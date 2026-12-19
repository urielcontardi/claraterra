# Plano de Execução — `CAR-ZeroLoad` (InovaCAR Ciclo 1 — Desafio 3)

**Objetivo:** Conquistar vaga entre as 15 aceleradas na Fase 1 (até R$ 50.000 por desempenho) e disputar o **1º lugar geral no Demoday** (+R$ 100.000, total até **R$ 150.000**).  
**Prazo final de submissão (Fase 1):** `22/01/2027` (Cronograma Atualizado em 08/12/2026).  
**Margem de segurança alvo:** tudo pronto e enviado até `18/01/2027` (4 dias de folga para revisões ou instabilidades no envio).

---

## 1. Por que `CAR-ZeroLoad` (Desafio 3) tem a maior probabilidade de vitória

| Critério do Edital | Peso | Desempate | Como o `CAR-ZeroLoad` busca nota 5/5 |
|---|---:|---:|---|
| **Aderência ao desafio** | **2** | **1º** | Ataca a lacuna real do código oficial do MGI/FBDS (`Rural-Environmental-Registry/dsp-*`, atualizado em 04/12/2026), onde downloads espaciais ainda sobrecarregam o `geoserver-download`. Cobre 100% do briefing do Desafio 3 (APIs granulares, filtros pré-download, ciência de dados/clusters, dashboard linha do tempo MGI/SFB, NL-SQL, Hub de Conhecimento, LGPD e e-PING). |
| **Capacidade de desenvolvimento** | **2** | **2º** | Protótipo **100% funcional** rodando sobre **~39 mil imóveis reais + histórico real** do GeoServer oficial do SICAR (DF + Amapá), com testes automatizados (`pytest`), Docker Compose compatível com `dsp-core` e benchmark real mensurável. |
| **Criatividade e inovação** | 1 | **3º** | Funde 3 padrões internacionais ainda ausentes no SICAR: (1) **Cloud-Native Geospatial Zero-Server** (GeoParquet + PMTiles + DuckDB no SeaweedFS S3), (2) **Passaporte GeoID anônimo** (padrão ONU/FAO + Linux Foundation AgStack para Crédito Verde/EUDR sem vazar dados pessoais) e (3) **OGC API Features** (padrão `@kartverket` Noruega). |
| **Potencial de escala** | 1 | — | Arquitetura particionada por UF/espaço direto em Object Storage S3 escala para os **+8 milhões de imóveis** do Brasil e é replicável em qualquer país que adote o CAR DPG (Colômbia, Peru, Indonésia, Congo). |
| **Viabilidade financeira** | 1 | — | 100% software livre (GPL-3.0, mesma licença do RER-DSP), zero licenças proprietárias, zero API paga obrigatória (NL-to-SQL roda offline/determinístico com LLM open-weights opcional) e reduz drasticamente custo de servidores/banda do governo. |

---

## 2. Arquitetura Técnica Alvo (Plug-and-Play no RER-DSP)

```mermaid
flowchart LR
  subgraph SICAR_DSP["Ecossistema Oficial RER-DSP (MGI / FBDS)"]
    gsDb[("geoserver-db (PostGIS dsp.*)")]
    wfs["GeoServer SICAR WFS"]
    s3[("SeaweedFS S3 (já existente no DSP)")]
  end

  subgraph ZEROLOAD["Módulo CAR-ZeroLoad (GPL-3.0)"]
    etl["1. ETL Cloud-Native\n(GeoParquet ZSTD + Spatial Sort + PMTiles)"]
    ml["2. Motor Inteligência\n(Sobreposição STRtree · ISO 19157 · GeoID · ESG · K-Means)"]
    api["3. API FastAPI + DuckDB Spatial\n(REST · OGC API Features · ESG Batch · Cache LRU/ETag · LGPD)"]
    nlp["4. NL-to-Spatial-SQL\n(Offline Auditável + LLM Plugável)"]
    ui["5. Portal Web Interativo\n(Mapa · Filtros · Linha do Tempo MGI/SFB · ESG · Hub Conhecimento)"]
  end

  gsDb --> etl
  wfs --> etl
  etl --> ml
  ml --> s3
  s3 -->|"HTTP Range Requests\n(Zero carga no GeoServer)"| api
  api --> nlp
  api --> ui
  api -->|"OGC API Features"| qgis["QGIS / Python / Bancos Crédito Verde / Fiscais"]
```

---

## 3. Cronograma de Execução em 6 Fases (19/12/2026 → 22/01/2027)

