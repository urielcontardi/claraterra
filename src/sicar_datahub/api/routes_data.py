"""Rotas REST de Acesso Granular, Exportação Pré-Filtrada, Dossiê 1-Clique, TRACES NT e Telemetria."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field
from shapely.geometry import Point

from sicar_datahub.config import BENCHMARKS_DIR
from sicar_datahub.engine.dossier import build_dossier
from sicar_datahub.engine.query import QueryFilters, get_engine
from sicar_datahub.engine.traces_nt import (
    TRACES_POLYGON_THRESHOLD_HA,
    build_traces_nt_feature,
    serialize_traces_nt_geojson,
    validate_traces_nt_feature,
    validate_traces_nt_geojson,
)

router = APIRouter(prefix="/api/v1", tags=["Dados Granulares, Dossiê & TRACES NT"])


class EsgBatchRequest(BaseModel):
    codes: list[str] = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Lista de códigos CAR ou GeoIDs para pré-triagem em lote.",
    )


class DossierRequest(BaseModel):
    codes: list[str] = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Lista de até 200 códigos CAR ou GeoIDs para geração de Dossiê 1-Clique.",
    )
    reference_date: str | None = Field(
        None,
        description="Data de referência ISO (YYYY-MM-DD) para avaliar calendários CMN 5.303 e EUDR (ex: 2027-06-10).",
    )


class TracesNtRequest(BaseModel):
    codes: list[str] = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Lista de até 200 códigos CAR ou GeoIDs para exportação GeoJSON estrito EUDR TRACES NT.",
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
            "X-Claraterra-Bytes": str(len(data)),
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


@router.get(
    "/assessment/summary",
    summary="Resumo nacional do sidecar Assessment v2 (27 UFs x 7 camadas federais em EPSG:6933)",
)
def assessment_v2_summary() -> dict[str, Any]:
    summary = get_engine().get_assessment_v2_summary()
    if summary is None:
        raise HTTPException(status_code=404, detail="Sidecar nacional Assessment v2 não configurado neste ambiente.")
    return summary


@router.get(
    "/assessment/sources",
    summary="Proveniência auditável das 7 bases federais (datas, URLs oficiais, polígonos válidos e SHA-256)",
)
def assessment_v2_sources() -> dict[str, Any]:
    return get_engine().get_assessment_sources()


@router.post(
    "/dossier",
    summary="Dossiê Auditável 1-Clique (4 Normas CMN/EUDR + Bônus Verde + SHA-256 + TRACES NT)",
)
def create_dossier(req: DossierRequest, response: Response) -> dict[str, Any]:
    engine = get_engine()
    items, not_found = engine.fetch_properties_batch(req.codes, include_geometry=True, max_codes=200)
    if not items:
        raise HTTPException(
            status_code=404,
            detail="Nenhum imóvel encontrado para os códigos informados.",
        )

    v2_map = engine.assessment_v2_batch(items)
    assessments_by_code: dict[str, dict[str, Any]] = {}
    for item in items:
        cod = str(item.get("cod_imovel") or "")
        v2 = v2_map.get(cod)
        if v2 and v2.get("matched"):
            assessments_by_code[cod] = v2
        else:
            assessments_by_code[cod] = engine.assessment_for(item)

    try:
        bundle = build_dossier(
            items,
            assessments_by_code=assessments_by_code,
            rule_engine=engine.rule_engine,
            execution_mode="api_publica",
            reference_date=req.reference_date,
            federal_sources=engine.get_assessment_sources()["sources"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    dossier_json = bundle["dossier_json"]
    response.headers["X-Dossier-SHA256"] = dossier_json["dossier_sha256"]
    response.headers["X-Dossier-Not-Found"] = str(len(not_found))
    return dossier_json


@router.get(
    "/dossier/{cod_or_geoid}/html",
    summary="Dossiê Executivo HTML self-contained (pronto para visualização ou impressão em PDF)",
)
def get_dossier_html(
    cod_or_geoid: str,
    reference_date: str | None = Query(
        None,
        description="Data de referência ISO (YYYY-MM-DD) para avaliar prazos CMN 5.303 / EUDR.",
    ),
) -> Response:
    engine = get_engine()
    item = engine.get_imovel_detail(cod_or_geoid)
    if not item:
        raise HTTPException(status_code=404, detail=f"Imóvel ou GeoID não encontrado: {cod_or_geoid}")

    v2 = item.get("assessment_v2")
    chosen_assessment = v2 if (isinstance(v2, dict) and v2.get("matched")) else item.get("assessment")
    try:
        bundle = build_dossier(
            [item],
            assessments_by_code={str(item["cod_imovel"]): chosen_assessment} if chosen_assessment else None,
            rule_engine=engine.rule_engine,
            execution_mode="api_publica",
            reference_date=reference_date,
            federal_sources=engine.get_assessment_sources()["sources"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return Response(
        content=bundle["dossier_html"],
        media_type="text/html; charset=utf-8",
        headers={
            "X-Dossier-SHA256": bundle["dossier_json"]["dossier_sha256"],
        },
    )


@router.post(
    "/dossier/traces-nt",
    summary="Exportação GeoJSON estrito pronto para upload no EUDR TRACES NT (EPSG:4326, >=6 casas)",
)
def export_traces_nt(req: TracesNtRequest) -> Response:
    engine = get_engine()
    items, _ = engine.fetch_properties_batch(req.codes, include_geometry=True, max_codes=200)
    if not items:
        raise HTTPException(
            status_code=404,
            detail="Nenhum imóvel encontrado para os códigos informados.",
        )

    features: list[dict[str, Any]] = []
    errors: list[str] = []
    for item in items:
        cod = str(item.get("cod_imovel") or "")
        area_raw = item.get("area")
        try:
            area_ha = float(area_raw) if area_raw is not None else 0.0
        except (TypeError, ValueError):
            area_ha = 0.0
        if area_ha <= 0:
            errors.append(f"{cod}: área inválida")
            continue

        # Regra EUDR TRACES NT: Polygon/MultiPolygon obrigatório > 4 ha; Point para <= 4 ha (quando centróide disponível)
        geom: Any
        if area_ha <= TRACES_POLYGON_THRESHOLD_HA and item.get("centroid_lon") is not None and item.get("centroid_lat") is not None:
            geom = Point(float(item["centroid_lon"]), float(item["centroid_lat"]))
        else:
            geom = item.get("geometry")

        if geom is None:
            errors.append(f"{cod}: geometria ausente")
            continue

        try:
            feat = build_traces_nt_feature(
                geom,
                area_ha=area_ha,
                cod_imovel=cod,
                geoid=item.get("geoid"),
                producer_country="BR",
                source_crs="EPSG:4674",
            )
            vres = validate_traces_nt_feature(feat)
            if not vres.valid:
                errors.append(f"{cod}: {'; '.join(vres.errors)}")
                continue
            features.append(feat)
        except Exception as exc:
            errors.append(f"{cod}: {exc}")

    if not features:
        raise HTTPException(
            status_code=422,
            detail=f"Nenhuma feição válida pôde ser exportada para TRACES NT: {'; '.join(errors[:5])}",
        )

    fc = {"type": "FeatureCollection", "features": features}
    raw_bytes = serialize_traces_nt_geojson(fc, min_decimals=6)
    vres_fc = validate_traces_nt_geojson(raw_bytes)
    if not vres_fc.valid:
        raise HTTPException(
            status_code=422,
            detail=f"GeoJSON falhou na validação estrita TRACES NT: {'; '.join(vres_fc.errors[:5])}",
        )
    digest = hashlib.sha256(raw_bytes).hexdigest()
    return Response(
        content=raw_bytes,
        media_type="application/geo+json; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="traces_nt_eudr.geojson"',
            "X-TRACES-NT-Features": str(len(features)),
            "X-TRACES-NT-SHA256": digest,
        },
    )


@router.get("/telemetry", summary="Tempos do motor e estimativas de tamanho (não mede tráfego real)")
def telemetry() -> dict[str, Any]:
    """Comparações legadas usam JSON estimado e uma referência WFS local ou de fallback.
    Não medem tráfego HTTP, I/O em storage remoto ou economia real.
    """
    return get_engine().get_telemetry()


@router.get("/benchmarks", summary="Benchmark local: motor Claraterra vs SQL direto no mesmo snapshot")
def benchmarks() -> dict[str, Any]:
    bpath = BENCHMARKS_DIR / "benchmark_results.json"
    if not bpath.exists():
        return {"status": "not_run_yet", "scenarios": []}
    return json.loads(bpath.read_text(encoding="utf-8"))
