"""Recursos de feições compatíveis com OGC API - Features - Part 1: Core (1.0).

Conformidade verificada pela suíte automatizada ``tests/test_ogc_conformance.py``
(sem alegação de certificação formal externa OGC CITE / TEAM Engine).
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from sicar_datahub.engine.query import QueryFilters, get_engine

class OGCValidationRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def validated(request):
            try:
                return await handler(request)
            except RequestValidationError as exc:
                raise HTTPException(400, "Parâmetro de consulta inválido") from exc

        return validated


router = APIRouter(prefix="/ogc", tags=["OGC API - Features"], route_class=OGCValidationRoute)
CRS84 = "http://www.opengis.net/def/crs/OGC/1.3/CRS84"
GREGORIAN_TRS = "http://www.opengis.net/def/uom/ISO-8601/0/Gregorian"
COLLECTION = "imoveis"
DEFAULT_BRAZIL_BBOX: list[float] = [-73.9872, -33.7512, -34.7930, 5.2718]

OGC_CONFORMANCE_CLASSES: list[str] = [
    "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/core",
    "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/oas30",
    "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/geojson",
]


class GeoJSONResponse(JSONResponse):
    media_type = "application/geo+json"


def _link(href: Any, rel: str, media: str = "application/json", title: str | None = None) -> dict[str, str]:
    payload = {"href": str(href), "rel": rel, "type": media}
    if title:
        payload["title"] = title
    return payload


def _spatial_extent_bbox() -> list[float]:
    engine = get_engine()
    bboxes = getattr(engine, "_uf_full_bboxes", None) or {}
    if not bboxes:
        return list(DEFAULT_BRAZIL_BBOX)
    minx = min(bb[0] for bb in bboxes.values())
    miny = min(bb[1] for bb in bboxes.values())
    maxx = max(bb[2] for bb in bboxes.values())
    maxy = max(bb[3] for bb in bboxes.values())
    return [round(minx, 6), round(miny, 6), round(maxx, 6), round(maxy, 6)]


def _collection(request: Request, collection_id: str) -> dict[str, Any]:
    if collection_id != COLLECTION:
        raise HTTPException(404, "Coleção não encontrada")
    ufs = ", ".join(get_engine().get_telemetry()["ufs_loaded"])
    return {
        "id": COLLECTION,
        "title": f"Imóveis Rurais do CAR ({ufs})",
        "description": "Polígonos cadastrais do SICAR. O filtro datetime refere-se à última atualização.",
        "itemType": "feature",
        "crs": [CRS84],
        "extent": {
            "spatial": {
                "bbox": [_spatial_extent_bbox()],
                "crs": CRS84,
            },
            "temporal": {
                "interval": [["2014-01-01T00:00:00Z", None]],
                "trs": GREGORIAN_TRS,
            },
        },
        "links": [
            _link(request.url_for("ogc_collection", collection_id=COLLECTION), "self", title="Metadados da coleção"),
            _link(
                request.url_for("ogc_items", collection_id=COLLECTION),
                "items",
                GeoJSONResponse.media_type,
                title="Feições da coleção em GeoJSON",
            ),
        ],
    }


@router.get("", summary="OGC API Landing Page")
@router.get("/", include_in_schema=False)
def ogc_landing(request: Request) -> dict[str, Any]:
    return {
        "title": "Claraterra — OGC API - Features",
        "description": "Acesso geoespacial granular ao Cadastro Ambiental Rural em CRS84.",
        "links": [
            _link(request.url_for("ogc_landing"), "self", title="Landing page OGC API - Features"),
            _link(
                request.url_for("openapi"),
                "service-desc",
                "application/vnd.oai.openapi+json;version=3.0",
                title="Definição OpenAPI",
            ),
            _link(request.url_for("swagger_ui_html"), "service-doc", "text/html", title="Documentação interativa da API"),
            _link(request.url_for("ogc_conformance"), "conformance", title="Declaração de conformidade OGC"),
            _link(request.url_for("ogc_collections"), "data", title="Coleções de feições disponíveis"),
        ],
    }


@router.get("/conformance")
def ogc_conformance() -> dict[str, Any]:
    return {"conformsTo": list(OGC_CONFORMANCE_CLASSES)}


@router.get("/collections")
def ogc_collections(request: Request) -> dict[str, Any]:
    return {
        "links": [_link(request.url_for("ogc_collections"), "self", title="Lista de coleções")],
        "collections": [_collection(request, COLLECTION)],
    }


@router.get("/collections/{collection_id}")
def ogc_collection(request: Request, collection_id: str) -> dict[str, Any]:
    return _collection(request, collection_id)


def _bbox(raw: str | None) -> tuple[float, float, float, float] | None:
    if raw is None:
        return None
    try:
        west, south, east, north = map(float, raw.split(","))
        if (all(map(math.isfinite, (west, south, east, north)))
                and -180 <= west <= 180 and -180 <= east <= 180
                and -90 <= south <= north <= 90):
            return west, south, east, north
    except ValueError:
        pass
    raise HTTPException(400, "bbox deve conter quatro coordenadas válidas em CRS84: oeste,sul,leste,norte")


def _datetime(raw: str | None) -> tuple[str | None, str | None] | None:
    if raw is None:
        return None
    try:
        def parse(value: str) -> datetime:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})", value, re.I):
                raise ValueError
            return datetime.fromisoformat(value.upper().replace("Z", "+00:00"))

        if "/" not in raw:
            instant = parse(raw).isoformat()
            return instant, instant
        start, end = raw.split("/")
        left = None if start in {"", ".."} else parse(start)
        right = None if end in {"", ".."} else parse(end)
        if left is not None and right is not None and left > right:
            raise ValueError
        return left.isoformat() if left else None, right.isoformat() if right else None
    except ValueError:
        raise HTTPException(400, "datetime deve ser instante ou intervalo RFC 3339") from None


def _feature(item: dict) -> dict:
    return {
        "type": "Feature", "id": item["cod_imovel"], "geometry": item["geometry"],
        "properties": {k: v for k, v in item.items() if k != "geometry"},
    }


@router.get("/collections/{collection_id}/items", response_class=GeoJSONResponse)
def ogc_items(
    request: Request,
    collection_id: str,
    bbox: str | None = Query(None, description="CRS84: oeste,sul,leste,norte"),
    datetime_filter: str | None = Query(None, alias="datetime"),
    uf: str | None = Query(None),
    status_imovel: str | None = Query(None),
    esg_grade: str | None = Query(None),
    limit: int = Query(100),
    offset: int = Query(0),
) -> dict[str, Any]:
    if collection_id != COLLECTION:
        raise HTTPException(404, "Coleção não encontrada")
    if not 1 <= limit <= 1000 or not 0 <= offset <= 2**63 - 1:
        raise HTTPException(400, "limit deve estar entre 1 e 1000 e offset ser não negativo")
    res = get_engine().query_imoveis(QueryFilters(
        uf=uf, status_imovel=status_imovel, esg_grade=esg_grade, ogc_bbox=_bbox(bbox),
        ogc_datetime=_datetime(datetime_filter), limit=limit, offset=offset, include_geometry=True, geojson_crs84=True,
    ))
    links = [_link(request.url, "self", GeoJSONResponse.media_type),
             _link(request.url_for("ogc_collection", collection_id=COLLECTION), "collection")]

    def page(new_offset: int, rel: str) -> dict:
        url = request.url.include_query_params(limit=limit, offset=new_offset)
        return _link(url, rel, GeoJSONResponse.media_type)

    if offset + res["returned"] < res["total_matched"] and res["returned"]:
        links.append(page(offset + limit, "next"))
    if offset:
        links.append(page(max(0, offset - limit), "prev"))
    return {
        "type": "FeatureCollection",
        "timeStamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "numberMatched": res["total_matched"],
        "numberReturned": res["returned"],
        "links": links,
        "features": [_feature(item) for item in res["items"]],
    }


@router.get("/collections/{collection_id}/items/{feature_id}", response_class=GeoJSONResponse)
def ogc_item(request: Request, collection_id: str, feature_id: str) -> dict[str, Any]:
    if collection_id != COLLECTION:
        raise HTTPException(404, "Coleção não encontrada")
    engine = get_engine()
    res = engine.query_imoveis(QueryFilters(
        uf=engine.uf_hint(feature_id), cod_imovel=feature_id,
        limit=1, include_geometry=True, geojson_crs84=True,
    ))
    if not res["items"]:
        raise HTTPException(404, "Feição não encontrada")
    return {
        **_feature(res["items"][0]),
        "links": [
            _link(request.url, "self", GeoJSONResponse.media_type),
            _link(request.url_for("ogc_collection", collection_id=COLLECTION), "collection"),
        ],
    }
