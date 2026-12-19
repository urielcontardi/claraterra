# Auditoria Técnica Comparativa: Conecta Gov.br (SICAR) vs. RER-DSP Oficial (dez/2026) vs. CAR-ZeroLoad

**Documento de Suporte para Defesa em Banca — Edital 7.4 (InovaCAR · Ciclo 1 · Desafio 3)**  
**Data da Auditoria:** 19 de dezembro de 2026  
**Escopo Inspecionado (Fontes Primárias):**
- Organização oficial [`Rural-Environmental-Registry`](https://github.com/Rural-Environmental-Registry) no GitHub:
  - `dsp-backend` (`main@69b803e` / `develop@ddb2373`, push em 17/12/2026)
  - `dsp-job-geo-file-generation` (`main@3675eb9` / `develop@ceee86b`, push em 17/12/2026)
  - `dsp-core` (`main@5a47e80` / `develop@d4ce0ce`, push em 17/12/2026)
  - `dsp-docs` (`main@65d3941`, push em 10/12/2026)
  - `dsp-job-data-migration` (`main`, push em 17/12/2026) e `geo-dataset-readiness` (v0.0.1)
- Catálogo oficial de APIs Governamentais do **Conecta Gov.br** (`gov.br/conecta/catalogo/sistemas/ambiental`) e especificações **OpenAPI 3.0.1 (Swagger YAML)** oficiais das 4 APIs do SICAR no API Gateway do SERPRO (`apigateway.conectagov.estaleiro.serpro.gov.br`).
- Base de código do protótipo **CAR-ZeroLoad** (`sicar-datahub`).

---

> [!IMPORTANT]
> **Alerta Estratégico de Calibração para a Banca (Achado Crítico de Auditoria):**  
> Embora diagramas mais antigos em `dsp-docs` (`docs/pt-br/architecture/overview.md`) e nos `README.md` de `dsp-backend` e `dsp-job-geo-file-generation` ainda mencionem *"CSV pré-gerado"*, a auditoria direta do código Java em `main` (dez/2026) comprova que **o `dsp-job-geo-file-generation` JÁ pré-gera tanto CSV quanto GeoPackage (`.gpkg`) no SeaweedFS S3** (via `CsvGeoFileExporter.java` e `GpkgGeoFileExporter.java`, usando `mil.nga.geopackage:6.6.5`).  
> **Nunca afirmar na banca que o RER-DSP gera "apenas CSV".** A tese vencedora — 100% factual e irrefutável perante engenheiros do MGI/Dataprev/SFB — é reconhecer o avanço do `CSV + GPKG` no S3 e demonstrar, com evidências de código, que **o RER-DSP entrega arquivos territoriais monolíticos (estado/município inteiro), mantém dependência de WFS em toda busca/download, carrega arquivos inteiros em heap JVM (`byte[]`), usa `boundary_box` + `Collections.shuffle()` no clique por coordenada e não oferece consultas granulares pré-filtradas, OGC API - Features, formatos Cloud-Native (GeoParquet/HTTP Range), verificação ESG/GeoID em lote nem inteligência analítica.**

---

## 1. Tabela Comparativa Blindada: Conecta Gov.br (SICAR) vs. RER-DSP Oficial vs. CAR-ZeroLoad

| Dimensão Técnica / Governança | Conecta Gov.br — APIs do SICAR (SERPRO / MGI / Dataprev) | RER-DSP Oficial (`Rural-Environmental-Registry/dsp-*`, dez/2026) | **CAR-ZeroLoad** (Módulo Plug-and-Play GPL-3.0) |
| :--- | :--- | :--- | :--- |
| **Propósito Principal** | Interoperabilidade **G2G transacional** (consulta pontual 1-a-1 de cadastro, demonstrativo, temas e CPF/CNPJ). | Portal público de consulta em mapa (WMS) e download de **arquivos territoriais fechados** (nível 2/estado e nível 3/município). | **Motor Cloud-Native Geospatial + API granular + OGC API + Inteligência ESG/ISO 19157/Observabilidade** plugável ao RER-DSP. |
| **Público-Alvo & Acesso** | **Restrito a órgãos públicos** (Administração Pública Federal, Estadual, Municipal e demais Poderes). Vetado a cidadãos, pesquisadores independentes, ONGs, bancos privados, cooperativas e exportadores. | **Público geral** (aberto via navegador e API REST sem autenticação obrigatória). | **Público geral, pesquisadores, gestores públicos (MGI/SFB/estados) e mercado de crédito verde/EUDR** (aberto, auditável e LGPD-safe). |
| **Burocracia de Onboarding** | **Alta:** adesão institucional ao Conecta Gov.br, **cadastro prévio de IPs para liberação de firewall no SERPRO**, credenciais OAuth2/JWT em homologação e produção. | **Baixa** para usuário final (portal web); implantação exige 2 bancos PostGIS + 2 GeoServers + SeaweedFS + Nginx + 2 jobs Spring Batch. | **Mínima:** API aberta pronta para consumo imediato (QGIS, Python, REST, OGC) e container único Docker acoplável ao mesmo SeaweedFS do `dsp-core`. |
| **Granularidade de Consulta** | **Apenas unitária por chave exata:** `GET /{codigoImovel}` ou `GET /{cpfCnpj}`. Sem filtro espacial, territorial, de porte ou status. | **Apenas hierarquia territorial fixa** (`level2`, `level3`, `theme`) ou 1 `aoiId` por vez. Sem filtro por status (`AT/PE/SU/CA`), `m_fiscal`, condição, tipo, BBOX livre ou data. | **Multidimensional pré-download:** `uf`, `municipio`, `cod_imovel`, `geoid`, `status_imovel`, `condicao`, `tipo_imovel`, `min/max_area`, `min/max_mf`, `updated_since`, `esg_grade`, `has_overlap`, `bbox`, `lat/lon`. |
| **Formatos de Saída** | JSON proprietário com geometria em **WKT** (`MULTIPOLYGON(...)`) como string (em `api-sicar-demonstrativo`, o exemplo nem inclui o prefixo `MULTIPOLYGON`). | **CSV** (com geometria WKT) e **GeoPackage (`.gpkg`)** (SQLite monolítico, 1 tema por arquivo). ZIP de 1 AOI via WFS. **Sem GeoParquet, sem GeoJSON paginado.** | **GeoParquet 1.1** (ZSTD + ordenação espacial Morton), **GeoJSON** (RFC 7946 / OGC API) e **CSV** — sempre **pré-filtrados** no servidor. |
| **Padrões Geoespaciais / OGC** | **Nenhum padrão OGC** (REST JSON customizado; não conecta nativamente em QGIS). | **OGC legado:** WMS e WFS 2.0.0 via GeoServer (`geoserver-exhibition` e `geoserver-download`). **Sem OGC API - Features.** | **OGC API - Features 1.0 Core** (`/ogc`, `/ogc/conformance`, `/ogc/collections/imoveis/items`), GeoParquet 1.1, **e-PING**, consumo nativo em QGIS 3.x+. |
| **Motor de Armazenamento e Consulta** | API Gateway SERPRO → backend legado SICAR/Dataprev. | 2 instâncias PostgreSQL/PostGIS (`dsp-db` + `dsp-geoserver-db`) + 2 GeoServers JVM + SeaweedFS S3 (armazenamento de arquivos estáticos). | **Zero-Server sobre Object Storage S3 (SeaweedFS):** arquivos GeoParquet particionados por UF (`uf=XX/`) com Row Group BBOX pruning lidos em ms via **DuckDB Spatial**. |
| **Dependência de GeoServer WFS nos Downloads** | Não usa GeoServer (consome serviço interno SICAR). | **Permanece dependente do WFS:** `DownloadService.downloadFile()` chama `geoServerWfsClient.countFeatures()` **mesmo quando o arquivo está no S3**; `search()` dispara 2 chamadas WFS por tema; `features-bundle` é 100% WFS. | **Zero dependência de GeoServer WFS em runtime.** Consultas, recortes e exportações leem diretamente do GeoParquet (S3/disco) com redução de **99,80% a 99,9986%** na banda. |
| **Uso de Memória / Escalabilidade de Download** | Payloads unitários pequenos (1 imóvel), mas exige N chamadas sequenciais para carteiras. | **`ResponseEntity<byte[]>` em RAM:** `PreGeneratedGeoFileService.fetch()` carrega todo o arquivo S3 em `byte[]` no heap JVM; `CsvGeoFileExporter` monta o CSV estadual inteiro em `StringBuilder` na RAM. | **Leitura colunar e espacial com predicate pushdown:** retorna apenas as feições e colunas filtradas (KB em vez de GB); 40 reqs concorrentes em 801 ms sobre 8,45M imóveis. |
| **Precisão Espacial (Point-in-Polygon)** | Inexistente (não há consulta por coordenada `lat/lon`). | **Aproximada e não-determinística:** `dsp-db` não guarda polígonos; `getDetailsByCoordinates` testa `ST_Contains(a.boundary_box, point)` e escolhe via **`Collections.shuffle()`** em caso de múltiplos matches. | **Point-in-Polygon geométrico real** sobre o polígono exato via DuckDB Spatial (com pruning prévio por BBOX/Morton), determinístico e sub-100 ms. |
| **Consultas em Lote (Batch)** | **Não suporta** (apenas 1 código ou 1 CPF/CNPJ por requisição). | **Não suporta** (`getDeatilsByIdentifier/{identifier}` é estritamente 1-a-1). | **Nativo:** `POST /api/v1/esg-check/batch` valida até **500 imóveis/requisição** (por `cod_imovel` ou Passaporte GeoID) em ~240 ms. |
| **Privacidade & LGPD (Lei nº 13.709/2018)** | **Expõe PII** (`cpfCadastrante`, `nomeCadastrante` em `api-sicar-imovel`; consulta por CPF em `api-sicar-cpfcnpj`), exigindo acesso fechado. | Dados públicos sem CPF na camada `dsp`, mas sem mecanismo de verificação anônima para crédito rural nem middleware de trilha LGPD explícita. | **Privacy-by-Design:** zero PII (`X-LGPD-Personal-Data: none`), **Passaporte GeoID** (SHA-256 determinístico da geometria — padrão ONU/FAO + AgStack) e trilha de auditoria anonimizada em JSONL. |
| **Qualidade de Dados (ISO 19157)** | Não fornece score de qualidade. | Ausente no `dsp-backend` (existe apenas o plugin desktop experimental `geo-dataset-readiness` v0.0.1 para QGIS validar `.gpkg`/`.gdb` estáticos). | **Score ISO 19157 (0–100) em runtime** por imóvel e por UF/município, alinhado às 4 categorias da Nota Técnica SICAR AD / `geo-dataset-readiness`. |
| **Detecção de Sobreposições** | Apenas campos numéricos declaratórios de sobreposição com TI/UC/Embargos em `api-sicar-demonstrativo` (1 imóvel por vez). | **Ausente** no `dsp-backend` (não calcula sobreposição imóvel×imóvel). | **Cálculo geométrico vetorizado (`STRtree`/GEOS)** já executado sobre **8,45M imóveis nas 27 UFs** (identificando 4,72M com sobreposição ≥1% e 2,35M conflitos críticos ≥25%). |
| **Inteligência ESG / Crédito Verde / EUDR** | Não possui classificação ESG nem identificador anônimo compatível com EUDR. | Apenas até `maxCards = 5` somatórios simples de área (`kpi_measure`). | **Prontidão ESG (A–D)**, Passaporte GeoID (EUDR-ready), **Clusterização K-Means (5 perfis territoriais)** e API bancária em lote. |
| **Observabilidade de Gestão (MGI/SFB)** | Logs de faturamento/auditoria de barramento (sem painel de gargalos do CAR). | Sem painel de funil de análise, *aging* da fila ou gargalos por porte (`≤ 4 MF` vs `> 4 MF`). | **Dashboard Gerencial em Linha do Tempo (`/api/v1/timeline`)**: funil de análise, *aging*, gargalos de agricultura familiar e evolução histórica de retificações. |
| **Busca em Linguagem Natural & Conhecimento** | Documentação técnica Swagger restrita; sem busca semântica. | Página estática `GET /config/about` (abas Markdown). Sem NL-to-SQL nem dicionário vivo. | **NL-to-Spatial-SQL auditável 100% offline** (`/api/v1/nl-query`, exibe o SQL DuckDB gerado; LLM local opcional via `CAR_LLM_URL`) + **Hub de Conhecimento Vivo** (`/api/v1/knowledge`). |
| **Licença & Compatibilidade** | Proprietário / Serviço estatal (SERPRO/Dataprev). | **GPL-3.0** (`Copyright © 2026 Government of Brazil — MGI`). | **GPL-3.0** (100% compatível para incorporação direta na organização `Rural-Environmental-Registry`). |

---

## 2. Evidências Concretas da Auditoria do Código-Fonte (`Rural-Environmental-Registry`)

A organização oficial `Rural-Environmental-Registry` no GitHub reúne **14 repositórios** ativos (atualizados até 17/12/2026): os 7 módulos do cadastro (`rer-core`, `rer-backend`, `rer-frontend`, `rer-authentication`, `rer-calc_engine`, `rer-gateway`, `rer-map_component`), o plugin QGIS experimental (`geo-dataset-readiness`) e os **6 repositórios da Data Sharing Platform (`dsp-*`)**: `dsp-core`, `dsp-backend`, `dsp-frontend`, `dsp-job-data-migration`, `dsp-job-geo-file-generation` e `dsp-docs`.

### 2.1. Inventário Real de Controllers e Endpoints do `dsp-backend` (`main@69b803e` / `develop@ddb2373`)

Stack confirmada em `build.gradle`: **Java 21**, **Spring Boot 3.4.2**, **JPA/Hibernate Spatial**, **AWS SDK v2 S3 (`2.29.0`, cliente síncrono)**, **springdoc-openapi (`2.8.4`)**. Context-path padrão: `/dsp-backend`.  
A API inteira resume-se a **6 controllers e 13 endpoints**:

| Controller / Interface (`br.car.dsp.*`) | Endpoints Reais | Função e Escopo |
| :--- | :--- | :--- |
| `AboutController` / `AboutApi` | `GET /config/about` | Retorna conteúdo Markdown das abas da página "Sobre". |
| `ConfigController` / `ConfigApi` | `GET /config/installation` | Retorna labels de hierarquia, telas e até 5 cards KPI (`installation-config.json`). |
| `MapController` / `MapApi` | `GET /map/getBaseMaps`<br>`GET /map/getLayers` | Retorna JSONs estáticos de mapas-base e grupos de camadas WMS. |
| `TerritoryController` / `TerritoryApi` | `GET /territory/options?level=&parentId=`<br>`GET /territory/boundary-box?level1Ids=&level2Ids=&level3Ids=` | Lista unidades administrativas L1/L2/L3 e retorna envelope retangular da seleção. |
| `TotalizerController` / `TotalizerApi` | `POST /totalizer/getTotalizers`<br>`GET /totalizer/getDeatilsByIdentifier/{identifier}` *(sic)*<br>`GET /totalizer/getDetailsByCoordinates?lat=&lng=` | Somatórios territoriais (`TotalizerFilterRequest`: apenas `level2Ids`, `level3Ids`) e ficha de 1 AOI por ID ou coordenada. |
| `DownloadController` / `DownloadApi` | `GET /downloads/themes`<br>`POST /downloads/search`<br>`GET /downloads/file?level2=&level3=&theme=&format=`<br>`GET /downloads/features-bundle?aoiId=&format=` | Catálogo de temas, checagem de disponibilidade e download de arquivo territorial (`csv`/`gpkg`) ou ZIP de 1 AOI. |

> **Nota de divergência documental encontrada:** `dsp-docs/docs/pt-br/modules/backend.md` ainda lista endpoints legados (`/geoServices/getRegions`, `/state/getAll`, `/state/getCitiesByUf`, `/state/getUfsByRegion`) que **já foram removidos** do código Java real e substituídos por `/territory/options`. Além disso, `TotalizerApi.java` preserva o typo histórico `getDeatilsByIdentifier` por retrocompatibilidade com o frontend.

---

### 2.2. Seis Limitações Arquiteturais Comprovadas no Código do `dsp-backend` e `dsp-job-geo-file-generation`

#### Achado 1 — O `dsp-backend` continua batendo no `GeoServer Download` (WFS) em TODA busca e em TODO download, mesmo quando o arquivo já existe no SeaweedFS S3
- **Arquivo:** `dsp-backend/src/main/java/br/car/dsp/service/DownloadService.java` (commit `fce2e73`: *"fix(download): tie availability and S3 serving to WFS feature count"*).
- **Evidência:**
  - Em `DownloadService.downloadFile(...)` (linhas 139–153), **antes** de consultar o SeaweedFS (`preGeneratedGeoFileService.fetch(...)`), o backend dispara obrigatoriamente `geoServerWfsClient.countFeatures(wfsBaseUrl, themeConfig.typeName(), cqlFilter)` contra o `geoserver-download` (`WFS 2.0.0 GetFeature&resultType=hits`).
  - Em `DownloadService.search(...)` (linhas 81–100), para **cada tema** configurado, o backend executa **duas consultas WFS síncronas** (`countFeatures` + `fetchLatestAttributeValue` com `sortBy=updated_at D&count=1`) contra o `geoserver-download`, além de um `HeadObject` no S3.
  - Em `DownloadService.downloadFeaturesBundle(aoiId, format)` (linhas 224–286), o download individual de um imóvel **nunca usa S3**: faz `countFeatures` + `downloadCsv`/`downloadGpkg` diretamente via WFS para cada tema e compacta tudo em ZIP na hora.

#### Achado 2 — Gargalo severo de `CQL_FILTER` em URL HTTP GET para temas vinculados (`aoi_linked`)
- **Arquivos:** `dsp-backend/src/main/java/br/car/dsp/service/DownloadTerritoryFilterBuilder.java` (linhas 763–779) e `GeoServerWfsClient.java` (linhas 597–620).
- **Evidência:** Para camadas temáticas vinculadas ao imóvel (`strategy: "aoi_linked"`, caso típico de APP, Reserva Legal e Vegetação Nativa), `buildAoiLinkedFilter` executa `areaOfInterestRepository.findIdsByTerritoryLevel2Id(level2)` (carregando todos os IDs do estado na JVM) e concatena uma string `field IN ('id1', 'id2', ...)` passada via **parâmetro `CQL_FILTER=` na URL de uma requisição HTTP GET** ao GeoServer. Enquanto o job batch resolveu isso com subquery SQL (`TerritoryFeatureFilterBuilder.java` no `dsp-job-geo-file-generation`), o backend em runtime ainda envia listas de IDs via GET — inviável na escala de estados como MG (1,17 milhão de imóveis) ou BA (>1 milhão).

#### Achado 3 — Carregamento integral em Heap JVM (`byte[]`), sem HTTP Streaming, sem Pre-Signed URL e sem Range Requests
- **Arquivos:** `DownloadApi.java` (linhas 79 e 87), `PreGeneratedGeoFileService.java` (linha 394), `FeaturesBundleZipBuilder.java` (linhas 11–22) e `CsvGeoFileExporter.java` (linhas 652–678 no `dsp-job-geo-file-generation`).
- **Evidência:**
  - `PreGeneratedGeoFileService.fetch(...)` usa `client.getObjectAsBytes(...).asByteArray()`, trazendo **100% do arquivo `.csv` ou `.gpkg` estadual para a memória RAM do `dsp-backend`** e retornando `ResponseEntity<byte[]>`.
  - `FeaturesBundleZipBuilder` monta o ZIP inteiro em `ByteArrayOutputStream` na memória.
  - No job batch, embora `GpkgGeoFileExporter.java` escreva em streaming para o disco (`/tmp/dsp-geo-files`, em lotes `BATCH_SIZE = 2500`), **`CsvGeoFileExporter.java` acumula o CSV estadual inteiro em um único `StringBuilder` na heap JVM** antes de converter para `byte[]` (`csv.toString().getBytes(StandardCharsets.UTF_8)`).

#### Achado 4 — Point-in-Polygon impreciso (retângulo envolvente `boundary_box`) e seleção aleatória (`Collections.shuffle`)
- **Arquivos:** `dsp-backend/src/main/java/br/car/dsp/repository/AreaOfInterestRepository.java` (linhas 462–482), `TotalizerService.java` (linhas 121–145) e `dsp-docs/docs/pt-br/architecture/overview.md`.
- **Evidência:** Por decisão de performance, o `dsp-db` não armazena polígonos completos (apenas `boundary_box` e `centroid_coordinates`). Logo, `GET /totalizer/getDetailsByCoordinates` executa `ST_Contains(a.boundary_box, ST_MakePoint(lng, lat))` — gerando falsos positivos em polígonos irregulares/côncavos. Pior: quando múltiplos retângulos envolventes cobrem o ponto clicado, `TotalizerService.java` (linhas 131–134) chama **`Collections.shuffle(shuffledIds)`**, tornando a resposta **não-determinística** (mesmo após o SQL ordenar por `area ASC`).

#### Achado 5 — Downloads monolíticos (CSV/GPKG) sem filtros analíticos pré-download e sem suporte a formatos Cloud-Native
- **Arquivos:** `DownloadSearchRequest.java`, `DownloadService.java` (`WFS_BACKED_FORMATS = Set.of("csv", "gpkg")`), `GpkgGeoFileExporter.java`, `S3ObjectKeyBuilder.java`.
- **Evidência:**
  - O layout do bucket SeaweedFS (`dsp-geo-files`) é `{format}/level-2/{slug}_{themeCode}.{ext}` e `{format}/level-3/{parentSlug}_{slug}_{themeCode}.{ext}`.
  - Não existe **nenhum filtro de atributo ou recorte espacial** (`status`, `m_fiscal`, `condicao`, `bbox`, `updated_since`, sobreposição). Um analista que precisa apenas de imóveis ativos `≤ 4 MF` em uma microbacia de MG precisa baixar arquivos estaduais/municipais inteiros em `.gpkg` (SQLite binário monolítico, sem leitura colunar/parcial eficiente via HTTP Range Requests) ou `.csv` (WKT textual sem compressão colunar).
  - Não existe suporte a **GeoParquet**, **ordenamento espacial Morton/Hilbert**, **OGC API - Features 1.0** ou consultas SQL/Arrow sobre o S3.

#### Achado 6 — Ausência de Inteligência Analítica, Qualidade ISO 19157 em Runtime e Privacidade/ESG em Lote
- **Arquivos:** `TotalizerService.java` (`DEFAULT_MAX_CARDS = 5`), `dsp-job-data-migration/.../KpiCalculationService.java`, `geo-dataset-readiness/README.md`.
- **Evidência:**
  - Os totalizadores do DSP limitam-se a contagem/soma de áreas em até 5 cards (`AREA_OF_INTEREST` + `THEME_1..4`).
  - O repositório oficial `geo-dataset-readiness` (v0.0.1, experimental) é um **plugin desktop QGIS** para validar manualmente bases de referência estáticas (`.gpkg`/`.gdb`) contra a ISO 19157:2013 no âmbito do SICAR AD — **não está integrado ao `dsp-backend`** nem calcula qualidade contínua por imóvel em API pública.
  - Não há detecção de sobreposição imóvel×imóvel, classificação ESG/crédito verde, Passaporte GeoID para EUDR, dashboard de gargalos em linha do tempo nem busca em linguagem natural.

---

### 2.3. Ponto de Extensão Oficial Descoberto no Código (Prova de Acoplamento Limpo)

A auditoria identificou **dois contratos oficiais** nos repositórios da organização que tornam a integração do **CAR-ZeroLoad** nativa e não-invasiva:
1. **Interface `GeoFileExporter.java` (`dsp-job-geo-file-generation`) + `GeoFileExporterRegistry.java`:**  
   A própria documentação oficial (`dsp-docs/docs/pt-br/modules/job-geo-file-generation/overview.md`) especifica:
   > *"Novo formato: implementar `GeoFileExporter` e declarar em `formats[]` do tema — chaves e endpoints do backend permanecem."*  
   O CAR-ZeroLoad pode materializar partições **GeoParquet 1.1 (ZSTD + Morton)** no **mesmo bucket SeaweedFS (`dsp-geo-files`)** disparado pelas mesmas flags de watermark (`requires_s3_file_regeneration`) já gravadas pelo `dsp-job-data-migration`.
2. **Gateway único Nginx (`dsp-core/config/Gateway/nginx/default.conf.template`):**  
   Todo tráfego HTTP do DSP entra pelo `dsp-gateway` (porta `8026` → `8080`). Basta adicionar dois blocos `location` (`/ogc/` e `/api/v1/`) apontando para o container `car-zeroload` na mesma rede `dsp_network`, lendo o mesmo `dsp-object-storage` (`http://dsp-object-storage:8333`) — sem alterar uma única linha de `dsp-backend`, `dsp-frontend` ou `dsp-db`.

---

## 3. Auditoria das APIs Oficiais do SICAR no Conecta Gov.br

Na categoria **Ambiental** do Catálogo de APIs Governamentais (`https://www.gov.br/conecta/catalogo/sistemas/ambiental`), sob responsabilidade da **Diretoria de Cadastro Ambiental Rural (DICAR/MGI — `dicar@gestao.gov.br`)** e operação tecnológica **SERPRO (API Gateway Estaleiro) / Dataprev (`docs.dataprev.gov.br`)**, existem exatamente **4 APIs do SICAR** (todas inspecionadas diretamente via seus arquivos OpenAPI 3.0.1 YAML oficiais):

| API no Conecta Gov.br | Versão / Data | Endpoint de Produção (SERPRO Estaleiro) | Entrada | Principais Campos de Saída | Expõe PII? | Impacto Estimado Conecta |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: |
| **SICAR - Imóvel**<br>(`sicar-imovel`) | `1.0`<br>13/11/2024 | `GET /api-sicar-imovel/v1/{codigoImovel}`<br>*(hom: `/api-sicar-imovel-hom/v1/`)* | `codigoImovel` (path, unitário) | `identificadorImovel`, `situacaoImovel`, `tipoImovel`, **`cpfCadastrante`**, **`nomeCadastrante`**, `nomeImovel`, `areaTotalImovel`, `quantidadeModulosFiscais`, `poligonoAreaImovel` (WKT), `identificacaoAnterior/Posterior`, `aderiuPra`. | **SIM** (`cpfCadastrante`, `nomeCadastrante`) | R$ 4,49 / chamada |
| **SICAR - Demonstrativo**<br>(`api-sicar-demonstrativo`) | `1.0.0`<br>10/09/2024 | `GET /api-sicar-demonstrativo/v1/{codigoImovel}`<br>*(hom: `/api-sicar-demonstrativo-hom/v1/`)* | `codigoImovel` (path, unitário) | `situacaoImovel` (`AT/PE/CA/SU`), `descricaoEtapaCadastro`, `areaTotalImovel`, `quantidadeModulosFiscais`, áreas de RL (averbada, proposta, passivo, recompor), APP, Uso Restrito, contadores de sobreposição (`TI`, `UC`, `AreasEmbargadas`), `poligonoAreaImovel`. | Não explícito (mas restrito a órgãos públicos) | R$ 12,61 / chamada |
| **SICAR - Tema**<br>(`sicar-tema`) | `1.0`<br>13/11/2024 | `GET /api-sicar-tema/v1/{codigoImovel}`<br>*(hom: `/api-sicar-tema-hom/v1/`)* | `codigoImovel` (path, unitário) | Array `results[]`: `tema` (ex.: Área Líquida do Imóvel), `identificadorImovel`, `areaTotalTema`, `poligonoAreaTema` (WKT `MULTIPOLYGON`). | Não explícito (restrito a órgãos públicos) | R$ 39,32 / chamada |
| **SICAR - Consulta CPF/CNPJ**<br>(`consulta-sicar-cpf-cnpj`) | `1.0.0`<br>10/09/2024 | `GET /api-sicar-cpfcnpj/v1/{cpfCnpj}`<br>*(hom: `/api-sicar-cpfcnpj-hom/v1/`)* | `cpfCnpj` (path, unitário) | Array `results[]`: `identificadorImovel`, `codigoImovel`, `indicadorAtivo` (`boolean`). | **SIM** (chave de busca é CPF/CNPJ) | — |

### Restrições Estruturais de Acesso e Uso Verificadas no Conecta Gov.br
1. **Barreira Institucional (G2G Exclusivo):** o campo *Público-Alvo* nas 4 fichas oficiais restringe o consumo a *"Órgãos e as entidades da administração pública federal direta, autárquica e fundacional e os demais Poderes da União"* (estendido a estados e municípios mediante adesão formal ao Conecta Gov.br). **Sociedade civil, academia, bancos privados, cooperativas, tradings e plataformas de rastreabilidade EUDR não têm acesso.**
2. **Barreira de Rede e Autenticação:** exige adesão formal no Gerenciador Conecta, **cadastramento prévio de endereços IP fixos do órgão consumidor para criação de regra de firewall no SERPRO**, além de obtenção de token OAuth2/JWT em `https://apigateway.conectagov.estaleiro.serpro.gov.br/oauth2/jwt-token`.
3. **Inadequação para Uso Analítico e Geoespacial:** os 4 Swaggers oferecem **exclusivamente consultas unitárias por identificador exato** (`/{codigoImovel}` ou `/{cpfCnpj}`). Não há busca por município, UF, BBOX, coordenada `lat/lon`, módulos fiscais, status, janela temporal, batch de carteira, OGC API - Features ou GeoParquet. Para analisar 10.000 imóveis de um município, um órgão precisaria saber os 10.000 códigos previamente e disparar 10.000 a 30.000 requisições HTTP sequenciais contra o gateway do SERPRO.

---

## 4. Arquitetura de Coexistência e Acoplamento (Três Camadas Complementares)

```mermaid
flowchart TB
  subgraph g2g ["1. Conecta Gov.br (G2G Restrito · PII)"]
    cg["SERPRO API Gateway<br/>OAuth2 + Firewall IP<br/>Imóvel · Demonstrativo · Tema · CPF/CNPJ"]
  end

  subgraph dsp ["2. RER-DSP Oficial (Portal Público · PostGIS + SeaweedFS)"]
    mig["dsp-job-data-migration<br/>Watermark Incremental"]
    geoDb[("dsp-geoserver-db<br/>PostGIS (geom completa)")]
    dspDb[("dsp-db<br/>Negócio + Flags S3")]
    jobGeo["dsp-job-geo-file-generation<br/>CSV + GPKG → S3"]
    s3[("SeaweedFS S3<br/>Bucket: dsp-geo-files")]
    gsEx["GeoServer Exhibition<br/>WMS Mapa"]
    be["dsp-backend (Java)<br/>Portal Web + KPIs"]
    gw["dsp-gateway (Nginx)<br/>Entrada Única"]
  end

  subgraph zl ["3. CAR-ZeroLoad (Plug-and-Play GPL-3.0 · Cloud-Native)"]
    gpJob["Worker GeoParquet 1.1 + Enrich<br/>ZSTD · Morton · STRtree · GeoID · ISO 19157"]
    duck["CAR-ZeroLoad API (FastAPI + DuckDB Spatial)<br/>/api/v1/* · /ogc (OGC API Features) · ESG Batch · Timeline · NL-to-SQL"]
  end

  mig --> dspDb
  mig --> geoDb
  geoDb --> gsEx
  geoDb --> jobGeo
  jobGeo -->|"csv/ e gpkg/"| s3
  geoDb --> gpJob
  gpJob -->|"geoparquet/uf=XX/"| s3
  s3 -->|"HTTP Range / Row Group Pruning"| duck
  dspDb --> be
  s3 --> be
  gw -->|"/dsp/ e /dsp-backend/"| be
  gw -->|"/geoserver-exhibition/"| gsEx
  gw -->|"/api/v1/ e /ogc/"| duck
```

---

## 5. Defesa Blindada em Banca: 5 Perguntas Difíceis (MGI / Dataprev / SFB) e Respostas Prontas

### Pergunta 1 (Engenheiro do RER-DSP / MGI)
> *"Nós já evoluímos o RER-DSP com SeaweedFS S3 e o `dsp-job-geo-file-generation` já pré-gera tanto CSV quanto GeoPackage (`.gpkg`) incrementalmente por watermark. O CAR-ZeroLoad não está duplicando o que o DSP já faz?"*

**Resposta Pronta:**  
> *"Excelente ponto — e nós auditamos diretamente os repositórios `dsp-backend`, `dsp-job-geo-file-generation` e `dsp-core` atualizados agora em dezembro de 2026. Reconhecemos o ótimo trabalho de engenharia já feito no `GpkgGeoFileExporter` com streaming em disco (`BATCH_SIZE = 2500`), preservação de `EPSG:4674` (SIRGAS 2000) e orquestração por watermark.*
> *O CAR-ZeroLoad **não substitui nem duplica** o RER-DSP — ele resolve exatamente os cinco gargalos que permanecem no código atual quando o DSP escala para o Brasil inteiro:*
> 1. *O S3 do DSP hoje entrega **arquivos territoriais fechados** (UF ou município inteiro, sem nenhum filtro de status, módulo fiscal, condição ou BBOX);*
> 2. *No `DownloadService.java`, mesmo quando o arquivo já existe no SeaweedFS, o backend ainda chama `geoServerWfsClient.countFeatures()` antes de ler o S3 — e no `PreGeneratedGeoFileService.fetch()` carrega o arquivo inteiro em `byte[]` na heap JVM, gerando risco de OOM em estados como MG (1,17M imóveis);*
> 3. *Na consulta por coordenada (`getDetailsByCoordinates`), o `dsp-db` testa `ST_Contains` contra o retângulo `boundary_box` e desempata com `Collections.shuffle()`, sem precisão poligonal;*
> 4. *O DSP ainda não expõe **OGC API - Features 1.0** nem formato **Cloud-Native (GeoParquet)** consultável com HTTP Range Requests;*
> 5. *Faltam a camada de **verificação ESG/GeoID em lote (LGPD-safe)**, qualidade **ISO 19157 em runtime**, detecção de sobreposição imóvel×imóvel e o painel gerencial de gargalos.*
> *Nosso módulo se acopla de forma limpa ao **mesmo SeaweedFS (`dsp-geo-files`)** e ao **mesmo gateway Nginx (`dsp-gateway`)** do `dsp-core`, potencializando o investimento público já feito no CAR DPG."*

---

### Pergunta 2 (Arquiteto da Dataprev / SGD — Conecta Gov.br)
> *"O Governo Federal já oferece 4 APIs oficiais do SICAR no Conecta Gov.br (Imóvel, Demonstrativo, Tema e CPF/CNPJ), com OAuth2, rastreabilidade e governança do MGI/SERPRO. Por que precisariamos de outra camada de API?"*

**Resposta Pronta:**  
> *"As APIs do Conecta Gov.br e o CAR-ZeroLoad atendem a **camadas completamente distintas e complementares** da Infraestrutura Nacional de Dados:*
> - *Auditamos os 4 Swaggers oficiais no Catálogo do Conecta (`api-sicar-imovel`, `api-sicar-demonstrativo`, `api-sicar-tema` e `api-sicar-cpfcnpj`). Elas são **APIs G2G transacionais de acesso restrito**: exigem adesão institucional de órgão público, liberação prévia de IP no firewall do SERPRO e autenticação OAuth2 — e precisam ser fechadas justamente porque trafegam **PII** (`cpfCadastrante`, `nomeCadastrante` e busca por CPF/CNPJ).*
> - *Além disso, todas as 4 APIs operam apenas em modo **point-lookup 1-a-1** (`GET /{codigoImovel}` ou `GET /{cpfCnpj}`). Elas não aceitam filtro por município, BBOX, coordenada `lat/lon`, agricultura familiar (`≤ 4 MF`), consulta em lote nem padrão OGC para QGIS.*
> - *Já o **Desafio 3 do InovaCAR** pede acesso **amplo, ágil, transparente, com requisitos burocráticos mínimos e baixo processamento operacional** para sociedade civil, pesquisadores, cooperativas, bancos de crédito verde, cadeias exportadoras (EUDR) e gestores estaduais. O CAR-ZeroLoad entrega exatamente essa camada pública de alta vazão e **zero PII**, preservando o Conecta Gov.br para transações governamentais sigilosas."*

---

### Pergunta 3 (Especialista Geoespacial / SFB)
> *"Por que adotar GeoParquet 1.1 + DuckDB Spatial + OGC API - Features em vez de simplesmente tunar PostGIS + GeoServer + GeoPackage? Como vocês garantem fidelidade geométrica em SIRGAS 2000 (`EPSG:4674`) e consistência com o banco oficial?"*

**Resposta Pronta:**  
> *"Porque o custo computacional e de rede muda de ordem de grandeza:*
> - *GeoPackage (`.gpkg`) é excelente para entrega offline no QGIS, mas é um arquivo SQLite monolítico: para filtrar 20 imóveis em Minas Gerais, o servidor precisa ler/entregar o arquivo estadual inteiro ou acionar o GeoServer WFS + PostGIS em tempo real. Com **GeoParquet 1.1** (compressão ZSTD + particionamento Hive por UF + ordenação espacial **Morton** + Row Groups de 4.096 feições com estatísticas de `bbox`), o DuckDB Spatial aplica **partition pruning + row-group BBOX pruning** diretamente sobre o SeaweedFS S3 via HTTP Range Requests.*
> - *Em nossos benchmarks reais sobre **100% do Brasil (8.453.552 imóveis nas 27 UFs, 3,40 GB totais em ZSTD vs. ~14,57 GB em GeoJSON WFS)**, uma consulta pontual em Minas Gerais caiu de **2,16 GB (30,6 min)** para **115,4 KB em 232,6 ms** (**-99,9947% de banda**, **7.905x mais rápido**), e um Point-in-Polygon real no Mato Grosso rodou em **61,5 ms**.*
> - *Quanto à fidelidade geodésica e consistência: preservamos o CRS oficial **SIRGAS 2000 (`EPSG:4674`)** nos metadados GeoParquet 1.1 (convertendo para `CRS84` apenas na serialização OGC API - Features 1.0, conforme norma OGC), e a atualização incremental acopla-se diretamente ao mecanismo de **watermark + `requires_s3_file_regeneration`** já existente no `dsp-job-data-migration` — regerando apenas a partição da UF modificada."*

---

### Pergunta 4 (Jurídico / Encarregado LGPD / Crédito Rural — BACEN / SFB)
> *"Vocês propõem um endpoint bancário de verificação ESG em lote (`/api/v1/esg-check/batch`) usando um 'Passaporte GeoID'. Isso não gera risco à LGPD nem cria um 'selo paralelo' que conflite com o demonstrativo oficial do SICAR?"*

**Resposta Pronta:**  
> *"Pelo contrário — o desenho foi pensado sob dois pilares rígidos: **privacidade por design (LGPD)** e **transparência sem substituição de ato administrativo**:*
> 1. ***Zero dados pessoais (Lei nº 13.709/2018):** o CAR-ZeroLoad nunca ingere, armazena ou trafega CPF, CNPJ, nome do proprietário ou endereço pessoal (header explícito `X-LGPD-Personal-Data: none` + log de auditoria com IP em hash SHA-256). O **Passaporte GeoID** segue o padrão internacional aberto da **ONU/FAO (`fao-geoid`) e Linux Foundation (`agstack/asset-registry`)**: é um hash SHA-256 determinístico derivado exclusivamente da geometria pública do perímetro do imóvel. Bancos, cooperativas e auditores da **EUDR** conseguem validar conformidade ambiental de até 500 propriedades por requisição sem jamais expor dados pessoais do produtor.*
> 2. ***Indicador analítico auditável, não substituto do demonstrativo legal:** a nota de prontidão ESG (A–D) e o score de qualidade ISO 19157 (0–100) são explicitamente identificados como indicadores técnicos de pré-triagem derivados da base pública oficial (status `AT/PE/SU/CA`, condição de análise e percentual real de sobreposição geométrica), exibindo todos os critérios de composição. Quando o banco ou órgão público precisa do demonstrativo com fé pública ou vínculo de CPF/PRA, ele segue utilizando o fluxo oficial do SICAR / Conecta Gov.br."*

---

### Pergunta 5 (Gestão de TI / Segurança / Sustentação — MGI / Dataprev)
> *"A stack oficial do RER-DSP é Java 21 / Spring Boot / PostgreSQL / Nginx. Introduzir um serviço Python / FastAPI / DuckDB com busca em Linguagem Natural não aumenta o custo de sustentação, cria risco de alucinação de IA ou dependência de APIs pagas?"*

**Resposta Pronta:**  
> *"Três garantias objetivas de engenharia e governança:*
> 1. ***Alinhamento de stack e licença na própria organização `Rural-Environmental-Registry`:** a organização já mantém Python oficialmente (`geo-dataset-readiness` e `dsp-core/scripts/apply_adopter_config.py`) e distribui tudo sob **GPL-3.0**. O CAR-ZeroLoad é 100% **GPL-3.0**, containerizado em Docker leve, stateless e desacoplado atrás do mesmo `dsp-gateway` (Nginx). Se for desativado, o restante do RER-DSP continua funcionando sem impacto. E, se o MGI preferir gerar o GeoParquet dentro do próprio Spring Batch Java, o contrato `GeoFileExporter.java` já permite plugar um `GeoParquetGeoFileExporter` mantendo o serviço de leitura stateless.*
> 2. ***Zero alucinação e zero custo obrigatório de IA externa:** nosso motor **NL-to-Spatial-SQL** (`/api/v1/nl-query`) opera **100% offline e de forma determinística** por padrão (sem chamar OpenAI/APIs pagas e sem risco de vazamento de dados). Mais importante: ele **nunca inventa números** — traduz a pergunta para uma consulta SQL DuckDB somente-leitura, executa sobre os dados reais e **exibe o SQL exato gerado ao usuário** para auditoria científica e jurídica. A conexão a um LLM open-weights local (`CAR_LLM_URL`, ex.: Ollama/vLLM on-premises) é estritamente opcional.*
> 3. ***Custo líquido negativo em infraestrutura:** ao retirar até **99,99%** do tráfego de downloads pesados e das consultas de contagem/filtro do GeoServer WFS e da heap JVM do `dsp-backend`, o serviço se paga reduzindo egress de rede, memória e réplicas necessárias no cluster do MGI/Dataprev."*

---

## 6. Recomendações Pontuais de Ajuste nos Textos de Submissão (Para Blindagem 100%)

Com base nesta auditoria, recomenda-se calibrar **uma única premissa** nos materiais textuais/falados da submissão (`README.md`, `respostas_inscricao.md` e roteiro de pitch) antes da banca final:
- **Evitar dizer:** *"Hoje, o job `dsp-job-geo-file-generation` pré-gera apenas CSV no S3..."*
- **Substituir por:** *"Hoje, o job `dsp-job-geo-file-generation` pré-gera arquivos territoriais fechados (CSV e GeoPackage) no SeaweedFS S3 por UF/município, mas sem filtragem granular pré-download, sem leitura Cloud-Native (GeoParquet/HTTP Range), mantendo chamadas obrigatórias ao `geoserver-download` (WFS) em toda busca/download (`DownloadService.java`) e carregamento integral em memória (`byte[]`)."*

Esse ajuste demonstra à banca do MGI/Dataprev/SFB um **domínio raro e atualizado do código real em produção** — transformando uma possível objeção técnica em demonstração imediata de maturidade de engenharia.
