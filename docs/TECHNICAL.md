# Claraterra — Guia Técnico, Instalação e API

[← Voltar para a apresentação](../README.md) · [Demo ao vivo](https://claraterra.contardi.dev/) · [Licença (`GPL-3.0-or-later`)](../LICENSE)

Este guia reúne instalação local, execução via Docker, CLI 100% offline, arquitetura de dados, principais endpoints HTTP/OGC e suíte de testes do **Claraterra**.

---

## Pré-requisitos

- Python `>= 3.11` e [`uv`](https://docs.astral.sh/uv/) (ou Docker / Docker Compose)

---

## Quick Start

### 1. Clonar e instalar dependências

```bash
git clone https://github.com/urielcontardi/claraterra.git
cd claraterra
uv sync --extra dev
```

### 2. Gerar base de exemplo (DF e AP) e iniciar a aplicação

```bash
uv run python scripts/run_pipeline.py --ufs DF AP
uv run uvicorn sicar_datahub.api.main:app --host 127.0.0.1 --port 8000
```

Após subir o servidor, acesse:

- `http://localhost:8000/` — interface web (consulta, carteira e panorama)
- `http://localhost:8000/docs` — documentação interativa OpenAPI
- `http://localhost:8000/ogc` — interface OGC API - Features Part 1: Core
- `http://localhost:8000/health` — verificação de saúde do runtime

---

## Docker Compose

```bash
docker compose up --build

# Opcional: com storage S3 local (SeaweedFS)
docker compose --profile dsp-s3 up --build
```

Para detalhes de validação com Docker, OGC API e QGIS, consulte [validacao-docker-qgis.md](validacao-docker-qgis.md).

---

## CLI 100% offline (CPF e Lista Suja do MTE locais)

A API pública não recebe nem armazena CPF. Para cruzar carteiras bancárias e a Lista Suja do MTE sem enviar dados pessoais pela rede, execute o CLI local diretamente na sua máquina:

```bash
uv run python -m sicar_datahub.cli.claraterra_local \
  --input carteira.csv \
  --mte-csv lista_suja_mte.csv \
  --source ./data \
  --assessment-source ./data/assessment_v2 \
  --output-dir ./dossie_local
```

Detalhes adicionais sobre o modo offline estão em [phase2-offline.md](phase2-offline.md).

---

## Arquitetura

O Claraterra lê partições **GeoParquet 1.1** (compressão ZSTD) diretamente de disco local ou S3 via **DuckDB Spatial** e HTTP Range GETs, evitando o download completo de shapefiles estaduais. Cada imóvel é cruzado em projeção de área equivalente (`EPSG:6933`) contra 7 bases públicas federais — IBAMA (embargos), FUNAI (terras indígenas), ICMBio (unidades de conservação), INCRA (quilombolas), SFB (florestas públicas), INPE (PRODES) e SINAFLOR (autorizações de supressão) — e avaliado por regras declarativas versionadas em YAML (CMN 5.193, 5.267, 5.303, EUDR / TRACES NT e Bônus Verde ≤ 4 MF).

```text
  Storage Local / S3 (GeoParquet 1.1 ZSTD · 27 UFs + Sidecar 7 camadas + DPG Colômbia)
          │
          ├──► DuckDB Spatial Pool + Regras declarativas YAML (SHA-256)
          │         ├── FastAPI + Portal Web (consulta, carteira e panorama)
          │         └── OGC API - Features Part 1: Core (/ogc)
          │
          └──► CLI Offline (claraterra_local · 0 bytes de CPF enviados)
```

---

## Principais endpoints (REST e OGC)

- `GET /api/v1/imoveis` e `GET /api/v1/export` — busca por código CAR, município, filtros ou bounding box, com exportação em CSV, GeoJSON e GeoParquet 1.1.
- `POST /api/v1/dossier` e `GET /api/v1/dossier/{cod_imovel}/html` — pré-triagem em lote ou individual com trilha SHA-256 e dossiê imprimível (HTML/PDF).
- `POST /api/v1/dossier/traces-nt` — exportação GeoJSON (`EPSG:4326`) compatível com o sistema europeu EUDR TRACES NT.
- `GET /ogc` e `GET /api/v1/rules` — interface OGC API - Features e inspeção das regras YAML versionadas.

---

## Testes

```bash
uv run pytest -q
```

---

## Documentação complementar

- [Runtime, armazenamento S3 e HTTP Range GETs](backend-runtime.md)
- [Benchmarks reproduzíveis](benchmarks.md)
- [Validação Docker, OGC e QGIS](validacao-docker-qgis.md)
- [Validação do fluxo oficial](validacao-fluxo-oficial.md)
- [Modo offline (Fase 2)](phase2-offline.md)
- [Regras declarativas YAML (Rule-as-Code)](../rules/README.md)
- [Prova internacional UN DPGA — Colômbia](dpg_international_proof.md)
- [Ficha de evidências e fontes oficiais](../submissao/ficha_evidencias_e_pendencias.md)
- [Fontes oficiais e checklist](../submissao/fontes_e_checklist.md)
- [Análise de TCO](../submissao/tco.md)
