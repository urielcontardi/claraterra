"""Rotas REST de Acesso Granular, Exportação Pré-Filtrada, ESG/GeoID e Telemetria."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field

from sicar_datahub.config import BENCHMARKS_DIR
from sicar_datahub.engine.query import QueryFilters, get_engine

router = APIRouter(prefix="/api/v1", tags=["Dados Granulares & ESG"])


class EsgBatchRequest(BaseModel):
    codes: list[str] = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Lista de códigos CAR ou GeoIDs para pré-triagem em lote.",
    )


def _parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if not bbox:
        return None
    parts = [p.strip() for p in bbox.split(",")]
    if len(parts) != 4:
        raise HTTPException(status_code=400, detail="bbox deve ter 4 valores: minLon,minLat,maxLon,maxLat")
    try:
        vals = tuple(float(p) for p in parts)
        return (vals[0], vals[1], vals[2], vals[3])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="bbox contém valores numéricos inválidos") from exc


@router.get("/imoveis", summary="Consulta granular pré-filtrada (sem download da base completa)")
def list_imoveis(
    uf: str | None = Query(None, description="Sigla UF (ex: DF, AP)"),
    municipio: str | None = Query(None, description="Filtro parcial por nome do município"),
    cod_municipio_ibge: int | None = Query(None),
    cod_imovel: str | None = Query(None),
    geoid: str | None = Query(None, description="Identificador geométrico legado, não anonimizado"),
    status_imovel: str | None = Query(None, description="AT, PE, SU, CA"),
    condicao: str | None = Query(None, description="Filtro parcial na condição de análise"),
    tipo_imovel: str | None = Query(None, description="IRU, AST, PCT"),
    min_area: float | None = Query(None),
    max_area: float | None = Query(None),
    min_mf: float | None = Query(None, description="Módulos fiscais mínimo"),
    max_mf: float | None = Query(None, description="Limite superior de módulos fiscais; não comprova agricultura familiar"),
    iru_ate_4_mf: bool | None = Query(None, description="IRU com 0 < MF ≤ 4"),
    updated_since: str | None = Query(None, description="Data ISO mínima de atualização (ex: 2024-01-01)"),
    updated_before: str | None = Query(None, description="Data ISO máxima de atualização (ex: 2024-12-31)"),
    created_after: str | None = Query(None, description="Data ISO mínima de criação (ex: 2024-01-01)"),
    created_before: str | None = Query(None, description="Data ISO máxima de criação (ex: 2024-12-31)"),
    esg_grade: str | None = Query(None, description="A, B, C ou D"),
    cluster_name: str | None = Query(None),
    has_overlap: bool | None = Query(None),
    min_overlap_pct: float | None = Query(None),
    bbox: str | None = Query(None, description="minLon,minLat,maxLon,maxLat"),
    lat: float | None = Query(None, description="Latitude para consulta point-in-polygon"),
    lon: float | None = Query(None, description="Longitude para consulta point-in-polygon"),
    include_geometry: bool = Query(False, description="Incluir polígono GeoJSON"),
    simplify: bool = Query(
        False,
        description="Simplificar levemente geometrias (ST_SimplifyPreserveTopology) para visualização rápida no mapa",
    ),
    limit: int = Query(150, ge=1, le=2000),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    f = QueryFilters(
        uf=uf,
        municipio=municipio,
        cod_municipio_ibge=cod_municipio_ibge,
        cod_imovel=cod_imovel,
        geoid=geoid,
        status_imovel=status_imovel,
        condicao=condicao,
        tipo_imovel=tipo_imovel,
        min_area=min_area,
        max_area=max_area,
        min_mf=min_mf,
        max_mf=max_mf,
        iru_ate_4_mf=iru_ate_4_mf,
        updated_since=updated_since,
        updated_before=updated_before,
        created_after=created_after,
        created_before=created_before,
        esg_grade=esg_grade,
        cluster_name=cluster_name,
        has_overlap=has_overlap,
        min_overlap_pct=min_overlap_pct,
        bbox=_parse_bbox(bbox),
        lat=lat,
        lon=lon,
        limit=limit,
        offset=offset,
        include_geometry=include_geometry,
        simplify=simplify,
    )
    return get_engine().query_imoveis(f)


@router.get("/map/clusters", summary="Resumo espacial por UF (27 estados) para visão nacional com bolhas proporcionais")
def map_clusters(
    municipio: str | None = Query(None),
    cod_municipio_ibge: int | None = Query(None),
    condicao: str | None = Query(None),
    status_imovel: str | None = Query(None, description="AT, PE, SU, CA"),
    tipo_imovel: str | None = Query(None, description="IRU, AST, PCT"),
    esg_grade: str | None = Query(None, description="A, B, C ou D"),
    has_overlap: bool | None = Query(None),
    min_mf: float | None = Query(None),
    max_mf: float | None = Query(None),
    iru_ate_4_mf: bool | None = Query(None, description="IRU com 0 < MF ≤ 4"),
    updated_since: str | None = Query(None),
    updated_before: str | None = Query(None),
) -> dict[str, Any]:
    f = QueryFilters(
        municipio=municipio,
        cod_municipio_ibge=cod_municipio_ibge,
        condicao=condicao,
        status_imovel=status_imovel,
        tipo_imovel=tipo_imovel,
        esg_grade=esg_grade,
        has_overlap=has_overlap,
        min_mf=min_mf,
        max_mf=max_mf,
        iru_ate_4_mf=iru_ate_4_mf,
        updated_since=updated_since,
        updated_before=updated_before,
    )
    return get_engine().get_map_clusters(f)


@router.get(
    "/imoveis/{cod_or_geoid}",
    summary="Detalhe de um imóvel (datas de criação/atualização e histórico quando disponível na UF)",
)
def get_imovel(cod_or_geoid: str) -> dict[str, Any]:
    detail = get_engine().get_imovel_detail(cod_or_geoid)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Imóvel ou GeoID não encontrado: {cod_or_geoid}")
    return detail


@router.get("/export", summary="Exportação otimizada pré-filtrada (GeoJSON, CSV ou GeoParquet)")
def export_imoveis(
    format: str = Query("geojson", pattern="^(geojson|csv|geoparquet)$"),
    uf: str | None = Query(None),
    municipio: str | None = Query(None),
    cod_municipio_ibge: int | None = Query(None),
    status_imovel: str | None = Query(None),
    condicao: str | None = Query(None),
    tipo_imovel: str | None = Query(None),
    max_mf: float | None = Query(None),
    min_mf: float | None = Query(None),
    iru_ate_4_mf: bool | None = Query(None, description="IRU com 0 < MF ≤ 4"),
    updated_since: str | None = Query(None, description="Data ISO mínima de atualização (ex: 2024-01-01)"),
    updated_before: str | None = Query(None, description="Data ISO máxima de atualização (ex: 2024-12-31)"),
    created_after: str | None = Query(None, description="Data ISO mínima de criação (ex: 2024-01-01)"),
    created_before: str | None = Query(None, description="Data ISO máxima de criação (ex: 2024-12-31)"),
    esg_grade: str | None = Query(None),
    has_overlap: bool | None = Query(None),
    bbox: str | None = Query(None),
    limit: int = Query(1000, ge=1, le=5000),
) -> Response:
    f = QueryFilters(
        uf=uf,
        municipio=municipio,
        cod_municipio_ibge=cod_municipio_ibge,
        status_imovel=status_imovel,
        condicao=condicao,
        tipo_imovel=tipo_imovel,
        max_mf=max_mf,
        min_mf=min_mf,
        iru_ate_4_mf=iru_ate_4_mf,
        updated_since=updated_since,
        updated_before=updated_before,
        created_after=created_after,
        created_before=created_before,
        esg_grade=esg_grade,
        has_overlap=has_overlap,
        bbox=_parse_bbox(bbox),
        limit=limit,
    )
    data, media_type, filename = get_engine().export_filtered(f, fmt=format)
    return Response(
        content=data,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-CAR-ZeroLoad-Bytes": str(len(data)),
        },
    )


@router.get("/esg-check/{cod_or_geoid}", summary="Pré-triagem por código CAR ou GeoID")
def esg_check_single(cod_or_geoid: str) -> dict[str, Any]:
    res = get_engine().esg_check_batch([cod_or_geoid])
    if not res["results"]:
        raise HTTPException(status_code=404, detail=f"Imóvel ou GeoID não encontrado: {cod_or_geoid}")
    return {
        "lgpd_compliant": res["lgpd_compliant"],
        "privacy_scope": res["privacy_scope"],
        "standard": res["standard"],
        "result": res["results"][0],
        "telemetry": res["telemetry"],
    }


@router.post("/esg-check/batch", summary="Pré-triagem cadastral e cruzamentos em lote")
def esg_check_batch(req: EsgBatchRequest) -> dict[str, Any]:
    return get_engine().esg_check_batch(req.codes)


@router.get("/telemetry", summary="Tempos do motor e estimativas de tamanho (não mede tráfego real)")
def telemetry() -> dict[str, Any]:
    """Comparações legadas usam JSON estimado e uma referência WFS local ou de fallback.
    Não medem tráfego HTTP, I/O em storage remoto ou economia real.
    """
    return get_engine().get_telemetry()


@router.get("/benchmarks", summary="Benchmark local: motor CAR-ZeroLoad vs SQL direto no mesmo snapshot")
def benchmarks() -> dict[str, Any]:
    bpath = BENCHMARKS_DIR / "benchmark_results.json"
    if not bpath.exists():
        return {"status": "not_run_yet", "scenarios": []}
    return json.loads(bpath.read_text(encoding="utf-8"))