### Fase 1 — Ingestão Real e Lakehouse Cloud-Native (Dias 1–3 | 19–21/12)
- **Entregáveis:**
  - `src/sicar_datahub/etl/ingest_wfs.py`: ingestão paginada e resiliente do WFS oficial `https://geoserver.car.gov.br/geoserver/sicar/wfs`.
  - Base real completa de **2 UFs de biomas distintos**:
    - **DF (Cerrado — sede ENAP/MGI/SFB/Ibram-DF):** ~21.058 imóveis (`sicar_imoveis_df`) + ~7.042 registros históricos (`sicar_imoveis_historico_df`).
    - **AP (Amazônia Legal — prioridade climática Noruega/CAR DPG):** ~17.859 imóveis (`sicar_imoveis_ap`) + camada histórica (`sicar_imoveis_historico_ap`).
  - Materialização em **GeoParquet particionado por UF** (`data/lakehouse/imoveis/uf=DF/`, `uf=AP/`), com colunas `bbox` (`xmin, ymin, xmax, ymax`), centroide, geometria WKB, ordenação espacial (Hilbert/Z-order) e compressão ZSTD.
- **Critério de pronto:** ~39k imóveis reais + histórico convertidos em GeoParquet válido, redução de tamanho em disco comprovada vs GeoJSON/WFS bruto, consultas DuckDB Spatial rodando em `< 50 ms`.

### Fase 2 — Motor de Ciência de Dados, Passaporte GeoID e Qualidade ISO 19157 (Dias 4–6 | 22–24/12)
- **Entregáveis:**
  - `src/sicar_datahub/etl/enrich.py`:
    1. **Detecção Espacial Real de Sobreposições:** `shapely.STRtree` sobre os polígonos reais de cada UF calculando `overlap_count` e `overlap_pct` real entre imóveis vizinhos.
    2. **Passaporte GeoID (padrão ONU/FAO + AgStack):** hash SHA-256 determinístico da geometria canônica + metadados não-pessoais, permitindo verificação de conformidade EUDR/Crédito Verde sem expor dados sensíveis (LGPD).
    3. **Score de Qualidade Cadastral ISO 19157 (0–100):** alinhado às categorias do plugin oficial `geo-dataset-readiness` do MGI (validade topológica, completude de atributos, domínio de status/tipo, área > 0, ausência de sobreposição crítica).
    4. **Score de Prontidão ESG / Crédito Sustentável (A / B / C / D):** regra transparente e explicável (status `AT/PE/SU/CA`, condição de análise, sobreposição, atualidade cadastral, enquadramento agricultura familiar `≤ 4 MF`).
    5. **Clusterização Automática (K-Means / `scikit-learn`):** segmentação interpretável em 5 perfis territoriais reais (ex.: *Agricultura Familiar Regularizada*, *Pequenos Imóveis Parados na Fila*, *Médias/Grandes em Atualização*, *Risco de Sobreposição/Passivo*, *Assentamentos/PCTs*).
- **Critério de pronto:** tabela enriquecida salva em `data/enriched/`, estatísticas validadas sem `NaN` críticos e explicabilidade por imóvel garantida.

### Fase 3 — API de Alta Performance, OGC API Features e NL-to-Spatial-SQL (Dias 7–10 | 25–28/12)
- **Entregáveis:**
  - `src/sicar_datahub/engine/query.py`: DuckDB Spatial com **BBOX predicate pushdown**, cache LRU + cabeçalhos `ETag` / `Cache-Control` / `GZip`, e telemetria ao vivo de **bytes economizados** vs download estadual completo.
  - `src/sicar_datahub/api/routes_data.py`:
    - `GET /api/v1/imoveis` (filtros combinados: `uf`, `municipio`, `bbox`, `lat/lon`, `status`, `condicao`, `tipo`, `min_mf`, `max_mf`, `updated_since`, `esg_grade`, `cluster`, `has_overlap`).
    - `GET /api/v1/imoveis/{cod_imovel}` (raio-X completo + histórico real de retificações).
    - `GET /api/v1/export` (download pré-filtrado em **GeoJSON, GeoParquet ou CSV**).
    - `GET /api/v1/esg-check/{cod_imovel}` e `POST /api/v1/esg-check/batch` (verificação bancária/crédito verde com Passaporte GeoID + LGPD).
  - `src/sicar_datahub/api/routes_ogc.py`: **OGC API - Features 1.0** (`/ogc`, `/ogc/conformance`, `/ogc/collections`, `/ogc/collections/imoveis/items`) pronto para abrir no QGIS e alinhado ao padrão `@kartverket` / e-PING.
  - `src/sicar_datahub/engine/analytics.py`: agregações reais para o **Dashboard Linha do Tempo & Gargalos (MGI/SFB)** (funil de status/condição, série temporal de criações/atualizações/retificações históricas, *aging* médio por estágio e porte).
  - `src/sicar_datahub/engine/nlp.py`: tradutor **Linguagem Natural → SQL Espacial auditável** (funciona 100% offline/open-source, exibe a query SQL gerada + explicação normativa do Código Florestal/Dicionário, e suporta plug opcional para LLM open-weights).
  - `src/sicar_datahub/engine/knowledge.py`: **Hub de Conhecimento Vivo** (dicionário de dados auto-introspectivo com distribuições reais da base, guias QGIS/Python/API, leis e FAQ).
  - Middleware de **auditoria LGPD** (logs estruturados sem dados pessoais, headers de governança e rate limit configurável).
