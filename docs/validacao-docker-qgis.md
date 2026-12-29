# Validação local: Docker, OGC API Features e GeoParquet no QGIS

Última atualização em **29/12/2026**, Linux amd64, Docker Engine **29.1.3**, Compose
**5.0.1**. Somente fixture sintética nas exportações QGIS; sem credenciais.

## Docker — build limpo resolvido e smoke test validado (29/12/2026)

```sh
docker compose config --quiet
docker compose --profile dsp-s3 config --quiet
docker build --no-cache --progress=plain -t claraterra:clean-build-check .
```

- **Causa raiz do bloqueio anterior (20/12/2026):** o `Dockerfile` anterior fazia
  download manual das extensões via `urllib.request.urlopen("https://extensions.duckdb.org/...")`,
  que recebia `HTTP 403` / Cloudflare `error code: 1010` por assinatura do cliente
  HTTP Python, além de não copiar `rules/` (necessário ao motor `Rule-as-Code`).
- **Correção reproduzível (29/12/2026):** o `Dockerfile` passou a copiar `rules/`
  (também liberado no `.dockerignore`, excluindo os `.mp4` de vídeo para manter o
  contexto de build em `1,02 MB`) e a instalar as extensões oficiais pelo
  mecanismo nativo do DuckDB (`INSTALL spatial; LOAD spatial; INSTALL httpfs; LOAD httpfs;`),
  preservando a verificação de assinaturas padrão (`allow_unsigned_extensions=false`)
  sem nenhum contorno de rede ou identidade.
- **Resultado do build limpo (`--no-cache`):** concluiu todas as etapas `1/9` a `9/9`
  em **15 s** com `python:3.12-slim` (CPython **3.12.16**, `uv 0.14.0`, `duckdb 2.0.1`),
  incluindo validação de `ST_Area(ST_GeomFromText('POLYGON((0 0,1 0,1 1,0 1,0 0))')) == 1.0`
  no próprio build.
- **Smoke test real em contêiner (`docker run --rm`):**
  1. **Offline (`--network none`, `autoload_known_extensions=False`, `autoinstall_known_extensions=False`, `allow_unsigned_extensions=False`):**
     `LOAD spatial` (revisão `37bff11aea`) e `LOAD httpfs` (revisão `f71cfdb4bf`)
     passaram e `ST_Area(POLYGON((0 0,1 0,1 1,0 1,0 0)))` retornou `1.0`.
  2. **API HTTP em contêiner efêmero:** `/health` retornou **`HTTP 200`**
     (`{"status":"ok","service":"claraterra","version":"2.0.0","license":"GPL-3.0","rer_dsp_compatible":false}`)
     e `/api/v1/rules` carregou os **6 pacotes YAML** embarcados na imagem.
  3. O contêiner e a imagem temporária de validação foram removidos ao final.

## Conformidade OGC API - Features - Part 1: Core (`1.0`)

- A suíte automatizada dedicada [`tests/test_ogc_conformance.py`](../tests/test_ogc_conformance.py)
  (**24 casos de teste**) valida sistematicamente os requisitos obrigatórios das
  classes declaradas em `/ogc/conformance`:
  - `http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/core`
  - `http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/oas30`
  - `http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/geojson`
- Cobre landing page `/ogc` (links `self`, `service-desc`, `service-doc`, `conformance`,
  `data` resolvíveis), especificação OpenAPI 3.x, coleções `/ogc/collections` e
  `/ogc/collections/imoveis` (com `extent` espacial CRS84 + temporal ISO-8601,
  `crs`, `itemType`, `links`), feições `/ogc/collections/imoveis/items` com
  `Content-Type: application/geo+json`, `timeStamp`, `numberMatched`, `numberReturned`,
  paginação `next`/`prev`, filtros `bbox`/`limit`/`datetime`, além de HTTP `400`
  para parâmetros inválidos e `404` para coleções/feições inexistentes.
- **Limite transparente:** comprova conformidade automatizada em CI local; a
  certificação formal externa via **OGC CITE / TEAM Engine** permanece prevista
  para a Fase 2.

## GeoParquet — escopo e procedimento

