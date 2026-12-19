# CAR-ZeroLoad — Motor Cloud-Native, Passaporte GeoID ESG e Observabilidade do SICAR

**InovaCAR (Ciclo 1) — Desafio 3:** *Ampliando o acesso aos dados do CAR*  
**Licença:** GNU General Public License v3.0 (GPL-3.0) — 100% compatível com o ecossistema oficial [`Rural-Environmental-Registry`](https://github.com/Rural-Environmental-Registry) (**CAR DPG**).

---

## Por que este projeto existe?

O ecossistema oficial **RER Data Sharing Platform (`dsp-*`)** do MGI/FBDS utiliza PostGIS (`dsp.*`), **SeaweedFS S3** e dois GeoServers (`geoserver-exhibition` e `geoserver-download`). Hoje, o job `dsp-job-geo-file-generation` (`CsvGeoFileExporter.java` + `GpkgGeoFileExporter.java`) pré-gera apenas pacotes territoriais fechados (CSV e GeoPackage) no SeaweedFS S3, sem filtragem analítica pré-download, sem streaming HTTP e ainda dependendo do `geoserver-download` (WFS) para contagem e downloads de feições (`DownloadService.java`) — obrigando pesquisadores, fiscais e instituições financeiras a baixarem arquivos estaduais ou municipais inteiros para consultas pontuais.

O **CAR-ZeroLoad** é um módulo **plug-and-play em código aberto** que adiciona ao RER-DSP três padrões internacionais consolidados:
1. **Cloud-Native Geospatial Zero-Server** (*Overture Maps / Source Cooperative*): **GeoParquet 1.1 particionado por UF** (compressão ZSTD + ordenação espacial Morton + Row Group BBOX pruning) lido em milissegundos via **DuckDB Spatial** direto sobre o SeaweedFS S3 — reduzindo **>99% da banda e da carga no GeoServer**.
2. **Passaporte GeoID Anônimo (LGPD + EUDR)** (*ONU/FAO `fao-geoid` + Linux Foundation `agstack/asset-registry`*): hash determinístico SHA-256 da geometria do imóvel para verificação bancária/crédito verde em lote sem expor CPF ou dados pessoais (**Lei nº 13.709/2018**).
3. **OGC API - Features 1.0 + Qualidade ISO 19157** (*Kartverket Noruega + plugin oficial `geo-dataset-readiness` do MGI*): consumo direto no QGIS 3.x+, Python e APIs governamentais (**e-PING**), com detecção real de sobreposições (`STRtree`), score de qualidade ISO 19157 e clusterização K-Means.

---

## Principais Módulos Entregues

- **ETL Cloud-Native (`src/sicar_datahub/etl/ingest_wfs.py`):** ingere camadas reais do GeoServer oficial do SICAR (`sicar_imoveis_<uf>` e `sicar_imoveis_historico_<uf>`) e materializa em GeoParquet particionado por UF.
- **Motor de Ciência de Dados (`src/sicar_datahub/etl/enrich.py`):** sobreposições geométricas reais (`STRtree`), Passaporte GeoID, Qualidade ISO 19157 (0–100), Prontidão ESG/Crédito Verde (A–D) e clusterização K-Means (5 perfis territoriais).
- **API Interoperável (`src/sicar_datahub/api/`):** consultas granulares (UF, município, BBOX, `lat/lon` point-in-polygon, status, condição, `m_fiscal`, janela temporal), exportação pré-filtrada (**GeoJSON / GeoParquet / CSV**), **OGC API - Features 1.0** (`/ogc`), verificação bancária ESG em lote (`/api/v1/esg-check/batch`) e middleware de auditoria LGPD.
- **Dashboard Gerencial em Linha do Tempo (MGI/SFB):** funil de análise, *aging* da fila, gargalos por porte (`≤ 4 MF` vs `> 4 MF`) e evolução histórica real de retificações.
- **Busca em Linguagem Natural (NL-to-Spatial-SQL):** 100% offline/open-source com SQL auditável exibido ao usuário e suporte plugável a LLM open-weights (`CAR_LLM_URL`).
- **Central / Hub de Conhecimento Vivo:** dicionário de dados auto-atualizado, biblioteca legislativa, guias rápidos (QGIS, Python, Crédito Verde, RER-DSP), FAQ e painel de benchmarks reais.

---

## Como Executar (Quickstart)

### Local (com `uv`)
```bash
uv sync --extra dev
# 1. Ingerir dados reais do SICAR, enriquecer e rodar benchmarks
uv run python scripts/run_pipeline.py --ufs DF AP
# 2. Subir a API + Portal Web
uv run uvicorn sicar_datahub.api.main:app --host 0.0.0.0 --port 8000
# 3. Rodar suite de testes automatizados
uv run pytest -v
```
Acesse:
- Portal Web: `http://localhost:8000/`
- Swagger / OpenAPI: `http://localhost:8000/docs`
- OGC API - Features (QGIS): `http://localhost:8000/ogc`

### Com Docker Compose (plug-and-play no RER-DSP / SeaweedFS S3)
```bash
docker compose up --build
# Opcional com SeaweedFS S3 local:
docker compose --profile dsp-s3 up --build
```
