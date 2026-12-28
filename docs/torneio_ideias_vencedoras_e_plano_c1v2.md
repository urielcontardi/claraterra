# Dossiê do Torneio Adversarial — Ideias Vencedoras e Plano de Execução `CAR-ZeroLoad C1 v2`

> **Nota histórica de marca (28/12/2026):** Este documento é preservado como registro histórico do Torneio Adversarial original. Após banca dedicada de naming, a marca oficial da proposta vencedora evoluiu de `CAR-ZeroLoad` / `CAR-ZeroLoad C1 v2` para **`Claraterra`** (`https://github.com/urielcontardi/claraterra`), mantendo integralmente a arquitetura, as métricas e o escopo técnico aqui consolidados.

**Projeto:** InovaCAR (Edital ENAP nº 299/2026 · Ciclo 1 · Programa CAR DPG)  
**Data de consolidação:** 25/12/2026  
**Prazo oficial da Fase 1:** `22/01/2027` *(meta de protocolo interno: `20/01/2027`)*  
**Demoday da Fase 2:** `10/06/2027` *(aceleração remota: `08/03/2027` a `18/06/2027`)*  
**Decisão estratégica:** **Foco total no Plano 1 (`CAR-ZeroLoad C1 v2 + OpenASV-SINAFLOR + DPG Internacional` — Desafio 3)**, mantendo **`OpenDelta-VHR` (Desafio 2)** como reserva estratégica para eventual 2ª inscrição sob a **Cláusula 4.4 do Edital**.

---

## 1. Resumo Executivo do Torneio Adversarial

Para eliminar viés de confirmação, dívidas regulatórias ocultas e promessas tecnicamente frágeis antes do fechamento da submissão da Fase 1, foi conduzido um **Torneio Adversarial em 3 Rodadas**, avaliando **10+ propostas candidatas** nos Desafios 1, 2 e 3 sob o crivo de **3 Juízes Hostis Independentes**, simulando exatamente a composição institucional, de mercado e científico-diplomática do ecossistema **CAR DPG**:

| Juiz | Perfil Simulado | Eixo de Rigor e Critérios de Corte |
| :--- | :--- | :--- |
| **Juiz 1** | **MGI / SFB / Dataprev** *(Governo & DPG)* | Aderência ao ecossistema real (`Rural-Environmental-Registry/dsp-*`, Módulo de Cadastro Java, Central do Proprietário, AB+S/Serpro), licença `GPL-3.0-or-later`, LGPD sem claims indevidos, neutralidade institucional (*Do No Harm*), ausência de sobreposição com sistemas oficiais. |
| **Juiz 2** | **Impact Hub & Investidores Anjo** *(Negócio & Tração 90d)* | Dor imediata pós-Cláusula 13.2 (sustentabilidade em código aberto), janela regulatória 2027, conversão em 90 dias de aceleração, *unit economics* reais (margem infra vs. operacional), *counter-positioning* frente a incumbents privados (Agrotools, Niceplanet, Serasa, Audsat). |
| **Juiz 3** | **FBDS & Embaixada Real da Noruega** *(Ciência, Clima, Agricultura Familiar & UN DPGA)* | Rigor geoespacial/científico (sem alucinação generativa em PEC-PCD, limites físicos de sensores, distinção de *border-sliver* para não penalizar agricultura familiar), pós-NICFI soberano, compliance dos **9 indicadores da UN DPGA** e prova real de portabilidade para outro país tropical. |

### 1.1 Pódio Final Consolidado (Rodada 3)

| Posição | Proposta | Desafio | Nota Final | Prob. Fase 1 | Prob. Top 3 Demoday | Prob. 1º Lugar | Veredito da Banca |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| 🥇 **1º** | **`CAR-ZeroLoad C1 v2 + módulo OpenASV-SINAFLOR`** *(fusão com `CAR-Veritas` como Camada 7 plugável + DPG Internacional)* | **Desafio 3** | **`9,4 / 10`** | **88–95%** | **76–85%** | **40–50%** | **Unanimidade 3/3** para fundir `CAR-Veritas` como Camada 7 plugável no `CAR-ZeroLoad`. Combina protótipo nacional já operacional (8,45M imóveis), aderência direta ao `dsp-*`, janela regulatória CMN 2027 + EUDR TRACES NT e portabilidade DPG comprovável em 2º país tropical. |
| 🥈 **2º** | **`OpenDelta-VHR`** *(Base 2008 congelada + cascata S2 → CBERS-4A 2m + AROSICS + S1 SAR + PyQGIS HITL)* | **Desafio 2** | **`8,8 / 10`** | **72–88%** | **72–78%** | **26–40%** | Eleita **#1 pelo Impact Hub (`9,2/10`)** e **#2 pela FBDS/Noruega (`9,6/10` em rigor científico)**. Excelente tese soberana pós-NICFI; reservada como **2ª inscrição opcional (Cláusula 4.4)** caso haja folga operacional após consolidar o Plano 1. |
| 🥉 **3º** | **`TrilhaCAR`** *(jornada guiada de retificação e regularização cadastral)* | **Desafio 1** | **`7,5 / 10`** | — | — | — | **Cortada na final.** Penalizada por troca de stack frente ao padrão governamental (**Vue/DSGov**) e porque o fluxo oficial de retificação ainda exige o **Módulo de Cadastro Java offline → geração de `.ret` → envio via Central do Proprietário**, limitando o impacto ponta-a-ponta na Fase 1. |

