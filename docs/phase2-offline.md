# Fase 2 — contrato offline v1

O resultado do piloto é um GeoParquet independente, `assessment.parquet`, para
join por `cod_imovel` (chave única no recorte; `geoid` disponível para consulta).
Nenhuma partição nacional existente é substituída. A falta de linha no join
significa **Não avaliado**, nunca área zero.

| Prefixo | Tema |
| --- | --- |
| `ibama_embargo` | Polígonos de embargo publicados pelo IBAMA/PAMGIA |
| `funai_ti` | Terras indígenas poligonais da FUNAI |
| `icmbio_uc` | Unidades de conservação federais do ICMBio |
| `overlap_iru_iru` | IRU × IRU do recorte, excluindo a própria inscrição |
| `overlap_iru_ast_pct` | IRU × união dos assentamentos e povos/comunidades tradicionais do recorte |

Cada prefixo tem `_coverage` (`coberto` ou `nao_coberto`), `_status`
(`intersecao`, `sem_intersecao`, `nao_avaliado`), `_count` (int32),
`_area_ha` (float64), `_pct` (float64, percentual da geometria consultada) e
`_reason` (texto/nulo). Métricas nulas se não avaliado, zero se avaliado sem
interseção de área. `_coverage` descreve a disponibilidade do recorte do
snapshot para a consulta, não a área coberta por polígonos nem uma garantia
de completude temática. Os cinco temas são independentes, não somar áreas
ou percentuais. O manifest JSON registra o recorte e a proveniência por fonte.
Os rótulos de interface são **Interseção detectada**, **Sem interseção no recorte
consultado**, **Não avaliado**. Cobertura e estado do cruzamento não são sinônimos.

`condicao` é o texto da fonte, não uma conclusão do pipeline.
`pre_triagem_status`: `revisao_sugerida` (interseção, status diferente de
AT ou geometria indisponível), `dados_insuficientes` (cobertura incompleta),
ou `consulta_indicativa`. Nenhum estado aprova crédito ou garante conformidade.
`iru_ate_4_mf` é verdadeiro exclusivamente no recorte IRU com 0 < MF ≤ 4;
essa contagem não comprova agricultura familiar.

## Método e limites

