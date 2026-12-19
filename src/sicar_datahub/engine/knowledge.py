"""Central / Hub de Conhecimento Vivo do SICAR (Dicionário de Dados auto-atualizado,
Arcabouço Legislativo, Guias Técnicos QGIS/Python/e-PING e FAQ).
"""

from __future__ import annotations

import json
from typing import Any

from sicar_datahub.config import BENCHMARKS_DIR, LAKEHOUSE_DIR
from sicar_datahub.engine.query import get_engine


FIELD_DOCS: list[dict[str, str]] = [
    {
        "field": "cod_imovel",
        "type": "VARCHAR",
        "origin": "SICAR Oficial",
        "description": "Identificador nacional único do imóvel no CAR (formato UF-IBGE-HASH32).",
        "lgpd": "Dado público cadastral (não expõe CPF/nome).",
    },
    {
        "field": "geoid",
        "type": "VARCHAR",
        "origin": "CAR-ZeroLoad (FAO/AgStack)",
        "description": "Passaporte GeoID determinístico (SHA-256 do polígono) para rastreabilidade EUDR e Crédito Verde sem exposição pessoal.",
        "lgpd": "Anonimizado por design (LGPD Art. 12).",
    },
    {
        "field": "status_imovel",
        "type": "VARCHAR(2)",
        "origin": "SICAR Oficial",
        "description": "Situação do registro: AT (Ativo), PE (Pendente), SU (Suspenso), CA (Cancelado).",
        "lgpd": "Público.",
    },
    {
        "field": "condicao",
        "type": "VARCHAR",
        "origin": "SICAR Oficial",
        "description": "Estágio real no fluxo de análise estadual (ex.: Aguardando análise, Em análise, Analisado em conformidade, Aguardando atendimento a notificação).",
        "lgpd": "Público.",
    },
    {
        "field": "tipo_imovel",
        "type": "VARCHAR(3)",
        "origin": "SICAR Oficial",
        "description": "Categoria fundiária: IRU (Imóvel Rural), AST (Assentamento Reforma Agrária), PCT (Povos e Comunidades Tradicionais).",
        "lgpd": "Público.",
    },
    {
        "field": "area",
        "type": "DOUBLE",
        "origin": "SICAR Oficial",
        "description": "Área declarada do imóvel rural em hectares (ha).",
        "lgpd": "Público.",
    },
    {
        "field": "m_fiscal",
        "type": "DOUBLE",
        "origin": "SICAR Oficial",
        "description": "Tamanho em Módulos Fiscais (≤ 4 MF = pequena propriedade familiar, Lei 12.651/2012).",
        "lgpd": "Público.",
    },
    {
        "field": "overlap_pct",
        "type": "FLOAT",
        "origin": "CAR-ZeroLoad (STRtree)",
        "description": "Percentual real de sobreposição geométrica com imóveis ativos/pendentes vizinhos (desconsidera slivers < 1%).",
        "lgpd": "Derivado geoespacial público.",
    },
    {
        "field": "iso19157_score",
        "type": "DOUBLE (0–100)",
        "origin": "CAR-ZeroLoad (ISO 19157)",
        "description": "Índice de qualidade cadastral/geométrica alinhado ao plugin oficial geo-dataset-readiness do MGI.",
        "lgpd": "Derivado técnico público.",
    },
    {
        "field": "esg_grade / esg_score",
        "type": "VARCHAR(1) / INT",
        "origin": "CAR-ZeroLoad ESG",
        "description": "Classificação de Prontidão para Crédito Sustentável (A, B, C, D) e pontuação 0–100 com parecer explicável.",
        "lgpd": "Derivado técnico público.",
    },
    {
        "field": "cluster_name",
        "type": "VARCHAR",
        "origin": "CAR-ZeroLoad ML (K-Means)",
        "description": "Perfil territorial automático agrupando imóveis por porte, fila histórica, risco de sobreposição e prontidão ESG.",
        "lgpd": "Derivado estatístico público.",
    },
]

LEGISLATION: list[dict[str, str]] = [
    {
        "norma": "Lei nº 12.651/2012 (Código Florestal)",
        "escopo": "Institui o CAR como registro público eletrônico nacional obrigatório para todos os imóveis rurais, definindo APP, Reserva Legal e regime especial para ≤ 4 módulos fiscais.",
    },
    {
        "norma": "Decreto nº 7.830/2012",
        "escopo": "Regulamenta o SICAR, as diretrizes federais de governança e a implementação dos Programas de Regularização Ambiental (PRA) nos estados.",
    },
    {
        "norma": "Lei nº 13.709/2018 (LGPD)",
        "escopo": "Regula a proteção de dados pessoais. O CAR-ZeroLoad aplica privacidade por design (zero exposição de CPF/titular nas APIs abertas + Passaporte GeoID + log de auditoria).",
    },
    {
        "norma": "e-PING & OGC API - Features 1.0",
        "escopo": "Padrões de Interoperabilidade de Governo Eletrônico e serviços geoespaciais modernos (adotados por agências como a Kartverket da Noruega), substituindo downloads pesados.",
    },
    {
        "norma": "ISO 19157:2013 & Nota Técnica SICAR AD",
        "escopo": "Padrão internacional de qualidade de dados geográficos (topologia, domínio, completude), alinhado ao plugin oficial geo-dataset-readiness do MGI.",
    },
    {
        "norma": "EUDR (Regulamento UE 2023/1115) & CAR DPG",
        "escopo": "Exige geolocalização auditável livre de desmatamento para commodities. O Passaporte GeoID (padrão ONU/FAO + AgStack) prepara o CAR brasileiro como Bem Público Digital global.",
    },
]

