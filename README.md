# Claraterra

**Acesso sub-segundo ao CAR e triagem socioambiental aberta para crédito verde (CMN) e exportação (EUDR)**

[![Licença: GPL-3.0-or-later](https://img.shields.io/badge/License-GPL--3.0--or--later-166534.svg)](LICENSE)
[![GeoParquet 1.1](https://img.shields.io/badge/GeoParquet-1.1%20ZSTD-0D1B16.svg)](https://geoparquet.org/releases/v1.1.0/)
[![DuckDB Spatial](https://img.shields.io/badge/Engine-DuckDB%20Spatial-166534.svg)](https://duckdb.org/)
[![UN DPGA Ready](https://img.shields.io/badge/UN%20DPGA-9%20Indicadores-166534.svg)](docs/dpg_international_proof.md)
[![Demo ao vivo](https://img.shields.io/badge/Demo_24%2F7-claraterra.contardi.dev-0D1B16.svg)](https://claraterra.contardi.dev/)

**InovaCAR (Ciclo 1 · Desafio 3 · Edital Enap nº 299/2026):** *Ampliando o acesso aos dados do CAR*  
**Repositório público:** [https://github.com/urielcontardi/claraterra](https://github.com/urielcontardi/claraterra) · **Demo ao vivo (24/7 · Oracle Cloud Always Free `sa-saopaulo-1`):** [https://claraterra.contardi.dev/](https://claraterra.contardi.dev/) *(espelho: `proposal.contardi.dev`)*

---

## O que é o Claraterra

O **Claraterra** é uma camada aberta (`read-only`, licença **`GPL-3.0-or-later`**) de acesso granular cloud-native, pré-triagem socioambiental auditável e Bem Público Digital (DPG) para o **Cadastro Ambiental Rural (CAR)** — projetada para operar em paralelo ao ecossistema público oficial (`Rural-Environmental-Registry/dsp-*` e `SeaweedFS S3`), sem tocar na base transacional do SICAR e de forma complementar ao **Agro Brasil + Sustentável (MAPA/Serpro)**.

Com **GeoParquet 1.1 ZSTD**, **DuckDB Spatial (`EPSG:6933`)**, **HTTP `206` Range GETs** e um motor declarativo **`Rule-as-Code` (YAML + SHA-256)**, o Claraterra permite consultar recortes dos **8.453.552 imóveis das 27 UFs** em milissegundos, gerar **Dossiês 1-Clique** com **GeoJSON estrito EUDR TRACES NT** e cruzar carteiras + Lista Suja do MTE **100% offline** sem enviar um único CPF pela rede (*Zero-Data-Egress*).

---

## Principais Capacidades Verificadas

| Pilar | Entregas Reais e Métricas Auditadas | Referência |
|---|---|---|
| **Base Nacional CAR (27/27 UFs)** | **8.453.552 imóveis rurais** (`840,6M ha`) em **`3,40 GiB`** de partições GeoParquet 1.1 ZSTD (`EPSG:4674`), com leitura seletiva via HTTP `206` Range GETs (ensaio real `SeaweedFS 4.58`: **18 Range GETs**, apenas **`3,31%`** do objeto lido). | [`docs/backend-runtime.md`](docs/backend-runtime.md) |
| **Sidecar Nacional `assessment_v2` (7 Camadas Federais)** | Todos os **8.453.552 imóveis** pré-cruzados em **`EPSG:6933`** (`266,41 MiB` ZSTD · consulta pontual DuckDB **`< 37 ms`**) contra **IBAMA Embargos (`97.629`)**, **FUNAI TI (`19.867`)**, **ICMBio UC (`187.845`)**, **INCRA Quilombolas (`19.979`)**, **SFB CNFP Tipo B (`282.188`)**, **INPE PRODES 6 biomas (`1.235.112` ≥ 2019 · `972.769` ≥ 2021)** e **Camada 7 `OpenASV-SINAFLOR` (`1.185.943`)**. | [`submissao/ficha_evidencias_e_pendencias.md`](submissao/ficha_evidencias_e_pendencias.md) |
| **Postura Neutra *Do No Harm* (`OpenASV-SINAFLOR`)** | Reconciliação factual dos `1.235.112` imóveis com PRODES ≥ 2019: **`127.504`** `asv_federal_publicada`, **`62.058`** `sobreposicao_parcial_revisao_humana` e **`1.045.550`** `sem_poligono_federal_conferencia_estadual` (sinalizando conferência estadual ou TCA/PRA/PRAD/Laudo). Zero rótulos acusatórios. | [`rules/cmn_5303_2026.yaml`](rules/cmn_5303_2026.yaml) |
| **Motor `Rule-as-Code` (YAML + SHA-256)** | **6 pacotes declarativos** versionados: **CMN 5.193/2024 (MCR 2-9)**, **CMN 5.267/2025 (MCR 2-7 · > 300 ha)**, **CMN 5.303/2026**, **EUDR (Reg. UE 2025/2650 · TRACES NT)**, **Modo Bônus Verde (`≤ 4 MF` · Triagem Nível 1 → Serpro AB+S)** e **Colômbia `CO-EUDR`**. Separação determinística *Material vs. Border-Sliver* (`< 0,5 ha` e `< 1,0%`). | [`rules/README.md`](rules/README.md) |
| **Dossiê 1-Clique + TRACES NT + CLI *Zero-Data-Egress*** | Exportação `dossier.json` + `dossier.html` autocontido com selo SHA-256 e GeoJSON **TRACES NT** (`EPSG:4326`, RFC 7946, `≥ 6` casas decimais, corte `4 ha`, chunking `≤ 25 MB`). CLI `claraterra_local` executa carteira + `--mte-csv` localmente com **0 bytes de carteira e 0 CPFs transmitidos** (`privacy_receipt.json`). | [`src/sicar_datahub/cli/claraterra_local.py`](src/sicar_datahub/cli/claraterra_local.py) |
| **Prova Internacional UN DPGA (Colômbia)** | **0 linhas alteradas no motor (`DuckDBPool`):** **9.260 UAFs (ANT · 24,08M ha · 25 departamentos)** × **1.941 RUNAP (PNN)** × **989 Resguardos Indígenas (ANT)** em `52,54 MiB` (`CC BY-SA 4.0`) cruzados em **`4,15 s`** (`75,7 ms`/parcela em Leticia; **`518` slivers salvos**). Matriz completa dos **9 indicadores UN DPGA**. | [`docs/dpg_international_proof.md`](docs/dpg_international_proof.md) |
| **Busca NLP Offline, UX 1-Clique & Interoperabilidade** | Interpretador determinístico offline sobre **5.571 municípios do IBGE** (`0` LLM pago · SQL auditável), atalho **1-clique por perfil** acima da dobra na UI ao vivo (*Agricultor Familiar*, *Cooperativa de Crédito*, *Exportador EUDR*, *Colômbia · DPG Global*), conformidade automatizada **OGC API - Features Part 1: Core (`1.0`)** (`24` testes em `test_ogc_conformance.py`; `/ogc/conformance` declarando `core`, `oas30`, `geojson`), build **Docker limpo validado**, exportação **CSV / GeoJSON / GeoParquet 1.1** (validada em **PyQGIS 4.4.1 / GDAL 3.13.3**) e auditoria LGPD v2 com **HMAC-SHA-256** rotacionável. | [`docs/validacao-docker-qgis.md`](docs/validacao-docker-qgis.md) |

---

## Arquitetura (4 Camadas `read-only` sobre Storage S3 / Local)

```text
  [SeaweedFS S3 / Storage Local]
   ├── data/enriched/uf={UF}/data.parquet      (27 UFs · 8,45M imóveis · 3,40 GiB GeoParquet 1.1 ZSTD)
   ├── data/assessment_v2/uf={UF}/data.parquet (27 UFs × 7 camadas federais · EPSG:6933 · 266,41 MiB)
   └── data/dpg_international/*.parquet        (Prova UN DPGA Colômbia · 9.260 UAFs · 52,54 MiB CC BY-SA 4.0)
            │
            ├── HTTP 206 Range GETs / Leitura Colunar (DuckDB Spatial Pool + Cache LRU)
            │
            ├──► API FastAPI + Web UI (`sicar_datahub.api.main:app`)
            │     ├── GET  /health                   ("service": "claraterra")
            │     ├── GET  /api/v1/imoveis & /export (GeoJSON, CSV, GeoParquet 1.1)
            │     ├── POST /api/v1/dossier           (Dossiê 4-Normas + Bônus Verde + SHA-256)
            │     ├── POST /api/v1/dossier/traces-nt (GeoJSON estrito EUDR TRACES NT)
            │     ├── GET  /api/v1/rules             (Rule-as-Code YAML + SHA-256)
            │     ├── GET  /api/v1/dpg/international (Brasil vs. Colômbia · UN DPGA)
            │     └── GET  /ogc                      (OGC API - Features)
            │
            └──► CLI Zero-Data-Egress (`python -m sicar_datahub.cli.claraterra_local`)
                  └── Carteira CSV + Lista Suja MTE 100% em memória local → 0 bytes enviados pela rede
```

---

## Execução Local Rápida

### Pré-requisitos
- Python `>= 3.11` e [`uv`](https://docs.astral.sh/uv/) (ou `pip`)
- Extensão DuckDB `spatial` (e `httpfs` para snapshots remotos S3/HTTP)

### 1. Clonar e instalar dependências

```bash
git clone https://github.com/urielcontardi/claraterra.git
cd claraterra
uv sync --extra dev
```

### 2. Gerar snapshot de exemplo (ou apontar `CAR_DATA_DIR` para a base completa)

```bash
uv run python scripts/run_pipeline.py --ufs DF AP
```

### 3. Subir a aplicação web e a API

```bash
uv run uvicorn sicar_datahub.api.main:app --host 127.0.0.1 --port 8000
```

- Portal Web: `http://localhost:8000/`
- OpenAPI / Swagger: `http://localhost:8000/docs`
- OGC API - Features: `http://localhost:8000/ogc`
- Healthcheck: `http://localhost:8000/health`

### 4. Executar o CLI *Zero-Data-Egress* (100% offline com CPF/Lista Suja MTE local)

```bash
uv run python -m sicar_datahub.cli.claraterra_local \
  --input carteira.csv \
  --mte-csv lista_suja_mte.csv \
  --source ./data \
  --assessment-source ./data/assessment_v2 \
  --output-dir ./dossie_local
```

*(O módulo legado `python -m sicar_datahub.cli.zeroload_local` permanece mantido como alias compatível.)*

### 5. Executar a suíte de testes automatizados (`81` nativos + `2` opt-in = `83` testes)

```bash
uv run pytest -q
```

### 6. Docker Compose (build limpo reproduzível)

```bash
docker compose up --build
# Perfil opcional com SeaweedFS S3 local (mesmo object storage usado no Rural-Environmental-Registry/dsp-core):
docker compose --profile dsp-s3 up --build
```

---

## Transparência Metodológica e Limites Técnicos

- **Independência institucional:** o Claraterra é um protótipo independente de código aberto. Não substitui o SICAR oficial, o `dsp-core`, as certidões ambientais estaduais, a validação oficial do **Agro Brasil + Sustentável (MAPA/Serpro)**, a análise estadual de APP/Reserva Legal em escala de 5 m nem o envio autenticado de DDS no TRACES NT.
- **Privacidade e LGPD:** as projeções públicas não incluem CPF ou titular, mas código CAR, GeoID e localização podem vincular registros e não constituem anonimato jurídico absoluto. Em `/health`, `rer_dsp_compatible: false` indica ausência de integração oficial homologada; `lgpd_compliant: false` nas rotas legadas indica ausência de certificação jurídica; `X-LGPD-Personal-Data` retorna `not-assessed`.
- **Medições honestas:** o [benchmark local](docs/benchmarks.md) compara o motor com SQL direto sobre o mesmo snapshot local, e o ensaio de Range GETs em SeaweedFS (`3,31%` do objeto) foi conduzido em laboratório controlado — não representa economia faturada na produção do SICAR.
- **Calendário INPE/PRODES:** o ano de referência INPE/PRODES `Y` cobre **`01/08/(Y-1)` a `31/07/Y`**; portanto **`PRODES year >= 2020`** é o corte legal exato pós-`31/07/2019` (CMN 5.193/5.303), enquanto `PRODES 2019` (`01/08/2018–31/07/2019`) é mantido na Fase 1 apenas como faixa conservadora de auditoria (refinável por `year >= 2020` / `image_date` na Fase 2). Para o **EUDR (`31/12/2020`)**, **`PRODES 2021`** cobre `01/08/2020–31/07/2021` (ano de transição exigindo conferência de `image_date`).
- **Rotas `/ogc`:** conformes aos requisitos **OGC API - Features - Part 1: Core (`1.0`)** (`core`, `oas30`, `geojson`) com verificação automatizada de 24 casos em [`tests/test_ogc_conformance.py`](tests/test_ogc_conformance.py); a certificação formal externa via **OGC CITE / TEAM Engine** permanece prevista para a Fase 2.

---

## Documentação e Pacote de Submissão InovaCAR

- [Respostas Oficiais de Inscrição (5 Critérios)](submissao/respostas_inscricao.md)
- [Ficha de Evidências Verificadas e Hashes SHA-256](submissao/ficha_evidencias_e_pendencias.md)
- [TCO Governo, Modelo Red Hat e Unit Economics B2B](submissao/tco.md)
- [Arquitetura Complementar ao `dsp-*` e `Agro Brasil + Sustentável`](submissao/auditoria_dsp_vs_claraterra.md)
- [Fontes Oficiais e Checklist de Submissão](submissao/fontes_e_checklist.md)
- **Vídeos Finais (`1920×1080` · 30 fps · H.264/AAC):** [Pitch Executivo (`02:42.28` · `14,59 MiB`)](https://claraterra.contardi.dev/static/Claraterra_Pitch_Final_3min.mp4?v=claraterra) · [Protótipo ao Vivo (`02:19.95` · `33,25 MiB`)](https://claraterra.contardi.dev/static/Claraterra_Prototipo_Final_3min.mp4?v=claraterra)
- [Prova Internacional UN DPGA — Colômbia](docs/dpg_international_proof.md)
- [Guia de Runtime & SeaweedFS S3](docs/backend-runtime.md) · [Benchmarks Locais](docs/benchmarks.md) · [Regras YAML](rules/README.md)

## Licença

Distribuído sob **GNU General Public License v3.0 ou posterior (`GPL-3.0-or-later`)** — ver [`LICENSE`](LICENSE). Compatível com o ecossistema `Rural-Environmental-Registry/dsp-*`, com a Cláusula 12 (§§12.1 e 12.5) do Edital Enap nº 299/2026 e com o **Digital Public Goods Standard (UN DPGA)**.
