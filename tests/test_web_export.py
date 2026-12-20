"""Regressão DOM + API local da exportação; fixtures sem rede externa."""

from io import BytesIO
import csv
import json
from pathlib import Path
import shutil
import socket
import subprocess
import threading
import time

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from fastapi.testclient import TestClient
from shapely import to_wkb
from shapely.affinity import translate
import uvicorn

from sicar_datahub.api import main
from sicar_datahub.engine import query
from test_backend_phase1 import BASE_POLYGON, fixture_rows


def test_export_matches_rendered_viewport(tmp_path, monkeypatch):
    if shutil.which("node") is None:
        pytest.skip("Node necessário para exercitar o JavaScript do portal")

    base = {**fixture_rows()[0], "condicao": "Aguardando análise"}
    outside = translate(BASE_POLYGON, xoff=2)
    rows = [base] * 601 + [
        {**base, "xmin": outside.bounds[0], "xmax": outside.bounds[2], "geometry": to_wkb(outside)},
        {**base, "cod_municipio_ibge": 1600279},
        {**base, "status_imovel": "CA"},
        {**base, "esg_grade": "B"},
        {**base, "overlap_count": 1},
        {**base, "m_fiscal": 3},
        {**base, "tipo_imovel": "AST"},
        {**base, "condicao": "Outro estágio"},
        {**base, "data_atualizacao": "2024-12-31T00:00:00Z"},
        {**base, "data_atualizacao": "2026-01-01T00:00:00Z"},
    ]
    rows = [
        {**r, "cod_imovel": f"AP-{r['cod_municipio_ibge']}-{idx:032X}",
         "geoid": f"GEOID-BR-AP-{idx:016X}"}
        for idx, r in enumerate(rows)
    ]
    parquet = tmp_path / "enriched" / "uf=AP" / "data.parquet"
    parquet.parent.mkdir(parents=True)
    table = pa.Table.from_pylist(rows)
    geo = {"version": "1.1.0", "primary_column": "geometry",
           "columns": {"geometry": {"encoding": "WKB", "geometry_types": ["Polygon"]}}}
    pq.write_table(table.replace_schema_metadata({b"geo": json.dumps(geo).encode()}), parquet)
    engine = query.CarQueryEngine(tmp_path / "enriched", tmp_path / "lakehouse", threads=1)
    monkeypatch.setattr(query, "_ENGINE_SINGLETON", engine)
    monkeypatch.setattr(main, "LGPD_AUDIT_LOG", tmp_path / "audit.jsonl")

    # Serve só no loopback, em porta efêmera, para o fetch real do JS.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(main.app, log_level="warning", lifespan="off"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(0.01)
            assert server.started
            script = Path(__file__).with_name("web_export_dom.cjs")
            result = subprocess.run(
                ["node", str(script), f"http://127.0.0.1:{port}", str(main.WEB_DIR / "app.js")],
                check=True, capture_output=True, text=True, timeout=30,
            )
            records = json.loads(result.stdout)
            assert records[0]["ids"] == [row["cod_imovel"] for row in rows[:600]]
            assert records[1]["ids"] == [rows[601]["cod_imovel"]]
            assert records[2]["ids"] == sorted(row["cod_imovel"] for row in rows)[:30]
            client = TestClient(main.app)
            for record in records:
                for url in record["urls"]:
                    response = client.get(url)
                    assert response.status_code == 200
                    if "format=geojson" in url:
                        ids = [feature["id"] for feature in response.json()["features"]]
                    elif "format=csv" in url:
                        ids = [row["cod_imovel"] for row in csv.DictReader(response.text.splitlines())]
                    else:
                        table = pq.read_table(BytesIO(response.content), columns=["cod_imovel"])
                        ids = table.column("cod_imovel").to_pylist()
                    assert ids == record["ids"], url
        except subprocess.CalledProcessError as error:
            pytest.fail(error.stderr)
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            engine.close()