### 1.2 Ideias Eliminadas nas Rodadas 1 e 2 (Motivos Exatos dos Juízes)

| Ideia Eliminada | Desafio | Rodada de Corte | Motivos Exatos Apontados pelos Juízes |
| :--- | :---: | :---: | :--- |
| **`MIR-Acordo`** | Desafio 1 | Rodada 1/2 | Dependência de integração direta no app oficial *Meu Imóvel Rural (MIR)* sem código aberto publicado; fricção jurídica para acordos fundiários extrajudiciais vinculantes em 90 dias. |
| **`MIR-Voz & Campo`** | Desafio 1 | Rodada 1/2 | Mesmo bloqueio de acoplamento ao MIR + alta sobrecarga operacional de canais de voz/WhatsApp frente à janela da Fase 1; sobreposição parcial com vencedores do haCARthon (MeuCAR / CAR Vivo). |
| **`MIR-PréVoo`** | Desafio 1 | Rodada 1/2 | Escopo reduzido a checklist prévio sem resolver o gargalo central do Módulo de Cadastro Java offline → `.ret` → Central do Proprietário; baixa defensabilidade técnica frente às finalistas. |
| **`HidroIA-CAR`** | Desafio 2 | Rodada 1 | **Bloqueio de licença e física do sensor:** o DEM `FABDEM` possui licença **`CC BY-NC-SA`** (incompatível com uso comercial e com os critérios UN DPGA/GPL-3.0) e radar **Sentinel-1 banda-C não penetra dossel florestal denso** para modelar micro-hidrografia sob copa na Amazônia. |
| **`GeoBase-Delta` v1** | Desafio 2 | Rodada 1/2 | **Lock-in e rigor cartográfico:** dependência proprietária do **Google AlphaEarth** (quebra soberania/DPG) e uso de super-resolução sintética (**`SEN2SR`**) em entregáveis submetidos à norma **PEC-PCD**, rejeitado pelo Juiz 3 por risco de alucinação geométrica em evidência legal. |
| **`CAR-Chronos 2008`** | Desafio 2 | Rodada 1/2 | **Resolução física insuficiente e baixa replicabilidade DPG:** imagens **Landsat (30 m)** não resolvem faixas estreitas de **APP (5 m a 15 m)** exigidas pelo Código Florestal, e o marco temporal de **22/07/2008** é específico da legislação brasileira, enfraquecendo a tese de Bem Público Digital internacional. |
| **`CAR-Veritas` *(isolado)*** | Desafio 3 | Rodada 2 *(fundido)* | Como produto standalone, esbarrou em **disponibilidade real de dados estaduais** (**SEMAS-PA** sem WFS aberto; **SIGA-GO** exige *Basic Auth*) e no **risco jurídico/institucional do rótulo "ASV-washing"**. **Resgatado por unanimidade (3/3)** para entrar como **Camada 7 plugável (`OpenASV-SINAFLOR`)** sob postura neutra *Do No Harm* dentro do `CAR-ZeroLoad C1 v2`. |

---

## 2. Fatos Regulatórios, Competitivos e Diplomáticos Críticos (2026/2027)

Todos os juízes auditaram a base legal, técnica e de mercado vigente em **2026/2027**. Os marcos abaixo são **premissas obrigatórias** de produto, copy, código e pitch:

### 2.1 Linha do Tempo Regulatória — Convergência Crítica Pós-Demoday

```mermaid
flowchart LR
    A["01/03/2026\nCMN 5.267/2025\nSensoriamento >300 ha"] --> B["30/12/2026\nEUDR (UE 2025/2650)\nGrandes e Médias"]
    B --> C["04/01/2027\nCMN 5.303/2026\nTrava PRODES >15 MF"]
    C --> D["22/01/2027\nPrazo Fase 1\nInovaCAR"]
    D --> E["10/06/2027\nDEMODAY\nInovaCAR Fase 2"]
    E --> F["30/06/2027 (+20d)\nEUDR PMEs\nTRACES NT"]
    F --> G["01/07/2027 (+21d)\nCMN 5.303/2026\nTrava PRODES >4-15 MF"]
    G --> H["03/01/2028\nCMN 5.303/2026\nTrava PRODES <=4 MF"]
```

### 2.2 Regras Regulatórias Verificadas (proibido citar normas revogadas!)

1. **Resolução CMN nº 5.081/2023 está REVOGADA** pela **Resolução CMN nº 5.193/2024** (**MCR 2-9**). Toda referência no código, UI, dossiês e pitch deve citar **CMN nº 5.193/2024 (MCR 2-9)** e suas atualizações:
   - Exigências centrais de impedimento socioambiental no crédito rural: **CAR ativo**; ausência de sobreposição impeditiva com **Terras Indígenas (TI)**, **Unidades de Conservação (UC)**, **Territórios Quilombolas**, **Embargos IBAMA** (com exceção de transição operacional para embargos vigente até **meados de 2027**), **CNFP Tipo B (Florestas Públicas Não Destinadas)** e **desmatamento PRODES pós-31/07/2019**.
   - **Veto por Trabalho Análogo à Escravidão (Lista Suja do MTE):** verificação obrigatória por **CPF/CNPJ**, **fora** da camada espacial pública do CAR (o SICAR público não expõe CPF/CNPJ por LGPD). A solução **não pode** declarar conformidade plena de crédito sem sinalizar esse cheque cadastral externo ou processá-lo localmente via insumo institucional autorizado (`--mte-csv`).
