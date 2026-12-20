# CAR-ZeroLoad e Ecossistema CAR DPG (`Rural-Environmental-Registry/dsp-*`)

**Nota técnica de submissão · Revisão 20/12/2026.**  
Esta nota delimita com precisão o que o ecossistema público oficial já entrega e onde o **CAR-ZeroLoad** atua como camada complementar (`read-only`) para o Desafio 3 do InovaCAR. A análise dos repositórios públicos do CAR DPG serve como referência técnica de integração — não implica afiliação, homologação ou medição da infraestrutura de produção do SICAR.

---

## 1. O que o Governo Já Entrega vs. Onde o CAR-ZeroLoad Complementa

| Dimensão | Ecossistema Oficial (`consulta.car.gov.br` / `dsp-*` / Conecta) | Camada Complementar **CAR-ZeroLoad** (`GPL-3.0-or-later`) |
|---|---|---|
| **Visualização individual** | O portal público (`consulta.car.gov.br`) já oferece visualização cartográfica WMS (polígonos amarelos), busca por código/município e demonstrativo 1-a-1. | Complementa com navegação fluida nacional (27 UFs · 8,45M imóveis), zoom satélite (`z14`), inspetor lateral com sobreposição e links diretos de auditoria ao portal oficial. |
| **Pacotes de dados abertos** | `dsp-job-geo-file-generation` publica pacotes estaduais (CSV/GPKG/Shapefile) em `SeaweedFS S3` (referência [`Rural-Environmental-Registry`](https://github.com/Rural-Environmental-Registry)). | Propõe estender a publicação com snapshots imutáveis em **GeoParquet 1.1 ZSTD** (`EPSG:4674`, 3,40 GiB para as 27 UFs), permitindo leitura parcial via **HTTP Range (`206`)** direto no SeaweedFS S3. |
| **Acesso programático e recortes multi-atributo** | Portal web sujeito a proteções anti-automação (WAF/CAPTCHA); APIs no [Catálogo Conecta — Ambiental](https://www.gov.br/conecta/catalogo/sistemas/ambiental) voltadas a integrações conveniadas; WFS exige filtragem posterior para consultas combinadas complexas. | **API aberta de leitura** (`/api/v1/imoveis`, `/api/v1/export`, `/ogc`) que aplica filtros cadastrais + espaciais (UF, IBGE, status, faixa de MF, período de atualização, BBOX e ponto-em-polígono) **antes** do download, sem alterar a base oficial. |
| **Consultas em lote e privacidade** | Consulta interativa individual não atende triagem rápida de carteiras com dezenas de códigos sem exposição de PII. | **Pré-triagem cadastral em lote** (`/api/v1/esg-check/*`) por código CAR ou `geoid`, sem campo de CPF/titular na resposta e com trilha `lgpd_audit_v2.jsonl` (HMAC-SHA-256 rotacionável). |
| **Interoperabilidade moderna** | GPKG/Shapefile estaduais e WFS tradicional. | **GeoParquet 1.1** validado em PyQGIS 4.4.1 / GDAL 3.13.3 (`EPSG:4674`) + rotas **OGC API Features (`/ogc`)** em CRS84 *(nota: sem certificação formal OGC CITE/TEAM Engine ainda)*. |
| **Acessibilidade não técnica** | Exige familiaridade com jargões do CAR, códigos e softwares GIS desktop. | **Busca em português natural 100% offline** (regras determinísticas + 5.571 municípios IBGE, zero LLM) exibindo **SQL auditável**, somada ao Hub de Conhecimento (Dicionário, Guias e FAQ). |
| **Cruzamento socioambiental (Piloto)** | Camadas de embargo, TIs e UCs residem em órgãos distintos (IBAMA, FUNAI, ICMBio). | Sidecar offline auditável (`CAR_ASSESSMENT_DIR`) testado no **piloto real de MT (9.943 imóveis × IBAMA/FUNAI/ICMBio em `EPSG:6933`)**, com proveniência SHA-256 e rótulos honestos de pré-triagem (`revisao_sugerida` / `consulta_indicativa`). |

---

## 2. Referências Públicas Auditadas

- **CAR DPG (`Rural-Environmental-Registry`, GPL-3.0):** [`dsp-core`](https://github.com/Rural-Environmental-Registry/dsp-core), [`dsp-backend`](https://github.com/Rural-Environmental-Registry/dsp-backend) e [`dsp-job-geo-file-generation`](https://github.com/Rural-Environmental-Registry/dsp-job-geo-file-generation).
- **APIs governamentais:** [Catálogo Conecta — Ambiental](https://www.gov.br/conecta/catalogo/sistemas/ambiental) e documentação oficial de WFS do GeoServer SICAR (MMA).
- **Limites mantidos com transparência:**
  - Não afirmamos que "mesmo para 1 fazenda o governo baixa 2,16 GB": o gargalo atacado pelo CAR-ZeroLoad é o acesso programático aberto, os recortes analíticos pré-filtrados, os lotes sem CPF e a leitura Cloud-Native sobre o S3.
  - O ensaio remoto de HTTP Range (`18` respostas `206`, `3,31%` do objeto) usou `chrislusf/seaweedfs:4.58` real sobre fixture sintética em laboratório — não o ambiente de produção do DSP.
  - O `geoid` geométrico é identificador auxiliar do polígono (não substitui matrícula nem garante anonimização jurídica por si só), e nenhum indicador do protótipo substitui certificação ISO, parecer oficial, conformidade EUDR ou concessão de crédito.

---

## 3. Proposta de Integração Piloto na Fase 2

Em ambiente autorizado junto ao MGI/SFB:
1. Estender o job de publicação para gerar um snapshot versionado em **GeoParquet 1.1 particionado por UF** no mesmo `SeaweedFS S3` (somente leitura pela API CAR-ZeroLoad, com credenciais de privilégio mínimo);
2. Mapear campos publicáveis e políticas de retenção da auditoria `lgpd_audit_v2.jsonl`;
3. Medir no **mesmo snapshot cadastral** a taxa real de Range GETs, latência, rollback, conformidade OGC (TEAM Engine) e build Docker limpo (pendente apenas do acesso liberado ao endpoint oficial da extensão DuckDB `spatial`).

*Ver detalhes técnicos em [`docs/backend-runtime.md`](../docs/backend-runtime.md), [`docs/benchmarks.md`](../docs/benchmarks.md) e [`ficha_evidencias_e_pendencias.md`](ficha_evidencias_e_pendencias.md).*
