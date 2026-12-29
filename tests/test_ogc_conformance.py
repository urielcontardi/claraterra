"""Suíte automatizada de conformidade OGC API - Features - Part 1: Core (1.0).

Valida sistematicamente os requisitos obrigatórios das classes declaradas em
``/ogc/conformance``:
- http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/core
- http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/oas30
- http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/geojson

Nota metodológica: esta suíte comprova conformidade automatizada aos requisitos
Core/OAS30/GeoJSON da especificação OGC 17-069r4 em CI local; não substitui nem
alega certificação formal externa pelo OGC CITE / TEAM Engine.
"""

from __future__ import annotations

from datetime import datetime
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient

from sicar_datahub.api.main import app

client = TestClient(app)

CRS84 = "http://www.opengis.net/def/crs/OGC/1.3/CRS84"
REQUIRED_CONFORMANCE_CLASSES = {
    "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/core",
    "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/oas30",
    "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/geojson",
}


def _link_map(links: list[dict]) -> dict[str, dict]:
    return {link["rel"]: link for link in links}


def _path_with_query(href: str) -> str:
    parsed = urlsplit(href)
    return f"{parsed.path}?{parsed.query}" if parsed.query else parsed.path


def _iter_positions(coords):
    if isinstance(coords, (list, tuple)) and coords:
        if isinstance(coords[0], (int, float)):
            yield coords
        else:
            for part in coords:
                yield from _iter_positions(part)


def test_ogc_landing_page_links_and_resolution() -> None:
    resp = client.get("/ogc")
    assert resp.status_code == 200
    assert "application/json" in resp.headers["content-type"]

    body = resp.json()
    assert isinstance(body.get("title"), str) and body["title"].strip()
    assert isinstance(body.get("description"), str) and body["description"].strip()
    links = body.get("links")
    assert isinstance(links, list) and len(links) >= 4

    by_rel = _link_map(links)
    for rel in ("self", "service-desc", "conformance", "data"):
        assert rel in by_rel, f"Link obrigatório '{rel}' ausente em /ogc"
        assert by_rel[rel]["href"].startswith("http")
        assert by_rel[rel].get("type")

    # Todos os links declarados na landing page devem responder 200 OK
    for rel in ("self", "service-desc", "conformance", "data"):
        target = client.get(_path_with_query(by_rel[rel]["href"]))
        assert target.status_code == 200, f"Link '{rel}' ({by_rel[rel]['href']}) falhou com {target.status_code}"

    # Barra final opcional (/ogc/) deve responder igualmente
    assert client.get("/ogc/").status_code == 200


def test_ogc_conformance_declaration() -> None:
    resp = client.get("/ogc/conformance")
    assert resp.status_code == 200
    assert "application/json" in resp.headers["content-type"]

    body = resp.json()
    conforms_to = body.get("conformsTo")
    assert isinstance(conforms_to, list)
    assert len(conforms_to) == len(set(conforms_to)), "URIs duplicadas em conformsTo"
    assert REQUIRED_CONFORMANCE_CLASSES.issubset(set(conforms_to))


def test_ogc_openapi_service_desc_oas30() -> None:
    landing = client.get("/ogc").json()
    service_desc = _link_map(landing["links"])["service-desc"]
    assert "openapi" in service_desc["type"]

    oas_resp = client.get(_path_with_query(service_desc["href"]))
    assert oas_resp.status_code == 200
    doc = oas_resp.json()
    assert str(doc.get("openapi", "")).startswith("3.")
    assert "info" in doc and "paths" in doc

    paths = doc["paths"]
    for required_path in (
        "/ogc",
        "/ogc/conformance",
        "/ogc/collections",
        "/ogc/collections/{collection_id}",
        "/ogc/collections/{collection_id}/items",
        "/ogc/collections/{collection_id}/items/{feature_id}",
    ):
        assert required_path in paths, f"Rota OGC ausente na especificação OpenAPI: {required_path}"


def test_ogc_collections_and_single_collection_metadata() -> None:
    resp = client.get("/ogc/collections")
    assert resp.status_code == 200
    assert "application/json" in resp.headers["content-type"]

    body = resp.json()
    assert "self" in _link_map(body["links"])
    collections = body.get("collections")
    assert isinstance(collections, list) and len(collections) >= 1

    col = collections[0]
    assert col["id"] == "imoveis"
    assert col["itemType"] == "feature"
    assert CRS84 in col["crs"]

    extent = col.get("extent")
    assert isinstance(extent, dict)
    spatial = extent.get("spatial")
    assert isinstance(spatial, dict)
    assert spatial.get("crs") == CRS84
    bboxes = spatial.get("bbox")
    assert isinstance(bboxes, list) and len(bboxes) >= 1
    west, south, east, north = bboxes[0]
    assert -180.0 <= west <= east <= 180.0
    assert -90.0 <= south <= north <= 90.0

    temporal = extent.get("temporal")
    assert isinstance(temporal, dict)
    intervals = temporal.get("interval")
    assert isinstance(intervals, list) and len(intervals) >= 1 and len(intervals[0]) == 2

    col_links = _link_map(col["links"])
    assert "self" in col_links
    assert "items" in col_links
    assert col_links["items"]["type"] == "application/geo+json"

    # Endpoint individual da coleção deve refletir os mesmos metadados
    single = client.get("/ogc/collections/imoveis")
    assert single.status_code == 200
    assert single.json()["id"] == "imoveis"
    assert single.json()["extent"] == extent