A imagem [oficial QGIS](https://github.com/qgis/qgis-docker) `4.0-trixie` para
amd64, digest `sha256:4da8a2d87f2214fb22b120362af6e66a2bd7ec6a49f4d25c9b19385b6eba26ca`,
trouxe QGIS **4.0.3** e GDAL **3.10.3**, mas não incluiu o driver `Parquet`
(`gdal.GetDriverByName("Parquet")` retornou `None`). A
[documentação do GDAL](https://gdal.org/en/stable/drivers/vector/parquet.html)
explica a dependência Arrow/Parquet. Versão de GDAL suficiente não implica
que o driver esteja presente.

O teste usa a resposta binária real de `/api/v1/export?format=geoparquet`
via FastAPI TestClient (ASGI, sem escutar porta). Depois abre os bytes como
arquivo local com `QgsVectorLayer(..., "ogr")`, seguindo o modo standalone do
[PyQGIS](https://docs.qgis.org/3.44/en/docs/pyqgis_developer_cookbook/intro.html#using-pyqgis-in-standalone-scripts).
É um teste de leitura e filtragem de camada, sem interface gráfica, render,
navegador ou uso do QGIS como cliente HTTP das rotas `/ogc`. **Não é uma
certificação OGC** nem um ensaio formal TEAM Engine/OGC CITE.

### Como reproduzir em Linux x86-64-v3

O ambiente isolado combina **QGIS 4.4.1-Auckland**, **GDAL 3.13.3** e
`libgdal-arrow-parquet` **3.13.3**, todos do conda-forge. O
[lock explícito](../tests/qgis-linux-64.lock) registra URLs e SHA-256 dos
pacotes resolvidos; também foi testado recriar o ambiente em outro prefixo
com esse lock a partir do cache local validado. Só o subprocesso do QGIS
recebe os hooks de ativação. Requer a `.venv` do projeto com o extra dev
(`uv sync --locked --extra dev`) e as extensões DuckDB nativas oficiais
já provisionadas para a ABI correspondente.

```sh
tmp=$(mktemp -d)
mamba_image=mambaorg/micromamba@sha256:ce2026639d612fbe837a35ca9d513292a8d776a24a5e6c82cccf9dddf45ad3d2
docker pull "$mamba_image"
docker run --rm --network none --entrypoint /bin/cat "$mamba_image" /bin/micromamba > "$tmp/micromamba"
chmod 700 "$tmp/micromamba"
MAMBA_ROOT_PREFIX="$tmp/mamba" "$tmp/micromamba" --no-rc create -y \
  -p "$tmp/qgis" --file tests/qgis-linux-64.lock
cat > "$tmp/qgis-python" <<'SH'
#!/bin/sh
here=$(dirname -- "$0")
export MAMBA_ROOT_PREFIX="$here/mamba"
exec "$here/micromamba" --no-rc run -p "$here/qgis" python "$@"
SH
chmod 700 "$tmp/qgis-python"
CAR_QGIS_VALIDATION_PYTHON="$tmp/qgis-python" \
  .venv/bin/python -m pytest -q -s tests/test_qgis_export.py
```

### Evidência da amostra

- **6 feições** ao filtrar só AP; **2 feições** no recorte com status AT,
  nota A, município 1600303, BBOX `-52,-1,-50,1` e limite 2. Nos dois,
  QGIS/OGR reconheceu **EPSG:4674 (SIRGAS 2000)**. O teste valida IDs
  sintéticos, UF, município, polígonos não vazios e válidos no GEOS, áreas
  em coordenadas da camada e envelopes X/Y esperados.
- No próprio QGIS, a expressão AT/A selecionou **3 das 6 feições**;
  interseção geométrica com uma caixa pequena selecionou **5 de 6** e
  excluiu o triângulo cujo envelope cruza a caixa. Esse teste em PyQGIS
  não muda a semântica do parâmetro `bbox` da exportação, que usa envelopes.
- O BBOX disjunto `10,10,11,11` devolveu **0 feições**. O arquivo
  GeoParquet 1.1 preservou o CRS no GDAL e não declarou tipos geométricos;
  QGIS 4.4.1 o abriu como tabela válida, sem geometria ou CRS de camada.

SHA-256 dos bytes servidos pela API nativa nessa execução:

| Caso | Bytes | SHA-256 |
| --- | ---: | --- |
| AP | 12426 | `524bdd0a86734577520cc46e993102c502bf56ad0f4beb8f6ef83210c7d2fc1e` |
| Filtrado | 12380 | `1195f4b0bac0198be88c3093499aa87c4612fb5c2b804fcc0176a89eb0632e63` |
| Vazio | 7095 | `db597ce1d8b61ef6a4ab541fc294289e0209e8544f259212610946cc48fd7e94` |

Suíte completa com PyQGIS ativo no prefixo recriado: **31 passaram** e
**1 foi pulado** (SeaweedFS opcional não configurado).