- **Critério de pronto:** OpenAPI/Swagger completo em `/docs`, todas as rotas respondendo em `< 100 ms`, validação OGC funcionando.

### Fase 4 — Portal Web Interativo de Nível Produção (Dias 11–16 | 29/12–03/01)
- **Entregáveis (`src/sicar_datahub/web/`):**
  - Design institucional limpo (inspirado no Padrão Digital de Governo Gov.br, acessível WCAG 2.2 AA) com **5 módulos integrados**:
    1. **Explorar & Filtrar no Mapa (Leaflet):** polígonos reais do SICAR coloridos por Status / Nota ESG / Cluster / Sobreposição, filtros pré-download combinados, clique no imóvel para ficha completa + GeoID, botões de exportação granular (GeoJSON/CSV/GeoParquet) e **contador em tempo real de banda economizada**.
    2. **Assistente em Linguagem Natural:** caixa de perguntas prontas + livre, resposta com tabela, SQL auditável expansível e botão *"Ver no Mapa"*.
    3. **Linha do Tempo & Gargalos (MGI/SFB):** gráficos interativos (Chart.js) de evolução anual/mensal, funil de regularização, *aging* da fila de análise, taxa de retificação histórica e gargalos ≤4 MF vs >4 MF.
    4. **Inteligência ESG & Clusters:** distribuição dos clusters K-Means, painel de qualidade ISO 19157, ranking de sobreposições reais e **Simulador de Verificação de Crédito Verde / GeoID** (individual e em lote).
    5. **Hub de Conhecimento & Benchmarks:** dicionário de dados vivo, comparativo visual dos benchmarks reais (WFS integral vs `CAR-ZeroLoad`), snippets copiáveis (QGIS, Python/DuckDB, `curl`) e legislação.
- **Critério de pronto:** fluxo ponta a ponta testado no navegador sem erros de console, carregamento instantâneo e visual impecável para gravação do vídeo de 3 min.

### Fase 5 — Benchmark Real, Testes, Docker & Empacotamento DPG (Dias 17–21 | 04–08/01)
- **Entregáveis:**
  - `scripts/run_benchmark.py`: benchmark reproduzível comparando:
    - **Cenário 1 (Consulta pontual/imóvel):** download WFS estadual tradicional vs `/api/v1/imoveis/{cod}` (meta: **>99,9% redução de banda**, latência `< 30 ms`).
    - **Cenário 2 (Recorte municipal / BBOX):** WFS/GeoPackage completo vs filtro BBOX + GeoParquet (meta: **>95% redução de banda**, latência `< 60 ms`).
    - **Cenário 3 (Verificação bancária em lote — 50 imóveis):** consultas manuais/WFS vs `/api/v1/esg-check/batch` (meta: `< 100 ms` para o lote inteiro).
    - **Cenário 4 (Concorrência):** 50 requisições simultâneas com cache LRU/ETag sem degradar o servidor.
  - `tests/test_api.py`: suite `pytest` cobrindo ETL, filtros espaciais, OGC API Features, exportação, ESG/GeoID, LGPD, NL-SQL, timeline e knowledge hub.
  - `Dockerfile` + `docker-compose.yml` (incluindo perfil de integração com **SeaweedFS S3**, igual ao `dsp-core` do MGI) + `LICENSE` (GPL-3.0) + `README.md` técnico bilíngue (PT/EN, reforçando vocação DPG internacional!).
- **Critério de pronto:** `pytest` 100% verde, `docker compose up` sobe do zero sem erro, resultados de benchmark gravados em `data/benchmarks/benchmark_results.json`.

