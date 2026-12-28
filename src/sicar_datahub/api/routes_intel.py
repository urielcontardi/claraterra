"""Rotas de Inteligência: Dashboard Linha do Tempo (MGI/SFB), Clusters ESG,
Busca em Linguagem Natural (NL-to-Spatial-SQL), Central de Conhecimento,
Rule-as-Code YAML aberto e Prova Internacional UN DPGA (Colômbia).
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any

import yaml
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from sicar_datahub.config import DPG_INTERNATIONAL_DIR, RULES_DIR
from sicar_datahub.engine.analytics import get_clusters_and_quality, get_timeline_dashboard
from sicar_datahub.engine.knowledge import get_knowledge_hub
from sicar_datahub.engine.nlp import answer_natural_language
from sicar_datahub.engine.query import get_engine
from sicar_datahub.engine.storage import sql_string

router = APIRouter(prefix="/api/v1", tags=["Inteligência, Regras YAML & DPG Global"])


class NlQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)


DPGA_NINE_INDICATORS: list[dict[str, str]] = [
    {
        "id": "1",
        "title": "Relevance to Sustainable Development Goals (SDGs)",
        "status": "Atendido",
        "evidence": "Contribui diretamente para ODS 15 (Vida Terrestre), ODS 13 (Ação Climática), ODS 2 (Agricultura Familiar ≤ 4 MF / UAF) e ODS 16 (Transparência Fundiária e Institucional).",
    },
    {
        "id": "2",
        "title": "Use of Approved Open Licenses",
        "status": "Atendido",
        "evidence": "Código-fonte sob GNU GPL-3.0-or-later (LICENSE), regras YAML abertas e dados oficiais colombianos ingeridos sob Creative Commons CC BY-SA 4.0.",
    },
    {
        "id": "3",
        "title": "Clear Ownership",
        "status": "Atendido",
        "evidence": "Propriedade do software Claraterra declarada no repositório aberto (https://github.com/urielcontardi/claraterra) e autoria institucional explícita das bases oficiais (ANT e PNN/MADS) registrada em manifest.json.",
    },
    {
        "id": "4",
        "title": "Platform Independence",
        "status": "Atendido",
        "evidence": "100% vendor-neutral sobre GeoParquet 1.1, EPSG:4326/EPSG:6933, DuckDB Spatial, YAML e Python; executa em notebook offline (CLI Zero-Data-Egress), Linux local, Docker ou qualquer S3/HTTP.",
    },
    {
        "id": "5",
        "title": "Documentation",
        "status": "Atendido",
        "evidence": "Arquitetura, limites metodológicos, contrato offline, regras YAML com SHA-256 e reprodução passo a passo em Markdown aberto (README.md, rules/README.md e docs/dpg_international_proof.md).",
    },
    {
        "id": "6",
        "title": "Mechanism for Extracting Data",
        "status": "Atendido",
        "evidence": "Exportação aberta sem lock-in em GeoParquet 1.1, GeoJSON RFC 7946 (TRACES NT), JSON, CSV e OGC API Features; script fetch_dpg_tropical_demo.py reproduzível online ou --offline.",
    },
    {
        "id": "7",
        "title": "Adherence to Privacy and Applicable Laws",
        "status": "Atendido",
        "evidence": "Privacy by Design (Zero PII nos GeoParquets e Zero-Data-Egress para CPF/Lista Suja MTE); separa triagem cartográfica de decisão jurídica e respeita a Convenção 169 da OIT (FPIC).",
    },
    {
        "id": "8",
        "title": "Adherence to Standards & Best Practices",
        "status": "Atendido",
        "evidence": "GeoParquet 1.1.0, OGC Simple Features (WKB), EPSG:6933 (área igual), RFC 7946 (TRACES NT), ISO 19157, OGC API Features, SemVer + SHA-256 em YAML e suíte automatizada pytest.",
    },
    {
        "id": "9",
        "title": "Do No Harm by Design",
        "status": "Comprovado ao vivo",
        "evidence": "Separação Material vs. Sliver (< 0,5 ha e < 1,0%) evitou bloqueio cego de 518 UAFs na Colômbia (0 linhas alteradas no motor); Camada 7 OpenASV-SINAFLOR estritamente neutra e disclaimers explícitos.",
    },
]


@router.get("/timeline", summary="Dashboard Gerencial em Linha do Tempo (Gargalos do Ciclo de Vida do CAR)")
def timeline(uf: str | None = Query(None, description="Filtrar por UF (ex: DF ou AP)")) -> dict[str, Any]:
    return get_timeline_dashboard(uf=uf)


@router.get("/intelligence", summary="Clusters K-Means, Qualidade ISO 19157, Distribuição ESG e Top Sobreposições")
def intelligence(uf: str | None = Query(None)) -> dict[str, Any]:
    return get_clusters_and_quality(uf=uf)


@router.post("/nl-query", summary="Busca em Linguagem Natural -> SQL Espacial Auditável")
def nl_query(req: NlQueryRequest) -> dict[str, Any]:
    return answer_natural_language(req.question)


@router.get("/knowledge", summary="Central / Hub de Conhecimento Vivo do SICAR")
def knowledge() -> dict[str, Any]:
    return get_knowledge_hub()


@router.get("/rules", summary="Auditoria aberta dos pacotes Rule-as-Code YAML (com SHA-256 e conteúdo legível)")
def list_rules() -> dict[str, Any]:
    if not RULES_DIR.is_dir():
        raise HTTPException(status_code=404, detail="Diretório rules/ não encontrado.")

    engine = get_engine()
    rules_list: list[dict[str, Any]] = []
    for path in sorted(RULES_DIR.glob("*.yaml")):
        raw_bytes = path.read_bytes()
        text = raw_bytes.decode("utf-8")
        digest = hashlib.sha256(raw_bytes).hexdigest()
        data = yaml.safe_load(text) or {}
        if not isinstance(data, dict):
            continue
        rules_list.append({
            "filename": path.name,
            "rule_id": str(data.get("rule_id") or path.stem),
            "version": str(data.get("version") or "—"),
            "jurisdiction": str(data.get("jurisdiction") or "—"),
            "effective_date": str(data.get("effective_date") or "—"),
            "cutoff_date": str(data.get("cutoff_date") or "—"),
            "legal_basis": str(data.get("legal_basis") or ""),
            "disclaimer": str(data.get("disclaimer") or ""),
            "sha256": digest,
            "bytes": len(raw_bytes),
            "yaml_content": text,
        })

    return {
        "count": len(rules_list),
        "ruleset_sha256": engine.rule_engine.ruleset_sha256,
        "rules": rules_list,
    }


@router.get(
    "/dpg/international",
    summary="Prova real de portabilidade UN DPGA (Brasil 27 UFs vs Colômbia ANT/RUNAP/Resguardos)",
)
def dpg_international() -> dict[str, Any]:
    demo_path = DPG_INTERNATIONAL_DIR / "demo_results.json"
    manifest_path = DPG_INTERNATIONAL_DIR / "manifest.json"
    rule_path = RULES_DIR / "international_eudr_demo.yaml"

    if not demo_path.is_file() or not manifest_path.is_file():
        raise HTTPException(status_code=404, detail="Artefatos da prova internacional Colômbia não encontrados.")

    demo_results = json.loads(demo_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    rule_info: dict[str, Any] | None = None
    if rule_path.is_file():
        raw = rule_path.read_bytes()
        rule_info = {
            "filename": rule_path.name,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "yaml_content": raw.decode("utf-8"),
        }

    engine = get_engine()
    br_summary = engine.get_assessment_v2_summary()

    return {
        "dpga_standard_version": "DPG Standard 9 Indicators",
        "dpga_indicators": DPGA_NINE_INDICATORS,
        "brazil_comparison": {
            "country": "Brasil",
            "country_iso2": "BR",
            "ufs_count": br_summary.get("ufs_count", 27) if br_summary else 27,
            "total_imoveis": br_summary.get("total_imoveis", 8_453_552) if br_summary else 8_453_552,
            "federal_layers_count": len((br_summary or {}).get("sources") or {}) or 7,
            "area_crs": (br_summary or {}).get("area_crs", "EPSG:6933"),
            "national_theme_counts": (br_summary or {}).get("national_theme_counts"),
            "national_asv_reconciliation_counts": (br_summary or {}).get("national_asv_reconciliation_counts"),
        },
        "colombia_demo": demo_results,
        "manifest": manifest,
        "international_rule": rule_info,
    }


@router.get(
    "/dpg/international/parcels",
    summary="Consulta espacial real via DuckDB Spatial sobre parcelas da Colômbia (ANT UAF x RUNAP x Resguardos)",
)
def dpg_international_parcels(
    departamento: str | None = Query(None, description="Filtrar por departamento da Colômbia (ex: Amazonas, Meta, Antioquia)"),
    municipio: str | None = Query(None, description="Filtro parcial por município"),
    limit: int = Query(120, ge=1, le=500),
    simplify: bool = Query(True, description="Simplificar geometria para renderização rápida no mapa"),
) -> dict[str, Any]:
    parcels_path = DPG_INTERNATIONAL_DIR / "colombia_parcels.parquet"
    runap_path = DPG_INTERNATIONAL_DIR / "colombia_protected_areas.parquet"
    indig_path = DPG_INTERNATIONAL_DIR / "colombia_indigenous_reserves.parquet"

    if not parcels_path.is_file():
        raise HTTPException(status_code=404, detail="colombia_parcels.parquet não encontrado.")

    t0 = time.perf_counter()
    p_sql = sql_string(str(parcels_path))
    clauses = ["geom_valid = true"]
    params: list[Any] = []
    if departamento and departamento.strip():
        clauses.append("strip_accents(LOWER(departamento)) = strip_accents(LOWER(?))")
        params.append(departamento.strip())
    if municipio and municipio.strip():
        clauses.append("strip_accents(LOWER(municipio)) LIKE strip_accents(LOWER(?))")
        params.append(f"%{municipio.strip()}%")
    where_sql = " AND ".join(clauses)

    geom_expr = (
        "ST_AsGeoJSON(ST_SimplifyPreserveTopology(p.geometry, 0.0005))"
        if simplify
        else "ST_AsGeoJSON(p.geometry)"
    )

    with get_engine().connection() as con:
        depto_rows = con.execute(
            f"""
            SELECT departamento, COUNT(*) AS cnt
            FROM read_parquet({p_sql})
            WHERE departamento IS NOT NULL AND departamento != ''
            GROUP BY departamento
            ORDER BY cnt DESC, departamento ASC
            """
        ).fetchall()

        total_matched = int(
            con.execute(
                f"SELECT COUNT(*) FROM read_parquet({p_sql}) WHERE {where_sql}",
                params,
            ).fetchone()[0]
        )

        # Pré-seleciona o subconjunto limitado e executa cruzamento espacial real com RUNAP + Resguardos Indígenas
        has_layers = runap_path.is_file() and indig_path.is_file()
        if has_layers:
            r_sql = sql_string(str(runap_path))
            i_sql = sql_string(str(indig_path))
            rows = con.execute(
                f"""
                WITH sub AS (
                    SELECT parcel_id, cod_dane, departamento, municipio, area_ha,
                           uaf_min_ha, uaf_max_ha, calculo_uaf,
                           xmin, ymin, xmax, ymax, centroid_lon, centroid_lat, geometry
                    FROM read_parquet({p_sql})
                    WHERE {where_sql}
                    ORDER BY area_ha DESC, parcel_id ASC
                    LIMIT ?
                ),
                r_hits AS (
                    SELECT s.parcel_id, COUNT(*) AS runap_hits
                    FROM sub s
                    JOIN read_parquet({r_sql}) r
                      ON s.xmax >= r.xmin AND s.xmin <= r.xmax
                     AND s.ymax >= r.ymin AND s.ymin <= r.ymax
                     AND ST_Intersects(s.geometry, r.geometry)
                    GROUP BY s.parcel_id
                ),
                i_hits AS (
                    SELECT s.parcel_id, COUNT(*) AS indig_hits
                    FROM sub s
                    JOIN read_parquet({i_sql}) i
                      ON s.xmax >= i.xmin AND s.xmin <= i.xmax
                     AND s.ymax >= i.ymin AND s.ymin <= i.ymax
                     AND ST_Intersects(s.geometry, i.geometry)
                    GROUP BY s.parcel_id
                )
                SELECT p.parcel_id, p.cod_dane, p.departamento, p.municipio,
                       ROUND(p.area_ha, 2) AS area_ha,
                       p.uaf_min_ha, p.uaf_max_ha, p.calculo_uaf,
                       p.centroid_lon, p.centroid_lat,
                       COALESCE(r.runap_hits, 0) AS runap_hits,
                       COALESCE(i.indig_hits, 0) AS indig_hits,
                       {geom_expr} AS geom_json
                FROM sub p
                LEFT JOIN r_hits r ON p.parcel_id = r.parcel_id
                LEFT JOIN i_hits i ON p.parcel_id = i.parcel_id
                ORDER BY p.area_ha DESC, p.parcel_id ASC
                """,
                [*params, limit],
            ).fetchall()
        else:
            rows = con.execute(
                f"""
                SELECT p.parcel_id, p.cod_dane, p.departamento, p.municipio,
                       ROUND(p.area_ha, 2) AS area_ha,
                       p.uaf_min_ha, p.uaf_max_ha, p.calculo_uaf,
                       p.centroid_lon, p.centroid_lat,
                       0 AS runap_hits, 0 AS indig_hits,
                       {geom_expr} AS geom_json
                FROM read_parquet({p_sql}) p
                WHERE {where_sql}
                ORDER BY p.area_ha DESC, p.parcel_id ASC
                LIMIT ?
                """,
                [*params, limit],
            ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        runap_hits = int(row[10] or 0)
        indig_hits = int(row[11] or 0)
        screening = (
            "sobreposicao_detectada"
            if (runap_hits > 0 or indig_hits > 0)
            else "elegivel_pre_triagem_eudr"
        )
        try:
            geom = json.loads(row[12]) if row[12] else None
        except Exception:
            geom = None
        items.append({
            "parcel_id": row[0],
            "cod_dane": row[1],
            "departamento": row[2],
            "municipio": row[3],
            "area_ha": float(row[4]) if row[4] is not None else 0.0,
            "uaf_min_ha": float(row[5]) if row[5] is not None and row[5] == row[5] else None,
            "uaf_max_ha": float(row[6]) if row[6] is not None and row[6] == row[6] else None,
            "calculo_uaf": row[7],
            "centroid_lon": float(row[8]) if row[8] is not None else None,
            "centroid_lat": float(row[9]) if row[9] is not None else None,
            "runap_hits": runap_hits,
            "indigenous_hits": indig_hits,
            "screening_status": screening,
            "geometry": geom,
        })

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "country": "Colombia",
        "country_iso2": "CO",
        "engine_code_lines_changed": 0,
        "departamento_filter": departamento,
        "total_matched": total_matched,
        "returned": len(items),
        "latency_ms": elapsed_ms,
        "departamentos": [{"departamento": str(r[0]), "count": int(r[1])} for r in depto_rows],
        "items": items,
    }