2. **Resolução CMN nº 5.267/2025 (MCR 2-7, vigente desde `01/03/2026`):**
   - Torna obrigatório o **monitoramento contínuo por sensoriamento remoto** para operações de crédito rural em empreendimentos/imóveis **acima de 300 ha**, criando demanda imediata e recorrente para cooperativas de crédito e correspondentes bancários.
3. **Resolução CMN nº 5.303/2026 (maio/2026):**
   - Escalona a **trava PRODES × CAR** no crédito rural em três degraus:
     - **`04/01/2027`:** imóveis **`> 15` Módulos Fiscais (MF)**;
     - **`01/07/2027`:** imóveis **`> 4` a `15` MF** — **exatamente 21 dias após o Demoday (`10/06/2027`)!**
     - **`03/01/2028`:** imóveis **`≤ 4` MF** (agricultura familiar / pequena propriedade).
   - **Válvula de regularização prevista na norma:** aceita **Termo de Compromisso Ambiental** e **laudo técnico de sensoriamento remoto** (o que alimenta diretamente tanto o dossiê de triagem do `CAR-ZeroLoad C1 v2` quanto o fluxo técnico do `OpenDelta-VHR`).
4. **EUDR — Regulamento (UE) 2025/2650 (adiamento/escalonamento vigente):**
   - **`30/12/2026`:** grandes e médias empresas;
   - **`30/06/2027`:** micro e pequenas empresas — **exatamente 20 dias após o Demoday (`10/06/2027`)!**
   - **Requisitos técnicos estritos do sistema TRACES NT (União Europeia):**
     - Sistema de referência: **`EPSG:4326` (WGS84)**;
     - Precisão mínima de coordenadas: **`≥ 6` casas decimais**;
     - Tipo de geometria por área: **`Polygon`** para parcelas **`> 4 ha`**; **`Point`** (ou `Polygon`) para parcelas **`≤ 4 ha`**;
     - Propriedade **`Area`** em formato **numérico** (obrigatória para geometrias `Point` de parcelas ≤ 4 ha e padronizada no export);
     - Teto de arquivo GeoJSON por submissão: **`25 MB`**.

### 2.3 Fato Diplomático e Tecnológico Pós-NICFI (Chave para FBDS & Noruega)

- **Fim do programa NICFI / PlanetScope gratuito:** o contrato de acesso gratuito aos mosaicos PlanetScope via NICFI **encerrou-se em janeiro de 2025**, e a **licitação da nova fase foi cancelada pela Noruega em setembro de 2025**.
- **Consequência estratégica:** qualquer proposta que dependa de PlanetScope gratuito está obsoleta. O **`CBERS-4A WPM L4 (2 m)`** do **INPE** torna-se a **resposta aberta e soberana pós-NICFI** para a América Latina e o Sul Global — adotado com total honestidade científica sobre suas limitações reais: **lançado em `20/12/2019`** (não cobre retrospectivamente 2008) e **revisita nominal de 31 dias** (exigindo composição com `Sentinel-2 10 m` e fallback `Sentinel-1 SAR` sob cobertura de nuvens na Amazônia).

### 2.4 Mapa Competitivo e Posicionamento de Mercado

- **Setor Público — Complementaridade com o `Agro Brasil + Sustentável` (MAPA/Serpro):**
  - Nunca competir com o `AB+S` (MAPA/Serpro) nem com o `RER-DSP` (MGI/Dataprev).
  - Posicionar o `CAR-ZeroLoad C1 v2` como **camada de acesso cloud-native de baixíssimo custo + motor de pré-triagem Nível 1** que prepara recortes, valida geometrias TRACES NT e alimenta o `AB+S` com dados saneados.
- **Setor Privado — *Counter-Positioning* frente aos Incumbents (`Agrotools`, `Niceplanet`, `Serasa`, `Audsat`):**
  - Os incumbents operam contratos enterprise pesados voltados a grandes tradings, frigoríficos e bancos Tier 1, deixando de fora a **cauda longa produtiva e financeira do Brasil**: **+1.100 cooperativas agropecuárias**, **+700 cooperativas de crédito** e milhares de **pequenos e médios exportadores** (café, cacau, soja, madeira, pecuária) pressionados simultaneamente pela **EUDR PME (`30/06/2027`)** e pela **CMN 5.303 `>4–15 MF` (`01/07/2027`)**.
  - Por ser **open-source (`GPL-3.0-or-later`)** e **cloud-native (GeoParquet + DuckDB Spatial)**, o `CAR-ZeroLoad C1 v2` derruba o custo marginal de infraestrutura e destrava essa cauda longa com transparência auditável que caixas-pretas proprietárias não conseguem replicar sem canibalizar suas margens.

---

