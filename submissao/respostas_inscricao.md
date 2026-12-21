# CAR-ZeroLoad — Respostas Oficiais para Inscrição no InovaCAR

**Edital Enap nº 299/2026 · Ciclo 1 · Fase 1 · Desafio 3 — Ampliando o acesso aos dados do CAR**

- **Nome da solução:** **CAR-ZeroLoad** — Motor Cloud-Native de Consulta Seletiva, Interoperabilidade Geoespacial e Pré-Triagem do CAR
- **Demonstração ao vivo:** [https://proposal.contardi.dev/](https://proposal.contardi.dev/)
- **Vídeos finais verificados (upload obrigatório no formulário Enap · pré-visualização online):**
  - **Pitch Executivo:** `CAR-ZeroLoad_Pitch_Final_3min.mp4` (`2m36,7s` / `156,72s` · `14,18 MB` · 1080p 30fps AAC estéreo · [preview](https://proposal.contardi.dev/static/CAR-ZeroLoad_Pitch_Final_3min.mp4))
  - **Demonstração do Protótipo:** `CAR-ZeroLoad_Prototipo_Final_3min.mp4` (`2m41,9s` / `161,88s` · `57,08 MB` · 1080p 30fps AAC estéreo · [preview](https://proposal.contardi.dev/static/CAR-ZeroLoad_Prototipo_Final_3min.mp4))
  - *Stems limpos sem voz (`pitch_no_voice.mp4`, `prototipo_no_voice.mp4`, `*_bgm.wav`) disponíveis em `video/stems/` para eventual substituição do TTS por voz humana do proponente antes do protocolo (Cláusula 13.1).*
- **Licença do código próprio:** `GPL-3.0-or-later` (100% compatível com o ecossistema público `Rural-Environmental-Registry/dsp-*` do CAR DPG)

> `[PREENCHER PELO PROPONENTE: Nome completo / Razão social, CPF ou CNPJ, E-mail, Telefone, UF/Município e confirmação de elegibilidade conforme §4 do Edital nº 299/2026]`

---

## Resumo Executivo da Solução

O Cadastro Ambiental Rural (CAR) reúne **8.453.552 imóveis rurais nas 27 UFs** (840,6 milhões de hectares no snapshot nacional integrado ao protótipo), constituindo um dos maiores ativos geoespaciais públicos do mundo. O portal oficial de Consulta Pública (`consulta.car.gov.br`, baseado na arquitetura `Rural-Environmental-Registry/dsp-*`) já cumpre papel essencial na visualização cartográfica em mapa (WMS) de imóveis individuais e na disponibilização de pacotes estaduais em armazenamento compatível com S3 (`SeaweedFS`), além das APIs conveniadas no Catálogo Conecta.

Entretanto, para **pesquisadores, órgãos estaduais, cooperativas, bancos e jornalistas de dados**, persiste um gargalo crítico no acesso analítico e programático: consultas abertas sofrem barreiras de automação (WAF/CAPTCHA) no portal web, a inspeção um-a-um não atende recortes multi-atributo nem carteiras em lote, e a obtenção de subconjuntos específicos ainda induz o download de pacotes territoriais inteiros para filtragem posterior em estações locais.

O **CAR-ZeroLoad** resolve esse gargalo operando como uma **camada aberta de leitura seletiva (`read-only`) acoplável em paralelo ao próprio SeaweedFS S3 oficial**, sem modificar a base cadastral nem concorrer com o fluxo transacional do SICAR. Com **GeoParquet 1.1** (`EPSG:4674`), **DuckDB Spatial** via **HTTP Range GETs**, rotas **OGC API Features (`/ogc`)**, **busca em português natural 100% offline com SQL auditável** (5.571 municípios do IBGE), **pré-triagem cadastral/socioambiental sem CPF** e um **Hub de Conhecimento** integrado, o CAR-ZeroLoad entrega exatamente os polígonos e atributos necessários — em milissegundos e sem download desperdiçado.

---

## Critério 1 — Aderência ao Desafio (Peso 2)

O Desafio 3 do InovaCAR busca soluções funcionais que tornem os dados públicos do CAR mais **acessíveis, compreensíveis, interoperáveis e reaproveitáveis**, reduzindo a carga operacional de consulta e entrega. O **CAR-ZeroLoad** ataca diretamente cada dimensão dessa dor com aderência arquitetural ao que o governo já constrói:

1. **Diálogo técnico cirúrgico com o ecossistema `Rural-Environmental-Registry/dsp-*` (CAR DPG · GPL-3.0):**
   - Reconhecemos com rigor o que a plataforma oficial já entrega: visualização cartográfica 1-a-1 (WMS), demonstrativo individual e pacotes estaduais (CSV/GPKG) gerados por `dsp-job-geo-file-generation` e publicados em `SeaweedFS S3`.
   - O CAR-ZeroLoad **não substitui** o SICAR, o `dsp-core` nem as APIs do Catálogo Conecta. Ele propõe estender o pipeline de publicação já existente com snapshots imutáveis em **GeoParquet particionado por UF**, permitindo que qualquer usuário ou sistema leia apenas as colunas e blocos de bytes relevantes antes de transferir dados ao cliente.
2. **Eliminação do muro entre consulta 1-a-1 e download integral:**
   - Em vez de obrigar quem precisa de um recorte específico (por exemplo, imóveis ativos de um município, até 4 módulos fiscais, atualizados a partir de uma data e dentro de uma caixa espacial) a baixar um pacote estadual inteiro ou enfrentar bloqueios WAF/CAPTCHA no navegador, a API aplica todos os filtros **no servidor** e exporta exatamente o recorte em **CSV, GeoJSON ou GeoParquet 1.1 (`EPSG:4674`)**.
   - **Evidência controlada (Serra do Navio/AP · IBGE `1600055`):** em ensaio local reproduzível sobre o mesmo snapshot estadual do Amapá (`17.633` imóveis, BBOX `[-52.05, 0.87, -51.93, 1.00]`, status `AT`, última atualização em 2025), ambos os braços — baixar o pacote da UF e filtrar no cliente vs. exportar o recorte via `/api/v1/export` — geraram **CSV final idêntico** (**41 registros únicos · 3.303 bytes · mesmo SHA-256**), enquanto o corpo da resposta ASGI caiu de **6.762.662 bytes (`6,76 MB`) para 13.209 bytes (`13,2 KB`)** (redução de **99,8%**), com mediana de parede aquecida caindo de **63,59 ms para 37,23 ms** (**61,73 → 35,83 ms** no replay; primeira execução fria: 100,19 → 686,99 ms). Como a comparação externa com o WFS oficial apresentou divergência temporal de snapshot (87 códigos WFS vs. 41 locais, 7 em comum) e o portal retornou bloqueio de acesso no ambiente automatizado, propomos validar paridade e economia de banda real na Fase 2 com acesso autorizado ao mesmo snapshot.
3. **Piloto socioambiental real e pré-triagem explicável (Mato Grosso · 9.943 imóveis):**
   - Para ampliar o valor analítico sem ultrapassar o caráter declaratório do CAR, construímos um módulo offline auditável que cruzou **9.943 imóveis reais do noroeste de MT** (`bbox [-59.4, -10.6, -57.7, -8.9]`) em projeção equivalente **EPSG:6933** contra bases públicas oficiais coletadas com manifesto SHA-256: **IBAMA/PAMGIA** (994 embargos → **989** imóveis com interseção), **FUNAI** (5 Terras Indígenas → **29** interseções) e **ICMBio/INDE** (1 UC federal → **72** interseções), além de sobreposições internas **IRU×IRU** (7.180) e **IRU×AST/PCT** (3.162).
   - A interface diferencia explicitamente `Interseção detectada`, `Sem interseção no recorte consultado` e `Não avaliado`, emitindo rótulos claros de **Pré-Triagem Cadastral** (`revisao_sugerida` / `consulta_indicativa`) — **nunca** prometendo aprovação automática de crédito, certificação EUDR ou regularidade ambiental.
4. **Privacidade por padrão (LGPD v2) e Hub de Conhecimento:**
   - Nenhuma resposta de mapa, detalhe ou lote expõe CPF ou nome de titular; imóveis podem ser consultados por código CAR ou `geoid` geométrico auxiliar.
   - A trilha de auditoria (`lgpd_audit_v2.jsonl`) registra apenas metadados de rota/latência e, quando habilitada com `CAR_AUDIT_HMAC_KEY` e `CAR_AUDIT_KEY_ID` rotacionável, pseudonimiza endereços via **HMAC-SHA-256** sem gravar IP bruto, query string ou código de imóvel.
   - Para traduzir jargões cadastrais a públicos não técnicos, a aba **Velocidade & Guia** reúne **Dicionário Simples dos Dados**, **Guias Rápidos (GeoJSON, Python e API)**, **FAQ**, especificação OpenAPI (`/docs`) e catálogo `/ogc`, além do painel **Gargalos do CAR** para gestores públicos (MGI, SFB e estados).

---

## Critério 2 — Capacidade de Desenvolvimento (Peso 2)

A capacidade técnica não é apresentada apenas como intenção arquitetural: o **CAR-ZeroLoad já está construído, testado e acessível ao vivo** em **[https://proposal.contardi.dev/](https://proposal.contardi.dev/)**, com evidências auditáveis e limites documentados com transparência no repositório:

- **Base nacional completa no protótipo:** **8.453.552 imóveis rurais das 27 UFs** enriquecidos em **3,40 GiB** de partições Parquet ZSTD (origem: espelho público da camada Área do Imóvel do SICAR via Source Cooperative, referência 16/07/2026), com navegação fluida de visão nacional até zoom satélite (`z14`) e inspetor detalhado.
- **Engenharia verificada por testes automatizados:** **34 testes automatizados** na suíte (**32 testes nativos** passando em `uv run pytest -q` cobrindo API, paginação, filtros, OGC, GeoParquet 1.1, reuso de pool DuckDB, NLP, auditoria HMAC, sidecar ambiental e DOM de exportação + **2 testes de integração opt-in**: SeaweedFS 4.58 real e leitura GeoParquet em PyQGIS 4.4.1 / GDAL 3.13.3, documentados em `docs/validacao-docker-qgis.md`).
- **Leitura parcial real via HTTP Range em SeaweedFS 4.58:** ensaio integrado contra gateway `chrislusf/seaweedfs:4.58` real observou **18 respostas HTTP `206 Partial Content`** por consulta seletiva, transferindo apenas **110.778 de 3.350.714 bytes (`3,31%` do objeto)** tanto em acesso anônimo quanto autenticado (`CAR_S3_AUTH=env`), comprovando a mecânica Cloud-Native sobre o mesmo object storage adotado no CAR DPG (`docs/backend-runtime.md`).
- **GeoParquet 1.1 validado em PyQGIS 4.4.1 / GDAL 3.13.3:** bytes binários servidos por `/api/v1/export?format=geoparquet` foram abertos diretamente via `QgsVectorLayer(..., "ogr")` (QGIS 4.4.1-Auckland + GDAL 3.13.3 + `libgdal-arrow-parquet`), reconhecendo **EPSG:4674 (SIRGAS 2000)**, geometrias válidas no GEOS, filtros de atributo e interseção espacial (`docs/validacao-docker-qgis.md`). *(Nota transparente: validação de leitura de arquivo local, sem certificação formal OGC CITE/TEAM Engine; o build limpo do Dockerfile encontrou bloqueio HTTP 403/Cloudflare 1010 ao baixar a extensão `spatial` do DuckDB no ambiente de teste e será fechado na Fase 2 em ambiente com acesso liberado à origem oficial.)*
- **Benchmark local reproduzível (`data/benchmarks/benchmark_results.json`, 20/12/2026):** paridade de JSON canônico comprovada entre o motor e SQL direto sobre MG (1,17M), MT (217k) e DF (21k):
  - Recorte analítico MG (Alfenas, AT, ≤4 MF, 2.066 correspondências / 100 retornadas / 96.069 B JSON): mediana **104,53 ms** (motor frio) vs. **94,63 ms** (SQL direto);
  - Ponto em polígono MT + sidecar ambiental: mediana **38,75 ms** vs. **53,01 ms**;
  - Lote de 50 imóveis em 3 UFs (0 CPF): mediana **374,27 ms** vs. **383,94 ms**;
  - Concorrência (40 filtros municipais distintos × 8 trabalhadores): onda inteira em **1.035,54 ms** (cache vazio) e **36,58 ms** (cache LRU aquecido; **0,72 ms** mediana por consulta).
- **Piloto ambiental MT 100% reproduzível:** execução documentada em `docs/phase2-pilot-mt.json` (9.943 linhas, replay offline com SHA-256 idêntico) e acoplada via `CAR_ASSESSMENT_DIR`.

### Identificação da Equipe e Disponibilidade (Preenchimento Obrigatório pelo Proponente)

> `[PREENCHER PELO PROPONENTE — Equipe e Governança:]`
> - **Nome(s) e Papéis na Equipe:** `[PREENCHER: nome completo, função técnica/produto e papel na aceleração]`
> - **Formação Acadêmica:** `[PREENCHER: graduação/pós-graduação relevante]`
> - **Experiência Comprovável:** `[PREENCHER: anos de experiência e entregas anteriores em engenharia de dados, geoprocessamento, APIs públicas ou sistemas críticos]`
> - **Disponibilidade para a Fase 2 (Aceleração):** `[PREENCHER: confirmar disponibilidade ≥ 60% de dedicação ou carga horária exigida no Edital nº 299/2026]`
> - **Repositório Público (GitHub):** `[PREENCHER: inserir URL pública verificada do repositório GPL-3.0, se aplicável]`

---

## Critério 3 — Criatividade e Inovação (Peso 1)

A inovação do **CAR-ZeroLoad** não está em redesenhar telas, mas em **inverter o paradigma de acesso a grandes bases geoespaciais públicas no Brasil**, combinando três avanços no mesmo fluxo operacional:

1. **Cloud-Native Geospatial sobre o SeaweedFS S3 oficial:** em vez de depender de um banco geoespacial monolítico sob carga intensa para servir recortes públicos ou forçar downloads de pacotes estaduais inteiros, o motor combina **GeoParquet 1.1 colunar (ZSTD)**, **estatísticas de envelope (min/max BBOX)** e **DuckDB Spatial com HTTP Range Requests**. Na validação em SeaweedFS 4.58, apenas **3,31% do arquivo** precisou ser lido para responder a uma consulta seletiva.
2. **Busca em Português Natural 100% Offline, Determinística e Auditável:** para democratizar o acesso a produtores, prefeituras, jornalistas e gestores sem depender de LLMs pagos nem sofrer alucinações, implementamos um interpretador determinístico acoplado ao dicionário offline dos **5.571 municípios do IBGE** (`ibge_municipios.tsv`). Cada pergunta em português traduz intenções cadastrais e espaciais em filtros estruturados e exibe o **SQL técnico auditável** lado a lado com o mapa.
3. **Pré-Triagem Socioambiental Explicável em `EPSG:6933` sem Exposição de PII:** o sidecar analítico separa claramente **cobertura da camada**, **estado do cruzamento** (`Interseção detectada`, `Sem interseção no recorte consultado`, `Não avaliado`) e **proveniência com SHA-256** (IBAMA, FUNAI, ICMBio e CAR IRU×IRU / IRU×AST/PCT), calculando áreas em projeção equivalente `EPSG:6933` e permitindo checagem de carteiras em lote sem trafegar CPF.

---

## Critério 4 — Potencial de Escala (Peso 1)

A arquitetura foi desenhada desde o início para escalar horizontalmente no Brasil inteiro e ser replicada internacionalmente no contexto do **CAR Digital Public Good (DPG)**:

- **Compactação nacional enxuta:** todos os **8,45 milhões de imóveis das 27 UFs** cabem em **3,40 GiB** de arquivos GeoParquet particionados por UF com compressão ZSTD — facilitando replicação regional, versionamento por prefixo imutável (`snapshot-YYYY-MM-DD/enriched/uf=XX/data.parquet`) e rollback imediato sem downtime.
- **Concorrência sem gargalo global:** o backend utiliza um **pool configurável de conexões DuckDB** (`CAR_DUCKDB_POOL_SIZE`, `CAR_DUCKDB_THREADS`) onde cada operação adquire um cursor isolado em sessão exclusiva — **sem lock global envolvendo SQL** — somado a um **cache LRU com limites de entradas e bytes** que reduziu a onda de 40 consultas concorrentes de **1.035,54 ms para 36,58 ms** quando aquecida.
- **Implantação incremental sem risco institucional:** permite começar a Fase 2 com 2 ou 3 UFs prioritárias em modo somente leitura, validar atualização periódica, permissões mínimas S3 e observabilidade, e expandir para todas as 27 UFs sem alterar o núcleo transacional do SICAR.
- **Replicabilidade internacional via GPL-3.0:** a adoção da licença **`GPL-3.0-or-later`** garante compatibilidade jurídica direta com os repositórios do `Rural-Environmental-Registry` (CAR DPG), permitindo que outros países tropicais e órgãos estaduais reutilizem o mesmo motor sobre seus próprios registros rurais e armazenamentos S3.

---

## Critério 5 — Viabilidade Financeira (Peso 1)

O **CAR-ZeroLoad** combina baixíssimo custo de operação pública com um caminho claro e ético de sustentabilidade pós-aceleração:

- **TCO de referência transparente ([`tco.md`](tco.md)):** para um piloto institucional completo em 12 meses (1 instância 4 vCPU / 16 GiB sem GPU, 200 GB-mês de armazenamento + backup, 100 GB/mês de egress, observabilidade, 48 h de implantação e 16 h/mês de operação/manutenção + reserva técnica de 10%), o custo total estimado no **Ano 1 é de R$ 49.500** (`R$ 45.000` subtotal + `R$ 4.500` reserva), caindo para **R$ 37.800/ano** em regime recorrente antes de reserva. *(Cenário de planejamento datado de 19/12/2026; valores sujeitos a aferição em piloto autorizado.)*
- **Zero vendor lock-in e zero custo variável de IA:** o núcleo utiliza exclusivamente software livre (Python, FastAPI, DuckDB, GeoParquet, Leaflet, SeaweedFS/S3 padrão). A busca em linguagem natural é 100% determinística e offline — **não paga por token nem depende de API proprietária de IA** — e a pilha roda em nuvem soberana do governo (Dataprev/Serpro), on-premises ou qualquer nuvem compatível com S3.
- **Modelo de sustentabilidade pós-aceleração (Open-Core Ético / Serviços):**
  1. **Núcleo público 100% gratuito e GPL-3.0:** o motor de consulta seletiva, exportação GeoParquet/OGC, NLP offline e painel de gargalos permanecem abertos e gratuitos para o MGI, SFB, órgãos estaduais, universidades e sociedade civil — com possibilidade de cessão/adoção institucional prevista no Edital (§12.5).
  2. **Receita recorrente sobre valor agregado corporativo:** a sustentabilidade da equipe após a aceleração é viabilizada por **serviços especializados de integração, suporte/SLA dedicado e conectores corporativos sob demanda** para o setor privado e entes subnacionais — incluindo fluxos de diligência para a **Resolução CMN nº 5.081/2023** (crédito rural), **rastreabilidade EUDR (União Europeia)**, conectores ERP/GIS para bancos, cooperativas e tradings, além de pipelines customizados de cruzamento ambiental estadual.

---

## Plano de Validação Proposto para a Fase 2 (Aceleração)

1. **Integração piloto somente-leitura com `dsp-core` / SeaweedFS S3:** publicar partições GeoParquet 1.1 versionadas em ambiente autorizado e medir latência, taxa de HTTP `206` e economia real de egress frente ao fluxo vigente no **mesmo snapshot cadastral**.
2. **Fechamento da imagem Docker e validação OGC completa:** concluir build limpo em ambiente com acesso oficial às extensões DuckDB assinadas e submeter as rotas `/ogc` à suíte de conformidade **OGC TEAM Engine / CITE** e cliente QGIS HTTP.
3. **Expansão do sidecar ambiental auditável:** ampliar o pipeline `EPSG:6933` (IBAMA, FUNAI, ICMBio e camadas estaduais autorizadas) do recorte piloto de MT para estados prioritários, com trilha de proveniência imutável e governança conjunta com MGI/SFB.

---

*Referências técnicas auditáveis no pacote de submissão: [`tco.md`](tco.md) · [`auditoria_dsp_vs_zeroload.md`](auditoria_dsp_vs_zeroload.md) · [`ficha_evidencias_e_pendencias.md`](ficha_evidencias_e_pendencias.md) · [`fontes_e_checklist.md`](fontes_e_checklist.md) · [`roteiro_video_pitch.md`](roteiro_video_pitch.md) · [`roteiro_video_prototipo.md`](roteiro_video_prototipo.md).*