QUICK_GUIDES: list[dict[str, str]] = [
    {
        "title": "Conectar direto no QGIS 3.x (sem baixar Shapefile)",
        "category": "QGIS / OGC API",
        "snippet": "No QGIS: Camada -> Gerenciador de Fontes de Dados -> WFS / OGC API - Features -> Nova Conexão -> URL: http://localhost:8000/ogc -> Conectar -> Adicione a coleção 'imoveis' com filtro de extensão de tela.",
    },
    {
        "title": "Consultar GeoParquet direto em Python com DuckDB (zero servidor)",
        "category": "Python / Ciência de Dados",
        "snippet": "import duckdb\nduckdb.sql(\"\"\"\n  SELECT cod_imovel, geoid, municipio, area, esg_grade\n  FROM read_parquet('data/enriched/uf=AP/data.parquet')\n  WHERE status_imovel = 'AT' AND m_fiscal <= 4 AND overlap_count = 0\n  LIMIT 10\n\"\"\").show()",
    },
    {
        "title": "Verificação Bancária / Crédito Verde em Lote via API (LGPD-safe)",
        "category": "API / Crédito Verde",
        "snippet": "curl -X POST http://localhost:8000/api/v1/esg-check/batch \\\n  -H 'Content-Type: application/json' \\\n  -d '{\"codes\": [\"DF-5300108-0000AE7221F4458582BE077E36495213\"]}'",
    },
    {
        "title": "Integração Plug-and-Play no RER-DSP oficial (SeaweedFS S3)",
        "category": "Arquitetura RER-DSP",
        "snippet": "# No docker-compose do Rural-Environmental-Registry/dsp-core,\n# o dsp-job-geo-file-generation grava pacotes territoriais fechados (CSV e GeoPackage) no S3.\n# Aponte CAR_DATA_DIR ou s3://dsp-geo-files/geoparquet/ no CAR-ZeroLoad\n# para servir GeoParquet 1.1 + API granular + OGC API sem depender do geoserver-download (WFS).",
    },
]

FAQ_ITEMS: list[dict[str, str]] = [
    {
        "q": "O CAR-ZeroLoad substitui ou compete com o RER-DSP oficial do MGI?",
        "a": "Não substitui — potencializa! Ele foi projetado como um módulo plug-and-play (licença GPL-3.0, idêntica ao Rural-Environmental-Registry) no mesmo SeaweedFS S3 do RER-DSP. Enquanto o dsp-job-geo-file-generation (CsvGeoFileExporter.java + GpkgGeoFileExporter.java) pré-gera apenas pacotes territoriais fechados (CSV e GeoPackage) no SeaweedFS S3 — sem filtragem analítica pré-download, sem streaming e ainda dependendo do GeoServer WFS para contagem e downloads de feições —, o CAR-ZeroLoad adiciona GeoParquet 1.1 particionado + DuckDB Spatial + OGC API - Features com filtragem granular e zero dependência de WFS.",
    },
    {
        "q": "Como a redução de banda de >99% acontece na prática?",
        "a": "No fluxo tradicional, um analista ou banco precisa baixar arquivos estaduais inteiros (dezenas de MB a vários GB). Com GeoParquet ordenado espacialmente (código Morton) + Row Groups com estatísticas BBOX + DuckDB Spatial, lemos apenas os blocos necessários e devolvemos poucos KB em milissegundos.",
    },
    {
        "q": "A busca em Linguagem Natural exige pagar OpenAI ou API proprietária?",
        "a": "Não! O motor NL-to-Spatial-SQL roda 100% offline/open-source, sem custo recorrente e exibindo o SQL auditável gerado. Caso o órgão deseje, pode plugar qualquer modelo open-weights local (Ollama/vLLM) via variável de ambiente CAR_LLM_URL.",
    },
    {
        "q": "Como o sistema protege dados pessoais segundo a LGPD?",
        "a": "Nenhuma coluna pessoal (CPF, nome, telefone) entra no Lakehouse público. Consultas bancárias e EUDR usam o Passaporte GeoID (hash geométrico determinístico) e toda requisição gera trilha de auditoria anonimizada.",
    },
]


def get_knowledge_hub() -> dict[str, Any]:
    eng = get_engine()
    src = eng._imoveis_glob(None)
    con = eng._get_con()

    with eng._lock:
        live_stats = con.execute(
            f"""
            SELECT
                COUNT(*) AS total,
                COUNT(DISTINCT uf) AS ufs,
                COUNT(DISTINCT cod_municipio_ibge) AS municipios,
                MIN(dat_criacao) AS min_created,
                MAX(data_atualizacao) AS max_updated,
                ROUND(AVG(CASE WHEN geom_valid THEN 100.0 ELSE 0.0 END), 2) AS valid_geom_pct
            FROM read_parquet('{src}', hive_partitioning=true)
            """
        ).fetchone()

    manifest = {}
    mpath = LAKEHOUSE_DIR / "manifest.json"
    if mpath.exists():
        manifest = json.loads(mpath.read_text(encoding="utf-8"))

    bench = {}
    bpath = BENCHMARKS_DIR / "benchmark_results.json"
    if bpath.exists():
        bench = json.loads(bpath.read_text(encoding="utf-8"))

    return {
        "live_dataset": {
            "total_records": int(live_stats[0] or 0),
            "ufs_count": int(live_stats[1] or 0),
            "municipios_count": int(live_stats[2] or 0),
            "oldest_registration": live_stats[3],
            "latest_update": live_stats[4],
            "valid_geometry_pct": float(live_stats[5] or 0),
        },
        "data_dictionary": FIELD_DOCS,
        "legislation": LEGISLATION,
        "quick_guides": QUICK_GUIDES,
        "faq": FAQ_ITEMS,
        "lakehouse_manifest": manifest,
        "benchmarks": bench,
        "telemetry": eng.get_telemetry(),
    }