## 3. Especificação Completa das 2 Ideias Vencedoras

---

### 3.1 Ideia 1 (🥇 FOCO TOTAL — Desafio 3): `CAR-ZeroLoad C1 v2 + OpenASV-SINAFLOR + DPG Internacional`

#### A. Proposta de Valor
Evolução arquitetural, regulatória e diplomática do protótipo nacional já em operação (`sicar-datahub` — 8.453.552 imóveis reais nas 27 UFs em 3,40 GB GeoParquet ZSTD), transformando-o em um **Bem Público Digital completo de acesso cloud-native e pré-triagem socioambiental auditável para o CAR**, integrando:
1. **Motor Cloud-Native Geospatial (`GeoParquet + DuckDB Spatial + OGC API Features`)** paralelo ao `RER-DSP` (`SeaweedFS S3`), eliminando o gargalo de downloads integrais em WFS;
2. **Motor de Pré-Triagem Regulatória CMN 5.193/5.267/5.303 + Exportador EUDR TRACES NT** (GeoJSON estrito `EPSG:4326`, ≥6 casas, `Polygon`/`Point` pela regra de 4 ha, `Area` numérico, teto 25 MB);
3. **Camada 7 Plugável `OpenASV-SINAFLOR`** (fusão da antiga ideia `CAR-Veritas`) para cruzamento factual e neutro entre alertas/supressão e **Autorizações de Supressão Vegetal (ASV) públicas do SINAFLOR/IBAMA**;
4. **Modo Bônus Verde (Triagem Nível 1)** voltado à preparação de carteiras de agricultura familiar e cooperativas para programas de crédito/juros diferenciados e integração futura com **Serpro Agro Brasil + Sustentável (`AB+S`)**;
5. **DPG Internacional (Portabilidade Comprovada):** abstração de schema cadastral geoespacial validada ao vivo com **dataset público de um 2º país tropical** no mesmo motor, demonstrando na prática a replicabilidade exigida por **MGI, FBDS, Noruega e UN DPGA**.

#### B. Arquitetura Técnica (7 Camadas + Adaptador Multi-País)

```mermaid
flowchart TB
    subgraph SRC["Fontes Abertas & Sidecars Versionados (Snapshot Imutavel)"]
        S1["SICAR WFS / GeoParquet 27 UFs\n(8,45M imoveis)"]
        S2["Camadas CMN 5.193 / 5.303\nTI · UC · Quilombola · IBAMA Embargos · CNFP Tipo B · PRODES"]
        S3["Camada 7: OpenASV-SINAFLOR\n(Base publica SINAFLOR/IBAMA)"]
        S4["Dataset Publico 2o Pais Tropical\n(Prova DPG Internacional)"]
        S5["Insumo Institucional Opcional\n--mte-csv (Lista Suja MTE local)"]
    end

    subgraph CORE["Motor CAR-ZeroLoad C1 v2 (GPL-3.0-or-later · DuckDB Spatial + Python)"]
        E1["Ingestao & Particionamento\nGeoParquet ZSTD + Indice Espacial + Manifesto SHA-256"]
        E2["Analise Espacial com Filtro Geometrico\nSobreposicao Material vs. Border-Sliver"]
        E3["Motor Regulatorio & Neutralidade Do No Harm\nCMN 5.193 / 5.267 / 5.303 + OpenASV + Modo Bonus Verde N1"]
        E4["Exportador Estrito TRACES NT\nEPSG:4326 · >=6 casas · Polygon >4ha / Point <=4ha · <=25MB"]
    end

    subgraph OUT["Interfaces & Distribuicao"]
        O1["API REST + OGC API Features 1.0 (/ogc)"]
        O2["Portal Web: Mapa + Dossie 1-Clique + Aba DPG Internacional"]
        O3["Integracao Opcional S3 / SeaweedFS\n(Paralelo ao RER-DSP, nao-intrusivo)"]
        O4["Handoff Nivel 1 -> Serpro AB+S / Cooperativas"]
    end

    S1 --> E1
    S2 --> E1
    S3 --> E1
    S4 --> E1
    S5 -. "processamento local / sem expor CPF" .-> E3
    E1 --> E2 --> E3 --> E4
    E3 --> O1
    E4 --> O2
    E1 --> O3
    E3 --> O4
```

#### C. Travas Obrigatórias dos 3 Juízes (Requisitos Inegociáveis)

