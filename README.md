# Claraterra

Consulta rápida aos **8,45 milhões de imóveis do CAR** (27 UFs) e pré-triagem socioambiental aberta contra 7 bases públicas federais, com geração de dossiês auditáveis para crédito rural e exportação.

**Demo ao vivo:** [https://claraterra.contardi.dev/](https://claraterra.contardi.dev/) · **Licença:** [`GPL-3.0-or-later`](LICENSE)

---

## O que resolve

- **Consulta em segundos sem baixar um estado inteiro:** lê partições GeoParquet 1.1 com DuckDB Spatial e HTTP Range GETs, evitando downloads manuais de gigabytes de shapefiles.
- **Pré-triagem consolidada em 7 bases federais:** cruza cada imóvel (em área equivalente `EPSG:6933`) contra IBAMA (embargos), FUNAI (terras indígenas), ICMBio (unidades de conservação), INCRA (quilombolas), SFB (florestas públicas), INPE (PRODES) e SINAFLOR (autorizações de supressão).
- **Dossiê pronto para crédito rural e exportação:** aplica regras abertas em YAML (CMN 5.193, 5.267, 5.303, EUDR / TRACES NT e Bônus Verde ≤ 4 MF) e exporta dossiê PDF/HTML, JSON com hash SHA-256 e GeoJSON compatível com TRACES NT.
- **Privacidade por padrão e modo 100% offline:** a API pública não recebe nem armazena CPF; para cruzar carteiras bancárias e a Lista Suja do MTE sem enviar dados pessoais pela rede, o CLI local processa tudo na sua máquina.

---

## Quick Start

Requer Python `>= 3.11` e [`uv`](https://docs.astral.sh/uv/) (ou Docker).

### Clonar e instalar

```bash
git clone https://github.com/urielcontardi/claraterra.git
cd claraterra
uv sync --extra dev
```

### Gerar base de exemplo e subir a aplicação

```bash
uv run python scripts/run_pipeline.py --ufs DF AP
uv run uvicorn sicar_datahub.api.main:app --host 127.0.0.1 --port 8000
```

Acesse `http://localhost:8000/` (interface web), `/docs` (OpenAPI), `/ogc` (OGC API - Features) e `/health`.

### Docker Compose

```bash
docker compose up --build
# Opcional: com SeaweedFS S3 local
docker compose --profile dsp-s3 up --build
```

### CLI 100% offline (com CPF e Lista Suja do MTE locais)

```bash
uv run python -m sicar_datahub.cli.claraterra_local \
  --input carteira.csv \
  --mte-csv lista_suja_mte.csv \
  --source ./data \
  --assessment-source ./data/assessment_v2 \
  --output-dir ./dossie_local
```

### Testes

```bash
uv run pytest -q
```

---

## Arquitetura e API

```text
  Storage Local / S3 (GeoParquet 1.1 ZSTD · 27 UFs + Sidecar 7 camadas + DPG Colômbia)
          │
          ├──► DuckDB Spatial Pool + Regras declarativas YAML (SHA-256)
          │         ├── FastAPI + Portal Web (consulta, carteira e panorama)
          │         └── OGC API - Features Part 1: Core (/ogc)
          │
          └──► CLI Offline (claraterra_local · 0 bytes de CPF enviados)
```

Principais endpoints:

- `GET /api/v1/imoveis` e `GET /api/v1/export` — busca por código CAR, município, filtros ou bounding box, com exportação em CSV, GeoJSON e GeoParquet 1.1.
- `POST /api/v1/dossier` e `GET /api/v1/dossier/{cod_imovel}/html` — pré-triagem em lote ou individual com trilha SHA-256 e dossiê imprimível.
- `POST /api/v1/dossier/traces-nt` — exportação GeoJSON (`EPSG:4326`) pronta para o sistema europeu EUDR TRACES NT.
- `GET /ogc` e `GET /api/v1/rules` — interface OGC API - Features e inspeção das regras YAML versionadas.

---

## Aviso de escopo

O Claraterra é um projeto independente de código aberto para consulta e pré-triagem sobre bases públicas. Ele não substitui o SICAR oficial, certidões ambientais estaduais ou federais, análise de APP e Reserva Legal em alta resolução, validação no Agro Brasil + Sustentável nem a emissão oficial de Due Diligence Statement (DDS) no TRACES NT. A verificação da Lista Suja do MTE exige CPF/CNPJ e ocorre apenas no CLI offline ou no portal oficial do MTE.

---

## Documentação

- [Runtime, armazenamento S3 e HTTP Range GETs](docs/backend-runtime.md)
- [Benchmarks reproduzíveis](docs/benchmarks.md)
- [Validação Docker, OGC e QGIS](docs/validacao-docker-qgis.md)
- [Regras declarativas YAML (Rule-as-Code)](rules/README.md)
- [Prova internacional UN DPGA (Colômbia)](docs/dpg_international_proof.md)
- [Ficha de evidências e fontes oficiais](submissao/ficha_evidencias_e_pendencias.md)

---

## Licença

Distribuído sob **GNU General Public License v3.0 ou posterior (`GPL-3.0-or-later`)** — consulte [`LICENSE`](LICENSE).
