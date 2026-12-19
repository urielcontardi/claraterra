"""Motor de Busca em Linguagem Natural (NL-to-Spatial-SQL + Explicador Normativo).

Funciona 100% offline/open-source (sem custo de API paga) com tradução auditável
para SQL DuckDB + filtros estruturados de mapa, além de explicar siglas e regras
do Código Florestal (Lei 12.651/2012), Decreto 7.830/2012 e LGPD.
"""

from __future__ import annotations

import re
import time
import unicodedata
from typing import Any

from sicar_datahub.engine.query import get_engine


def _norm(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


NORMATIVE_FAQ: list[tuple[list[str], str, str]] = [
    (
        ["o que e", "significa", "status", "pe", "at", "su", "ca"],
        "No SICAR, o campo `status_imovel` indica a situação cadastral: **AT (Ativo)** = regular perante o cadastro; **PE (Pendente)** = existem inconsistências ou notificações pendentes; **SU (Suspenso)** = suspenso por decisão administrativa/judicial; **CA (Cancelado)** = cancelado definitivamente (não elegível a crédito rural).",
        "Decreto nº 7.830/2012 e Manual Técnico do SICAR (SFB/MGI)",
    ),
    (
        ["iru", "ast", "pct", "tipo de imovel", "tipo_imovel"],
        "Os códigos de `tipo_imovel` no CAR são: **IRU** (Imóvel Rural privado/posse), **AST** (Assentamento da Reforma Agrária) e **PCT** (Território de Povos e Comunidades Tradicionais).",
        "Lei nº 12.651/2012 (Código Florestal) e IN MMA nº 2/2014",
    ),
    (
        ["modulo fiscal", "modulos fiscais", "4 mf", "pequena propriedade", "pronaf"],
        "Imóveis de **até 4 módulos fiscais (≤ 4 MF)** são enquadrados como pequena propriedade ou posse rural familiar pelo Código Florestal (Art. 3º, V), recebendo regime simplificado de recomposição de APP/Reserva Legal e prioridade em políticas como o Pronaf.",
        "Lei nº 12.651/2012, Art. 3º, V e Art. 61-A",
    ),
    (
        ["lgpd", "cpf", "privacidade", "dados pessoais", "geoid"],
        "O **CAR-ZeroLoad** aplica a **LGPD (Lei nº 13.709/2018)** por padrão: nenhum dado pessoal identificável (CPF, nome de titular ou contato) é exposto nas camadas abertas. Para verificação bancária e EUDR, utilizamos o **Passaporte GeoID** (hash determinístico do polígono inspirado no padrão ONU/FAO + AgStack).",
        "Lei nº 13.709/2018 (LGPD) e Padrão FAO GeoID / AgStack",
    ),
]


def answer_natural_language(question: str) -> dict[str, Any]:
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

    if not is_data_query:
        for keywords, ans, ref in NORMATIVE_FAQ:
            if any(k in q for k in keywords):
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

    # UF (todos os 27 estados do Brasil)
    uf_keywords = {
        "AC": ["acre", "rio branco"],
        "AL": ["alagoas", "maceio"],
        "AM": ["amazonas", "manaus"],
        "AP": ["amapa", "macapa", "santana"],
        "BA": ["bahia", "salvador", "barreiras"],
        "CE": ["ceara", "fortaleza"],
        "DF": ["brasilia", "distrito federal"],
        "ES": ["espirito santo", "vitoria"],
        "GO": ["goias", "goiania"],
        "MA": ["maranhao", "sao luis"],
        "MG": ["minas gerais", "minas", "belo horizonte"],
        "MS": ["mato grosso do sul", "campo grande"],
        "MT": ["mato grosso", "cuiaba", "sinop", "sorriso"],
        "PA": ["para", "belem", "altamira", "santarem"],
        "PB": ["paraiba", "joao pessoa"],
        "PE": ["pernambuco", "recife"],
        "PI": ["piaui", "teresina"],
        "PR": ["parana", "curitiba"],
        "RJ": ["rio de janeiro"],
        "RN": ["rio grande do norte", "natal"],
        "RO": ["rondonia", "porto velho"],
        "RR": ["roraima", "boa vista"],
        "RS": ["rio grande do sul", "porto alegre"],
        "SC": ["santa catarina", "florianopolis"],
        "SE": ["sergipe", "aracaju"],
        "SP": ["sao paulo", "campinas", "ribeirao preto"],
        "TO": ["tocantins", "palmas"],
    }
    matched_uf = None
    # Checa nomes mais longos primeiro (ex.: "mato grosso do sul" antes de "mato grosso")
    for code, kws in sorted(uf_keywords.items(), key=lambda kv: -max(len(x) for x in kv[1])):
        if any(k in q for k in kws) or re.search(rf"\b(?:uf|em|no|na|do|da)\s+{code.lower()}\b", q):
            matched_uf = code
            break
    if matched_uf:
        where.append(f"uf = '{matched_uf}'")
        map_filters["uf"] = matched_uf
        explanation_parts.append(f"UF = {matched_uf}")

    # Município específico conhecido
    for muni in ["macapa", "santana", "laranjal do jari", "oiapoque", "porto grande", "tartarugalzinho", "mazagao", "brasilia"]:
        if muni in q:
            where.append(f"LOWER(municipio) LIKE '%{muni}%'")
            map_filters["municipio"] = muni
            explanation_parts.append(f"Município contém '{muni}'")
            break

    # Status
    if "cancelad" in q or " ca " in f" {q} ":
        where.append("status_imovel = 'CA'")
        map_filters["status_imovel"] = "CA"
        explanation_parts.append("Status = CA (Cancelado)")
    elif "pendent" in q or " pe " in f" {q} ":
        where.append("status_imovel = 'PE'")
        map_filters["status_imovel"] = "PE"
        explanation_parts.append("Status = PE (Pendente)")
    elif "suspens" in q or " su " in f" {q} ":
        where.append("status_imovel = 'SU'")
        map_filters["status_imovel"] = "SU"
        explanation_parts.append("Status = SU (Suspenso)")
    elif "ativ" in q:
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
        where.append("m_fiscal <= 4.0")
        map_filters["max_mf"] = 4.0
        explanation_parts.append("Pequena propriedade familiar (≤ 4 MF)")
    elif "grande" in q:
        where.append("m_fiscal > 15.0")
        map_filters["min_mf"] = 15.0
        explanation_parts.append("Grande propriedade (> 15 MF)")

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
        explanation_parts.append("Alta prontidão ESG / Crédito Verde (Nota A)")

    # Filtro temporal (ex: desde 2024, 2025, 2026 ou último mês)
    m_year = re.search(r"(?:desde|a partir de|em)\s*(20\d{2})", q)
    if m_year:
        yr = m_year.group(1)
        where.append(f"data_atualizacao >= '{yr}-01-01'")
        map_filters["updated_since"] = f"{yr}-01-01"
        explanation_parts.append(f"Atualizados desde {yr}")
    elif "ultimo mes" in q or "recente" in q or "30 dias" in q:
        where.append("data_atualizacao >= '2026-11-18'")
        map_filters["updated_since"] = "2026-11-18"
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
            f"ROUND(AVG(esg_score), 1) AS score_esg_medio "
            f"FROM imoveis WHERE {where_sql} "
            f"GROUP BY {group_col} ORDER BY total_imoveis DESC LIMIT 20"
        )
        rows = eng.run_readonly_sql(sql, limit=20)
        total_sum = sum(int(r.get("total_imoveis", 0)) for r in rows)
        summary = (
            f"Encontrei **{total_sum:,}** imóveis distribuídos em **{len(rows)}** grupo(s)"
            + (f" aplicando os critérios: {', '.join(explanation_parts)}." if explanation_parts else ".")
        ).replace(",", ".")
    else:
        order_col = "overlap_pct DESC, area DESC" if "sobreposicao" in q else "area DESC" if "maior" in q else "esg_score DESC, area DESC"
        sql = (
            f"SELECT cod_imovel, geoid, uf, municipio, status_imovel, condicao, "
            f"ROUND(area, 2) AS area_ha, ROUND(m_fiscal, 2) AS m_fiscal, "
            f"overlap_pct, iso19157_score, esg_grade, cluster_name "
            f"FROM imoveis WHERE {where_sql} "
            f"ORDER BY {order_col} LIMIT 25"
        )
        count_sql = f"SELECT COUNT(*) AS total FROM imoveis WHERE {where_sql}"
        total = int(eng.run_readonly_sql(count_sql, limit=1)[0]["total"])
        rows = eng.run_readonly_sql(sql, limit=25)
        summary = (
            f"A consulta espacial retornou **{total:,}** imóvel(is) reais no Lakehouse"
            + (f" ({', '.join(explanation_parts)})" if explanation_parts else "")
            + f". Exibindo os {len(rows)} primeiros registros (clique em 'Aplicar no Mapa' para visualizar os polígonos)."
        ).replace(",", ".")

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
