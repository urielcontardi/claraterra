"""OGC API - Features 1.0 (Core) — padrão internacional de interoperabilidade
adotado pela Kartverket (Noruega) e compatível com e-PING, QGIS 3.x+, ArcGIS e GeoPandas.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request

from sicar_datahub.engine.query import QueryFilters, get_engine

router = APIRouter(prefix="/ogc", tags=["OGC API - Features 1.0"])


@router.get("", summary="OGC API Landing Page")
@router.get("/", include_in_schema=False)
def ogc_landing(request: Request) -> dict[str, Any]:
    base = str(request.base_url).rstrip("/")
    return {
        "title": "CAR-ZeroLoad OGC API - Features (SICAR / CAR DPG)",
        "description": "Acesso geoespacial interoperável e granular ao Cadastro Ambiental Rural (SIRGAS 2000 / WGS84).",
        "links": [
            {"href": f"{base}/ogc", "rel": "self", "type": "application/json", "title": "Landing page"},
            {"href": f"{base}/openapi.json", "rel": "service-desc", "type": "application/vnd.oai.openapi+json;version=3.0", "title": "OpenAPI"},
            {"href": f"{base}/ogc/conformance", "rel": "conformance", "type": "application/json", "title": "Conformance"},
            {"href": f"{base}/ogc/collections", "rel": "data", "type": "application/json", "title": "Collections"},
        ],
    }


@router.get("/conformance", summary="OGC API Conformance Declaration")
def ogc_conformance() -> dict[str, Any]:
    return {
        "conformsTo": [
            "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/core",
            "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/oas30",
            "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/geojson",
        ]
    }


@router.get("/collections", summary="Lista de coleções geoespaciais disponíveis")
def ogc_collections(request: Request) -> dict[str, Any]:
    base = str(request.base_url).rstrip("/")
    tel = get_engine().get_telemetry()
    return {
        "links": [
            {"href": f"{base}/ogc/collections", "rel": "self", "type": "application/json"}
        ],
        "collections": [
            {
                "id": "imoveis",
                "title": f"Imóveis Rurais do CAR ({', '.join(tel.get('ufs_loaded', []))})",
                "description": "Polígonos reais do SICAR enriquecidos com Passaporte GeoID, Qualidade ISO 19157, Score ESG e Sobreposições.",
                "extent": {
                    "spatial": {"bbox": [[-74.0, -34.0, -34.0, 6.0]]},
                    "temporal": {"interval": [["2014-01-01T00:00:00Z", None]]},
                },
                "itemType": "feature",
                "crs": ["http://www.opengis.net/def/crs/OGC/1.3/CRS84"],
                "links": [
                    {"href": f"{base}/ogc/collections/imoveis/items", "rel": "items", "type": "application/geo+json", "title": "Items (GeoJSON)"}
                ],
            }
        ],
    }


@router.get("/collections/imoveis/items", summary="Itens GeoJSON compatíveis com QGIS / OGC API Features")
def ogc_items(
    request: Request,
    bbox: str | None = Query(None, description="minLon,minLat,maxLon,maxLat"),
    uf: str | None = Query(None),
    status_imovel: str | None = Query(None),
    esg_grade: str | None = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    bbox_tuple = None
    if bbox:
        parts = [p.strip() for p in bbox.split(",")]
        if len(parts) != 4:
            raise HTTPException(status_code=400, detail="bbox inválido")
        bbox_tuple = tuple(float(p) for p in parts)  # type: ignore[assignment]

    res = get_engine().query_imoveis(
        QueryFilters(
            uf=uf,
            status_imovel=status_imovel,
            esg_grade=esg_grade,
            bbox=bbox_tuple,
            limit=limit,
            offset=offset,
            include_geometry=True,
        )
    )
    base = str(request.base_url).rstrip("/")
    links = [
        {"href": str(request.url), "rel": "self", "type": "application/geo+json"}
    ]
    if offset + limit < res["total_matched"]:
        links.append(
            {
                "href": f"{base}/ogc/collections/imoveis/items?limit={limit}&offset={offset + limit}",
                "rel": "next",
                "type": "application/geo+json",
            }
        )
    return {
        "type": "FeatureCollection",
        "numberMatched": res["total_matched"],
        "numberReturned": res["returned"],
        "links": links,
        "features": [
            {
                "type": "Feature",
                "id": item["cod_imovel"],
                "geometry": item["geometry"],
                "properties": {k: v for k, v in item.items() if k != "geometry"},
            }
            for item in res["items"]
        ],
    }
