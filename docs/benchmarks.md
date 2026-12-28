# Benchmark local reproduzível — Claraterra

O relatório em [`data/benchmarks/benchmark_results.json`](../data/benchmarks/benchmark_results.json) compara o **motor Python/DuckDB** com **SQL direto em DuckDB**, sem cache de resultados, sobre os **mesmos três Parquets locais enriquecidos** e, para MT e lote, o mesmo sidecar offline já calculado. Não representa um download integral do portal, WFS, rede, S3, HTTP, carga em serviço externo ou tempo de ingestão. Nenhum desses tempos foi medido. Não há baseline de download estimado.

## Rodar novamente

Após integrar as alterações do backend (motor com `connection()`, `close()` e pool configurável):

```bash
uv sync --locked
# CAR_DATA_DIR deve apontar para o diretório local que contém enriched/ e, opcionalmente, lakehouse/.
export CAR_DATA_DIR="$PWD/data"
uv run --locked python -m scripts.run_benchmark --repeats 3 --assessment data/raw/phase2-pilot-mt-20261219
# Alternativa sem substituir o relatório exibido pela UI:
uv run --locked python -m scripts.run_benchmark --repeats 10 --assessment data/raw/phase2-pilot-mt-20261219 --output /tmp/claraterra-reteste.json
```

É preciso ter a extensão **DuckDB Spatial instalada localmente para a versão usada**. O runner só carrega a extensão: não instala nem busca arquivos remotos. Precisa também de `enriched/uf={MG,MT,DF}/data.parquet` no formato que o motor consome. O conjunto padrão do pipeline DF/AP **não basta**: quando o benchmark é chamado dentro do pipeline e faltam partições, ele informa que não mediu e preserva o relatório anterior. A CLI dedicada falha com status diferente de zero na ausência de partições ou se as validações falharem.

O snapshot já existente usado nesta execução vem do GeoParquet nacional indicado em `scripts/download_national.py`, enriquecido no projeto (ver o produtor `etl/build_national.py`). Trata-se de uma cópia local publicada via Source Cooperative, não de uma extração do portal feita para medir tempo. Os binários não entram no Git; compare número de registros, bytes e SHA-256 dos três arquivos com a seção `snapshot` para reproduzir a mesma revisão dos dados. A seção `revision` inclui o HEAD do checkout e hashes dos arquivos efetivamente testados; isso distingue código em revisão antes do commit de código já presente naquele HEAD. Compare números apenas com dados, código e recursos equivalentes. O relatório só é gravado após a validação de todos os cenários. Sem `--assessment`, o runner registra cruzamentos não avaliados; esse resultado não é o relatório integrado.

## Cenários e verificações

Os parâmetros estão em [`scripts/fixtures/zeroload_benchmark.json`](../scripts/fixtures/zeroload_benchmark.json).

- **MG, recorte analítico:** Alfenas (IBGE 3101607), ativos até 4 módulos fiscais, primeira página com até 100 registros, sem geometria. Confere a contagem completa e o conteúdo da página.
- **MT, recorte espacial + sidecar:** ponto `(-59.34844797687872, -10.583955453827544)` dentro do bbox do piloto. Confere contagem, geometrias (Shapely + SQL sem pré-filtro BBOX), métricas e proveniência. Os dois imóveis têm match no sidecar, interseção com polígonos de embargo no snapshot IBAMA e nenhuma interseção com UCs federais no recorte ICMBio. O cálculo espacial ambiental não roda no caminho cronometrado.
- **Lote cadastral:** 50 códigos únicos (MG 20, MT 15, DF 15), amostrados deterministicamente em ordem por código. Os 15 de MT são do interior do piloto; os outros 35 estão fora do escopo. Confere UF, métricas, estados e proveniência de todos os resultados contra SQL direto. A amostra sobrerrepresenta o recorte por desenho e não estima proporções nacionais.
- **Concorrência:** 40 filtros distintos (20 municípios de MG, 19 de MT, 1 do DF, ordenados por IBGE após seleção por cardinalidade mínima). Oito trabalhadores e barreira de partida na primeira leva; não são 40 requisições simultâneas. Cada repetição executa duas ondas em cada variante: primeira e repetida para SQL direto; cache de resultados inicialmente vazio e depois aquecido para o motor. Exige todas as respostas iguais às do SQL direto, **zero acertos na primeira onda do motor e 40 na segunda, em cada repetição**. “Frio” não significa cache de disco, do SO ou do DuckDB limpo.