| Juiz | Trava / Condição Exigida | Como o `CAR-ZeroLoad C1 v2` Cumpre no Código e na UI |
| :--- | :--- | :--- |
| **Juiz 1 (MGI / SFB / Dataprev)** | **Licença `GPL-3.0-or-later`** compatível com `Rural-Environmental-Registry` | Cabeçalhos SPDX, `LICENSE` e metadados do pacote estritamente em `GPL-3.0-or-later`, sem dependências `CC BY-NC-SA` ou proprietárias no núcleo. |
| **Juiz 1 & Juiz 3** | **Neutralidade *Do No Harm* no `OpenASV-SINAFLOR`** | **Proibido** usar o rótulo acusatório `"ASV-washing"`, `"fraude"` ou `"ilegal"`. A Camada 7 reporta exclusivamente fatos verificáveis de proveniência documental e espacial (ex.: *há/não há polígono ASV público correspondente no snapshot SINAFLOR para o recorte e período*; *requer verificação documental no órgão ambiental estadual/federal*). |
| **Juiz 1 & Juiz 3** | **Aviso Lista Suja MTE + flag local `--mte-csv`** | Todo dossiê CMN exibe aviso explícito de que a verificação de **Lista Suja MTE (trabalho análogo à escravidão)** depende de **CPF/CNPJ** ausente no CAR público. Em uso institucional/cooperativa, a CLI/pipeline aceita `--mte-csv <caminho_local>` em ambiente privado sem persistir nem expor dados pessoais na API pública (respeito rigoroso à LGPD). |
| **Juiz 1** | **Modo Bônus Verde calibrado como Triagem Nível 1 (alimentando Serpro AB+S)** | Explicitado na UI, API e documentação como **pré-triagem técnica Nível 1** (elegibilidade preliminar baseada em dados públicos + porte/regularidade), nunca como selo oficial de concessão de crédito ou substituto do **Agro Brasil + Sustentável (MAPA/Serpro)**. |
| **Juiz 3 (FBDS / Noruega)** | **Distinção `Sobreposição Material` vs. `Border-Sliver` (Agricultura Familiar)** | Classificação geométrica explícita por área absoluta, fração relativa e largura/índice de esbeltez de borda (`sliver`), evitando falsos alertas que bloqueiam injustamente pequenos produtores (≤ 4 MF) por deslocamentos cartográficos centimétricos/métricos entre bases. |
| **Juiz 3 (FBDS / Noruega)** | **9 Indicadores UN DPGA + Prova Real em 2º País Tropical** | Matriz documentada cobrindo os **9 indicadores do padrão UN DPGA** (ODS, licença aberta, propriedade clara, independência de plataforma, documentação, privacidade/segurança, *Do No Harm*, padrões abertos, dados abertos/reuso) **+ dataset público real de um 2º país tropical** carregado e consultável no mesmo motor/interface. |
| **Juiz 1 & Juiz 3** | **Honestidade Epistêmica em Benchmarks e Integração** | Manter rigor já adotado em [`README.md`](file:///home/urielcontardi/.openclaw/workspace/bot-fd611f0a-85dd-42ca-a082-688f0a305ae5/sicar-datahub/README.md) e [`benchmarks.md`](file:///home/urielcontardi/.openclaw/workspace/bot-fd611f0a-85dd-42ca-a082-688f0a305ae5/sicar-datahub/docs/benchmarks.md): distinguir claramente medição local reproduzível de latência de produção, e protótipo compatível em paralelo de integração oficial homologada com o `RER-DSP`. |
| **Juiz 2 (Impact Hub / Anjos)** | **Modelo de Receita Transparente pós-Cláusula 13.2** | Separar núcleo aberto (`GPL-3.0-or-later`, gratuito e auditável) da camada de conveniência/operação (Dossiê Expresso PIX + Managed Service B2B), com margens realistas e canal de aquisição validável em 90 dias. |

#### D. Modelo de Negócio e *Unit Economics* (Validado pelo Juiz 2)

- **Modelo Híbrido Red Hat (Open-Core / Serviços sobre Bem Público Digital):**
  1. **Camada Pública DPG (R$ 0 — `GPL-3.0-or-later`):** motor completo, ETL, API, exportador TRACES NT e documentação abertos para governos (MGI, SFB, OEMAs), pesquisadores e países tropicais.
  2. **Dossiê Expresso via PIX (`R$ 149 – R$ 199` por imóvel/operação):** geração instantânea 1-clique do dossiê consolidado (CMN 5.193/5.303 + filtro *border-sliver* + Camada 7 `OpenASV-SINAFLOR` + GeoJSON validado **EUDR TRACES NT** + checklist documental para banco/trading/Serpro AB+S), voltado a técnicos de campo, consultores, despachantes rurais e pequenos exportadores.
  3. **Managed Service / SaaS Cooperativas (`R$ 1.500 – R$ 6.000/mês`):** hospedagem dedicada, atualização agendada de snapshots, monitoramento em lote de carteiras (crédito rural / exportação), integração local com `--mte-csv`, suporte SLA e painéis de governança para cooperativas agro (+1.100 no Brasil) e cooperativas de crédito (+700 no Brasil).
- **Estrutura de Margens Realista (sem inflar projeções):**
  - **Margem de infraestrutura (cloud-native GeoParquet + DuckDB):** **~90%** (custo computacional por consulta na casa de frações de centavo; snapshot nacional inteiro ocupa ~3,4 GB).
  - **Margem operacional consolidada (incluindo suporte técnico, atualização de camadas, vendas e conformidade):** **~55% a 65%**.

---

### 3.2 Ideia 2 (🥈 Reserva Estratégica / 2ª Inscrição Cláusula 4.4 — Desafio 2): `OpenDelta-VHR`

> **Status:** Aprovada com louvor pelo **Impact Hub (`9,2/10`, #1 em negócio)** e pela **FBDS/Noruega (`9,6/10`, #2 em rigor científico)**, nota geral **`8,8/10`**. Reservada como **2ª inscrição estratégica (Cláusula 4.4 do Edital — desafios distintos)** a ser executada somente se houver janela operacional segura sem diluir a qualidade máxima da Ideia 1.

#### A. Proposta de Valor
Pipeline aberto, auditável e soberano pós-NICFI para **detecção de mudanças de uso/cobertura e geração de evidência geoespacial de alta resolução** para manutenção de bases estaduais de referência (OEMAs), laudos de sensoriamento remoto previstos na **CMN 5.303/2026** e monitoramento contínuo `> 300 ha` exigido pela **CMN 5.267/2025**.

#### B. Arquitetura Técnica e Travas Obrigatórias dos 3 Juízes

1. **Base 2008 Congelada (`v0`):** não tenta reconstruir artificialmente a referência de julho/2008 com Landsat 30 m (erro que eliminou `CAR-Chronos 2008`). Consome uma **base de referência 2008 oficial/congelada (`v0`)** e concentra o motor na detecção de **deltas recentes** (pós-2019 / CMN 5.193 e pós-2020 / EUDR).
2. **Cascata Multissensor Soberana Pós-NICFI (sem alucinação generativa):**
   - **Estágio 1 — Triagem contínua:** **`Sentinel-2 (10 m)`** gratuito (alta cadência para detecção de mudança e priorização de alvos).
   - **Estágio 2 — Confirmação em alta resolução aberta:** **`CBERS-4A WPM L4 (2 m)`** (INPE), resposta soberana ao encerramento do NICFI/PlanetScope em 2025, respeitando sua janela temporal real (**lançamento em `20/12/2019`**) e **revisita de 31 dias**.
   - **Estágio 3 — Corregistro sub-pixel físico:** **`AROSICS`** para alinhamento geométrico rigoroso entre cenas multissensor (em vez de super-resolução generativa como `SEN2SR`, vetada para PEC-PCD).
   - **Estágio 4 — Fallback para nuvens persistentes na Amazônia:** **`Sentinel-1 SAR`** (cobertura ativa independente de nuvens para detecção de mudança estrutural sob cobertura atmosférica constante).
   - **Estágio 5 — Conector `BYO-Key` (*Bring Your Own Key*):** plug-in opcional para OEMAs, bancos ou cooperativas que já possuam licença própria de VHR comercial (Planet, Airbus, Maxar) plugarem sua chave sem criar lock-in no núcleo aberto.
3. **Plugin PyQGIS HITL (*Human-in-the-Loop*) — Sem Decisão Jurídica por OCR:**
   - Fluxo de revisão humana assistida dentro do QGIS (compatível com o ecossistema do plugin oficial `geo-dataset-readiness` / ISO 19157), onde o analista técnico inspeciona o delta, valida o corregistro e assina o laudo.
   - **Trava jurídica expressa:** **nenhuma decisão jurídica automatizada por OCR** sobre documentos ambientais ou processos administrativos; OCR (se usado futuramente) restringe-se à indexação auxiliar de metadados sob revisão humana obrigatória.

#### C. Modelo de Negócio (*Land-and-Expand* — Validado pelo Impact Hub)
- **Porta de entrada sem fricção:** **Laudo / Dossiê VHR avulso via PIX (`R$ 299`)** para proprietários, consultores e cooperativas precisando responder à trava PRODES (`CMN 5.303/2026`) ou auditar imóveis `> 300 ha` (`CMN 5.267/2025`).
- **Expansão recorrente:** **Assinatura mensal (`R$ 1.290/mês` MRR)** para escritórios de engenharia ambiental, cooperativas e correspondentes de crédito com monitoramento contínuo em carteira + customização/treinamento para OEMAs sobre o plugin PyQGIS aberto (`GPL-3.0-or-later`).

---

## 4. Plano Detalhado do que Falta no Plano 1 (`CAR-ZeroLoad C1 v2 + OpenASV + DPG Internacional`)

Estado atual consolidado do repositório `sicar-datahub`:
- **Já pronto e validado:** base nacional completa com **8.453.552 imóveis reais nas 27 UFs** em **3,40 GB GeoParquet ZSTD**, API FastAPI + DuckDB Spatial + `/ogc`, sidecar offline piloto MT (IBAMA + ICMBio), benchmark reproduzível (`docs/benchmarks.md`), Docker Compose + perfil `dsp-s3`, documentação técnica honesta e pacote base da Fase 1.
- **O que falta para elevar o protótipo ao nível vencedor (`9,4/10`):** executar as **3 Ondas abaixo até `20/01/2027`** e preparar a execução imediata do **Playbook dos 90 Dias de Fase 2 (`08/03` a `10/06/2027`)**.

---

### Onda 1 — Motores Regulatórios, Camada 7 `OpenASV-SINAFLOR` e Prova DPG Internacional *(em execução paralela agora)*

| Frente | Escopo Técnico Obrigatório | Critério de Pronto (DoD) |
| :--- | :--- | :--- |
| **1.1 Motor CMN 5.193 / 5.267 / 5.303 + Filtro *Border-Sliver*** | Atualizar referências normativas (remover qualquer menção ativa à CMN 5.081 revogada); incorporar regras de enquadramento **CMN 5.193 (MCR 2-9)** incluindo **CNFP Tipo B**, **PRODES pós-31/07/2019**, exceção transitória de embargos até meados/2027, gatilho **CMN 5.267 (`>300 ha`)** e cronograma escalonado **CMN 5.303 (`>15 MF`, `>4–15 MF`, `≤4 MF`)**; implementar classificador geométrico **Sobreposição Material vs. Border-Sliver**; adicionar aviso explícito **Lista Suja MTE** e suporte local via flag **`--mte-csv`**. | Testes unitários + casos sintéticos e reais distinguindo *material* vs. *border-sliver*; saída JSON com aviso MTE e proveniência de snapshot sem expor CPF/CNPJ. |
| **1.2 Exportador Estrito EUDR TRACES NT** | Gerar GeoJSON estritamente conforme ao **TRACES NT (Reg. UE 2025/2650)**: CRS **`EPSG:4326`**, arredondamento/precisão **`≥ 6` casas decimais**, regra automática **`Polygon` (> 4 ha)** vs. **`Point` (≤ 4 ha)**, atributo **`Area` numérico**, validação de anéis/winding order e verificação de teto **`≤ 25 MB`** (com split/aviso automático quando excedido). | Validador automatizado em `pytest` verificando todos os critérios TRACES NT em imóveis `≤ 4 ha`, `> 4 ha` e lotes multi-imóvel. |
| **1.3 Camada 7 Plugável `OpenASV-SINAFLOR` (*Do No Harm*)** | Módulo opcional de ingestão e cruzamento espaço-temporal com dados públicos de **ASV do SINAFLOR/IBAMA** (sem depender de WFS quebrado da SEMAS-PA ou Basic Auth do SIGA-GO), estruturado sob vocabulário estritamente **factual e neutro (*Do No Harm*)** — zero uso de rótulos acusatórios como "ASV-washing". | Sidecar plugável com manifesto de fonte/data, classificação factual de correspondência espacial/temporal e testes de regressão lexical garantindo neutralidade. |
| **1.4 Prova Real DPG Internacional + Compliance UN DPGA (`GPL-3.0-or-later`)** | Preparar adaptador de schema agnóstico de país e carregar um **dataset público real de um 2º país tropical** (além do Brasil) em GeoParquet no mesmo motor DuckDB Spatial; revisar cabeçalhos/licença **`GPL-3.0-or-later`**; documentar a matriz completa dos **9 indicadores da UN DPGA**. | Consultas reais funcionando no mesmo motor para Brasil e 2º país tropical, com metadados de licença e matriz dos 9 indicadores UN DPGA versionada. |

---

### Onda 2 — Integração Runtime, UI Dossiê 1-Clique + Aba DPG Internacional, Benchmarks, Docs & Vídeos vFinal *(alvo: até `14/01/2027`)*

1. **Integração Runtime e API:**
   - Expor na API FastAPI os novos endpoints/campos de **Pré-Triagem CMN 5.193/5.267/5.303**, **Camada 7 `OpenASV-SINAFLOR`**, **Modo Bônus Verde (Triagem Nível 1 → AB+S)**, **Exportador GeoJSON TRACES NT** e **seletor multi-país (DPG Internacional)** mantendo compatibilidade retroativa com contratos existentes.
2. **UI / UX de Demonstração (com inspeção real em navegador desktop e móvel):**
   - **Botão "Dossiê 1-Clique" por imóvel:** gera visualização executiva + download do pacote (Resumo CMN com status *material vs. border-sliver* + Camada 7 `OpenASV-SINAFLOR` neutra + aviso Lista Suja MTE + enquadramento Modo Bônus Verde Nível 1 + arquivo GeoJSON pronto para **TRACES NT**).
   - **Aba "DPG Internacional":** alternância ao vivo entre o recorte Brasil (SICAR) e o dataset público do **2º país tropical**, provando na tela que o motor não é hardcoded para o Brasil.
   - Validar em navegador real (desktop e viewport móvel), teclado/foco, contraste e estados vazios/erro antes de gravar qualquer vídeo.
3. **Benchmarks, Testes e Documentação Técnica:**
   - Reexecutar suíte completa `pytest` + benchmark reproduzível (`scripts/run_benchmark.py`) sobre o código integrado, garantindo 100% de correspondência entre código, JSON de resultados e texto de `README.md` / `docs/`.
   - Atualizar todos os textos do pacote em `sicar-datahub/submissao/` com os marcos regulatórios verificados (CMN 5.193/5.267/5.303, EUDR 2025/2650, pós-NICFI, posicionamento AB+S e modelo Red Hat + PIX + Managed Service).
4. **Vídeos vFinal (entregáveis obrigatórios da Fase 1):**
   - **Vídeo do Protótipo (MP4, máx. 3 min):** demonstração real sem cortes enganosos cobrindo: (a) consulta em milissegundos nos 8,45M imóveis, (b) Dossiê 1-Clique com CMN 5.193/5.303 + distinção *border-sliver* + Camada 7 `OpenASV-SINAFLOR` neutra + export GeoJSON TRACES NT, (c) Modo Bônus Verde Nível 1, e (d) Aba DPG Internacional alternando para o 2º país tropical.
   - **Vídeo de Pitch (MP4, máx. 3 min):** narrativa fechada para os 3 juízes — gargalo real do `RER-DSP`, convergência crítica pós-Demoday (`30/06` EUDR PME e `01/07` CMN 5.303 `>4–15 MF`), *counter-positioning* na cauda longa (+1.100 cooperativas agro / +700 cooperativas de crédito), neutralidade *Do No Harm* + complementaridade ao Serpro AB+S, e tese de Bem Público Digital internacional (UN DPGA + `GPL-3.0-or-later`).

---

### Onda 3 — Reauditoria Cega Final & Protocolo Oficial *(alvo: `15/01/2027` a `20/01/2027` · prazo limite `22/01/2027`)*

- **Reauditoria Cega Adversarial (Simulação dos 3 Juízes sobre o pacote final):**
  - **Checklist Técnico & Dados:** `pytest` 100% verde, `docker compose up --build` limpo do zero, benchmark reproduzível com hashes conferidos, export TRACES NT validado por schema, ZERO uso de dados pessoais/CPF na API pública.
  - **Checklist Regulatório & *Do No Harm*:** ZERO referência ativa à CMN 5.081 (apenas nota de revogação pela 5.193), ZERO rótulo acusatório ("ASV-washing"), aviso MTE explícito, Modo Bônus Verde claramente delimitado como Triagem Nível 1, zero afirmação falsa de certificação ISO/OGC ou integração oficial homologada com o `RER-DSP`.
  - **Checklist Edital ENAP nº 299/2026:** conferência dos limites de caracteres do formulário, duração exata dos 2 vídeos (`≤ 3m00s`), qualidade de áudio/legibilidade em tela, links públicos ativos (`https://proposal.contardi.dev/` e repositório GitHub `GPL-3.0-or-later`).
- **Decisão de Go/No-Go sobre a 2ª Inscrição (`OpenDelta-VHR` — Cláusula 4.4):** avaliada somente após o pacote do Plano 1 estar **100% congelado e auditado** até `18/01/2027`.
- **Protocolo formal até `20/01/2027`:** envio com **48 horas de margem de segurança** antes do encerramento oficial em `22/01/2027`.

---

### Playbook dos 90 Dias de Fase 2 (`08/03/2027` a `10/06/2027` — Rumo ao Demoday e ao 1º Lugar)

> **Vantagem de calendário irrepetível:** o Demoday acontece em **`10/06/2027`** — **20 dias antes da EUDR PME (`30/06/2027`)** e **21 dias antes da trava PRODES `>4–15 MF` da CMN 5.303 (`01/07/2027`)**. O objetivo dos 90 dias é chegar ao palco do Demoday com **tração real paga/pilotada**, **validação institucional** e **selo técnico-diplomático internacional**.

| Trilha (90 Dias) | Meta Concreta até `10/06/2027` | Evidência no Demoday |
| :--- | :--- | :--- |
| **1. Tração Comercial (3–5 Pilotos Cooperativas)** | Executar **3 a 5 pilotos reais** com cooperativas de **café**, **cacau** e **cooperativas de crédito**, rodando triagem de carteira em lote (CMN 5.193/5.267/5.303 + `--mte-csv` local + exportador **TRACES NT** + Dossiê Expresso PIX `R$ 149–199` / pré-contrato Managed Service `R$ 1,5k–6k/mês`). | Cartas de validação, nº de imóveis triados/exportados ao TRACES NT, taxa de redução de falsos positivos por *border-sliver* e receita/LOIs assinadas. |
| **2. Articulação Pública (1 ACT com OEMA + Alinhamento MGI/Serpro)** | Formalizar **1 Acordo de Cooperação Técnica (ACT)** (ou termo de piloto técnico formal) com uma **OEMA estadual** para testar o espelho `GeoParquet + SeaweedFS S3` em paralelo ao fluxo de downloads e validar a camada `OpenASV-SINAFLOR` e o handoff Nível 1 para o **Serpro AB+S**. | Documento de ACT/piloto assinado + métricas reais de alívio de carga no servidor geoespacial da OEMA parceira. |
| **3. Evolução de Engenharia (`DuckDB-WASM` + `OGC TEAM Engine`)** | (a) Embarcar **`DuckDB-WASM`** no portal para filtros e validação TRACES NT *client-side* (custo de servidor próximo de zero e privacidade máxima para `--mte-csv` direto no navegador do cooperado); (b) executar e publicar relatório oficial da suíte **`OGC TEAM Engine`** (conformance formal **OGC API Features 1.0**) + teste documentado de consumo no **QGIS**. | Relatório público verde do **OGC TEAM Engine**, demonstração *client-side* em `DuckDB-WASM` sem egress de servidor e interoperabilidade comprovada no QGIS. |
| **4. Diplomacia & Escala Global (Candidatura UN DPGA)** | Consolidar os **9 indicadores do padrão UN DPGA** com governança aberta, guia de adoção em inglês/espanhol/português e validação com parceiro técnico do **2º país tropical**, protocolando a **candidatura formal no Digital Public Goods Registry (DPGA)** antes do Demoday. | Protocolo oficial de candidatura ao **UN DPGA** + repositório replicável demonstrado ao vivo em dois países tropicais (alinhamento máximo com **MGI, FBDS e Embaixada da Noruega**). |
