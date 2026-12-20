"""Integração opt-in com SeaweedFS real, observando os Range GETs do DuckDB."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import os
import random
from threading import Thread
from urllib.parse import unquote, urlsplit
from uuid import uuid4

import httpx
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from sicar_datahub.engine.geoparquet import attach_geo_metadata
from sicar_datahub.engine.query import CarQueryEngine, QueryFilters
from sicar_datahub.engine.storage import RemoteSnapshot
from test_backend_phase1 import fixture_rows


@contextmanager
def observe_ranges(upstream):
    seen = []

    class Proxy(BaseHTTPRequestHandler):
        def _forward(self):
            headers = {k: v for k, v in self.headers.items()
                       if k.lower() in {"host", "range", "authorization", "x-amz-date", "x-amz-content-sha256"}}
            response = httpx.request(self.command, upstream + self.path, headers=headers, follow_redirects=False)
            seen.append((self.command, self.path, self.headers.get("Range"), response.status_code,
                         len(response.content), response.headers.get("Server", ""),
                         "Authorization" in self.headers))
            self.send_response(response.status_code)
            for name in ("accept-ranges", "content-range", "content-length", "content-type", "etag", "last-modified"):
                if name in response.headers:
                    self.send_header(name, response.headers[name])
            self.end_headers()
            if self.command == "GET":
                self.wfile.write(response.content)

        do_GET = _forward
        do_HEAD = _forward

        def log_message(self, *_):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Proxy) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", seen
        finally:
            server.shutdown()
            worker.join()


def test_seaweedfs_ranges_selective_projection(tmp_path, monkeypatch, request):
    endpoint = os.getenv("CAR_TEST_SEAWEEDFS")
    if not endpoint:
        pytest.skip("CAR_TEST_SEAWEEDFS não configurado (SeaweedFS descartável em loopback)")
    assert urlsplit(endpoint).hostname in {"localhost", "127.0.0.1"}, "Nunca execute contra produção"
    endpoint = endpoint.rstrip("/")
    bucket = "car-phase1-" + uuid4().hex[:12]
    path = "/snapshot/enriched/uf=AP/data.parquet"
    hist_path = "/snapshot/lakehouse/historico/uf=AP/data.parquet"
    rng = random.Random(4674)
    table = pa.Table.from_pylist(fixture_rows() * 10)
    table = table.append_column("campo_nunca_lido", pa.array([rng.randbytes(65536) for _ in range(len(table))]))
    buf = BytesIO()
    pq.write_table(attach_geo_metadata(table), buf, compression="zstd", row_group_size=5)
    obj = buf.getvalue()
    with httpx.Client(timeout=10) as client:
        client.put(f"{endpoint}/{bucket}").raise_for_status()
        def cleanup():
            with httpx.Client(timeout=10) as local:
                for key in (hist_path, path, ""):
                    local.delete(f"{endpoint}/{bucket}{key}")
        request.addfinalizer(cleanup)
        client.put(f"{endpoint}/{bucket}{path}", content=obj).raise_for_status()
        hist = BytesIO()
        pq.write_table(pa.Table.from_pylist([{
            "cod_imovel": fixture_rows()[0]["cod_imovel"], "dat_criacao": "2024-01-01T00:00:00Z",
            "status_imovel": "PE", "area": 15.0, "m_fiscal": 1.0,
            "tipo_imovel": "IRU", "flg_ativo": True,
        }]), hist)
        client.put(f"{endpoint}/{bucket}{hist_path}", content=hist.getvalue()).raise_for_status()
    for auth in ("anonymous", "env"):
        if auth == "env":
            # Credenciais sintéticas apenas para verificar emissão do cabeçalho SigV4.
            monkeypatch.setenv("AWS_ACCESS_KEY_ID", "car-phase1-test")
            monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test-secret-not-for-production")
            monkeypatch.delenv("AWS_SESSION_TOKEN", raising=False)
        with observe_ranges(endpoint) as (proxy, seen):
            remote = RemoteSnapshot(f"s3://{bucket}/snapshot", frozenset({"AP"}), frozenset(),
                                    proxy, auth)
            engine = CarQueryEngine(tmp_path / "empty", tmp_path / "lakehouse", remote=remote, threads=1)
            try:
                payload = engine.query_imoveis(QueryFilters(uf="AP", status_imovel="CA", limit=2))
                assert payload["total_matched"] == 10 and payload["returned"] == 2
                assert all(r["uf"] == "AP" and r["status_imovel"] == "CA" for r in payload["items"])
                gets = [row for row in seen if row[0] == "GET" and unquote(urlsplit(row[1]).path) == f"/{bucket}{path}"]
                assert gets and all(r[2] and r[2].startswith("bytes=") and r[3] == 206 for r in gets), seen
                assert all("SeaweedFS" in r[5] and r[6] == (auth == "env") for r in gets)
                body_bytes = sum(r[4] for r in gets)
                print(f"SeaweedFS {auth}: {len(gets)} Range GET 206, {body_bytes}/{len(obj)} bytes")
                assert 0 < body_bytes < len(obj)
            finally:
                engine.close()

    with observe_ranges(endpoint) as (proxy, seen):
        remote = RemoteSnapshot(f"{proxy}/{bucket}/snapshot", frozenset({"AP"}), frozenset({"AP"}))
        engine = CarQueryEngine(tmp_path / "empty", tmp_path / "lakehouse", remote=remote, threads=1)
        try:
            detail = engine.get_imovel_detail(fixture_rows()[0]["cod_imovel"])
            assert detail["historico_retificacoes"][0]["status_imovel"] == "PE"
            assert any(r[0] == "GET" and r[3] == 206 and "historico" in r[1] for r in seen)
        finally:
            engine.close()
