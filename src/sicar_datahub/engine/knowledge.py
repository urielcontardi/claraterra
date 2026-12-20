"""Central / Hub de Conhecimento Vivo do SICAR (Dicionário de Dados auto-atualizado,
Arcabouço Legislativo, Guias Técnicos de GeoJSON/Python/API e FAQ).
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
        "origin": "SICAR (snapshot cadastral)",
        "description": "Identificador nacional único do imóvel no CAR (formato UF-IBGE-HASH32).",
        "lgpd": "Chave cadastral que permite vincular registros; a projeção não inclui CPF/titular.",
    },
    {
        "field": "geoid",
        "type": "VARCHAR",
        "origin": "CAR-ZeroLoad (formato legado próprio)",
        "description": "Identificador determinístico derivado da geometria no snapshot, sem equivalência com padrões externos ou atestado EUDR.",
        "lgpd": "Pode vincular registros à mesma geometria; não garante anonimato.",
    },
    {
        "field": "status_imovel",
        "type": "VARCHAR(2)",
        "origin": "SICAR (snapshot cadastral)",
        "description": "Situação do registro: AT (Ativo), PE (Pendente), SU (Suspenso), CA (Cancelado).",
        "lgpd": "Público.",
    },
    {
        "field": "condicao",
        "type": "VARCHAR",
        "origin": "SICAR (snapshot cadastral)",
        "description": "Condição registrada no snapshot (ex.: Aguardando análise, Em análise, Analisado em conformidade, Aguardando atendimento a notificação).",
        "lgpd": "Público.",
    },
    {
        "field": "tipo_imovel",
        "type": "VARCHAR(3)",
        "origin": "SICAR (snapshot cadastral)",
        "description": "Categoria fundiária: IRU (Imóvel Rural), AST (Assentamento Reforma Agrária), PCT (Povos e Comunidades Tradicionais).",
        "lgpd": "Público.",
    },
    {
        "field": "area",
        "type": "DOUBLE",
        "origin": "SICAR (snapshot cadastral)",
        "description": "Área declarada do imóvel rural em hectares (ha).",
        "lgpd": "Público.",
    },
    {
        "field": "m_fiscal",
        "type": "DOUBLE",
        "origin": "SICAR (snapshot cadastral)",
        "description": "Tamanho em módulos fiscais. IRU com 0 < MF ≤ 4 é um recorte de porte, não prova de agricultura familiar.",
        "lgpd": "Público.",
    },
    {
        "field": "overlap_pct",
        "type": "FLOAT",
        "origin": "CAR-ZeroLoad (STRtree)",
        "description": "Percentual calculado sobre vizinhos no snapshot, conforme regras do enriquecimento; não substitui avaliação ambiental.",
        "lgpd": "Derivado geoespacial público.",
    },
    {
        "field": "iso19157_score",
        "type": "DOUBLE (0–100)",
        "origin": "CAR-ZeroLoad (nome de campo legado)",
        "description": "Heurística de qualidade cadastral e geométrica, sem avaliação de conformidade com ISO 19157.",
        "lgpd": "Derivado técnico público.",
    },
    {
        "field": "esg_grade / esg_score",
        "type": "VARCHAR / INT opcional",
        "origin": "CAR-ZeroLoad ESG",
        "description": "Nota cadastral histórica A–D e pontuação 0–100, sem indicar elegibilidade, aprovação de crédito ou regularidade ambiental. Novos cálculos mantêm os campos sem classificação.",
        "lgpd": "Derivado técnico público.",
    },
    {
        "field": "cluster_name",
        "type": "VARCHAR",
        "origin": "CAR-ZeroLoad ML (K-Means)",
        "description": "Perfil territorial automático agrupando imóveis por atributos do snapshot, como porte e sobreposição.",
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
        "escopo": "Referência sobre proteção de dados pessoais. A ausência de campos de CPF e titular não garante anonimato ou conformidade.",
    },
    {
        "norma": "e-PING e OGC API - Features",
        "escopo": "Referências técnicas. O protótipo oferece rotas /ogc sem declarar classes de conformidade; não houve homologação ou teste de cliente QGIS.",
    },
    {
        "norma": "ISO 19157",
        "escopo": "Referência de qualidade de dados geográficos; iso19157_score é o nome legado de uma heurística interna não certificada.",
    },
    {
        "norma": "EUDR (Regulamento UE 2023/1115)",
        "escopo": "Referência de contexto. GeoID e resultados cartográficos não comprovam conformidade.",
    },
]

QUICK_GUIDES: list[dict[str, str]] = [
    {
        "title": "Consultar itens geográficos (rota experimental)",
        "category": "GeoJSON / API",
        "snippet": "curl 'http://localhost:8000/ogc/collections/imoveis/items?limit=5' # aplicação sem conformidade OGC ou cliente QGIS validados",
    },
    {
        "title": "Consultar GeoParquet direto em Python com DuckDB",
        "category": "Python / Ciência de Dados",
        "snippet": "import duckdb\nduckdb.sql(\"\"\"\n  SELECT cod_imovel, geoid, municipio, area, esg_grade\n  FROM read_parquet('data/enriched/uf=AP/data.parquet')\n  WHERE status_imovel = 'AT' AND m_fiscal <= 4 AND overlap_count = 0\n  LIMIT 10\n\"\"\").show()",
    },
    {
        "title": "Pré-triagem cadastral e cruzamentos em lote via API",
        "category": "API / Pré-triagem",
        "snippet": "curl -X POST http://localhost:8000/api/v1/esg-check/batch \\\n  -H 'Content-Type: application/json' \\\n  -d '{\"codes\": [\"DF-5300108-0000AE7221F4458582BE077E36495213\"]}'",
    },
    {
        "title": "Ler um snapshot próprio em armazenamento compatível com S3",
        "category": "Arquitetura de referência",
        "snippet": "# Configure CAR_DATA_DIR para uso local, ou CAR_PARQUET_URI e CAR_PARQUET_UFS para leitura remota. Consulte docs/backend-runtime.md. Não é integração oficial com o RER-DSP.",
    },
]

FAQ_ITEMS: list[dict[str, str]] = [
    {
        "q": "O CAR-ZeroLoad é integrado oficialmente ao RER-DSP?",
        "a": "Não. O protótipo pode operar em paralelo com snapshot próprio, inclusive em storage compatível com S3. Não houve homologação no ambiente oficial.",
    },
    {
        "q": "O tamanho do recorte mede economia real de tráfego?",
        "a": "Não. O tamanho exibido no mapa é uma estimativa do JSON gerado. Métricas legadas usam uma referência WFS local ou de fallback, não bytes medidos na rede ou no storage. O benchmark local compara consultas no mesmo snapshot; não prevê o desempenho de produção.",
    },
    {
        "q": "A busca em linguagem natural chama um modelo externo?",
        "a": "Não. Ela interpreta termos por regras locais e exibe o SQL gerado. Isso não elimina o custo de operação, computação, armazenamento ou transferência.",
    },
    {
        "q": "GeoID e registros de auditoria são anônimos?",
        "a": "Não há garantia de anonimato. A projeção não inclui CPF nem titular, mas código CAR, GeoID e localização permitem vincular registros. A auditoria não grava o endereço de cliente bruto e só registra um pseudônimo se houver chave configurada.",
    },
]


def get_knowledge_hub() -> dict[str, Any]:
    eng = get_engine()
    src = eng.imoveis_relation()

    with eng.connection() as con:
        live_stats = con.execute(
            f"""
            SELECT
                COUNT(*) AS total,
                COUNT(DISTINCT uf) AS ufs,
                COUNT(DISTINCT cod_municipio_ibge) AS municipios,
                MIN(dat_criacao) AS min_created,
                MAX(data_atualizacao) AS max_updated,
                ROUND(AVG(CASE WHEN geom_valid THEN 100.0 ELSE 0.0 END), 2) AS valid_geom_pct
            FROM {src}
            """
        ).fetchall()[0]

    manifest = {}
    mpath = LAKEHOUSE_DIR / "manifest.json"
    if not eng.remote and mpath.exists():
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
