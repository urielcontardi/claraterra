# TCO Governo, Unit Economics B2B e Modelo de Sustentabilidade — Claraterra

**Data-base: 28/12/2026 · Valores em BRL nominais · Horizonte: 12 meses.**  
Este documento apresenta: (1) as premissas transparentes de planejamento para o **piloto institucional governamental (Ano 1)** do **Claraterra** (Desafio 3 do InovaCAR); (2) o **modelo de negócios estilo Red Hat** 100% compatível com a **Cláusula 12 (§§12.1 e 12.5)** do Edital Enap nº 299/2026 (PI 100% do autor e Termo de Cessão de Uso gratuito opcional), com o **Briefing Oficial (código aberto / DPG)** e com a licença **`GPL-3.0-or-later`**; e (3) os **Unit Economics B2B realistas** para cooperativas e pequenos/médios exportadores na janela regulatória **2027 (EUDR + CMN 5.303)**. Valores unitários são hipóteses de planejamento — não constituem cotação vinculante nem economia faturada medida na produção do SICAR — e serão aferidos em piloto autorizado na Fase 2.

---

## 1. TCO de Referência do Piloto Governamental (Ano 1)

- **Escopo operacional:** serviço somente-leitura (`read-only`) rodando em paralelo ao fluxo oficial (`dsp-core` / `SeaweedFS S3`), cobrindo os **8.453.552 imóveis das 27 UFs (`3,40 GiB`)** + sidecar nacional **`assessment_v2` (7 camadas federais · `266,41 MiB`)**, sem substituir a infraestrutura transacional do SICAR e sem contrato de alta disponibilidade 24×7 na fase de piloto.
- **Arquitetura de custo mínimo:** 1 instância lógica (4 vCPU, 16 GiB RAM, **sem GPU**), 200 GB-mês de storage S3 + backup (folga de > 50× sobre os `3,66 GiB` combinados de `enriched/` + `assessment_v2/` para múltiplos snapshots versionados e rollback), 100 GB/mês de saída (egress), 100 mil requisições/mês e janela de atualização mensal.
- **Zero custo variável de IA e zero *vendor lock-in*:** o motor SQL/espacial (`DuckDB Spatial`), a exportação **GeoParquet 1.1**, o motor **`Rule-as-Code` (YAML)**, o exportador **TRACES NT** e o interpretador **NLP determinístico** sobre os **5.571 municípios do IBGE** são 100% abertos (`GPL-3.0-or-later`) e 100% offline — **zero custo por token de LLM** e portabilidade plena entre Dataprev, Serpro, infraestrutura de OEMAs ou qualquer nuvem S3.

| Item | Premissa de planejamento | Mensal (R$) | Implantação (R$) |
|---|---|---:|---:|
| Instância de API/ETL | 1 × 4 vCPU / 16 GiB (sem GPU); compartilhamento só após teste de carga | 480 | — |
| Armazenamento S3 + backup | 200 GB-mês × R$ 0,20/GB-mês (snapshots versionados CAR + `assessment_v2` + rollback) | 40 | — |
| Tráfego de saída (egress) | 100 GB/mês × R$ 0,60/GB | 60 | — |
| Operações de objetos S3 | Reserva para requisições `GET` / `206 Partial Content` e transações | 20 | — |
| Logs, métricas e auditoria | Retenção controlada (`lgpd_audit_v2.jsonl` HMAC-SHA-256) e alertas básicos | 150 | — |
| Operação e manutenção | 16 h/mês × R$ 150/h (atualização de camadas, saúde do serviço e suporte N2) | 2.400 | — |
| Implantação inicial | 48 h × R$ 150/h (deploy, permissões mínimas S3, testes e documentação) | — | 7.200 |
| **Subtotal** | Fixos + variáveis no cenário de piloto | **3.150** | **7.200** |

### Consolidação Financeira (Piloto Governo)

- **Ano 1 (com implantação):** `R$ 7.200 + (12 × R$ 3.150) = R$ 45.000`
- **Reserva técnica (10% sobre o subtotal):** `R$ 4.500`
- **TCO total de referência — Ano 1:** **`R$ 49.500`**
- **Ano recorrente equivalente (sem nova implantação, antes de reserva/reajustes):** **`R$ 37.800/ano`** (`R$ 3.150/mês`)

### Análise de Sensibilidade (variações isoladas, antes da reserva)

