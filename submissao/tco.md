# TCO e Modelo de Sustentabilidade — CAR-ZeroLoad

**Data-base: 19/12/2026 (revisão editorial 20/12/2026) · Valores em BRL nominais · Horizonte: 12 meses.**  
Este documento apresenta premissas transparentes de planejamento para o piloto institucional do **CAR-ZeroLoad** (Desafio 3 do InovaCAR). Os valores unitários são hipóteses arredondadas de referência — não constituem cotação vinculante de provedor, compromisso contratual ou economia comprovada sobre a infraestrutura atual do SICAR — e devem ser calibrados com os custos reais do ambiente autorizado na Fase 2.

---

## 1. Cenário de Referência do Piloto (Ano 1)

- **Escopo operacional:** serviço somente-leitura (`read-only`) rodando em paralelo ao fluxo oficial (`dsp-core` / SeaweedFS S3), sem substituir a infraestrutura transacional do SICAR e sem contrato de alta disponibilidade 24×7 na fase de piloto.
- **Arquitetura de custo mínimo:** 1 instância lógica (4 vCPU, 16 GiB RAM, **sem GPU**), 100 GB-mês de objetos em storage S3 (com folga ampla sobre os **3,40 GiB** atuais das 27 UFs para múltiplos snapshots versionados e rollback), 100 GB-mês de backup separado, 100 GB/mês de saída (egress), 100 mil requisições/mês e janela de atualização mensal.
- **Zero custo variável de IA e zero vendor lock-in:** o motor SQL/espacial (DuckDB Spatial), a exportação GeoParquet 1.1, a interface web e o interpretador NLP determinístico sobre os 5.571 municípios do IBGE são 100% open-source (`GPL-3.0-or-later` no código próprio) e 100% offline — **zero API paga por token** e portabilidade total entre Dataprev, Serpro, infraestrutura estadual ou nuvem pública S3.

| Item | Premissa de planejamento | Mensal (R$) | Implantação (R$) |
|---|---|---:|---:|
| Instância de API/ETL | 1 × 4 vCPU / 16 GiB (sem GPU); compartilhamento só após teste de carga | 480 | — |
| Armazenamento S3 + backup | 200 GB-mês × R$ 0,20/GB-mês (snapshots versionados + rollback) | 40 | — |
| Tráfego de saída (egress) | 100 GB/mês × R$ 0,60/GB | 60 | — |
| Operações de objetos S3 | Reserva para requisições `GET` / `206 Partial Content` e transações | 20 | — |
| Logs, métricas e auditoria | Retenção controlada (LGPD v2 HMAC) e alertas básicos | 150 | — |
| Operação e manutenção | 16 h/mês × R$ 150/h (custo carregado de referência) | 2.400 | — |
| Implantação inicial | 48 h × R$ 150/h (deploy, revisão de acesso, testes e documentação) | — | 7.200 |
| **Subtotal** | Fixos + variáveis no cenário de piloto | **3.150** | **7.200** |

### Consolidação Financeira

- **Ano 1 (com implantação):** `R$ 7.200 + (12 × R$ 3.150) = R$ 45.000`
- **Reserva técnica (10% sobre o subtotal):** `R$ 4.500`
- **TCO total de referência — Ano 1:** **`R$ 49.500`**
- **Ano recorrente equivalente (sem nova implantação, antes de reserva/reajustes):** **`R$ 37.800/ano`** (`R$ 3.150/mês`)

### Análise de Sensibilidade (variações isoladas, antes da reserva)

- **Egress 5× maior (100 → 500 GB/mês):** `+ R$ 240/mês` (`+ R$ 2.880/ano`).
- **Esforço operacional adicional (+8 h/mês):** `+ R$ 1.200/mês` (`+ R$ 14.400/ano`).
- **Itens fora do escopo do piloto (reestimar se contratados em produção):** alta disponibilidade multi-zona, ambiente separado de homologação, recuperação de desastres inter-regional, suporte 24×7, integrações institucionais sob medida, aquisição de camadas privadas de terceiros e tributos não contemplados. Em infraestrutura governamental já existente, deve-se contabilizar tanto o custo incremental quanto a capacidade consumida — nunca imputar custo zero.

