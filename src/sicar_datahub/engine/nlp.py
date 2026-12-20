"""Motor de Busca em Linguagem Natural (NL-to-Spatial-SQL + Explicador Normativo).

Funciona 100% offline/open-source (sem custo de API paga) com tradução auditável
para SQL DuckDB + filtros estruturados de mapa, além de explicar siglas e regras
do Código Florestal (Lei 12.651/2012), Decreto 7.830/2012 e LGPD.
"""

from __future__ import annotations

import re
import time
import unicodedata
from datetime import date, datetime, timedelta, timezone
from importlib.resources import files
from typing import Any

from sicar_datahub.engine.query import get_engine
from sicar_datahub.engine.screening import IRU_ATE_4_MF_SQL
from sicar_datahub.engine.storage import UF_NAMES


def _norm(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


NORMATIVE_FAQ: list[tuple[list[str], str, str]] = [
    (
        ["o que e", "significa", "status", "pe", "at", "su", "ca"],
        "No SICAR, o campo `status_imovel` indica a situação cadastral: **AT (Ativo)** = consta como ativo no cadastro; **PE (Pendente)** = existem inconsistências ou notificações pendentes; **SU (Suspenso)** = suspenso por decisão administrativa/judicial; **CA (Cancelado)** = consta como cancelado no cadastro.",
        "Decreto nº 7.830/2012 e Manual Técnico do SICAR (SFB/MGI)",
    ),
    (
        ["iru", "ast", "pct", "tipo de imovel", "tipo_imovel"],
        "Os códigos de `tipo_imovel` no CAR são: **IRU** (Imóvel Rural privado/posse), **AST** (Assentamento da Reforma Agrária) e **PCT** (Território de Povos e Comunidades Tradicionais).",
        "Lei nº 12.651/2012 (Código Florestal) e IN MMA nº 2/2014",
    ),
    (
        ["modulo fiscal", "modulos fiscais", "4 mf", "pequena propriedade", "pronaf"],
        "O filtro **IRU com 0 < MF ≤ 4** é um recorte cadastral de porte; não comprova agricultura familiar nem elegibilidade ao Pronaf.",
        "Lei nº 12.651/2012, Art. 3º, V e Art. 61-A",
    ),
    (
        ["lgpd", "cpf", "privacidade", "dados pessoais", "geoid"],
        "As respostas abertas do **CAR-ZeroLoad** não expõem campos de CPF, nome de titular ou contato. O campo `geoid` é um identificador determinístico derivado da geometria no snapshot (formato próprio do protótipo), sem equivalência com padrões externos e sem atestado de anonimato ou certificação LGPD, pois o código CAR, o GeoID e a localização ainda podem vincular registros.",
        "Lei nº 13.709/2018 (LGPD) — referência normativa (sem atestado de conformidade)",
    ),
]


_STATE_NAMES = sorted(((_norm(n), uf) for uf, n in UF_NAMES.items()), key=lambda row: -len(row[0]))
_STATE_NAMES.append(("minas", "MG"))
_PLACE_MARKER = re.compile(r"\b(?:municipio(?:\s+d[eoas])?|cidade(?:\s+d[eoas])?|em|no|na|de|do|da)\s+")
_UF_CONTEXT = re.compile(r"\b(?:uf|estado(?:\s+d[eoas])?|em|no|na|d[oa])\s+([a-z]{2})\b")


def _place_index() -> dict[str, list[tuple[str, int, str]]]:
    names: dict[str, list[tuple[str, int, str]]] = {}
    rows = files("sicar_datahub.engine").joinpath("ibge_municipios.tsv").read_text(encoding="utf-8")
    for line in rows.splitlines():
        uf, code, city = line.split("\t")
        names.setdefault(_norm(city), []).append((uf, int(code), city))
    return names


_MUNICIPALITIES = _place_index()
_STATE_LABELS = {name for name, _ in _STATE_NAMES}
_MAX_CITY_WORDS = max(len(n.split()) for n in _MUNICIPALITIES)


def _resolves_places(q: str) -> tuple[str | None, tuple[str, int, str] | None, list[str]]:
    explicit = next((m.group(1).upper() for m in _UF_CONTEXT.finditer(q)
                     if m.group(1).upper() in UF_NAMES), None)
    forced_city = bool(re.search(r"\b(?:municipio|cidade)\s+d[eoas]\s+", q))
    named = next((code for name, code in _STATE_NAMES if re.search(rf"\b{re.escape(name)}\b", q)), None)
    uf = explicit or (None if forced_city else named)
    positions = [m.end() for m in _PLACE_MARKER.finditer(q)] + [0]
    matches = set()
    for pos in positions:
        for i, token in enumerate(re.finditer(r"\S+", q[pos:]), 1):
            if i > _MAX_CITY_WORDS:
                break
            name = q[pos:pos + token.end()].rstrip(".,?!:;)")
            if not forced_city and not explicit and name in _STATE_LABELS:
                continue
            for row in _MUNICIPALITIES.get(name, ()):
                if not uf or uf == row[0]:
                    matches.add((len(name), row))
    if not matches:
        return uf, None, []
    best = max(length for length, _ in matches)
    candidates = sorted(row for length, row in matches if length == best)
    if len(candidates) > 1:
        return uf, None, [f"{r[2]} ({r[0]}, IBGE {r[1]})" for r in candidates]
    row = candidates[0]
    return row[0], row, []


def answer_natural_language(question: str, *, today: date | None = None) -> dict[str, Any]:
    t0 = time.perf_counter()
    q_raw = question.strip()
    q = _norm(q_raw)
    eng = get_engine()

    # 1. Verifica se é pergunta estritamente conceitual/normativa
    is_data_query = any(
        w in q
        for w in [
            "quantos",
            "quais",
            "mostre",
            "listar",
            "liste",
            "buscar",
            "imoveis",
            "gargalo",
            "ranking",
            "maior",
            "maiores",
            "media",
            "total",
            "sobreposicao",
            "esg",
            "amapa",
            "brasilia",
            "distrito federal",
            "macapa",
            "atualizado",
            "cancelado",
            "pendente",
            "ativo",
            "cluster",
        ]
    )

    is_definition = bool(re.match(r"(?:o que (?:e|sao|significa)|qual o significado|defina)\b", q))
    if is_definition or not is_data_query:
        for keywords, ans, ref in NORMATIVE_FAQ:
            if any(re.search(rf"\b{re.escape(k)}\b", q) for k in keywords if k not in {"o que e", "significa"}):
                return {
                    "mode": "normative_knowledge",
                    "question": q_raw,
                    "answer": ans,
                    "reference": ref,
                    "sql": None,
                    "map_filters": {},
                    "rows": [],
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                }

    # 2. Tradução determinística auditável para SQL + filtros estruturados de mapa
    where: list[str] = ["1=1"]
    map_filters: dict[str, Any] = {}
    explanation_parts: list[str] = []

    matched_uf, municipality, ambiguous = _resolves_places(q)
    if ambiguous:
        return {
            "mode": "nl_to_spatial_sql", "question": q_raw,
            "answer": "Mais de um município corresponde ao nome. Informe a UF: " + ", ".join(ambiguous),
            "criteria_detected": [], "sql": None, "map_filters": {}, "rows": [],
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }
    if matched_uf:
        where.append(f"uf = '{matched_uf}'")
        map_filters["uf"] = matched_uf
        explanation_parts.append(f"UF = {matched_uf}")
    if municipality:
        _, ibge, name = municipality
        where.append(f"cod_municipio_ibge = {ibge}")
        map_filters.update(municipio=name, cod_municipio_ibge=ibge)
        explanation_parts.append(f"Município = {name} (IBGE {ibge})")

    # Status
    if "cancelad" in q or re.search(r"\bstatus\s+ca\b", q):
        where.append("status_imovel = 'CA'")
        map_filters["status_imovel"] = "CA"
        explanation_parts.append("Status = CA (Cancelado)")
    elif "pendent" in q or re.search(r"\bstatus\s+pe\b", q):
        where.append("status_imovel = 'PE'")
        map_filters["status_imovel"] = "PE"
        explanation_parts.append("Status = PE (Pendente)")
    elif "suspens" in q or re.search(r"\bstatus\s+su\b", q):
        where.append("status_imovel = 'SU'")
        map_filters["status_imovel"] = "SU"
        explanation_parts.append("Status = SU (Suspenso)")
    elif re.search(r"\bativ[oa]s?\b|\bstatus\s+at\b", q):
        where.append("status_imovel = 'AT'")
        map_filters["status_imovel"] = "AT"
        explanation_parts.append("Status = AT (Ativo)")

    # Condição
    if "aguardando analise" in q or "fila" in q:
        where.append("LOWER(condicao) LIKE '%aguardando an%'")
        map_filters["condicao"] = "Aguardando an"
        explanation_parts.append("Condição = Aguardando análise")
    elif "notificacao" in q or "retific" in q:
        where.append("LOWER(condicao) LIKE '%aguardando atendimento%'")
        map_filters["condicao"] = "aguardando atendimento"
        explanation_parts.append("Condição = Aguardando atendimento a notificação")
    elif "conformidade" in q:
        where.append("LOWER(condicao) LIKE '%em conformidade%'")
        map_filters["condicao"] = "em conformidade"
        explanation_parts.append("Condição = Em conformidade com a Lei 12.651/2012")

    # Tipo de imóvel
    if "assentamento" in q or " ast" in q:
        where.append("tipo_imovel = 'AST'")
        map_filters["tipo_imovel"] = "AST"
        explanation_parts.append("Tipo = AST (Assentamento)")
    elif "tradicion" in q or " pct" in q:
        where.append("tipo_imovel = 'PCT'")
        map_filters["tipo_imovel"] = "PCT"
        explanation_parts.append("Tipo = PCT (Povos/Comunidades Tradicionais)")

    # Porte / Módulos fiscais
    m_mf_max = re.search(r"(?:ate|menor que|<=)\s*(\d+(?:[.,]\d+)?)\s*(?:mf|modulo)", q)
    m_mf_min = re.search(r"(?:mais de|maior que|acima de|>=)\s*(\d+(?:[.,]\d+)?)\s*(?:mf|modulo)", q)
    if m_mf_max:
        val = float(m_mf_max.group(1).replace(",", "."))
        where.append(f"m_fiscal <= {val}")
        map_filters["max_mf"] = val
        explanation_parts.append(f"Módulos fiscais ≤ {val}")
    elif m_mf_min:
        val = float(m_mf_min.group(1).replace(",", "."))
        where.append(f"m_fiscal >= {val}")
        map_filters["min_mf"] = val
        explanation_parts.append(f"Módulos fiscais ≥ {val}")
    elif any(k in q for k in ["pequen", "familiar", "pronaf"]):
        where.append(IRU_ATE_4_MF_SQL)
        map_filters["iru_ate_4_mf"] = True
        explanation_parts.append("Recorte IRU com 0 < MF ≤ 4; não comprova agricultura familiar ou elegibilidade")
    elif re.search(r"\b(?:grandes? (?:imoveis|propriedades?)|(?:imoveis|propriedades?) (?:de grande porte|grandes?))\b", q):
        where.append("m_fiscal >= 15.0")
        map_filters["min_mf"] = 15.0
        explanation_parts.append("Módulos fiscais ≥ 15")

    # Sobreposição
    if "sem sobreposicao" in q:
        where.append("overlap_count = 0")
        map_filters["has_overlap"] = False
        explanation_parts.append("Sem sobreposição espacial")
    elif "sobreposicao" in q or "conflito" in q:
        if "critica" in q or "alta" in q:
            where.append("overlap_pct >= 25.0")
            map_filters["min_overlap_pct"] = 25.0
            explanation_parts.append("Sobreposição espacial crítica (≥ 25%)")
        else:
            where.append("overlap_count > 0")
            map_filters["has_overlap"] = True
            explanation_parts.append("Com sobreposição espacial detectada (STRtree)")

    # Nota ESG
    m_esg = re.search(r"(?:esg|nota)\s*([abcd])\b", q)
    if m_esg:
        g = m_esg.group(1).upper()
        where.append(f"esg_grade = '{g}'")
        map_filters["esg_grade"] = g
        explanation_parts.append(f"Nota ESG = {g}")
    elif "credito verde" in q or "prontidao" in q:
        where.append("esg_grade = 'A'")
        map_filters["esg_grade"] = "A"
        explanation_parts.append("Nota cadastral histórica A; não indica elegibilidade a crédito")

    # Filtro temporal (ex: desde 2024, 2025, 2026 ou último mês)
    m_year = re.search(r"(?:desde|a partir de|em)\s*(20\d{2})", q)
    if m_year:
        yr = m_year.group(1)
        where.append(f"data_atualizacao >= '{yr}-01-01'")
        map_filters["updated_since"] = f"{yr}-01-01"
        explanation_parts.append(f"Atualizados desde {yr}")
    elif "ultimo mes" in q or "recente" in q or "30 dias" in q:
        cutoff = ((today or datetime.now(timezone.utc).date()) - timedelta(days=30)).isoformat()
        where.append(f"data_atualizacao >= '{cutoff}'")
        map_filters["updated_since"] = cutoff
        explanation_parts.append("Atualizados nos últimos 30 dias")

    where_sql = " AND ".join(where)

    # 3. Escolhe entre consulta agregada (gargalos/resumo) ou listagem de imóveis
    if any(k in q for k in ["gargalo", "por uf", "por municipio", "por condicao", "por cluster", "agrupado", "distribuicao", "quantos"]):
        if "municipio" in q:
            group_col = "uf, municipio"
        elif "cluster" in q:
            group_col = "cluster_name"
        elif "condicao" in q or "gargalo" in q:
            group_col = "uf, condicao"
        elif "esg" in q:
            group_col = "uf, esg_grade"
        else:
            group_col = "uf, status_imovel"

        sql = (
            f"SELECT {group_col}, COUNT(*) AS total_imoveis, "
            f"ROUND(SUM(area), 1) AS area_ha, "
            f"ROUND(AVG(overlap_pct), 2) AS sobreposicao_media_pct, "
            f"ROUND(AVG(esg_score), 1) AS score_esg_medio, SUM(COUNT(*)) OVER () AS _total_all_groups "
            f"FROM imoveis WHERE {where_sql} "
            f"GROUP BY {group_col} ORDER BY total_imoveis DESC, {group_col} LIMIT 20"
        )
        rows = eng._run_generated_sql(sql, limit=20, uf=matched_uf)
        total_sum = int(rows[0]["_total_all_groups"]) if rows else 0
        for row in rows:
            row.pop("_total_all_groups")
        total_sum_fmt = f"{total_sum:,}".replace(",", ".")
        summary = (
            f"Encontrei **{total_sum_fmt}** imóveis no total; exibindo até **{len(rows)}** grupo(s)"
            + (f" aplicando os critérios: {', '.join(explanation_parts)}." if explanation_parts else ".")
        )
    else:
        order_col = "overlap_pct DESC, area DESC" if "sobreposicao" in q else "area DESC" if "maior" in q else "esg_score DESC, area DESC"
        sql = (
            f"SELECT cod_imovel, geoid, uf, municipio, status_imovel, condicao, "
            f"ROUND(area, 2) AS area_ha, ROUND(m_fiscal, 2) AS m_fiscal, "
            f"overlap_pct, iso19157_score, esg_grade, cluster_name "
            f"FROM imoveis WHERE {where_sql} "
            f"ORDER BY {order_col}, cod_imovel LIMIT 25"
        )
        count_sql = f"SELECT COUNT(*) AS total FROM imoveis WHERE {where_sql}"
        total = int(eng._run_generated_sql(count_sql, limit=1, uf=matched_uf)[0]["total"])
        rows = eng._run_generated_sql(sql, limit=25, uf=matched_uf)
        total_fmt = f"{total:,}".replace(",", ".")
        summary = (
            f"A consulta espacial retornou **{total_fmt}** imóvel(is) reais no Lakehouse"
            + (f" ({', '.join(explanation_parts)})" if explanation_parts else "")
            + f". Exibindo os {len(rows)} primeiros registros (clique em 'Aplicar no Mapa' para visualizar os polígonos)."
        )

    return {
        "mode": "nl_to_spatial_sql",
        "question": q_raw,
        "answer": summary,
        "criteria_detected": explanation_parts,
        "sql": sql,
        "map_filters": map_filters,
        "rows": rows,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
