"""Regressões do runtime; não dependem dos Parquets nacionais."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from io import BytesIO
import json
from pathlib import Path
import threading

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from fastapi.testclient import TestClient
from shapely import from_wkb, to_wkb
from shapely.geometry import MultiPolygon, Polygon

from sicar_datahub.api import main
from sicar_datahub.engine import query
from sicar_datahub.engine.geoid import canonical_geoid_v2
from sicar_datahub.engine.nlp import answer_natural_language
from sicar_datahub.engine.query import CarQueryEngine, QueryFilters
from sicar_datahub.engine.storage import RemoteSnapshot


BASE_POLYGON = Polygon([(-51.2, 0), (-51, 0), (-51, 0.2), (-51.2, 0.2), (-51.2, 0)])


def fixture_rows() -> list[dict]:
    rows = []
    for idx, (status, grade, updated) in enumerate(
        [("AT", "A", "2025-01-02T00:00:00Z"), ("AT", "A", "2025-01-02T00:00:00Z"),
         ("AT", "A", "2024-01-02T00:00:00Z"), ("AT", "B", "2025-01-02T00:00:00Z"),
         ("CA", "A", "2025-01-02T00:00:00Z")]
    ):
        rows.append({
            "cod_imovel": f"AP-1600303-{idx:032X}", "geoid": f"GEOID-BR-AP-{idx:016X}",
            "municipio": "Macapa", "cod_municipio_ibge": 1600303,
            "status_imovel": status, "condicao": "", "tipo_imovel": "IRU", "area": 20.0,
            "m_fiscal": 1.0, "is_small_property": True, "dat_criacao": "2023-01-01T00:00:00Z",
            "data_atualizacao": updated, "centroid_lon": -51.1, "centroid_lat": 0.1,
            "xmin": -51.2, "ymin": 0.0, "xmax": -51.0, "ymax": 0.2, "geom_valid": True,
            "overlap_count": 0, "overlap_pct": 0.0, "rectification_count": 0,
            "iso19157_score": 99.0, "iso19157_notes": "", "esg_grade": grade,
            "esg_score": 90, "esg_reason": "", "cluster_id": 1, "cluster_name": "Teste",
            "geometry": to_wkb(BASE_POLYGON),
        })
    return rows


def write_fixture_snapshot(path: Path) -> CarQueryEngine:
    root = path / "enriched"
    parquet = root / "uf=AP" / "data.parquet"
    parquet.parent.mkdir(parents=True)
    rows = fixture_rows()
    # Triângulo cujo envelope cruza a caixa de teste, mas cuja geometria não cruza.
    rows.append({**rows[0], "cod_imovel": "AP-1600303-TRIANGULO", "esg_grade": "T",
                 "geometry": to_wkb(Polygon([(-51.2, 0), (-51, 0), (-51, 0.2)]))})
    table = pa.Table.from_pylist(rows)
    geo = {"version": "1.1.0", "primary_column": "geometry",
           "columns": {"geometry": {"encoding": "WKB", "geometry_types": ["Polygon"]}}}
    pq.write_table(table.replace_schema_metadata({b"geo": json.dumps(geo).encode()}), parquet)
    return CarQueryEngine(root, path / "lakehouse", pool_size=4, threads=1)


@pytest.fixture
def client(tmp_path, monkeypatch):
    with query._ENGINE_LOCK:
        monkeypatch.setattr(query, "_ENGINE_SINGLETON", write_fixture_snapshot(tmp_path))
    monkeypatch.setattr(main, "LGPD_AUDIT_LOG", tmp_path / "events.jsonl")
    monkeypatch.delenv("CAR_AUDIT_HMAC_KEY", raising=False)
    monkeypatch.delenv("CAR_AUDIT_KEY_ID", raising=False)
    with TestClient(main.app) as client:
        yield client


def test_ogc_links_filter_and_item(client):
    root = "/ogc/collections/imoveis"
    assert client.get("/ogc").status_code == 200
    assert client.get(root).json()["links"][1]["href"].endswith(root + "/items")
    assert client.get("/ogc/collections/desconhecida").status_code == 404
    params = {"uf": "AP", "status_imovel": "AT", "esg_grade": "A", "limit": 1,
              "bbox": "-52,-1,-50,1", "datetime": "2025-01-01T00:00:00Z/.."}
    first = client.get(root + "/items", params=params)
    assert first.headers["content-type"] == "application/geo+json"
    a = first.json()
    assert a["numberMatched"] == 2 and a["numberReturned"] == 1
    next_url = next(link["href"] for link in a["links"] if link["rel"] == "next")
    b = client.get(next_url).json()
    assert b["numberMatched"] == 2 and b["numberReturned"] == 1
    assert a["features"][0]["id"] < b["features"][0]["id"]
    assert not any(link["rel"] == "next" for link in b["links"])
    prev_url = next(link["href"] for link in b["links"] if link["rel"] == "prev")
    assert client.get(prev_url).json()["features"] == a["features"]
    item = client.get(root + "/items/" + a["features"][0]["id"])
    assert item.headers["content-type"] == "application/geo+json"
    assert item.json()["geometry"] == a["features"][0]["geometry"]
    assert client.get(root + "/items/AP-inexistente").status_code == 404
    assert client.get(root + "/items", params={"uf": "DF"}).json()["numberMatched"] == 0
    actual = client.get(root + "/items", params={"bbox": "-51.19,0.15,-51.18,0.18", "esg_grade": "T"})
    assert actual.json()["numberMatched"] == 0
    for params in ({"bbox": "NaN,0,10,100"}, {"bbox": "a,1,b,2"}, {"datetime": "2025-01-01"}, {"limit": 0}):
        assert client.get(root + "/items", params=params).status_code == 400
    wrapped = client.get(root + "/items", params={"bbox": "177,-10,-170,10"})
    assert wrapped.status_code == 200 and wrapped.json()["numberMatched"] == 0


def test_geoparquet_metadata_and_filter(client):
    response = client.get("/api/v1/export", params={"format": "geoparquet", "uf": "AP", "limit": 2})
    assert response.status_code == 200
    table = pq.read_table(BytesIO(response.content))
    geo = json.loads(table.schema.metadata[b"geo"])
    assert geo["version"] == "1.1.0" and geo["primary_column"] == "geometry"
    col = geo["columns"]["geometry"]
    assert col["encoding"] == "WKB" and col["geometry_types"] == ["Polygon"]
    assert col["crs"]["id"] == {"authority": "EPSG", "code": 4674}
    assert col["crs"]["datum"]["ellipsoid"]["name"] == "GRS 1980"
    assert col["crs"]["coordinate_system"]["axis"][1]["direction"] == "east"
    assert all(field in table.column_names for field in ("xmin", "ymin", "xmax", "ymax"))
    assert table.num_rows == 2 and from_wkb(table["geometry"][0].as_py()).equals(BASE_POLYGON)
    empty = client.get("/api/v1/export", params={"format": "geoparquet", "uf": "DF"})
    assert pq.read_table(BytesIO(empty.content)).num_rows == 0


def test_concurrent_cold_pool_and_cache(tmp_path, monkeypatch):
    engine = write_fixture_snapshot(tmp_path)
    monkeypatch.setattr(query, "_ENGINE_SINGLETON", None)
    constructed = []
    def build(*args, **kwargs):
        constructed.append(True)
        return engine
    monkeypatch.setattr(query, "CarQueryEngine", build)
    original = engine._pool._open
    active = threading.Barrier(4, timeout=10)
    conns = []
    try:
        # Quatro aberturas precisam alcançar a barreira simultaneamente.
        # Um lock global envolvendo consulta ou abertura causaria BrokenBarrierError.
        def open_in_parallel():
            con = original()
            conns.append(con)
            active.wait()
            return con
        monkeypatch.setattr(engine._pool, "_open", open_in_parallel)

        def search(offset):
            return query.get_engine().query_imoveis(QueryFilters(uf="AP", limit=1, offset=offset))["items"][0]

        with ThreadPoolExecutor(max_workers=4) as workers:
            results = list(workers.map(search, range(4)))
        assert len(set(row["cod_imovel"] for row in results)) == 4
        assert len(constructed) == 1 and len(conns) == 4
        results[0]["uf"] = "mutado"
        assert search(0)["uf"] == "AP"
        engine.get_imovel_detail(results[1]["cod_imovel"])
        assert "historico_retificacoes" not in search(1)
        assert engine.get_telemetry()["cache_hits"] >= 2
    finally:
        query.close_engine()
    with pytest.raises(RuntimeError, match="encerrado"):
        with engine.connection():
            pass
    for con in conns:
        with pytest.raises(Exception, match="closed"):
            con.execute("SELECT 1")


def test_audit_without_key_and_after_rotation(client, tmp_path, monkeypatch):
    result = client.get("/api/v1/imoveis/identificador-teste", params={"secret": "not-in-log"})
    assert result.status_code == 404
    log = tmp_path / "events.jsonl"
    event = json.loads(log.read_text().splitlines()[0])
    assert event["route"] == "/api/v1/imoveis/{cod_or_geoid}"
    assert "client_hash" not in event and "identificador-teste" not in log.read_text()
    monkeypatch.setenv("CAR_AUDIT_HMAC_KEY", "test-key-a" * 4)
    monkeypatch.setenv("CAR_AUDIT_KEY_ID", "k1")
    identity = main.AuditIdentity.from_env()
    main.app.state.audit_identity = identity
    client.get("/ogc")
    client.get("/ogc")
    monkeypatch.setenv("CAR_AUDIT_HMAC_KEY", "test-key-b" * 4)
    monkeypatch.setenv("CAR_AUDIT_KEY_ID", "k2")
    main.app.state.audit_identity = main.AuditIdentity.from_env()
    client.get("/ogc")
    a, b, rotated = [json.loads(line) for line in log.read_text().splitlines()[1:]]
    assert a["client_hash"] == b["client_hash"] != rotated["client_hash"]
    assert a["client_hash_key_id"] == "k1" and rotated["client_hash_key_id"] == "k2"
    assert "test-key-" not in log.read_text() and "not-in-log" not in log.read_text()
    assert log.stat().st_mode & 0o777 == 0o600
    main.app.state.audit_identity = None


def test_nlp_real_municipalities_and_v1_geoid(client):
    r = answer_natural_language("Liste imóveis em Macapá atualizados nos últimos 30 dias", today=date(2025, 1, 31))
    assert r["map_filters"] == {"uf": "AP", "municipio": "Macapá", "cod_municipio_ibge": 1600303,
                                "updated_since": "2025-01-01"}
    assert r["rows"] and "cod_municipio_ibge = 1600303" in r["sql"]
    porto = answer_natural_language("Liste imóveis em Porto Grande")
    assert porto["map_filters"]["cod_municipio_ibge"] == 1600535 and "min_mf" not in porto["map_filters"]
    ambiguous = answer_natural_language("Liste imóveis em Bom Jesus")
    assert ambiguous["sql"] is None and "IBGE 2201903" in ambiguous["answer"]
    entry = fixture_rows()[0]
    found = client.get(f"/api/v1/esg-check/{entry['geoid'].lower()}")
    assert found.status_code == 200 and found.json()["result"]["geoid"] == entry["geoid"]


def test_geoid_candidate_canonicalizes_polygon_order_orientation_and_endianness():
    a = BASE_POLYGON
    ring = list(a.exterior.coords)[:-1]
    ring = ring[1:] + ring[:1]
    rotated = Polygon(ring[::-1])
    b = Polygon([(-50, 0), (-49, 0), (-49, 1), (-50, 1)])
    x = canonical_geoid_v2(to_wkb(MultiPolygon([a, b]), byte_order=0), " ap ")
    y = canonical_geoid_v2(to_wkb(MultiPolygon([b, rotated]), byte_order=1), "AP")
    assert x == y and x.startswith("GEOID-V2-BR-AP-")
    assert x != canonical_geoid_v2(to_wkb(MultiPolygon([b, rotated])), "PA")


def test_remote_configuration_requires_explicit_partitions():
    with pytest.raises(ValueError, match="CAR_PARQUET_UFS"):
        RemoteSnapshot("s3://test/path", frozenset(), frozenset())
    with pytest.raises(ValueError, match="CAR_HISTORY_UFS"):
        RemoteSnapshot("s3://test/path", frozenset({"AP"}), frozenset({"DF"}))
    with pytest.raises(ValueError, match="credenciais"):
        RemoteSnapshot("https://user:pw@example.test/path", frozenset({"AP"}), frozenset())


def test_nl_query_then_geoparquet_export_reuses_pool_cleanly(client):
    nl_data = client.post("/api/v1/nl-query", json={"question": "Liste imóveis ativos no AP"})
    assert nl_data.status_code == 200
    body = nl_data.json()
    assert body["mode"] == "nl_to_spatial_sql"
    # Vírgulas entre critérios em português não podem virar ponto.
    assert "UF = AP, Status = AT" in body["answer"]

    export = client.get("/api/v1/export", params={"format": "geoparquet", "uf": "AP", "limit": 5})
    assert export.status_code == 200
    table = pq.read_table(BytesIO(export.content))
    assert b"geo" in table.schema.metadata
    assert table.num_rows == 5

    nl_norm = client.post("/api/v1/nl-query", json={"question": "o que e lgpd e geoid?"})
    assert nl_norm.status_code == 200
    norm = nl_norm.json()
    assert norm["mode"] == "normative_knowledge"
    combined = f"{norm['answer']} {norm['reference']}".lower()
    assert "fao" not in combined and "agstack" not in combined and "eudr" not in combined


def test_knowledge_then_geoparquet_export_reuses_pool_cleanly(client):
    kh = client.get("/api/v1/knowledge")
    assert kh.status_code == 200
    assert kh.json()["live_dataset"]["total_records"] > 0

    export = client.get("/api/v1/export", params={"format": "geoparquet", "uf": "AP", "limit": 5})
    assert export.status_code == 200
    table = pq.read_table(BytesIO(export.content))
    assert b"geo" in table.schema.metadata
    assert table.num_rows == 5