- Unidade de comparação: área calculada da geometria consultada (não a área
  declarada em hectares). Transformação sempre lon/lat → **EPSG:6933**, projeção
  Lambert cilíndrica equivalente em metros ([ficha EPSG](https://epsg.io/6933)),
  com validação em teste contra área elipsoidal WGS 84 em três latitudes do
  Brasil. A união das interseções de área > 10⁻⁶ m² evita contar a mesma
  superfície mais de uma vez. Toque de borda não conta; não há filtro de 1%.
  Mede-se a geometria cartográfica com seus vértices existentes, sem densificar
  segmentos ou corrigir a precisão do levantamento. Não é medição pericial.
- Contagem: identificadores distintos com área positiva, não quantidade de
  pedaços. O teste e o GeoParquet não somam interseções de categorias diferentes.
  O limite de 10.000 candidatos por consulta retorna não avaliado, com motivo
  explícito, em vez de truncar pares e reportar uma falsa ausência.
- CAR: consultas cadastrais somente para IRU com status AT, PE ou SU e código
  não vazio. Candidatos também exigem esses status, código e geometria poligonal
  válida; CA fica fora. Exclui-se a própria inscrição, inclusive réplicas. Nos
  ETLs nacionais/WFS, o índice é da partição UF, sem busca além da fronteira.
  No piloto, o índice inclui polígonos recortados **pela consulta do bbox**,
  mas preserva a geometria inteira dos candidatos que cruzam seus limites. Só
  se emitem inscrições integralmente contidas no bbox. Réplicas idênticas dos
  campos selecionados são colapsadas; inscrições com múltiplas versões ou sem
  identificação não são emitidas. Geometrias válidas e identificadas de versões
  ambíguas ainda podem ser candidatas. Códigos e o texto declaratório continuam
  tal como o snapshot CAR local fornece. Geometrias sem bbox ou fora da
  partição/recorte não fazem parte do universo medido.
- Ambiente: avaliado contra o snapshot de cada tema para toda linha emitida,
  independentemente do tipo/status CAR. Só é considerado coberto se o serviço
  respondeu para o bbox inteiro e a contagem e as geometrias foram verificadas
  no ETL. Isso não comprova que o órgão cartografou todas as ocorrências.
  Consulta limitada a 2.000 feições e 24 MiB de resposta descomprimida por
  requisição, 12.000 candidatos CAR e bbox de até 2° × 2°. A coleta checa
  contagem antes/depois, IDs e recorte; não é uma transação, então mudanças
  concorrentes com a mesma contagem não são completamente detectáveis.
  Erros de rede, CRS inesperado, truncamento e feições irrecuperáveis tornam a
  camada indisponível. Reparo de geometria ambiental quando possível, com
  contagem auditada; não se reparam cadastros CAR.
- Escopo oficial: [IBAMA/PAMGIA — termos de embargo, camada poligonal](https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/adm_embargos_ibama_a/MapServer/0),
  sem pontos, embargos de outros órgãos ou inferência do status do ato;
  [FUNAI — terras indígenas poligonais](https://www.gov.br/funai/pt-br/atuacao/terras-indigenas/geoprocessamento-e-mapas/geprocessamento),
  sem tratar pontos/áreas em estudo como polígonos publicados de TI;
  [ICMBio/INDE — limites das UCs federais](https://www.gov.br/icmbio/pt-br/dados-icmbio/dados_geoespaciais/dados_geoespaciais),
  sem UCs estaduais/municipais, nem alegação de que representa toda figura
  territorial brasileira. Presença e ausência são registros cartográficos, não
  evidência de irregularidade ou regularidade administrativa. O download
  solicita somente IDs técnicos e geometrias; não persiste atributos pessoais.
- O piloto verificou a geometria no CRS declarado no parquet enriquecido de
  MT (EPSG:4674). A origem nacional local declara WGS84; a diferença de
  metadados legados não é corrigida retroativamente. Novos builds nacionais
  leem o CRS do parquet bruto. No ETL legado, `overlap_count/pct` são aliases
  de IRU×IRU, `is_small_property` é alias de `iru_ate_4_mf`. Sem snapshots
  ambientais nessas rotas de build, o ambiental permanece não avaliado; os
  campos legados `esg_*` são marcadores não classificatórios, e a heurística
  histórica de qualidade cadastral não é certificação ISO. Cache/dataset
  nacional preexistente preservado; métricas antigas não se tornam métricas
  da Fase 2 até regeneração explicitamente autorizada.

## Rodar e integrar

Modo rede (somente para adquirir o snapshot); use um diretório novo e fora do
runtime. A saída inclui `assessment.parquet`, `manifest.json` e o
GeoParquet de cada camada disponível (somente IDs técnicos + WKB). Requisições,
horário UTC, resposta, CRS e SHA-256 constam no manifesto. O manifesto é o
marcador de execução completa. Se a cadeia TLS do GeoServer FUNAI não vier
completa, `--ca-intermediates` aceita um PEM complementar obtido da AC
pública; a validação de hostname e cadeia até a raiz continua obrigatória.
Sem PEM adequado, não desabilite TLS: informe a camada como não avaliada.

```bash
uv sync --extra dev
uv run python -m sicar_datahub.etl.environmental \
  --car data/enriched/uf=MT/data.parquet --bbox -59.4 -10.6 -57.7 -8.9 \
  --output /tmp/car-phase2-mt --fetch
# Repetição 100% offline; o bbox deve ser o mesmo.
uv run python -m sicar_datahub.etl.environmental \
  --car data/enriched/uf=MT/data.parquet --bbox -59.4 -10.6 -57.7 -8.9 \
  --output /tmp/car-phase2-mt-offline --snapshots /tmp/car-phase2-mt
uv run pytest -q tests/test_phase2_offline.py
```

A fixture [phase2_assessment.json](../scripts/fixtures/phase2_assessment.json)
é sintética. Mantém o schema plano de integração (exceto WKB), incluindo
interseção, ausência, indisponibilidade e ambos os cruzamentos cadastrais.
`overlap_iru_ast_pct_pct` é o percentual do tema IRU×AST/PCT;
`overlap_iru_ast_pct_count` é a contagem do mesmo tema.

## Piloto real — noroeste de MT, 19/12/2026

Manifesto da execução: [phase2-pilot-mt.json](phase2-pilot-mt.json).
Bundle local ignorado pelo Git: `data/raw/phase2-pilot-mt-20261219/`.
Nenhuma publicação ou sobrescrita das partições nacionais. O replay via
`--snapshots data/raw/phase2-pilot-mt-20261219` gerou o mesmo SHA-256 do
`assessment.parquet`. Foram transferidos 3.096.885 bytes de respostas,
contando as verificações de contagem; a fonte FUNAI exigiu o intermediário
Sectigo OV R36 (identificado no AIA do certificado; cadeia HTTPS verificada).
O manifesto registra 1 feição da FUNAI reparada antes do cruzamento.

| Tema | Feições da fonte | Interseção | Sem interseção | Não avaliado |
| --- | ---: | ---: | ---: | ---: |
| IBAMA | 994 | 989 | 8.954 | 0 |
| FUNAI | 5 | 29 | 9.914 | 0 |
| ICMBio | 1 | 72 | 9.871 | 0 |
| IRU×IRU | — | 7.180 | 2.265 | 498 |
| IRU×AST/PCT | — | 3.162 | 6.283 | 498 |

9.943 linhas emitidas, das quais 8.955 IRU com `0 < MF <= 4`.
Foram removidas 3 réplicas idênticas entre os candidatos; 28 linhas
integralmente contidas tinham código ambíguo e não foram emitidas.
Esses números caracterizam apenas este recorte. A [ativação na API e na UI](backend-runtime.md#sidecar-offline-de-pré-triagem-opcional) é opcional; o [benchmark integrado](benchmarks.md) valida leitura do bundle, não repete o ETL ambiental no caminho de consulta.
