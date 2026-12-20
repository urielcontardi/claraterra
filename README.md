# CAR-ZeroLoad — Consulta e exportação de recortes do CAR

**InovaCAR (Ciclo 1) — Desafio 3:** Ampliando o acesso aos dados do CAR
**Licença:** GNU General Public License v3.0 (GPL-3.0).

O CAR-ZeroLoad é um protótipo independente. Serve snapshots cadastrais com DuckDB Spatial e permite consultar e baixar recortes sem entregar a base inteira em cada consulta. A leitura de um snapshot próprio em storage compatível com S3, como SeaweedFS, é uma opção para operar em paralelo ao RER-DSP, não uma integração oficial ou homologada.

## O que o protótipo entrega

- **Dados:** o ETL ingere camadas SICAR via WFS e materializa partições por UF. A consulta usa o snapshot configurado; não é consulta em tempo real ao SICAR.
- **Mapa e exportação:** filtros de UF, município (nome ou código IBGE), status, condição, porte, sobreposição, nota cadastral legada e datas. **Aplicar** consulta sem BBOX; o botão de área visível aplica o formulário e a BBOX. Esse filtro compara as caixas envolventes; não corta as geometrias no contorno da tela. Em zoom de polígonos, mover o mapa reaplica os últimos filtros exibidos na nova BBOX. Editar o formulário, mover o mapa ou iniciar uma consulta não altera o download até um novo resultado aparecer. Os formatos GeoJSON, GeoParquet 1.1 e CSV baixam os mesmos registros do resultado (até 600 na camada de polígonos; na visão geral, a amostra de até 30 registros, não o total das bolhas). O export mantém a geometria original quando o formato a inclui. A paridade pressupõe um snapshot imutável.
- **Pré-triagem:** detalhe e lote por código CAR ou GeoID, com cruzamentos cartográficos quando configurado o [sidecar offline](docs/phase2-offline.md). Campos históricos como `iso19157_score`, `esg_grade` e `esg_score` são heurísticas do projeto, não certificação ISO, análise de elegibilidade a crédito ou atestado de regularidade ambiental/EUDR. O porte IRU até 4 MF não comprova agricultura familiar.
- **Identificação e auditoria:** as projeções públicas não incluem campos de CPF ou titular. Código CAR, GeoID e localização permitem vincular registros e não garantem anonimato. Logs de auditoria podem incluir um pseudônimo de cliente quando configurado; isso também não equivale a anonimato ou conformidade legal.
- **Rotas geográficas:** `/ogc` disponibiliza coleções e itens GeoJSON; `conformsTo` não declara classes. Não houve validação formal OGC nem teste de interoperabilidade com QGIS. Há também a API granular em `/docs`.
- **Busca e conhecimento:** interpretação por regras locais, com SQL exibido e dicionário de municípios do IBGE, sem chamadas a modelos externos. Isso não elimina custos de ingestão, armazenamento, transferência, computação e operação.

## Medição e contratos

O [benchmark local](docs/benchmarks.md) compara o motor com SQL direto sobre os mesmos arquivos no ambiente reportado. Seus tempos não medem latência de produção, consumo no S3 ou economia real de tráfego. Os campos legados de banda na API comparam o tamanho estimado do JSON a uma referência WFS local ou de fallback; não medem bytes na rede.

O formato das respostas foi preservado. A exportação e o resumo por UF passam a aceitar `cod_municipio_ibge`. Em `/health`, `rer_dsp_compatible: false` indica que não há integração homologada, não uma prova de incompatibilidade; `lgpd_compliant: false` nas rotas de pré-triagem indica ausência de atestado, não uma avaliação jurídica. O cabeçalho legado `X-LGPD-Personal-Data` retorna `not-assessed`. A antiga flag por imóvel `lgpd_personal_data_exposed` descreve a ausência de CPF/titular na projeção, não a impossibilidade de identificação.

## Execução local

```bash
uv sync --extra dev
uv run python scripts/run_pipeline.py --ufs DF AP
uv run uvicorn sicar_datahub.api.main:app --host 127.0.0.1 --port 8000
uv run pytest -v
```

Portal: `http://localhost:8000/` · OpenAPI: `/docs` · Rotas geográficas: `/ogc`.

### Docker Compose

```bash
docker compose up --build
# Opcional: gateway de desenvolvimento. A API continua local até configurar CAR_PARQUET_URI.
docker compose --profile dsp-s3 up --build
```

Veja o [guia de runtime](docs/backend-runtime.md) para configuração do snapshot remoto e limites da validação.