## Medição e interpretação

- Mesmos arquivos por UF, mesmas colunas, filtros, limites e ordem (`esg_score DESC, area DESC, cod_imovel ASC, geoid ASC`) para a busca; a referência SQL não chama o motor. A consulta de lote valida as mesmas colunas e ordena por código para a comparação. O JSON canônico usa as mesmas chaves e separadores nas duas variantes; exclui telemetria e mantém apenas a parte de dados comparável.
- As duas variantes pré-abrem quatro sessões DuckDB de duas threads. As medições incluem espera por conexão, consulta, materialização e serialização JSON normalizada. Alguns custos internos do motor (cópia do cache e telemetria, por exemplo) fazem parte da chamada, mas o conteúdo de telemetria não compõe o JSON comparado.
- Inicialização e preparação de amostra, checksum dos arquivos e verificações das respostas ficam fora da região cronometrada. No recorte MT e lote, o motor usa seu índice em memória; a referência lê o mesmo Parquet do sidecar via SQL. A preparação do índice não é medida. As ondas de 40 filtros são listagens e não consultam o sidecar. A ordem das variantes é alternada entre repetições. Leitura de arquivos e montagem do ambiente podem aquecer o cache do SO, que não é limpo.
- Mediana e p95 (ordem estatística de posto `ceil(0,95 × n)`) são gravados separadamente para consultas e para a duração da onda (da criação do executor até a conclusão). A latência por consulta começa dentro do trabalhador, depois da barreira, e não inclui tempo na fila do executor; a duração da onda inclui. Com três repetições, o p95 dos cenários individuais é o máximo dos três; use mais repetições para estimar caudas com mais estabilidade.
- `local_input_file_bytes` é **tamanho em disco** dos arquivos de entrada, não número de bytes lidos pelo DuckDB. `canonical_json_bytes` mede o conteúdo comparável retornado, não o payload HTTP/TLS, não a transferência pelo portal. Não divida um pelo outro para inferir latência, economia de banda ou vantagem contra serviço externo.
- Na aba **Velocidade & Guia**, o botão de teste ao vivo faz uma única chamada à API desta instalação. O tempo observado pelo navegador inclui rede da instalação, leitura do corpo e parse JSON; não tem baseline externo e não elimina o cache do motor.

## Resultado integrado de 20/12/2026

Três repetições, 8 clientes por onda e igualdade de JSON canônico. Medianas
SQL direto/motor sem cache de resultado: MG 94,63/104,53 ms; MT 53,01/38,75 ms;
lote 383,94/374,27 ms. Nas ondas de 40 filtros, a mediana por onda foi
1.035,54 ms com cache de resultados vazio e 36,58 ms com cache aquecido
(mediana por consulta 0,72 ms); 0/120 e 120/120 acertos, respectivamente. SQL
direto: 1.001,04 ms na primeira onda e 958,31 ms na repetida. O ganho observado
é de reutilização de resultados neste workload local, não uma previsão de
latência em produção.

## Integração proposta com dsp-core

Proposta de piloto, não integração oficial: produzir e versionar um snapshot particionado, publicar em armazenamento compatível com S3 num ambiente autorizado e servir as consultas de recorte em paralelo, sem alterar o fluxo existente. Validar permissões, esquema, atualização, suporte a leitura parcial e interoperabilidade com dados do piloto antes de qualquer afirmação de desempenho ou compatibilidade. O benchmark local não testa esse arranjo.