---

## 2. Evidências Técnicas Medidas (que sustentam a eficiência, sem confundir com custos faturados)

- **Escala nacional compacta:** as **27 UFs completas (8.453.552 imóveis)** ocupam **3,40 GiB** (`3.650.976.585 bytes`) em partições GeoParquet ZSTD.
- **Leitura parcial em SeaweedFS 4.58 real:** ensaio de integração com `chrislusf/seaweedfs:4.58` registrou **18 Range GETs HTTP `206`**, lendo **110.778 de 3.350.714 bytes (`3,31%` do objeto)** por consulta seletiva sobre partição sintética ([`docs/backend-runtime.md`](../docs/backend-runtime.md)).
- **Ensaio local controlado (Serra do Navio/AP):** sobre o mesmo snapshot estadual (`17.633` imóveis), a resposta ASGI para o mesmo CSV de 41 registros caiu de **6.762.662 bytes (`6,76 MB`)** no pacote inteiro para **13.209 bytes (`13,2 KB`)** na exportação filtrada ([`docs/validacao-fluxo-oficial.md`](../docs/validacao-fluxo-oficial.md)).
- **Benchmark local MG/MT/DF (20/12/2026):** 3 partições totalizando **941.249.491 bytes** em disco; no recorte MG, **96.069 bytes** de JSON canônico para 100 linhas (mediana motor frio **104,53 ms** vs. **94,63 ms** SQL direto; onda de 40 consultas **1.035,54 ms** frio → **36,58 ms** cache LRU; [`data/benchmarks/benchmark_results.json`](../data/benchmarks/benchmark_results.json)).
- **Nota de rigor:** esses números comprovam eficiência arquitetural nos ensaios laboratoriais; não representam fatura de nuvem nem economia medida contra a infraestrutura oficial do SICAR.

---

## 3. Modelo de Sustentabilidade Pós-Aceleração

O **CAR-ZeroLoad** adota um modelo transparente de **Bem Público Digital + Serviços Especializados**, garantindo continuidade técnica sem aprisionar o poder público:

| Frente | Público-alvo | Licenciamento / Receita |
|---|---|---|
| **Núcleo CAR-ZeroLoad (Bem Público Digital)** | MGI, SFB, órgãos estaduais, universidades, pesquisadores e sociedade civil | **100% gratuito e código aberto (`GPL-3.0-or-later`)**, sem licenças por assento ou restrição de uso público (compatível com Termo de Cessão de Uso — §12.5 do Edital). |
| **Implantação, Customização e SLA Institucional** | Governos estaduais, consórcios públicos e órgãos ambientais | Contratos opcionais de implantação dedicada, operação assistida, integrações com bases estaduais e SLA de produção. |
| **Conectores Corporativos & Compliance (B2B)** | Bancos de crédito rural, cooperativas, tradings, seguradoras e empresas de ESG/AgTech | Serviços e conectores especializados sobre a API aberta: trilhas auditáveis para **Resolução CMN nº 5.081/2023**, dossiês de rastreabilidade **EUDR (União Europeia)**, conectores ERP/GIS e monitoramento em lote de carteiras (sempre preservando privacidade e o caráter declaratório do CAR). |

---

## 4. Métricas de Validação Financeira na Fase 2

Durante o piloto em ambiente autorizado, propomos instrumentar e comparar no mesmo snapshot cadastral:
1. Consumo real de CPU/RAM, duração do ETL mensal de publicação GeoParquet e tempo de restauração/rollback;
2. Bytes efetivamente lidos do SeaweedFS S3 (taxa real de Range GETs) e bytes entregues ao cliente por recorte concluído;
3. Custo total por recorte entregue e por lote de pré-triagem, separando implantação única de operação recorrente e execuções frias de aquecidas.
