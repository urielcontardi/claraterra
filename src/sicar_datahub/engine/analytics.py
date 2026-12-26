"""Motor de Analytics Gerencial — Dashboard Linha do Tempo e Gargalos do Ciclo de Vida do CAR
(voltado aos gestores do MGI, SFB e Órgãos Estaduais Gestores do CAR).
"""

from __future__ import annotations

import json
from typing import Any

from sicar_datahub.config import ENRICHED_DIR
from sicar_datahub.engine.query import get_engine
from sicar_datahub.engine.screening import IRU_ATE_4_MF_SQL


def get_timeline_dashboard(uf: str | None = None, use_cache: bool = True) -> dict[str, Any]:
    eng = get_engine()
    cpath = eng.local_cache_path("national_timeline_v2_cache.json") if not uf and use_cache else None
    if cpath is not None:
        try:
            return json.loads(cpath.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            pass
    src = eng.imoveis_relation(uf)

    with eng.connection() as con:
        # 1. KPIs gerais
        kpi_row = con.execute(
            f"""
            SELECT
                COUNT(*) AS total_imoveis,
                ROUND(SUM(area), 1) AS area_total_ha,
                ROUND(AVG(iso19157_score), 1) AS avg_iso19157,
                ROUND(AVG(esg_score), 1) AS avg_esg_score,
                COUNT(*) FILTER (WHERE {IRU_ATE_4_MF_SQL}) AS small_properties,
                SUM(CASE WHEN overlap_count > 0 THEN 1 ELSE 0 END) AS with_overlap,
                SUM(CASE WHEN overlap_pct >= 25 THEN 1 ELSE 0 END) AS critical_overlap,
                SUM(CASE WHEN LOWER(condicao) LIKE '%aguardando an%' THEN 1 ELSE 0 END) AS awaiting_analysis,
                SUM(CASE WHEN LOWER(condicao) LIKE '%aguardando atendimento%' OR LOWER(condicao) LIKE '%aguardando regulariza%' THEN 1 ELSE 0 END) AS awaiting_rectification,
                SUM(CASE WHEN LOWER(condicao) LIKE '%em conformidade%' THEN 1 ELSE 0 END) AS compliant,
                ROUND(AVG(days_since_creation) / 365.25, 2) AS avg_age_years,
                ROUND(AVG(days_since_update) / 365.25, 2) AS avg_stale_years,
                SUM(rectification_count) AS total_historical_rectifications,
                COUNT(*) FILTER (WHERE tipo_imovel = 'IRU') AS total_iru
            FROM {src}
            """
        ).fetchall()[0]

        # 2. Linha do tempo anual de ingressos (dat_criacao) e atualizações (data_atualizacao)
        created_series = con.execute(
            f"""
            SELECT SUBSTR(dat_criacao, 1, 4) AS year, COUNT(*) AS cnt
            FROM {src}
            WHERE dat_criacao IS NOT NULL AND LENGTH(dat_criacao) >= 4
            GROUP BY 1
            ORDER BY 1
            """
        ).fetchall()

        updated_series = con.execute(
            f"""
            SELECT SUBSTR(data_atualizacao, 1, 4) AS year, COUNT(*) AS cnt
            FROM {src}
            WHERE data_atualizacao IS NOT NULL AND LENGTH(data_atualizacao) >= 4
            GROUP BY 1
            ORDER BY 1
            """
        ).fetchall()

        # 3. Funil do ciclo de vida (condição x aging médio em anos)
        funnel_rows = con.execute(
            f"""
            SELECT
                COALESCE(NULLIF(condicao, ''), 'Não informado') AS stage,
                COUNT(*) AS cnt,
                ROUND(AVG(days_since_creation) / 365.25, 2) AS avg_years_since_creation,
                ROUND(AVG(days_since_update) / 365.25, 2) AS avg_years_since_update,
                ROUND(AVG(overlap_pct), 2) AS avg_overlap_pct
            FROM {src}
            GROUP BY 1
            ORDER BY cnt DESC
            """
        ).fetchall()

        # 4. Distribuição por status e tipo de imóvel
        status_rows = con.execute(
            f"""
            SELECT status_imovel, COUNT(*) AS cnt
            FROM {src}
            GROUP BY 1 ORDER BY cnt DESC
            """
        ).fetchall()

        # 5. Grupos disjuntos por tipo/porte; a faixa de IRU usa o predicado do KPI.
        size_rows = con.execute(
            f"""
            SELECT
                CASE
                    WHEN tipo_imovel IS DISTINCT FROM 'IRU' THEN 'Outros tipos ou tipo não informado'
                    WHEN m_fiscal IS NULL OR NOT isfinite(m_fiscal) OR m_fiscal <= 0 THEN 'IRU · MF inválido ou não informado'
                    WHEN {IRU_ATE_4_MF_SQL} THEN 'IRU · 0 < MF ≤ 4'
                    WHEN m_fiscal <= 15 THEN 'IRU · 4 < MF ≤ 15'
                    ELSE 'IRU · MF > 15'
                END AS porte,
                COUNT(*) AS total,
                SUM(CASE WHEN LOWER(condicao) LIKE '%aguardando an%' THEN 1 ELSE 0 END) AS aguardando_analise,
                SUM(CASE WHEN overlap_count > 0 THEN 1 ELSE 0 END) AS com_sobreposicao,
                ROUND(AVG(days_since_update) / 365.25, 2) AS anos_sem_atualizacao,
                ROUND(AVG(esg_score), 1) AS avg_esg
            FROM {src}
            GROUP BY 1
            ORDER BY total DESC
            """
        ).fetchall()

        # 6. Top municípios com maior volume / gargalo
        muni_rows = con.execute(
            f"""
            SELECT
                uf,
                municipio,
                COUNT(*) AS total,
                SUM(CASE WHEN LOWER(condicao) LIKE '%aguardando an%' THEN 1 ELSE 0 END) AS aguardando,
                SUM(CASE WHEN overlap_count > 0 THEN 1 ELSE 0 END) AS sobreposicoes,
                ROUND(AVG(iso19157_score), 1) AS avg_iso19157,
                ROUND(AVG(esg_score), 1) AS avg_esg
            FROM {src}
            GROUP BY 1, 2
            ORDER BY total DESC
            LIMIT 15
            """
        ).fetchall()

        # 7. Série temporal da camada histórica real (retificações por ano)
        hist_series = []
        hist_source = eng.historico_relation(uf)
        if hist_source:
            try:
                hist_series = con.execute(
                    f"""
                    SELECT SUBSTR(dat_criacao, 1, 4) AS year, COUNT(*) AS cnt
                    FROM {hist_source}
                    WHERE dat_criacao IS NOT NULL AND LENGTH(dat_criacao) >= 4
                    GROUP BY 1
                    ORDER BY 1
                    """
                ).fetchall()
            except Exception:
                hist_series = []

    years = sorted(
        {r[0] for r in created_series}
        | {r[0] for r in updated_series}
        | {r[0] for r in hist_series}
    )
    c_map = dict(created_series)
    u_map = dict(updated_series)
    h_map = dict(hist_series)

    small, total_iru = int(kpi_row[4]), int(kpi_row[13])
    small_pct = round(small * 100.0 / total_iru, 1) if total_iru else 0.0
    return {
        "schema_version": 2,
        "uf_filter": uf.upper() if uf else "TODAS",
        "kpis": {
            "total_imoveis": int(kpi_row[0] or 0),
            "area_total_ha": float(kpi_row[1] or 0),
            "avg_iso19157": float(kpi_row[2] or 0),
            "avg_esg_score": float(kpi_row[3] or 0),
            "small_properties": small,
            "small_properties_pct": small_pct,
            "iru_ate_4_mf": small,
            "iru_ate_4_mf_pct": small_pct,
            "total_iru": total_iru,
            "with_overlap": int(kpi_row[5] or 0),
            "critical_overlap": int(kpi_row[6] or 0),
            "awaiting_analysis": int(kpi_row[7] or 0),
            "awaiting_rectification": int(kpi_row[8] or 0),
            "compliant": int(kpi_row[9] or 0),
            "avg_age_years": float(kpi_row[10] or 0),
            "avg_stale_years": float(kpi_row[11] or 0),
            "total_historical_rectifications": int(kpi_row[12] or 0),
        },
        "timeline": {
            "years": years,
            "created": [int(c_map.get(y, 0)) for y in years],
            "updated": [int(u_map.get(y, 0)) for y in years],
            "historical_rectifications": [int(h_map.get(y, 0)) for y in years],
        },
        "lifecycle_funnel": [
            {
                "stage": r[0],
                "count": int(r[1]),
                "avg_years_since_creation": float(r[2] or 0),
                "avg_years_since_update": float(r[3] or 0),
                "avg_overlap_pct": float(r[4] or 0),
            }
            for r in funnel_rows
        ],
        "status_breakdown": [{"status": r[0], "count": int(r[1])} for r in status_rows],
        "bottlenecks_by_size": [
            {
                "porte": r[0],
                "total": int(r[1]),
                "aguardando_analise": int(r[2]),
                "com_sobreposicao": int(r[3]),
                "anos_sem_atualizacao": float(r[4] or 0),
                "avg_esg": float(r[5] or 0),
            }
            for r in size_rows
        ],
        "top_municipios": [
            {
                "uf": r[0],
                "municipio": r[1],
                "total": int(r[2]),
                "aguardando": int(r[3]),
                "sobreposicoes": int(r[4]),
                "avg_iso19157": float(r[5] or 0),
                "avg_esg": float(r[6] or 0),
            }
            for r in muni_rows
        ],
    }


def get_clusters_and_quality(uf: str | None = None, use_cache: bool = True) -> dict[str, Any]:
    eng = get_engine()
    cpath = eng.local_cache_path("national_intelligence_cache.json") if not uf and use_cache else None
    if cpath is not None:
        try:
            return json.loads(cpath.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            pass
    src = eng.imoveis_relation(uf)

    with eng.connection() as con:
        cluster_rows = con.execute(
            f"""
            SELECT
                cluster_id,
                cluster_name,
                COUNT(*) AS cnt,
                ROUND(AVG(area), 2) AS avg_area,
                ROUND(AVG(m_fiscal), 2) AS avg_mf,
                ROUND(AVG(overlap_pct), 2) AS avg_overlap,
                ROUND(AVG(iso19157_score), 1) AS avg_iso,
                ROUND(AVG(esg_score), 1) AS avg_esg
            FROM {src}
            GROUP BY 1, 2
            ORDER BY cnt DESC
            """
        ).fetchall()

        esg_rows = con.execute(
            f"""
            SELECT esg_grade, COUNT(*) AS cnt, ROUND(SUM(area), 1) AS area_ha
            FROM {src}
            GROUP BY 1
            ORDER BY esg_grade ASC
            """
        ).fetchall()

        top_overlaps = con.execute(
            f"""
            SELECT cod_imovel, geoid, uf, municipio, status_imovel, area, m_fiscal,
                   overlap_count, overlap_pct, esg_grade, iso19157_score
            FROM {src}
            WHERE overlap_count > 0
            ORDER BY overlap_pct DESC, area DESC
            LIMIT 12
            """
        ).fetchall()

        iso_buckets = con.execute(
            f"""
            SELECT
                CASE
                    WHEN iso19157_score >= 90 THEN 'Excelente (90-100)'
                    WHEN iso19157_score >= 75 THEN 'Bom (75-89)'
                    WHEN iso19157_score >= 60 THEN 'Atenção (60-74)'
                    ELSE 'Crítico (<60)'
                END AS faixa,
                COUNT(*) AS cnt
            FROM {src}
            GROUP BY 1
            ORDER BY cnt DESC
            """
        ).fetchall()

    summary_file = ENRICHED_DIR / "enrichment_summary.json"
    meta = json.loads(summary_file.read_text(encoding="utf-8")) if summary_file.exists() else {}

    return {
        "uf_filter": uf.upper() if uf else "TODAS",
        "clusters": [
            {
                "id": int(r[0]),
                "name": r[1],
                "count": int(r[2]),
                "avg_area_ha": float(r[3] or 0),
                "avg_m_fiscal": float(r[4] or 0),
                "avg_overlap_pct": float(r[5] or 0),
                "avg_iso19157": float(r[6] or 0),
                "avg_esg_score": float(r[7] or 0),
            }
            for r in cluster_rows
        ],
        "esg_distribution": [
            {"grade": r[0], "count": int(r[1]), "area_ha": float(r[2] or 0)}
            for r in esg_rows
        ],
        "iso19157_distribution": [{"faixa": r[0], "count": int(r[1])} for r in iso_buckets],
        "top_overlaps": [
            {
                "cod_imovel": r[0],
                "geoid": r[1],
                "uf": r[2],
                "municipio": r[3],
                "status_imovel": r[4],
                "area": float(r[5] or 0),
                "m_fiscal": float(r[6] or 0),
                "overlap_count": int(r[7]),
                "overlap_pct": float(r[8]),
                "esg_grade": r[9],
                "iso19157_score": float(r[10]),
            }
            for r in top_overlaps
        ],
        "enrichment_meta": meta,
    }
