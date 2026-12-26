# CAR-ZeroLoad C1 v2 — Arquitetura Complementar ao Ecossistema Público (`dsp-*` & `Agro Brasil + Sustentável`) e Posicionamento de Mercado

**Nota técnica de submissão · Revisão 26/12/2026.**  
Esta nota delimita com transparência: (1) o que o ecossistema público oficial (`consulta.car.gov.br`, `Rural-Environmental-Registry/dsp-*` e `Agro Brasil + Sustentável` do MAPA/Serpro) já entrega e onde o **CAR-ZeroLoad C1 v2** atua estritamente como **camada complementar (`read-only`)**; e (2) o ***counter-positioning* ético** do nosso Bem Público Digital frente aos fornecedores proprietários privados. A análise de repositórios e programas públicos serve como referência técnica de interoperabilidade — não implica afiliação, certificação oficial ou medição direta da infraestrutura de produção do SICAR.

---

## 1. Ecossistema Oficial (`dsp-*` / SICAR) vs. Camada Complementar CAR-ZeroLoad C1 v2

| Dimensão | Ecossistema Oficial (`consulta.car.gov.br` / `dsp-*` / Conecta) | Camada Complementar **CAR-ZeroLoad C1 v2** (`GPL-3.0-or-later`) |
|---|---|---|
| **Visualização individual** | Portal público já oferece mapa cartográfico WMS (polígonos amarelos), busca por código/município e demonstrativo 1-a-1. | Complementa com navegação fluida nacional (27 UFs · 8,45M imóveis), zoom satélite (`z14`), inspetor de 7 camadas federais e links diretos de conferência ao portal oficial. |
| **Pacotes de dados abertos** | `dsp-job-geo-file-generation` publica pacotes estaduais (CSV/GPKG/Shapefile) em `SeaweedFS S3` ([`Rural-Environmental-Registry`](https://github.com/Rural-Environmental-Registry)). | Estende a publicação com snapshots imutáveis em **GeoParquet 1.1 ZSTD** (`EPSG:4674`, `3,40 GiB` nas 27 UFs), permitindo leitura seletiva via **HTTP `206` Range GETs** direto no `SeaweedFS S3` (`3,31%` do objeto no ensaio `SeaweedFS 4.58`). |
| **Recortes multi-atributo e acesso programático** | Portal web sujeito a WAF/CAPTCHA; APIs no [Catálogo Conecta — Ambiental](https://www.gov.br/conecta/catalogo/sistemas/ambiental) voltadas a entes conveniados; WFS exige filtragem posterior para consultas combinadas. | **API aberta de leitura** (`/api/v1/imoveis`, `/api/v1/export`, `/ogc`) que aplica filtros cadastrais e espaciais **no servidor antes do download** (redução de `6,76 MB → 13,2 KB` no ensaio controlado de Serra do Navio/AP). |
| **Cruzamento socioambiental nacional** | Camadas de embargos, TIs, UCs, Quilombolas, Florestas Públicas, PRODES e ASVs residem em 6 órgãos/serviços distintos (IBAMA, FUNAI, ICMBio, INCRA, SFB, INPE). | Sidecar nacional **`assessment_v2`** (27/27 UFs · `8.453.552` imóveis · `EPSG:6933` · **`266,41 MiB` ZSTD** · DuckDB **`< 37 ms`**) cobrindo **7/7 camadas federais** com manifesto SHA-256, incluindo reconciliação neutra *Do No Harm* via **Camada 7 `OpenASV-SINAFLOR`** (`127.504` imóveis com ASV federal publicada). |
| **Regulação 2026/2027 & TRACES NT** | Consulta pública não gera pacote declarativo de regras CMN/EUDR nem normaliza GeoJSON para submissão no sistema europeu. | Motor **`Rule-as-Code` (YAML + SHA-256)** atualizado para **CMN 5.193/2024**, **CMN 5.267/2025**, **CMN 5.303/2026** e **EUDR (Reg. UE 2025/2650)** com separação *Material vs. Border-Sliver* (`< 0,5 ha` e `< 1%`) e **Exportador Estrito TRACES NT** (`EPSG:4326`, ≥6 casas, corte 4 ha, `Area` float, chunking `≤ 25 MB`). |
| **Privacidade & Sigilo Bancário** | Consulta individual não atende análise de carteiras financeiras; plataformas de mercado exigem envio de carteira/CPF para servidores de terceiros. | **Zero PII na API** + log `lgpd_audit_v2.jsonl` (`HMAC-SHA-256`) + **CLI `zeroload_local` (*Zero-Data-Egress*)** provado em teste forense de rede com **0 bytes de carteira e 0 CPFs transmitidos** (incluindo `--mte-csv` local da Lista Suja MTE). |
| **Acessibilidade & Interoperabilidade Global** | Focado em operadores técnicos do CAR brasileiro. | **NLP determinístico offline** (5.571 municípios IBGE · zero LLM) com SQL auditável + **GeoParquet 1.1** (validado em PyQGIS 4.4.1 / GDAL 3.13.3) + **OGC API Features (`/ogc`)** + **Prova Real UN DPGA na Colômbia** (`9.260` UAFs em `4,15 s`, **0 linhas de código alteradas**). |

---

## 2. Complementaridade Direta ao `Agro Brasil + Sustentável` (MAPA/Serpro)

Uma premissa inegociável da nossa arquitetura — reforçada sob a ótica institucional de MGI, SFB, Dataprev e Serpro — é **nunca concorrer com o `Agro Brasil + Sustentável` (AB+S)** nem reivindicar o papel de selo oficial de crédito ou conformidade ambiental estadual:

1. **Papel claramente delimitado — Triagem Nível 1 (*Fast-Track*) → `AB+S`:**
   - O **`Agro Brasil + Sustentável` (MAPA/Serpro)** é a plataforma oficial do Governo Federal voltada à qualificação socioambiental e à elegibilidade de benefícios como o desconto de até **`0,5 p.p.`** nos juros de custeio rural.
   - O **Modo Bônus Verde (`≤ 4 MF`)** do CAR-ZeroLoad C1 v2 (`rules/bonus_verde_af.yaml`) opera estritamente a montante como **Triagem Nível 1 (`triagem_nivel_1_elegibilidade_verde`)**: identifica rapidamente imóveis `IRU` com `0 < m_fiscal ≤ 4`, `status == AT`, cobertura `coberto` e ausência de impedimento material nas camadas federais, gera o pacote saneado (incluindo geometria padronizada `EPSG:4326` para **TRACES NT** e checklist documental) e **encaminha o produtor/cooperativa para adesão oficial no `Agro Brasil + Sustentável` (Serpro)**, **PRONAF Floresta/Sustentável**, **EUDR** e **PSA**.
2. **Transparência técnica obrigatória (`replaces_state_app_rl_analysis: false`):**
   - Todos os dossiês, respostas JSON e telas do Modo Bônus Verde exibem aviso explícito de que a pré-triagem **NÃO substitui a análise estadual integral do CAR (APP e Reserva Legal em escala de 5 m)** nem substitui a validação oficial na plataforma do MAPA/Serpro ou a decisão da instituição financeira.
3. **Alívio de fricção no funil oficial:**
   - Ao filtrar previamente *border-slivers* (`< 0,5 ha` e `< 1,0%`), corrigir auto-interseções/winding order RFC 7946 e apontar pendências cadastrais ou de ASV/TCA antes do protocolo, o CAR-ZeroLoad ajuda produtores familiares e cooperativas a chegarem ao **`AB+S`** e às OEMAs com dados muito mais limpos.

---

## 3. *Counter-Positioning* Ético frente aos Incumbents Privados (`Agrotools`, `Niceplanet`, `Serasa`, `Audsat`)

O mercado brasileiro de compliance socioambiental rural possui excelentes soluções proprietárias enterprise (`Agrotools`, `Niceplanet`, `Serasa Experian`, `Audsat`), estruturadas para atender **grandes bancos Tier 1, grandes tradings globais e grandes frigoríficos**. O **CAR-ZeroLoad C1 v2** ocupa uma posição estrutural complementar que esses modelos proprietários não conseguem replicar sem canibalizar suas margens:

| Vetor Estratégico | Incumbents Enterprise Proprietários | **CAR-ZeroLoad C1 v2** *(Bem Público Digital + Modelo Red Hat)* |
|---|---|---|
| **Público prioritário** | Grandes bancos, grandes tradings e grandes frigoríficos (contratos enterprise de alto ticket). | **Cauda longa excluída + Setor Público:** **`> 1.100` cooperativas agropecuárias**, **`> 700` cooperativas de crédito**, PMEs exportadoras (café, cacau, grãos, madeira) e OEMAs/MGI/SFB. |
| **Privacidade de carteira (LGPD / LC 105/2001)** | Exigem upload da carteira de clientes, geometrias privadas e/ou CPFs para APIs/nuvens de terceiros. | **CLI `zeroload_local` (*Zero-Data-Egress*):** puxa apenas *byte ranges* públicos via HTTP `206` e cruza carteira + `--mte-csv` **100% na rede local** (**0 bytes de carteira e 0 CPFs transmitidos**). |
| **Auditabilidade normativa** | Algoritmos e pesos em caixa-preta proprietária; difícil contestação técnica pelo produtor. | **`Rule-as-Code` aberto em YAML com SHA-256**, SQL auditável, separação transparente *Material vs. Border-Sliver* e vocabulário neutro *Do No Harm* (`OpenASV-SINAFLOR`). |
| **Custo marginal e lock-in** | Licenciamento proprietário fechado com alto custo por consulta/assento e *lock-in* contratual. | **Núcleo `GPL-3.0-or-later`** (`R$ 0` para governos), Dossiê Expresso PIX (`R$ 149–199`) e Managed Service acessível (`R$ 1,5k–6k/mês`) sobre infraestrutura sem GPU e sem LLM pago. |
| **Replicabilidade internacional (UN DPGA)** | Soluções comerciais centradas no mercado brasileiro. | **Bem Público Digital portátil** já comprovado ao vivo na **Colômbia (`9.260` UAFs em `4,15 s`, 0 linhas alteradas)** sob os **9 indicadores UN DPGA**. |

---

## 4. Referências Públicas Auditadas e Limites Mantidos com Transparência

- **CAR DPG (`Rural-Environmental-Registry`, GPL-3.0):** [`dsp-core`](https://github.com/Rural-Environmental-Registry/dsp-core), [`dsp-backend`](https://github.com/Rural-Environmental-Registry/dsp-backend) e [`dsp-job-geo-file-generation`](https://github.com/Rural-Environmental-Registry/dsp-job-geo-file-generation).
- **APIs e Programas Governamentais:** [Catálogo Conecta — Ambiental](https://www.gov.br/conecta/catalogo/sistemas/ambiental), documentação WFS GeoServer SICAR (MMA/SFB) e **Agro Brasil + Sustentável (MAPA/Serpro)**.
- **Limites mantidos com rigor epistêmico:**
  - Não afirmamos que "mesmo para 1 fazenda o governo baixa 2,16 GB": o gargalo real atacado é o acesso programático aberto, os recortes pré-filtrados, a triagem em lote sem vazamento de PII e a leitura Cloud-Native via HTTP `206`.
  - O ensaio de HTTP Range (`18` respostas `206`, `3,31%` do objeto) usou `chrislusf/seaweedfs:4.58` real em laboratório sobre fixture controlada — não a produção do DSP.
  - O `geoid` geométrico é identificador auxiliar do polígono (não substitui matrícula nem garante anonimização jurídica absoluta por si só), e nenhum indicador substitui certidões oficiais, análise estadual de APP/RL 5 m ou certificação formal OGC TEAM Engine (prevista na Fase 2).

---

## 5. Proposta de Integração Piloto na Fase 2 (ACT / MGI / SFB / OEMAs)

Em ambiente autorizado junto ao MGI/SFB e a 1 OEMA parceira:
1. Estender o job de publicação para gerar snapshots versionados em **GeoParquet 1.1 particionado por UF** + sidecar **`assessment_v2`** no mesmo `SeaweedFS S3` (leitura somente-leitura com privilégio mínimo);
2. Validar o handoff Nível 1 do **Modo Bônus Verde** para o **Agro Brasil + Sustentável (MAPA/Serpro)** e integrar camadas estaduais de ASV/embargo sob o mesmo contrato neutro *Do No Harm*;
3. Medir no **mesmo snapshot cadastral** a taxa real de Range GETs, latência, rollback, conformidade formal **OGC TEAM Engine** e build Docker limpo em ambiente com acesso oficial às extensões DuckDB.

*Ver detalhes técnicos em [`docs/backend-runtime.md`](../docs/backend-runtime.md), [`docs/benchmarks.md`](../docs/benchmarks.md), [`docs/dpg_international_proof.md`](../docs/dpg_international_proof.md) e [`ficha_evidencias_e_pendencias.md`](ficha_evidencias_e_pendencias.md).*