- **Egress 5× maior (100 → 500 GB/mês):** `+ R$ 240/mês` (`+ R$ 2.880/ano`).
- **Esforço operacional adicional (+8 h/mês):** `+ R$ 1.200/mês` (`+ R$ 14.400/ano`).
- **Itens fora do escopo do piloto (reestimar se contratados em produção):** alta disponibilidade multi-zona, homologação separada, DR inter-regional, SLA 24×7, camadas privadas de terceiros e tributos específicos. Em infraestrutura governamental já existente, deve-se contabilizar tanto o custo incremental quanto a capacidade consumida — nunca imputar custo zero.

---

## 2. Evidências Técnicas Medidas (que sustentam a eficiência)

- **Escala nacional compacta (`enriched/` + `assessment_v2/`):** **8.453.552 imóveis das 27 UFs** ocupam **3,40 GiB** (`3.650.976.585 bytes`), e o sidecar nacional das **7 camadas federais (`EPSG:6933`)** ocupa apenas **`266,41 MiB`** (`279.346.469 bytes`) com consulta pontual DuckDB **`< 37 ms`**.
- **Prova Internacional Compacta (Colômbia UN DPGA):** **9.260 UAFs + 1.941 RUNAP + 989 Resguardos** cabem em **`52,54 MiB`** ZSTD, cruzando o país inteiro em **`4,15 s`** (`75,7 ms`/parcela individual).
- **Leitura parcial em `SeaweedFS 4.58` real:** **18 Range GETs HTTP `206`**, lendo **110.778 de 3.350.714 bytes (`3,31%` do objeto)** por consulta seletiva ([`docs/backend-runtime.md`](../docs/backend-runtime.md)).
- **Ensaio local controlado (Serra do Navio/AP):** sobre o mesmo snapshot (`17.633` imóveis), a resposta ASGI para o mesmo CSV de 41 registros caiu de **6.762.662 bytes (`6,76 MB`) para 13.209 bytes (`13,2 KB` · `-99,8%`)** ([`docs/validacao-fluxo-oficial.md`](../docs/validacao-fluxo-oficial.md)).
- **Benchmark local MG/MT/DF (20/12/2026):** 3 partições totalizando **941,2 MB** em disco; onda de 40 consultas concorrentes × 8 workers caiu de **1.035,54 ms** (frio) para **36,58 ms** (cache LRU aquecido; **0,72 ms**/consulta; [`data/benchmarks/benchmark_results.json`](../data/benchmarks/benchmark_results.json)).
- **Nota de rigor:** esses números comprovam eficiência arquitetural em laboratório; não representam fatura de nuvem nem economia medida na produção do SICAR.

---

## 3. Modelo de Sustentabilidade Estilo Red Hat (Alinhado à Cláusula 12 e ao Briefing Oficial DPG)

Não existe contradição entre entregar um **Bem Público Digital 100% `GPL-3.0-or-later`** (aderente à **Cláusula 12 §§12.1 e 12.5** do Edital Enap nº 299/2026 — PI 100% do autor e Termo de Cessão de Uso gratuito opcional ao poder público — e ao **Briefing Oficial**) e construir um negócio recorrente saudável que não depende de compromisso de contratação pública. O **Claraterra** segue o **modelo Red Hat**: o software é livre e auditável; a monetização provém de **operação gerenciada, conveniência instantânea, curadoria normativa contínua e SLA institucional**.

| Linha de Oferta | Público-Alvo | Precificação de Referência | Relação com o Núcleo `GPL-3.0-or-later` |
|---|---|---|---|
| **1. Camada Pública DPG** | MGI, SFB, OEMAs, universidades, sociedade civil e países tropicais (UN DPGA) | **`R$ 0`** *(100% gratuito e código aberto)* | Todo o motor (GeoParquet/DuckDB, `Rule-as-Code`, `OpenASV-SINAFLOR`, TRACES NT, CLI *Zero-Data-Egress*, NLP offline) é livre e auditável. |
| **2. Dossiê Expresso PIX** *(autoatendimento 1-clique)* | Produtores rurais, técnicos de campo, consultores, despachantes e pequenos exportadores | **`R$ 149 – R$ 199`** por imóvel / operação | Conveniência hospedada com snapshots sempre atualizados: Dossiê CMN 5.193/5.267/5.303 + `OpenASV-SINAFLOR` + GeoJSON **TRACES NT** validado + checklist **Modo Bônus Verde → Serpro AB+S**. |
| **3. Managed Service Cooperativas (B2B SaaS / Dedicado)** | Cauda longa excluída pelos incumbents: **`> 1.100` cooperativas agropecuárias** + **`> 700` cooperativas de crédito** + PMEs exportadoras | **`R$ 1.500 – R$ 6.000 / mês`** *(faixas por porte de carteira e SLA)* | Hospedagem dedicada ou *on-prem* assistido, atualização agendada das 7 camadas federais + estaduais, suporte ao CLI *Zero-Data-Egress* (`--mte-csv` sem enviar CPF/carteira), webhooks CMN 5.267 (`> 300 ha`), treinamento e SLA. |
| **4. ACT / CPSI Estadual (2º sem/2027)** | OEMAs estaduais e consórcios públicos | **ACT técnico gratuito** → **CPSI** (LC 182/2021) após validação | Espelho GeoParquet/SeaweedFS S3 em paralelo, ingestão de bases estaduais de ASV/embargo e handoff Nível 1 para **Agro Brasil + Sustentável (Serpro)**. |

