"""Suite de testes automatizados (pytest) — Claraterra (InovaCAR Desafio 3)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from sicar_datahub.api.main import app

client = TestClient(app)


def test_health() -> None:
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["service"] == "claraterra"
    assert body["license"] == "GPL-3.0"
    assert body["rer_dsp_compatible"] is False
    assert r.headers.get("X-Claraterra-Version") == body["version"]
    assert r.headers.get("X-LGPD-Personal-Data") == "not-assessed"


def test_granular_query_and_legacy_estimates() -> None:
    r = client.get("/api/v1/imoveis", params={"uf": "DF", "max_mf": 4.0, "limit": 20})
    assert r.status_code == 200
    data = r.json()
    assert data["total_matched"] > 0
    assert 0 < data["returned"] <= 20
    tel = data["telemetry"]
    assert tel["bandwidth_saved_bytes"] == max(0, tel["traditional_wfs_bytes"] - tel["bytes_served"])
    for item in data["items"]:
        assert item["uf"] == "DF"
        assert item["m_fiscal"] <= 4.0
        assert item["geoid"].startswith("GEOID-BR-DF-")


def test_imovel_detail_and_esg_geoid() -> None:
    sample = client.get("/api/v1/imoveis", params={"uf": "DF", "limit": 5}).json()["items"]
    assert len(sample) > 0
    cod = sample[0]["cod_imovel"]
    geoid = sample[0]["geoid"]

    r_det = client.get(f"/api/v1/imoveis/{cod}")
    assert r_det.status_code == 200
    det = r_det.json()
    assert det["cod_imovel"] == cod
    assert det["geoid"] == geoid
    assert "geometry" in det
    assert "historico_retificacoes" in det

    # Lookup pelo identificador geométrico legado; não prova anonimato.
    r_esg = client.get(f"/api/v1/esg-check/{geoid}")
    assert r_esg.status_code == 200
    esg = r_esg.json()
    assert esg["lgpd_compliant"] is False
    assert "Não implica anonimato" in esg["privacy_scope"]
    assert esg["result"]["lgpd_personal_data_exposed"] is False
    assert esg["result"]["esg_grade"] in {"A", "B", "C", "D"}

    # Lote bancário
    codes = [i["cod_imovel"] for i in sample[:3]]
    r_batch = client.post("/api/v1/esg-check/batch", json={"codes": codes})
    assert r_batch.status_code == 200
    assert r_batch.json()["found"] == len(codes)


def test_point_in_polygon_and_bbox() -> None:
    sample = client.get("/api/v1/imoveis", params={"uf": "DF", "limit": 1}).json()["items"][0]
    lat, lon = sample["centroid_lat"], sample["centroid_lon"]
    r_pt = client.get("/api/v1/imoveis", params={"uf": "DF", "lat": lat, "lon": lon, "limit": 5})
    assert r_pt.status_code == 200
    assert r_pt.json()["total_matched"] >= 1

    bbox = f"{sample['xmin']},{sample['ymin']},{sample['xmax']},{sample['ymax']}"
    r_bb = client.get("/api/v1/imoveis", params={"uf": "DF", "bbox": bbox, "limit": 10})
    assert r_bb.status_code == 200
    assert r_bb.json()["total_matched"] >= 1


def test_exports_geojson_csv_geoparquet() -> None:
    for fmt, expected_ct in [
        ("geojson", "application/geo+json"),
        ("csv", "text/csv"),
        ("geoparquet", "application/vnd.apache.parquet"),
    ]:
        r = client.get("/api/v1/export", params={"uf": "DF", "format": fmt, "limit": 25})
        assert r.status_code == 200
        assert expected_ct in r.headers["content-type"]
        assert len(r.content) > 100


def test_date_range_filters_query_and_export() -> None:
    r = client.get(
        "/api/v1/imoveis",
        params={
            "uf": "DF",
            "updated_since": "2024-01-01",
            "updated_before": "2024-12-31",
            "limit": 50,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["total_matched"] > 0
    assert body["returned"] > 0
    for item in body["items"]:
        dt = item["data_atualizacao"][:10]
        assert "2024-01-01" <= dt <= "2024-12-31"

    r_created = client.get(
        "/api/v1/imoveis",
        params={
            "uf": "DF",
            "created_after": "2020-01-01",
            "created_before": "2021-12-31",
            "limit": 30,
        },
    )
    assert r_created.status_code == 200
    c_body = r_created.json()
    assert c_body["total_matched"] > 0
    for item in c_body["items"]:
        cdt = item["dat_criacao"][:10]
        assert "2020-01-01" <= cdt <= "2021-12-31"

    r_exp = client.get(
        "/api/v1/export",
        params={
            "uf": "DF",
            "format": "geojson",
            "updated_since": "2024-01-01",
            "updated_before": "2024-12-31",
            "limit": 15,
        },
    )
    assert r_exp.status_code == 200
    fc = r_exp.json()
    assert fc["type"] == "FeatureCollection"
    assert fc["numberMatched"] == body["total_matched"]
    assert 0 < len(fc["features"]) <= 15
    for feat in fc["features"]:
        dt = feat["properties"]["data_atualizacao"][:10]
        assert "2024-01-01" <= dt <= "2024-12-31"


def test_ogc_api_features() -> None:
    assert client.get("/ogc").status_code == 200
    conf = client.get("/ogc/conformance")
    assert conf.status_code == 200
    conforms_to = conf.json()["conformsTo"]
    assert "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/core" in conforms_to
    assert "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/oas30" in conforms_to
    assert "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/geojson" in conforms_to

    colls = client.get("/ogc/collections")
    assert colls.status_code == 200
    assert colls.json()["collections"][0]["id"] == "imoveis"

    items = client.get("/ogc/collections/imoveis/items", params={"uf": "DF", "limit": 5})
    assert items.status_code == 200
    body = items.json()
    assert body["type"] == "FeatureCollection"
    assert len(body["features"]) == 5


def test_timeline_intelligence_nlp_and_knowledge() -> None:
    tl = client.get("/api/v1/timeline")
    assert tl.status_code == 200
    assert tl.json()["kpis"]["total_imoveis"] > 0

    intel = client.get("/api/v1/intelligence")
    assert intel.status_code == 200
    assert len(intel.json()["clusters"]) >= 2

    nl1 = client.post("/api/v1/nl-query", json={"question": "Imóveis ativos até 4 módulos fiscais no DF com sobreposição"})
    assert nl1.status_code == 200
    assert nl1.json()["mode"] == "nl_to_spatial_sql"
    assert "SELECT" in nl1.json()["sql"]

    nl2 = client.post("/api/v1/nl-query", json={"question": "O que significa status PE no CAR?"})
    assert nl2.status_code == 200
    assert nl2.json()["mode"] == "normative_knowledge"

    kh = client.get("/api/v1/knowledge")
    assert kh.status_code == 200
    assert kh.json()["live_dataset"]["total_records"] > 0
    assert len(kh.json()["data_dictionary"]) >= 8


def test_map_clusters_and_simplified_bbox_polygons() -> None:
    r1 = client.get("/api/v1/map/clusters")
    assert r1.status_code == 200
    body = r1.json()
    assert body["total_ufs"] >= 2
    assert body["total_imoveis"] > 0
    assert len(body["clusters"]) == body["total_ufs"]

    top = body["clusters"][0]
    for key in (
        "uf",
        "total_imoveis",
        "area_total_ha",
        "overlap_pct",
        "avg_esg_score",
        "centroid_lat",
        "centroid_lon",
        "bbox",
    ):
        assert key in top
    assert len(top["bbox"]) == 4

    # Segunda chamada deve vir do cache em memória em < 20 ms
    r2 = client.get("/api/v1/map/clusters")
    assert r2.status_code == 200
    body2 = r2.json()
    assert body2["telemetry"]["cache_hit"] is True
    assert body2["telemetry"]["latency_ms"] < 20.0

    # Consulta espacial com bbox + simplify=true retornando polígonos simplificados
    r_geo = client.get(
        "/api/v1/imoveis",
        params={
            "uf": "DF",
            "bbox": "-48.05,-15.90,-47.70,-15.65",
            "include_geometry": True,
            "simplify": True,
            "limit": 200,
        },
    )
    assert r_geo.status_code == 200
    gbody = r_geo.json()
    assert gbody["total_matched"] > 0
    assert gbody["returned"] > 0
    assert gbody["items"][0]["geometry"]["type"] in {"Polygon", "MultiPolygon"}