### Fase 6 — Pacote de Submissão Campeão (Dias 22–31 | 09–18/01, prazo final 22/01)
- **Entregáveis (`submissao/`):**
  1. **Respostas calibradas do formulário (`respostas_inscricao.md`):** cada resposta mapeada diretamente às rubricas dos 5 critérios + evidências numéricas dos benchmarks + citações ao `Rural-Environmental-Registry/dsp-*`, LGPD, e-PING, ISO 19157, OGC e FAO GeoID.
  2. **Vídeo do Protótipo (`MP4`, alvo `2m45s`, limite rígido `3m00s`):**
     - `0:00–0:25`: A dor real (base de TB + `geoserver-download` do DSP sobrecarregado).
     - `0:25–1:05`: Mapa ao vivo com ~39k imóveis reais (DF + AP), filtros pré-download + exportação granular + contador de >99% de banda economizada + abertura no QGIS via OGC API Features.
     - `1:05–1:40`: Passaporte GeoID + Verificador ESG/Crédito Verde + detecção real de sobreposições + clusters K-Means + ISO 19157.
     - `1:40–2:10`: Dashboard Linha do Tempo de Gargalos (MGI/SFB) + Assistente NL-to-Spatial-SQL rodando ao vivo com SQL auditável.
     - `2:10–2:45`: Benchmark real medido lado a lado + Hub de Conhecimento + `docker-compose` plug-and-play no RER-DSP (GPL-3.0).
  3. **Vídeo de Pitch (`MP4`, alvo `2m45s`, limite rígido `3m00s`):**
     - Problema real (*Fernando Carvalho* + bancos + servidores do SICAR) → Lacuna do RER-DSP → Solução `CAR-ZeroLoad` com padrões globais (Overture/FAO/Noruega) → Resultados do benchmark → Capacidade técnica da equipe → Escala nacional (8M imóveis) e internacional (CAR DPG) + viabilidade financeira zero lock-in.
  4. **Treino para eventual banca ao vivo de 15 min (Edital 7.4):** deck de backup + perguntas difíceis preparadas (segurança/LGPD, sincronização incremental com PostGIS `dsp.*`, governança DPG, modelo de sustentabilidade B2G pós-aceleração).
  5. **Envio antecipado em 18/01/2027** (com janela de 4 dias até 22/01 para revisar ou reenviar se necessário, conforme Manual p. 3).

---

## 4. Estratégia para a Fase 2 (Aceleração: 08/03 a 18/06/2027)

- **Garantir 100% da premiação de desempenho (R$ 50.000):**
  - Presença **≥ 90%** nos encontros (garante faixa máxima de R$ 25k, contra R$ 10k em 60–70%).
  - **100% das entregas no prazo** (R$ 15k) + apresentação no **Demoday em 10/06/2027** (R$ 10k).
- **Garantir Top 3 no Demoday (+R$ 60k a +R$ 100k):**
  - Durante a aceleração, conectar com **MGI, FBDS, SFB e Dataprev** para rodar um **piloto real sobre o ambiente do `dsp-core`** com 1 ou mais estados completos;
  - Validar com 3 usuários reais do ecossistema (1 pesquisador/ONG, 1 instituição financeira de crédito rural e 1 técnico de órgão estadual) e levar **depoimentos e métricas de piloto real** para o Demoday;
  - Estruturar modelo de negócio **B2G Open-Core / Serviços de Implantação e Sustentação** (compatível com compras públicas / Lei nº 14.133/2021 e LC 182 Marco Legal das Startups — CPSI).

---

## 5. Matriz de Riscos e Mitigações

| Risco | Impacto | Mitigação |
|---|---|---|
| Vídeo passar de 3m00s (banca corta no minuto 3 — Edital 6.3) | Alto | Cronometrar roteiros para **2m45s** com margem de 15s e validar duração exata do `.mp4` antes do upload. |
| Instabilidade do GeoServer do SICAR na hora da demo | Médio | Lakehouse local em GeoParquet já ingerido previamente (demo roda 100% offline/local em milissegundos, com comando de sync ao vivo opcional). |
| Banca questionar privacidade / LGPD | Alto | Camada pública sem CPF/nome, Passaporte GeoID anônimo (hash geométrico), trilha de auditoria e conformidade explícita à Lei 13.709/2018. |
| Banca achar que duplica o RER-DSP do MGI | Alto | Posicionar explicitamente como **extensão modular plug-and-play do `Rural-Environmental-Registry/dsp-*`**, reutilizando SeaweedFS S3 e PostGIS `dsp.*`, e atacando exatamente o que o DSP ainda não tem. |
| Alta concorrência no Desafio 3 | Médio | Após concluir o `CAR-ZeroLoad` com excelência até ~10/01, avaliar usar a cláusula 4.4 do Edital para uma 2ª submissão complementar (Desafio 1 ou 2) apenas se não diluir a qualidade da principal. |
