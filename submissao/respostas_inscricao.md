# Claraterra — Respostas Oficiais para Inscrição no InovaCAR

**Edital Enap nº 299/2026 · Ciclo 1 · Fase 1 · Desafio 3 — Ampliando o acesso aos dados do CAR**

- **Nome da solução:** **Claraterra** — *Acesso sub-segundo ao CAR e triagem socioambiental aberta para crédito verde (CMN) e exportação (EUDR)* *(com Camada 7 `OpenASV-SINAFLOR` + Prova Internacional UN DPGA — Colômbia)*
- **Demonstração ao vivo:** [https://proposal.contardi.dev/](https://proposal.contardi.dev/)
- **Repositório público (GPL-3.0-or-later):** [https://github.com/urielcontardi/claraterra](https://github.com/urielcontardi/claraterra)
- **Vídeos obrigatórios (upload no formulário autenticado Enap · ambos `< 172s`, `< 48 MB`, `1920×1080` 30 fps H.264/AAC estéreo):**
  - **Vídeo 1 — Pitch Executivo:** [`Claraterra_Pitch_Final_3min.mp4`](https://proposal.contardi.dev/static/Claraterra_Pitch_Final_3min.mp4?v=claraterra) (`02:42.28` · `14,59 MiB` · SHA-256 `da8bebbb35e9f9d6ca4e34fe634cdd2551107a95e4262e50f991b453108094f2` · 6 cenas editoriais/SVG 100% desduplicadas do Protótipo · roteiro em [`roteiro_video_pitch.md`](roteiro_video_pitch.md)).
  - **Vídeo 2 — Demonstração do Protótipo:** [`Claraterra_Prototipo_Final_3min.mp4`](https://proposal.contardi.dev/static/Claraterra_Prototipo_Final_3min.mp4?v=claraterra) (`02:19.95` · `33,25 MiB` · SHA-256 `8c29fadd7183072d34007755f47c472979e35e7788e2101526c92d276f3bc69d` · ~91,3% tela cheia 1080p ao vivo com 27 UFs, 7 camadas federais, Dossiê 1-Clique, TRACES NT, Bônus Verde, CLI Zero-Data-Egress e Aba DPG Global Colômbia · roteiro em [`roteiro_video_prototipo.md`](roteiro_video_prototipo.md)).
- **Licença do código próprio:** **`GPL-3.0-or-later`** (100% compatível com `Rural-Environmental-Registry/dsp-*`, com a Cláusula 12 §§12.1 e 12.5 do Edital Enap nº 299/2026, com o Briefing Oficial e com o padrão **UN DPGA**)

> `[PREENCHER PELO PROPONENTE: Nome completo / Razão social, CPF ou CNPJ, E-mail, Telefone, UF/Município e confirmação de elegibilidade conforme §4 do Edital nº 299/2026]`

---

## Resumo Executivo da Solução

O Cadastro Ambiental Rural (CAR) reúne **8.453.552 imóveis rurais nas 27 UFs** (**840,6 milhões de hectares** no snapshot nacional integrado ao protótipo), dos quais **6.268.393** ainda aguardam análise cadastral (média de **7,89 anos**). O portal oficial de Consulta Pública (`consulta.car.gov.br`, baseado na arquitetura aberta `Rural-Environmental-Registry/dsp-*`) já resolve com eficiência a visualização cartográfica individual (WMS) e a publicação de pacotes estaduais em `SeaweedFS S3`, somados às integrações conveniadas do Catálogo Conecta.

Entretanto, às vésperas de uma **convergência regulatória sem precedentes imediatamente após o Demoday de 10/06/2027** — a entrada da **EUDR (Reg. UE 2025/2650)** para micro e pequenos operadores em **`30/06/2027` (D-20)** e a trava **PRODES × CAR** da **Resolução CMN nº 5.303/2026** para médias propriedades (`> 4 a 15 MF`) em **`01/07/2027` (D-21)**, somadas à vigência da **CMN nº 5.193/2024 (MCR 2-9)** e do monitoramento contínuo `> 300 ha` da **CMN nº 5.267/2025 (MCR 2-7)** — persiste um abismo operacional: quem precisa de recortes filtrados, pré-triagem de carteiras ou geometrias validadas para o **TRACES NT** esbarra em barreiras WAF/CAPTCHA na consulta 1-a-1 ou no download monolítico de pacotes estaduais inteiros, sem cruzamento integrado das bases federais.

O **Claraterra** fecha esse abismo operando como uma **camada aberta de leitura seletiva (`read-only`) acoplável em paralelo ao próprio `SeaweedFS S3` oficial** — sem tocar na base transacional do SICAR nem competir com o **Agro Brasil + Sustentável (MAPA/Serpro)**. Ele entrega, já funcionando e auditado:
1. **Acesso Cloud-Native Nacional:** **8.453.552 imóveis das 27 UFs** em **3,40 GiB GeoParquet 1.1 ZSTD (`EPSG:4674`)**, **DuckDB Spatial** via **HTTP `206` Range GETs**, **OGC API Features (`/ogc`)** e busca em português natural **100% offline** sobre os **5.571 municípios do IBGE** com SQL auditável;
2. **Sidecar Nacional `assessment_v2` (27/27 UFs × 7/7 Camadas Federais em `EPSG:6933`):** todos os **8.453.552 imóveis** cruzados em **`266,41 MiB` ZSTD** (consulta DuckDB **`< 37 ms`**) contra **IBAMA Embargos (`97.629`)**, **FUNAI TI (`19.867`)**, **ICMBio UC (`187.845`)**, **INCRA Quilombolas (`19.979`)**, **SFB CNFP Tipo B (`282.188`)**, **INPE PRODES 6 biomas (`1.235.112` ≥ 2019 · `972.769` ≥ 2021)** e **Camada 7 `OpenASV-SINAFLOR` (`1.185.943`)**, reconciliando de forma estritamente neutra (*Do No Harm*) **`127.504` imóveis** com `asv_federal_publicada`;
3. **Motor `Rule-as-Code` (YAML + SHA-256), Dossiê 1-Clique e CLI *Zero-Data-Egress*:** regras declarativas versionadas para **CMN 5.193/2024**, **CMN 5.267/2025**, **CMN 5.303/2026**, **EUDR 2025/2650 (exportador estrito TRACES NT)** e **Modo Bônus Verde (`≤ 4 MF`, Triagem Nível 1 → Serpro AB+S)**, com proteção contra bloqueio injusto por *border-slivers* (`< 0,5 ha` e `< 1,0%`) e prova forense de **0 bytes de carteira e 0 CPFs transmitidos** pela rede;
4. **Prova Real de Bem Público Digital Global (UN DPGA):** o **exato mesmo motor, com 0 linhas de código alteradas**, cruzou dados públicos oficiais da **Colômbia (`CC BY-SA 4.0`, `52,54 MiB`)** — **9.260 Unidades Agrícolas Familiares (ANT · 24,08M ha · 25 departamentos)** × **1.941 áreas protegidas (RUNAP/PNN)** × **989 Resguardos Indígenas (ANT)** — em **`4,15 s`** (`75,7 ms`/parcela em Leticia), cumprindo os **9 indicadores do padrão UN DPGA**.

---

## Critério 1 — Aderência ao Desafio (Peso 2)

O Desafio 3 do InovaCAR busca soluções funcionais que tornem os dados públicos do CAR mais **acessíveis, compreensíveis, interoperáveis e reaproveitáveis**, aliviando a carga de consulta e entrega. O **Claraterra** responde ponto a ponto às demandas do MGI, do SFB, das OEMAs, dos produtores e do ecossistema financeiro:

1. **Aderência cirúrgica ao ecossistema `Rural-Environmental-Registry/dsp-*` e complementaridade ao `Agro Brasil + Sustentável` (MAPA/Serpro):**
   - Reconhecemos integralmente o que a plataforma pública oficial já realiza: visualização cartográfica 1-a-1 (WMS), demonstrativo cadastral e geração de pacotes estaduais por `dsp-job-geo-file-generation` em `SeaweedFS S3`.
   - O **Claraterra** **não substitui** o SICAR, o `dsp-core`, as APIs conveniadas do Catálogo Conecta nem a plataforma **Agro Brasil + Sustentável (MAPA/Serpro)**. Ele atua em paralelo (`read-only`) estendendo a publicação S3 com snapshots imutáveis em **GeoParquet 1.1 particionado por UF** e servindo como **camada de pré-triagem Nível 1** que entrega recortes e geometrias já saneadas ao ecossistema público e privado.
2. **Eliminação do abismo entre consulta 1-a-1 e download monolítico:**
   - Todos os filtros cadastrais e espaciais (UF, município IBGE, status `AT/PE/SU/CA`, faixa de módulos fiscais, período de atualização, BBOX e ponto-em-polígono) são aplicados **no servidor antes da transferência**, exportando apenas o necessário em **CSV, GeoJSON (incluindo perfil estrito TRACES NT) ou GeoParquet 1.1 (`EPSG:4674`)**.
   - **Evidência controlada (Serra do Navio/AP · IBGE `1600055`):** sobre o mesmo snapshot estadual (`17.633` imóveis, BBOX `[-52.05, 0.87, -51.93, 1.00]`, status `AT`, 2025), ambos os braços geraram **CSV final idêntico** (**41 registros · 3.303 bytes · SHA-256 idêntico**), reduzindo o corpo ASGI de **6.762.662 bytes (`6,76 MB`) para 13.209 bytes (`13,2 KB` · `-99,8%`)** e a mediana aquecida de **63,59 ms para 37,23 ms**.
3. **Sidecar Nacional `assessment_v2` (27/27 UFs × 7/7 Camadas Federais) com Neutralidade *Do No Harm* e Rigor do Calendário INPE/PRODES:**
   - Elevamos o piloto inicial de MT (9.943 imóveis) para **cobertura nacional integral**: os **8.453.552 imóveis das 27 UFs** foram pré-cruzados em projeção equivalente **`EPSG:6933`** contra as **7 camadas federais oficiais com SHA-256** (`266,41 MiB` ZSTD; consulta DuckDB **`< 37 ms`**): **IBAMA Embargos (`97.629`)**, **FUNAI TI (`19.867`)**, **ICMBio UC (`187.845`)**, **INCRA Quilombolas (`19.979`)**, **SFB CNFP Tipo B (`282.188`)**, **INPE PRODES nos 6 biomas (`1.235.112` ≥ 2019 · `972.769` ≥ 2021)** e **Camada 7 `OpenASV-SINAFLOR` (`1.185.943`)**.
   - **Rigor do calendário INPE/PRODES:** o ano de referência INPE/PRODES `Y` cobre **`01/08/(Y-1)` a `31/07/Y`**; portanto **`PRODES year >= 2020`** é o corte legal exato pós-`31/07/2019` (CMN 5.193/5.303), enquanto `PRODES 2019` (`01/08/2018–31/07/2019`) é mantido na Fase 1 apenas como faixa conservadora de auditoria (refinável por `year >= 2020` / `image_date` na Fase 2). Para o **EUDR (`31/12/2020`)**, **`PRODES 2021`** cobre `01/08/2020–31/07/2021` (ano de transição exigindo conferência de `image_date`).
   - **Reconciliação factual e neutra (*Do No Harm*):** sobre os `1.235.112` imóveis com interseção PRODES ≥ 2019, a Camada 7 `OpenASV-SINAFLOR` classifica estritamente fatos verificáveis — **`127.504`** em `asv_federal_publicada` (cobertura ≥ 85% por ASV federal SINAFLOR), **`62.058`** em `sobreposicao_parcial_revisao_humana` e **`1.045.550`** em `sem_poligono_federal_conferencia_estadual` (indicando conferência em órgão estadual ou Termo de Compromisso Ambiental / PRA / PRAD / Laudo de Sensoriamento Remoto previstos na **CMN 5.303/2026**). **Zero rótulo acusatório** em todo o código, YAML ou interface.
4. **Regulação 2026/2027 Atualizada, Proteção à Agricultura Familiar e Privacidade (*Zero-Data-Egress*):**
   - Motor declarativo `Rule-as-Code` 100% atualizado para **CMN nº 5.193/2024 (MCR 2-9)**, **CMN nº 5.267/2025 (MCR 2-7, monitoramento `> 300 ha`)**, **CMN nº 5.303/2026 (escalonamento PRODES)** e **EUDR (Reg. UE 2025/2650 — TRACES NT)**.
   - **Separação determinística *Impedimento Material vs. Border-Sliver*:** interseções `< 0,5 ha` **e** `< 1,0%` da área do imóvel geram `alerta_borda_revisao` (conferência cartográfica), impedindo que deslocamentos de divisa entre bases públicas bloqueiem injustamente pequenos produtores (`≤ 4 MF`).
   - **Modo Bônus Verde (`≤ 4 MF`):** calibrado com total rigor como **Triagem Nível 1 (`triagem_nivel_1_elegibilidade_verde` / *fast-track*)** para encaminhar agricultores familiares elegíveis ao **Agro Brasil + Sustentável (MAPA/Serpro — desconto de até `0,5 p.p.`)**, **PRONAF Floresta/Sustentável**, **EUDR** e **PSA**, declarando explicitamente que **não substitui a análise estadual integral de APP e Reserva Legal em escala de 5 m**.
   - **LGPD + Sigilo Bancário (LC 105/2001):** a API pública nunca recebe nem expõe CPF/titular (emitindo aviso obrigatório de conferência da **Lista Suja do MTE** e auditando metadados em `lgpd_audit_v2.jsonl` com **HMAC-SHA-256** rotacionável). Para instituições financeiras e cooperativas, o CLI **`claraterra_local`** executa a conferência local (incluindo `--mte-csv`) com **0 bytes de carteira e 0 CPFs transmitidos** pela rede.

---

## Critério 2 — Capacidade de Desenvolvimento (Peso 2)

A capacidade de entrega é comprovada por **código, dados reais nacionais e internacionais, hashes SHA-256 e 57 testes automatizados** já operacionais (demo ao vivo em **[https://proposal.contardi.dev/](https://proposal.contardi.dev/)**):

- **Base nacional + Sidecar 27/27 UFs completos e auditados:** **8.453.552 imóveis reais** nas 27 UFs (`3,40 GiB` GeoParquet ZSTD) integrados ao sidecar nacional **`assessment_v2`** (`266,41 MiB` ZSTD em 27 partições UF ordenadas por `cod_imovel`; manifesto `manifest_v2.json` SHA-256 `39aa2146...b5c664a`; **7/7 camadas federais** cobertas; apenas `288` geometrias CAR inválidas isoladas como `nao_avaliado`, zero nulos indevidos; consulta pontual DuckDB **`< 37 ms`** em MT e BA).
- **Engenharia verificada por 57 testes automatizados:** **55 testes nativos passando** em `uv run pytest -q` — cobrindo API, paginação, OGC `/ogc`, GeoParquet 1.1, pool DuckDB, NLP offline (5.571 municípios IBGE), auditoria HMAC, integridade das 27 UFs × 7 camadas federais (`test_assessment_v2.py`), os 5 pacotes YAML regulatórios + TRACES NT + Dossiê 1-Clique + prova forense *Zero-Data-Egress* (`test_rules_dossier_cli.py`), prova internacional UN DPGA Colômbia (`test_dpg_international.py`), integração ponta a ponta (`test_c1v2_integration.py`) e DOM de exportação — somados a **2 testes opt-in** validados: **SeaweedFS 4.58 real** e **PyQGIS 4.4.1 / GDAL 3.13.3**.
- **Prova forense *Zero-Data-Egress* (`claraterra_local`):** `test_cli_zero_data_egress_http_range_network_isolation` inspeciona todas as requisições HTTP geradas pelo CLI em execução contra snapshots remotos via **HTTP `206` Range GETs** e comprova **0 bytes de carteira e 0 CPFs transmitidos**, emitindo `dossier.json`, `dossier.html` autocontido e `privacy_receipt.json` com selo SHA-256.
- **Exportador Estrito EUDR TRACES NT validado por testes:** reprojeção automática para **`EPSG:4326`**, anéis fechados e orientação **RFC 7946** sem auto-interseção, precisão **`≥ 6` casas decimais**, regra automática `Polygon`/`MultiPolygon` (`> 4 ha`) vs. `Point`/`Polygon` (`≤ 4 ha`), propriedade numérica `Area` (`float`), `ProducerCountry` e **chunking automático** sob o teto de **`25 MB`** (`26.214.400 bytes`).
- **Leitura parcial em SeaweedFS 4.58 real e validação em PyQGIS 4.4.1 / GDAL 3.13.3:**
  - Contra `chrislusf/seaweedfs:4.58` real, observamos **18 respostas HTTP `206 Partial Content`** por consulta seletiva, lendo apenas **110.778 de 3.350.714 bytes (`3,31%` do objeto)** tanto anônimo quanto autenticado (`CAR_S3_AUTH=env`).
  - Bytes reais de `/api/v1/export?format=geoparquet` abriram diretamente em `QgsVectorLayer(..., "ogr")` (**QGIS 4.4.1-Auckland + GDAL 3.13.3 + `libgdal-arrow-parquet`**), reconhecendo **EPSG:4674**, geometrias válidas no GEOS, filtros e interseção espacial *(nota honesta: validação local de arquivo, sem certificação formal OGC TEAM Engine ainda; build Docker limpo pausado na etapa 8/8 por bloqueio HTTP 403/Cloudflare 1010 na origem da extensão `spatial`, com fechamento previsto na Fase 2)*.
- **Benchmark local reproduzível (`data/benchmarks/benchmark_results.json`, 20/12/2026):** paridade de JSON canônico comprovada entre o motor e SQL direto sobre MG (1,17M), MT (217k) e DF (21k): MG **104,53 ms** (vs. **94,63 ms** SQL); ponto em polígono MT **38,75 ms** (vs. **53,01 ms**); lote de 50 imóveis em 3 UFs **374,27 ms** (vs. **383,94 ms**); 40 consultas concorrentes × 8 workers caindo de **1.035,54 ms** (frio) para **36,58 ms** (cache LRU aquecido; **0,72 ms**/consulta).
- **Prova Internacional Real (Colômbia · `docs/dpg_international_proof.md`):** ingestão direta das APIs oficiais da ANT e PNN (`CC BY-SA 4.0`, `52,54 MiB`), cruzando **9.260 UAFs × 1.941 RUNAP × 989 Resguardos** em **`4,15 s`** (`75,7 ms` p50 em consulta individual `EPSG:6933` em Leticia), validada automaticamente em `test_dpg_international.py`.

### Identificação da Equipe e Disponibilidade (Preenchimento Obrigatório pelo Proponente)

> `[PREENCHER PELO PROPONENTE — Equipe e Governança:]`
> - **Nome(s) e Papéis na Equipe:** `[PREENCHER: nome completo, função técnica/produto e papel na aceleração]`
> - **Formação Acadêmica:** `[PREENCHER: graduação/pós-graduação relevante]`
> - **Experiência Comprovável:** `[PREENCHER: anos de experiência e entregas anteriores em engenharia de dados, geoprocessamento, APIs públicas ou sistemas críticos]`
> - **Disponibilidade para a Fase 2 (Aceleração):** `[PREENCHER: confirmar disponibilidade ≥ 60% de dedicação ou carga horária exigida no Edital nº 299/2026]`
> - **Repositório Público (GitHub):** **`https://github.com/urielcontardi/claraterra`** (`GPL-3.0-or-later`)

---

## Critério 3 — Criatividade e Inovação (Peso 1)

A inovação do **Claraterra** não está em repaginar telas, mas em **combinar cinco quebras de paradigma no mesmo motor aberto e auditável**:

1. **Cloud-Native Geospatial sobre o SeaweedFS S3 oficial:** combina **GeoParquet 1.1 colunar (ZSTD)**, índices espaciais BBOX/Morton e **DuckDB Spatial com HTTP `206` Range GETs** (apenas **3,31% do objeto** lido no ensaio real em SeaweedFS 4.58), eliminando a necessidade de bancos monolíticos caros para servir recortes públicos.
2. **Moat Arquitetural *Zero-Data-Egress* (LGPD + Sigilo Bancário LC 105/2001):** enquanto plataformas proprietárias exigem que bancos e cooperativas subam suas carteiras de clientes e CPFs para nuvens de terceiros, o **`claraterra_local`** inverte o fluxo: busca apenas os *byte ranges* públicos necessários via HTTP `206` e executa o cruzamento (inclusive `--mte-csv` da Lista Suja do MTE) **100% na infraestrutura local do cliente**, com **0 bytes de carteira e 0 CPFs saindo da rede**, certificado por `privacy_receipt.json` SHA-256.
3. **Motor Declarativo `Rule-as-Code` (YAML + SHA-256) com Camada 7 `OpenASV-SINAFLOR` *Do No Harm*:** separa completamente a lógica normativa do código do motor. Alterações regulatórias do CMN, da União Europeia ou de outro país tropical exigem apenas versionar um YAML auditado por SHA-256 — já incorporando a distinção geométrica *Impedimento Material vs. Border-Sliver* (`< 0,5 ha` e `< 1,0%`), a reconciliação neutra de **127.504** imóveis com ASV federal publicada (sem rótulos acusatórios) e o **Manifesto de Monitoramento Contínuo** (`> 300 ha` · CMN 5.267/2025 via STAC Sentinel-2 / INPE DETER, arquitetura soberana pós-encerramento do NICFI/PlanetScope gratuito em 2025).
4. **Dossiê Auditável 1-Clique + Exportador Estrito TRACES NT + Modo Bônus Verde Nível 1:** em uma única operação, produz relatório executivo JSON/HTML autocontido com trilha criptográfica de regras e snapshots, arquivo GeoJSON pronto para submissão no sistema europeu **TRACES NT** e sinalização transparente de elegibilidade Nível 1 para **Agro Brasil + Sustentável (MAPA/Serpro)**.
5. **Busca em Português Natural 100% Offline, Determinística e Auditável:** interpretador sobre os **5.571 municípios do IBGE** (`ibge_municipios.tsv`) com **zero LLM pago e zero risco de alucinação**, traduzindo perguntas em linguagem natural para filtros estruturados e **SQL auditável** ao lado do mapa.

---

## Critério 4 — Potencial de Escala (Peso 1)

O **Claraterra** foi projetado para escalar simultaneamente **no Brasil inteiro (27 UFs + cauda longa do agro)** e **globalmente como Bem Público Digital (UN DPGA)**:

- **Escala Nacional Ultraleve e Concorrência Linear:** todos os **8.453.552 imóveis das 27 UFs** cabem em **3,40 GiB** (`enriched/`) e o cruzamento nacional completo das **7 camadas federais** ocupa apenas **`266,41 MiB`** (`assessment_v2/`), viabilizando snapshots imutáveis com rollback instantâneo sem downtime. O pool configurável de conexões DuckDB (sem lock global em SQL) + cache LRU reduziu 40 consultas concorrentes de **1.035,54 ms para 36,58 ms** (`0,72 ms`/req), enquanto a consulta pontual no sidecar nacional responde em **`< 37 ms`**.
- **Escala de Mercado na Cauda Longa Excluída:** enquanto plataformas proprietárias (*Agrotools, Niceplanet, Serasa, Audsat*) atendem grandes bancos e tradings em contratos enterprise, a arquitetura open-source de baixíssimo custo destrava a **cauda longa produtiva brasileira** — **mais de 1.100 cooperativas agropecuárias**, **mais de 700 cooperativas de crédito** e milhares de PMEs exportadoras de café, cacau, soja, madeira e pecuária pressionadas simultaneamente por **D-20 EUDR (`30/06/2027`)** e **D-21 CMN 5.303 (`01/07/2027`)**.
- **Prova Real de Escala Global — UN DPGA (Colômbia · 0 Linhas de Código Alteradas):** para comprovar que o **Claraterra** não é um projeto acoplado apenas ao Brasil, executamos o **exato mesmo motor (`DuckDBPool` + GeoParquet 1.1 + `EPSG:6933` + YAML)** sobre dados públicos oficiais da **República da Colômbia** (`CC BY-SA 4.0`, `52,54 MiB` total): **9.260 Unidades Agrícolas Familiares (ANT · 24.085.079,72 ha · 25 departamentos)** cruzadas contra **1.941 áreas protegidas (RUNAP/PNN)** e **989 Resguardos Indígenas (ANT)** em **`4,15 s`** (`75,7 ms`/parcela individual em Leticia), classificando **`6.551` parcelas elegíveis (`70,75%`)**, salvando **`518` parcelas familiares (`5,59%`)** de bloqueio cego por *sliver* de borda e apontando **`2.191` impedimentos materiais (`23,66%`)**. A matriz completa dos **9 indicadores do padrão UN DPGA** está documentada em [`docs/dpg_international_proof.md`](../docs/dpg_international_proof.md), preparando o protocolo formal no **Digital Public Goods Registry** na Fase 2 com impacto direto para países tropicais da América Latina, África e Sudeste Asiático.

---

## Critério 5 — Viabilidade Financeira (Peso 1)

O **Claraterra** alia **TCO governamental mínimo** a um **modelo de negócios estilo Red Hat** 100% compatível com a **Cláusula 12 (§§12.1 e 12.5)** do Edital Enap nº 299/2026 (PI 100% do autor, Termo de Cessão de Uso gratuito opcional ao poder público), com o **Briefing Oficial (diretriz de código aberto / DPG)** e com a licença **`GPL-3.0-or-later`** — sem contradição entre código aberto e sustentabilidade comercial, e sem depender de compromisso de contratação pública:

- **TCO Piloto Governo transparente ([`tco.md`](tco.md)):** para um piloto institucional completo em 12 meses (1 instância 4 vCPU / 16 GiB **sem GPU**, 200 GB-mês S3 + backup, 100 GB/mês egress, observabilidade LGPD v2, 48 h implantação + 16 h/mês operação + reserva de 10%), o custo de referência no **Ano 1 é de `R$ 49.500`** (`R$ 45.000` subtotal + `R$ 4.500` reserva), caindo para **`R$ 37.800/ano`** em regime recorrente. **Zero custo variável de IA** (NLP 100% determinístico offline) e **zero vendor lock-in** (roda em Dataprev, Serpro, OEMA on-premises ou qualquer nuvem S3).
- **Sustentabilidade Pós-Aceleração — Modelo Estilo Red Hat (Alinhado à Cláusula 12 e ao Briefing Oficial DPG):**
  1. **Camada Pública DPG (`R$ 0` · `GPL-3.0-or-later`):** o núcleo completo (motor GeoParquet/DuckDB, `Rule-as-Code`, `OpenASV-SINAFLOR`, TRACES NT, CLI *Zero-Data-Egress*, NLP offline e painel de gargalos) permanece 100% gratuito e aberto para MGI, SFB, OEMAs, pesquisadores e países tropicais (aderente à Cláusula 12 §§12.1 e 12.5 e ao padrão UN DPGA).
  2. **Dossiê Expresso via PIX (`R$ 149 – R$ 199` por imóvel/operação):** conveniência 1-clique hospedada para produtores, técnicos de campo, despachantes rurais e pequenos exportadores precisando de dossiê CMN 5.193/5.267/5.303 + `OpenASV-SINAFLOR` + GeoJSON validado **TRACES NT** + encaminhamento **Modo Bônus Verde → Serpro AB+S**.
  3. **Managed Service Cooperativas (`R$ 1.500 – R$ 6.000/mês`):** operação gerenciada com snapshots atualizados, monitoramento de carteiras em lote, suporte dedicado ao CLI *Zero-Data-Egress* (`--mte-csv`), SLA e painéis de governança para as **> 1.100 cooperativas agropecuárias** e **> 700 cooperativas de crédito** brasileiras.
  4. **ACT / CPSI com OEMAs Estaduais (2º semestre/2027):** acordos de cooperação técnica e contratos públicos de solução inovadora (Marco Legal das Startups — LC 182/2021) para espelho GeoParquet paralelo, integração de bases estaduais de ASV/embargo e handoff Nível 1 ao **Serpro AB+S**.
- **Unit Economics B2B Realistas ([`tco.md`](tco.md)):**
  - **Margem de infraestrutura cloud-native:** **~90%** (custo computacional por consulta em frações de centavo sobre `3,40 GiB` + `266,41 MiB`);
  - **Margem operacional projetada consolidada** (incluindo suporte técnico, curadoria regulatória, atualização de camadas e aquisição comercial): **55% a 65%**;
  - **Ponto de equilíbrio (*breakeven*):** alcançado com apenas **14 cooperativas** em Managed Service (ticket médio conservador de `R$ 3.000/mês`), validável ainda durante os 90 dias de aceleração graças à pressão regulatória imediata de **D-20 EUDR** e **D-21 CMN 5.303**.

---

## Plano de Validação nos 90 Dias de Fase 2 (`08/03/2027` a `10/06/2027`)

Chegar ao **Demoday (`10/06/2027` — 20 dias antes da EUDR PME e 21 dias antes da CMN 5.303 `> 4–15 MF`)** com quatro entregas verificáveis:

1. **Tração Comercial (3 a 5 Pilotos em Cooperativas):** rodar triagem de carteiras reais de café, cacau e crédito rural com `claraterra_local` (`--mte-csv`), exportação **TRACES NT** e mensuração real de falsos positivos evitados pelo filtro *border-sliver*, convertendo os primeiros contratos de Managed Service / Dossiê Expresso PIX.
2. **Articulação Pública (1 ACT com OEMA + Alinhamento MGI/SFB/Serpro AB+S):** formalizar piloto somente-leitura com espelho GeoParquet em `SeaweedFS S3` paralelo ao `dsp-*`, medindo paridade e redução real de egress no mesmo snapshot oficial e validando o handoff Nível 1 para o **Agro Brasil + Sustentável (Serpro)**.
3. **Engenharia & Conformidade (`DuckDB-WASM` + `OGC TEAM Engine` + Docker limpo):** embarcar **`DuckDB-WASM`** no navegador para validação *client-side* sem egresso, concluir o build Docker limpo em ambiente com acesso oficial às extensões DuckDB assinadas e publicar o relatório da suíte **OGC TEAM Engine** + consumo HTTP no QGIS.
4. **Diplomacia & Escala Global (Protocolo Formal UN DPGA):** consolidar a matriz dos **9 indicadores UN DPGA** com guia trilíngue (PT/ES/EN) e validação técnica da prova Colômbia, protocolando a candidatura oficial do **Claraterra** no **Digital Public Goods Registry (UN DPGA)** antes do Demoday.

---

*Referências técnicas auditáveis no pacote de submissão: [`tco.md`](tco.md) · [`auditoria_dsp_vs_claraterra.md`](auditoria_dsp_vs_claraterra.md) · [`ficha_evidencias_e_pendencias.md`](ficha_evidencias_e_pendencias.md) · [`fontes_e_checklist.md`](fontes_e_checklist.md) · [`roteiro_video_pitch.md`](roteiro_video_pitch.md) · [`roteiro_video_prototipo.md`](roteiro_video_prototipo.md).*