def test_ogc_unknown_collection_returns_404() -> None:
    assert client.get("/ogc/collections/colecao_inexistente").status_code == 404
    assert client.get("/ogc/collections/colecao_inexistente/items").status_code == 404
    assert client.get("/ogc/collections/colecao_inexistente/items/QUALQUER-ID").status_code == 404


def test_ogc_items_geojson_core_and_pagination() -> None:
    resp = client.get("/ogc/collections/imoveis/items", params={"uf": "DF", "limit": 3, "offset": 0})
    assert resp.status_code == 200
    assert "application/geo+json" in resp.headers["content-type"]

    body = resp.json()
    assert body["type"] == "FeatureCollection"
    assert isinstance(body["features"], list)
    assert body["numberReturned"] == len(body["features"]) == 3
    assert body["numberMatched"] >= body["numberReturned"]

    # timeStamp RFC 3339 válido
    ts = body.get("timeStamp")
    assert isinstance(ts, str) and ts.endswith("Z")
    datetime.fromisoformat(ts.replace("Z", "+00:00"))

    links = _link_map(body["links"])
    assert "self" in links and links["self"]["type"] == "application/geo+json"
    assert "collection" in links and links["collection"]["type"] == "application/json"

    for feat in body["features"]:
        assert feat["type"] == "Feature"
        assert isinstance(feat["id"], str) and feat["id"]
        geom = feat["geometry"]
        assert geom["type"] in {"Polygon", "MultiPolygon"}
        for lon, lat in _iter_positions(geom["coordinates"]):
            assert -180.0 <= lon <= 180.0
            assert -90.0 <= lat <= 90.0
        props = feat["properties"]
        assert isinstance(props, dict)
        assert "geometry" not in props
        assert "cpf" not in props

    # Paginação next / prev quando houver mais registros
    if body["numberMatched"] > 3:
        assert "next" in links
        next_resp = client.get(_path_with_query(links["next"]["href"]))
        assert next_resp.status_code == 200
        next_body = next_resp.json()
        assert next_body["type"] == "FeatureCollection"
        assert "prev" in _link_map(next_body["links"])
        assert next_body["features"][0]["id"] != body["features"][0]["id"]


def test_ogc_items_bbox_and_datetime_filtering() -> None:
    sample = client.get("/ogc/collections/imoveis/items", params={"uf": "DF", "limit": 1}).json()
    feat = sample["features"][0]
    props = feat["properties"]
    bbox = f"{props['xmin']},{props['ymin']},{props['xmax']},{props['ymax']}"

    in_box = client.get("/ogc/collections/imoveis/items", params={"uf": "DF", "bbox": bbox, "limit": 10})
    assert in_box.status_code == 200
    assert "application/geo+json" in in_box.headers["content-type"]
    in_body = in_box.json()
    assert in_body["numberReturned"] >= 1
    assert any(f["id"] == feat["id"] for f in in_body["features"])

    # BBOX disjunto (oceano Atlântico distante) deve retornar 0 feições com 200 OK
    empty_box = client.get("/ogc/collections/imoveis/items", params={"uf": "DF", "bbox": "10,10,11,11", "limit": 5})
    assert empty_box.status_code == 200
    assert empty_box.json()["numberReturned"] == 0
    assert empty_box.json()["features"] == []

    # Filtro datetime aberto (intervalo RFC 3339 válido)
    dt_resp = client.get(
        "/ogc/collections/imoveis/items",
        params={"uf": "DF", "datetime": "2014-01-01T00:00:00Z/..", "limit": 2},
    )
    assert dt_resp.status_code == 200
    assert dt_resp.json()["numberReturned"] >= 1


def test_ogc_single_feature_and_404() -> None:
    sample = client.get("/ogc/collections/imoveis/items", params={"uf": "DF", "limit": 1}).json()
    fid = sample["features"][0]["id"]

    resp = client.get(f"/ogc/collections/imoveis/items/{fid}")
    assert resp.status_code == 200
    assert "application/geo+json" in resp.headers["content-type"]

    feat = resp.json()
    assert feat["type"] == "Feature"
    assert feat["id"] == fid
    assert feat["geometry"]["type"] in {"Polygon", "MultiPolygon"}
    assert feat["properties"]["cod_imovel"] == fid
    links = _link_map(feat["links"])
    assert "self" in links and links["self"]["type"] == "application/geo+json"
    assert "collection" in links

    missing = client.get("/ogc/collections/imoveis/items/DF-9999999-00000000000000000000000000000000")
    assert missing.status_code == 404


@pytest.mark.parametrize(
    "bad_bbox",
    [
        "invalido",
        "-48,-16,-47",
        "-48,-16,-47,-15,0",
        "-48,-15,-47,-16",  # south > north
        "-200,-16,-47,-15",  # longitude < -180
        "-48,-95,-47,-15",  # latitude < -90
        "nan,-16,-47,-15",
    ],
)
def test_ogc_invalid_bbox_returns_400(bad_bbox: str) -> None:
    resp = client.get("/ogc/collections/imoveis/items", params={"uf": "DF", "bbox": bad_bbox})
    assert resp.status_code == 400


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": -5},
        {"limit": 1001},
        {"limit": "nao_inteiro"},
        {"offset": -1},
        {"offset": "abc"},
        {"datetime": "2024-01-01"},
        {"datetime": "2025-01-01T00:00:00Z/2024-01-01T00:00:00Z"},
        {"datetime": "data-invalida"},
    ],
)
def test_ogc_invalid_query_params_return_400(params: dict) -> None:
    resp = client.get("/ogc/collections/imoveis/items", params={"uf": "DF", **params})
    assert resp.status_code == 400
