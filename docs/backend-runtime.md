# CAR-ZeroLoad — runtime do backend, Fase 1

## Snapshot local ou remoto

Sem `CAR_PARQUET_URI` a API usa `CAR_DATA_DIR` (padrão: `data/`). Para leitura remota, publique o mesmo schema de Parquet enriquecido, com geometria SIRGAS 2000 (EPSG:4674, coordenadas lon/lat) e objetos imutáveis em um prefixo versionado:

```text
snapshot-2026-12-19/
  enriched/uf=AP/data.parquet
  enriched/uf=DF/data.parquet
  lakehouse/historico/uf=DF/data.parquet
```

| Variável | Uso |
| --- | --- |
| `CAR_PARQUET_URI` | Raiz como `s3://car/snapshot-2026-12-19` ou URL HTTPS (sem credenciais, query ou fragmento). |
| `CAR_PARQUET_UFS` | Lista obrigatória de partições enriquecidas publicadas, ex.: `AP,DF` (sem listagem remota). |
| `CAR_HISTORY_UFS` | Subconjunto opcional com histórico publicado. Vazio não tenta histórico nem usa histórico local. |
| `CAR_S3_ENDPOINT` | Endpoint opcional `http(s)://host[:port]`. Com endpoint explícito, usa path-style; dentro do Compose local, `http://seaweedfs-s3:8333`. Use HTTPS fora de laboratório. |
| `CAR_S3_AUTH` | `anonymous` (padrão, não carrega credenciais); com `env`, exige `AWS_ACCESS_KEY_ID` e `AWS_SECRET_ACCESS_KEY`, aceita `AWS_SESSION_TOKEN` e região AWS. O segredo do DuckDB é temporário e limitado ao prefixo. |
| `CAR_DUCKDB_POOL_SIZE`, `CAR_DUCKDB_THREADS` | Padrão 4 conexões por processo e 2 threads por conexão; ajuste considerando workers, CPU, memória e I/O. |

Instalação nativa: prepare extensões da **mesma versão** do DuckDB antes de iniciar, com `INSTALL spatial` no modo local e `INSTALL httpfs` adicional para modo remoto. O Dockerfile instala ambas no build. Não há download automático de extensões ao consultar. O perfil `dsp-s3` do Compose sobe um gateway de **desenvolvimento**, sem credenciais de produção e com porta publicada apenas no loopback. O perfil não exporta nem popula dados automaticamente. Prefira provisionar credenciais de leitura de escopo mínimo em ambientes integrados.

Cada operação toma uma conexão exclusiva de um pool limitado; não há lock compartilhado envolvendo SQL. O cache LRU isola cópias de resultados e tem limite de entradas e de bytes serializados. Caches analíticos locais são apenas lidos, não são sobrescritos pelo servidor e não valem para snapshots remotos. Monte um snapshot local consistente (inclusive seus arquivos de cache), não substitua Parquets em uso. Na troca do prefixo/snapshot ou credenciais, recrie os workers; o shutdown fecha as conexões e descarta o cache. Verifique prontidão com uma consulta real (o endpoint `/health` é liveness, não testa storage). As estimativas de banda no produto comparam tamanho de resposta e baseline WFS; **não medem** bytes do storage remoto.

Teste opt-in, somente com gateway anônimo de teste descartável:

```bash
docker run --rm --name car-range-dev -p 127.0.0.1:18333:8333 \
  --tmpfs /data:size=256m chrislusf/seaweedfs:4.58 server -dir=/data \
  -ip=127.0.0.1 -ip.bind=0.0.0.0 -s3 -s3.port=8333 \
  -master.volumeSizeLimitMB=32 -volume.max=15
# Em outro terminal:
CAR_TEST_SEAWEEDFS=http://127.0.0.1:18333 .venv/bin/pytest -q -s tests/test_seaweedfs_phase1.py
```

O teste gera uma partição sintética, consulta o gateway e observa respostas HTTP `206` e bytes efetivamente retornados em Range GET. O cenário de credenciais sintéticas comprova emissão de assinatura, não uma política IAM de produção. No teste da Fase 1, SeaweedFS 4.58 respondeu com 18 Range GET `206` e 110.778 de 3.350.714 bytes (~3,31% do objeto) por consulta seletiva, em cada modo. Isso não mede latência nacional nem capacidade de produção.