---

## 4. Unit Economics B2B Realistas (Validados para a Janela 2027)

Em vez de projetar margens irreais de software puro, separamos explicitamente **margem de infraestrutura** de **margem operacional consolidada**, incorporando o custo real de suporte técnico, atualização regulatória (CMN/EUDR) e aquisição comercial:

### 4.1 Estrutura de Margens e Premissas de Equilíbrio

| Indicador Financeiro | Premissa Realista (Claraterra) | Fundamentação Técnica / Operacional |
|---|---|---|
| **Margem Bruta de Infraestrutura** | **~90%** | Pilha sem GPU e sem LLM pago; base nacional inteira (`3,40 GiB` + `266,41 MiB`) roda em instâncias enxutas com custo marginal por consulta na casa de frações de centavo (`~R$ 250–350/mês` de nuvem por *tenant* ou pool compartilhado). |
| **Margem Operacional Projetada** | **55% – 65%** | Após descontar curadoria mensal de camadas oficiais (IBAMA, FUNAI, ICMBio, INCRA, SFB, INPE PRODES, SINAFLOR), suporte técnico a cooperativas, manutenção de regras YAML, impostos (~11–15% Simples/Lucro Presumido) e esforço comercial. |
| **Ticket Médio Ponderado (Managed Service)** | **`R$ 3.000 / mês`** *(faixa `R$ 1.500–6.000/mês`)* | Adequado à capacidade de pagamento de cooperativas de café, cacau, grãos e crédito rural (fração do custo anual de licenças enterprise de Agrotools/Niceplanet/Serasa). |
| **Contribuição Operacional Líquida por Cliente** | **`R$ 1.650 – R$ 1.950 / mês`** *(55%–65% sobre `R$ 3.000`)* | Margem disponível para cobrir custos fixos de equipe enxuta de engenharia, produto e compliance (~`R$ 24.000 – R$ 26.000/mês`). |
| **Ponto de Equilíbrio (*Breakeven*)** | **`14 cooperativas`** em Managed Service | `14 × R$ 3.000 = R$ 42.000/mês` de MRR (`~R$ 24.000–27.300/mês` de margem operacional), cobrindo 100% da estrutura fixa sem depender de rodadas dilutivas — além de receita incremental do **Dossiê Expresso PIX (`R$ 149–199`)** atuando como funil orgânico de aquisição. |

### 4.2 Catalisador de Conversão nos 90 Dias de Aceleração (`08/03` a `10/06/2027`)

- **Urgência regulatória real no calendário:** o Demoday ocorre em **`10/06/2027`** — exatamente **20 dias antes da EUDR para micro/pequenos (`30/06/2027`)** e **21 dias antes da trava PRODES `> 4–15 MF` da CMN 5.303 (`01/07/2027`)**.
- **Funil *Zero-Friction*:** o **Dossiê Expresso PIX (`R$ 149–199`)** e os pilotos gratuitos de 30 dias com o CLI **`claraterra_local`** eliminam a barreira de sigilo bancário (LC 105/2001) e reduzem drasticamente o CAC para converter **3 a 5 cooperativas piloto** ainda antes do Demoday, pavimentando o caminho até o *breakeven* de **14 clientes** no 2º semestre de 2027 e o primeiro **ACT → CPSI estadual**.

---

## 5. Métricas de Validação Financeira na Fase 2

Durante o piloto em ambiente autorizado, propomos instrumentar e comparar no mesmo snapshot cadastral:
1. Consumo real de CPU/RAM, duração da atualização mensal do GeoParquet nacional (`enriched/` + `assessment_v2/`) e tempo de rollback;
2. Bytes efetivamente lidos do `SeaweedFS S3` (taxa real de Range GETs HTTP `206`) e bytes entregues ao cliente por recorte concluído;
3. Custo real por dossiê emitido, taxa de conversão Dossiê Expresso PIX → Managed Service e economia de horas técnicas em cooperativas piloto (incluindo redução de retrabalho via filtro *border-sliver*).
