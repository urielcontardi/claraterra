# Validação local: Docker e GeoParquet no QGIS

Execução em **20/12/2026**, Linux amd64, Docker Engine **29.1.3**, Compose
**5.0.1**. Somente fixture sintética nas exportações; sem deploy, publicação
ou credenciais.

## Docker — build bloqueado

```sh
docker compose config --quiet
docker compose --profile dsp-s3 config --quiet
docker build --no-cache --progress=plain -t car-zeroload:validacao-local .
```

A configuração Compose passou nos dois perfis. O build sem cache resolveu
`python:3.12-slim` no digest
`sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14`
e completou `uv sync --locked --no-dev` com CPython **3.12.16**, uv **0.14.0**
e DuckDB **2.0.1**. Parou na etapa 8/8, no primeiro download (`spatial`),
com `urllib.error.HTTPError: HTTP Error 403: Forbidden`. Não foi produzida
imagem da API nem executado o healthcheck. O lock fixa as dependências da
aplicação; a tag da base e a instalação de uv no Dockerfile continuam mutáveis.

- No host, as requisições HTTPS diretas a
  `https://extensions.duckdb.org/v2.0.1/linux_amd64/{spatial,httpfs}.duckdb_extension.gz`
  responderam 403 com `Server: cloudflare` e `error code: 1010` no corpo.
  Segundo a [documentação do 1010](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-1xxx-errors/error-1010/),
  isso sinaliza bloqueio pela assinatura do cliente HTTP, não comprova
  inexistência do binário nem incompatibilidade de versão.
- Um build diagnóstico, **sem mudar o Dockerfile do checkout**, testou
  [o instalador do DuckDB com repositório explícito](https://duckdb.org/docs/2.0/extensions/extension_repositories)
  (`SET custom_extension_repository = 'https://extensions.duckdb.org'`).
  No contêiner limpo, DuckDB `v2.0.1`, ABI `linux_amd64`, falhou ao
  inicializar `httpfs` para acessar HTTPS. No host, em diretório de extensões
  separado, `INSTALL spatial FROM 'https://extensions.duckdb.org'` e
  `LOAD spatial` funcionaram; a tentativa explícita de instalar `httpfs` em
  seguida encontrou conflito de origem com `httpfs` já provisionado
  automaticamente. O resultado nativo **não** comprova o bootstrap da imagem.
- A API da validação QGIS usou as extensões nativas preexistentes da mesma
  ABI/versão. `LOAD spatial` e `LOAD httpfs` passaram com
  `allow_unsigned_extensions=false`; `duckdb_extensions()` reportou origem
  `core`, revisões `37bff11aea` (spatial) e `f71cfdb4bf` (httpfs).
  Esses binários não foram copiados para o build. Não se alteraram a
  identidade HTTP, as regras de acesso ou a verificação de assinaturas.

**Para fechar o Docker:** repetir o build limpo quando o mantenedor da origem
oficial confirmar acesso para o cliente de build; conferir que ambos os
`LOAD` passam e só então validar healthcheck e exportação com a imagem recém
construída. A validação Compose é estática; nem Compose nem SeaweedFS foram
iniciados nesta rodada.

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