## Interoperabilidade e identidade

- Prefixo `/ogc`: landing, lista e detalhe da coleção `imoveis`, listagem GeoJSON e item individual por `cod_imovel`. `next`/`prev` preservam os parâmetros; ordem por score, área e identificador cadastral. A estabilidade entre páginas pressupõe um snapshot imutável. GeoJSON em CRS84 (transformado de EPSG:4674 para WGS84 em ordem X/Y); BBOX 2D usa interseção real e aceita cruzamento do antimeridiano. `datetime` consulta a última atualização: instante RFC 3339 ou intervalo, inclusive aberto. Nem TEAM Engine nem teste oficial de cliente QGIS foi executado, por isso `conformsTo` não anuncia classes. Referência: [OGC API Features Core](https://docs.ogc.org/is/17-069r4/17-069r4.html).
- `/api/v1/export?format=geoparquet` gera [GeoParquet 1.1](https://geoparquet.org/releases/v1.1.0/) com WKB, tipos geométricos e CRS SIRGAS 2000 em PROJJSON. Isso corrige o **export da API**, não reescreve os arquivos de entrada. Não anuncia `covering`: as colunas BBOX existentes são planas e o formato padronizado exigiria um grupo aninhado. O motor ainda usa as colunas planas nos filtros do mapa.
- GeoID publicado continua no campo `geoid` com esquema legado `GEOID-BR-UF-HEX16`; buscas no detalhe/ESG normalizam caixa e espaços. A nova função de normalização geométrica é candidata **v2**, sem publicação nem migração: normaliza partes/anéis, emite WKB 2D little-endian e usa prefixo distinto. Não é identidade cadastral nem equivalência topológica; pontos adicionados, mudanças geométricas ou CRS diferente podem produzir outro ID. Para migração futura: validar/georreferenciar na etapa de ETL, fixar versões GEOS, medir colisões e casos sem geometria, preservar `geoid` legado e publicar `geoid_v2` e tabela de aliases separadamente antes de alterar lookup.
- NLP usa regras determinísticas e a lista offline `engine/ibge_municipios.tsv` extraída da [API pública de Localidades do IBGE](https://servicodados.ibge.gov.br/api/v1/localidades/municipios?orderBy=id) (5.571 registros, 19/12/2026: sigla UF, ID e nome). Consulta municípios pelo código, não por uma ocorrência do nome no cadastro. Nomes homônimos pedem UF; nomes de estado podem coincidir com cidades, então use “município de …” para explicitar. Nenhuma chamada a LLM. Para a UI aplicar exatamente o filtro do SQL, enviar `cod_municipio_ibge` ao endpoint em vez de depender apenas do texto `municipio`.

## Auditoria

`lgpd_audit_v2.jsonl` guarda data/hora, método, template da rota, status e tempo. Não guarda IP bruto, query/body nem o identificador real no path. Sem `CAR_AUDIT_HMAC_KEY`, sequer grava o pseudônimo. Se a operação precisar dele, provisionar um segredo aleatório de pelo menos 32 bytes e definir um `CAR_AUDIT_KEY_ID` não secreto que identifique a geração. HMAC-SHA-256 pseudonimiza o endereço que chega à API; não torna o log anônimo nem é uma assinatura de integridade do arquivo. Servidores HTTP/proxies podem ter seus próprios logs e políticas; não confiar cabeçalhos de IP de proxies não autorizados.

Para rotacionar, gerar uma chave nova, trocar chave e ID juntos e reiniciar/recriar todos os workers. Logs antigos mantêm o ID da geração anterior; não reprocessar nem juntar pseudônimos entre gerações. Restringir acesso e definir janela de retenção; revisar o arquivo legado `lgpd_audit.jsonl` separadamente, pois pode conter hashes não chaveados. O runtime não apaga nem migra esse arquivo.

## Sidecar offline de pré-triagem (opcional)

O runtime lê o [bundle da Fase 2](phase2-offline.md) quando
`CAR_ASSESSMENT_DIR` aponta para o diretório de `manifest.json` e
`assessment.parquet`. Exemplo nativo (somente loopback):

```bash
CAR_ASSESSMENT_DIR="$PWD/data/raw/phase2-pilot-mt-20261219" \
  .venv/bin/uvicorn sicar_datahub.api.main:app --host 127.0.0.1 --port 8000
```

No Compose a variável, se usada, deve ser um caminho **dentro do container**,
por exemplo `/app/data/raw/phase2-pilot-mt-20261219`. A implementação aceita
bundle v1 local de uma UF; não combina sidecar com `CAR_PARQUET_URI`.
Valida versão, área, bbox, cardinalidade, chaves, estados e SHA-256 do
assessment e da partição CAR inteira. Arquivos declarados inválidos interrompem
a inicialização; ausência de configuração não impede usar a API. Limites:
manifesto de 1 MiB, Parquet de 64 MiB, até 12.000 linhas. O índice é carregado
sem geometria uma vez por worker; monte bundle/partições imutáveis e reinicie
para trocar. O runtime não lê as camadas ambientais originais nem refaz o
cruzamento: a procedência e coleta são auditadas no manifesto offline.
Checksums vinculam os arquivos à revisão declarada, não autenticam a origem
de um manifesto arbitrário; provisionar somente bundles confiáveis.

- Detalhe `/api/v1/imoveis/{cod_or_geoid}`, verificação individual e
  lote `/api/v1/esg-check/*` incluem `assessment` por imóvel.
  O lookup por código confirma UF e GeoID no mesmo snapshot e não multiplica
  linhas. `matched: false` indica registro sem avaliação aplicável:
  estados `nao_avaliado`, métricas nulas e proveniência nula.
  Um match inclui `themes` (campos `coverage/status/count/area_ha/pct/reason`),
  `pre_triagem_status` e `provenance` com bbox CRS84, UF, coleta/camada
  por fonte, data de processamento, CRS de área e checksums. Não aplicável a
  todo o município, à UF inteira ou ao país. Listagem e exportação em massa
  não materializam o sidecar.
- Os campos `esg_grade/esg_score` permanecem como originalmente armazenados
  por compatibilidade; `score_scope=heuristica_legada` identifica notas
  históricas A–D, `sem_score` identifica os marcadores sem classificação dos
  novos cálculos. `esg_reason` neutraliza as frases antigas na leitura, sem
  regravar a base. `credit_recommendation` é uma chave legada que agora só
  contém rótulos de triagem/revisão, nunca decisão. `overlap_count/pct` refletem
  a base CAR em uso, não o sidecar; compare estados novos em `assessment`.
  `condicao` é declaratória e não é reinterpretada como parecer. Nenhum campo
  atesta regularidade, EUDR, concessão de crédito ou agricultura familiar.
- No timeline v2, `iru_ate_4_mf` conta linhas de `tipo_imovel = IRU` com
  `0 < MF ≤ 4`. O denominador de `iru_ate_4_mf_pct` é **todos os registros
  IRU do snapshot/UF selecionada**, incluindo MF inválido ou não informado;
  sem IRU, retorna 0%. São linhas, não uma deduplicação de imóveis e não uma
  estimativa da população nacional. `small_properties(_pct)` são aliases
  mantidos com a semântica corrigida; `is_small_property` nas respostas é
  também um alias desse recorte. A fila usa o mesmo grupo e a condição
  declaratória contendo `aguardando an`, sem supor status AT. O atalho abre
  DF e usa `iru_ate_4_mf=true&condicao=aguardando+an` no mapa/exportação.
  Tempo desde atualização não é tempo efetivo de fila. O cache analítico
  nacional anterior é preservado e descartado para esta consulta; futuro ETL
  pode produzir `national_timeline_v2_cache.json`. O runtime não o grava.

**Verificação do contêiner:** neste ambiente, o download oficial das extensões
DuckDB no Docker retornou HTTP 403; build não validado. Não foi trocada a origem
nem desabilitada a verificação de assinatura. Os testes desta integração foram
executados no runtime nativo com as extensões da versão instalada já
provisionadas. Para validar a imagem, repetir o build em ambiente autorizado
a acessar o endpoint oficial e exigir sucesso do `LOAD` no build; não usar
um contêiner preexistente para afirmar equivalência da revisão.
