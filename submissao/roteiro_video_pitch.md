# Roteiro Final — Vídeo 1: Pitch Executivo Desduplicado (`Claraterra`)

- **Evento:** InovaCAR · Ciclo 1 · Fase 1 · Desafio 3 (Ampliando o acesso aos dados do CAR)
- **Marca única:** **Claraterra** — *Acesso sub-segundo ao CAR e triagem socioambiental aberta para crédito verde (CMN) e exportação (EUDR)* · **Demo ao vivo:** `https://proposal.contardi.dev/` · **GitHub:** `https://github.com/urielcontardi/claraterra`
- **Arquivo renderizado:** `Claraterra_Pitch_Final_3min.mp4` (`1920×1080` · 30 fps · H.264 `+faststart` · AAC estéreo · **`02:42.28` / `162,28 s`** · **`14,59 MiB` / `15.294.324 B`** · SHA-256 `da8bebbb35e9f9d6ca4e34fe634cdd2551107a95e4262e50f991b453108094f2` · stems limpos em `video/stems/claraterra_pitch_no_voice.mp4`, `claraterra_pitch_bgm.wav` e `claraterra_pitch_voice_only.wav`)
- **Duração verificada:** **`02:42.28` (`162,28 s` · 4.868 frames @ 30 fps)** — **`17,7 s` de folga** abaixo do teto de `3:00` (`180 s`) do Edital nº 299/2026
- **Complementaridade 100% (ZERO repetição com o Vídeo 2):** Pitch Executivo + Arquitetura + Regulação + Impacto + UN DPGA + Negócio em **6 cenas editoriais/SVG puras**, com **0 segundos de repetição** das capturas de tela ao vivo do Vídeo 2 (`roteiro_video_prototipo.md`), encerrando com ponte direta para a demonstração prática.
- **Blindagem contra os 3 Juízes:** 100% números verificados (`manifest_v2.json`, `demo_results.json`, `benchmark_results.json`), regulação 2026/2027 atualizada (**CMN 5.193/2024**, **CMN 5.267/2025**, **CMN 5.303/2026**, **EUDR Reg. UE 2025/2650**), vocabulário estritamente neutro *Do No Harm* (zero rótulo acusatório), complementaridade explícita ao **Agro Brasil + Sustentável (MAPA/Serpro)** e licença **`GPL-3.0-or-later`** alinhada à **Cláusula 12 (§§12.1 e 12.5)** e ao **Briefing Oficial** do Edital Enap nº 299/2026.

---

## Mapa de Cenas e Cronometragem Alvo (`Claraterra`)

| Cena ID | Janela | Duração | Tipo Visual | Objetivo Estratégico |
|---|---|---:|---|---|
| `P01_gancho_d20_d21` | `0:00–0:24` | `24s` | Motion Editorial Escuro (`#0D1B16`) | **Gancho explosivo:** Demoday `10/06/2027` → **D-20 EUDR PME (`30/06/2027`)** + **D-21 CMN 5.303 (`01/07/2027`)** sobre `8,45M` imóveis (`6,27M` na fila) |
| `P02_slide_hoje` | `0:24–0:49` | `25s` | **Slide A SVG Full-Screen (`Hoje`)** | Honestidade sobre `consulta.car.gov.br` (`dsp-*`) vs. abismo tudo-ou-nada (WAF/CAPTCHA, `.gpkg` monolítico, 6 órgãos isolados, nuvens que exigem upload de carteira/CPF) |
| `P03_slide_arquitetura_claraterra` | `0:49–1:19` | `30s` | **Slide B SVG Full-Screen (`4 Camadas + Zero-Data-Egress`)** | SeaweedFS S3 (`3,40 GiB`) · GeoParquet 1.1 (`PyQGIS/GDAL`) · HTTP `206` (`3,31%` lido · AP `6,76 MB → 13,2 KB`) · DuckDB Pool (`36,58 ms`) + **CLI `claraterra_local` (`0 bytes` de carteira e `0 CPFs` na rede)** |
| `P04_sete_camadas_e_bonus` | `1:19–1:47` | `28s` | **Slide C Editorial (`27/27 UFs × 7/7 Camadas + AB+S`)** | Sidecar `assessment_v2` (`266,41 MiB`, `< 37 ms`): 7 camadas federais com SHA-256 + **Camada 7 `OpenASV-SINAFLOR`** neutra (`127,5 mil` com ASV federal publicada) + *border-sliver* + **Modo Bônus Verde (`≤ 4 MF` → Serpro AB+S)** |
| `P05_dpg_global_colombia` | `1:47–2:09` | `22s` | **Slide D Editorial (`Prova UN DPGA · Colômbia`)** | 9 indicadores UN DPGA + **9.260 UAFs (ANT · 24,08M ha)** × **1.941 RUNAP** × **989 Resguardos** em `52,54 MiB` (`CC BY-SA 4.0`) cruzados em **`4,15 s`** (`75,7 ms`/parcela · `518` slivers salvos · **0 linhas de código alteradas**) |
| `P06_negocio_tco_cta` | `2:09–2:32` | `23s` | Motion Editorial Escuro (`#0D1B16`) | `GPL-3.0-or-later`, TCO piloto governo `R$ 49,5 mil`, modelo Red Hat (PIX `R$ 149–199` + Cooperativas `R$ 1,5k–6k/mês`, breakeven `14` clientes, margem op. `55–65%`), Fase 2 (`90 dias`), `proposal.contardi.dev` + ponte para o Vídeo 2 |
| **TOTAL** | **`0:00–2:32`** | **`152s`** | **0% repetição c/ Vídeo 2** | **~28s de folga abaixo do teto de `3:00` (`180s`)** |

---

## Roteiro Detalhado por Cena (`spoken_text` + `caption_text`)

### `P01_gancho_d20_d21` (`0:00–0:24` · `24s`)
- **Direção visual (Remotion — `#0D1B16`):** Linha do tempo animada de alto contraste destacando a convergência regulatória pós-Demoday: **`10/06/2027` Demoday InovaCAR** → **`+20 dias (30/06/2027)` EUDR Micro/Pequenos (TRACES NT)** → **`+21 dias (01/07/2027)` CMN 5.303/2026 (`> 4–15 MF`)**, ladeada pelos KPIs reais: **`8.453.552` imóveis · `27` UFs · `840,6M ha` · `6,27M` na fila (`7,89 anos`)**. Selo de entrada: **`Claraterra · Desafio 3`**.
- **`spoken_text`:**
  > Vinte dias após o Demoday de junho de dois mil e vinte e sete entra em vigor a E-U-D-R para pequenos exportadores. Um dia depois, em primeiro de julho, dispara a trava PRODES da C-M-N cinco mil trezentos e três para médias propriedades — num país com oito vírgula quarenta e cinco milhões de imóveis no CAR e seis vírgula vinte e sete milhões ainda na fila. Para o Desafio Três, criamos o Claraterra.
- **`caption_text`:**
  > Demoday 10/06/2027 → D-20 EUDR PME (30/06/2027 · Reg. UE 2025/2650) + D-21 CMN 5.303/2026 (> 4–15 MF · 01/07/2027). 8.453.552 imóveis no CAR (27 UFs · 6,27M na fila). Apresentamos o Claraterra.

---

### `P02_slide_hoje` (`0:24–0:49` · `25s`)
- **Direção visual (Slide A SVG Full-Screen — `Hoje · O Abismo do Tudo-ou-Nada`):** 4 blocos vetoriais limpos: (01) `O que o DSP já resolve` (`consulta.car.gov.br`: mapa WMS 1-a-1 + pacotes estaduais em `SeaweedFS S3`); (02) `Barreira programática` (WAF/CAPTCHA na automação + download monolítico de pacotes estaduais inteiros); (03) `6 órgãos desconectados` (IBAMA, FUNAI, ICMBio, INCRA, SFB, INPE PRODES e SINAFLOR fora do CAR); (04) `Dilema de sigilo` (plataformas fechadas que cobram ticket enterprise e exigem upload da carteira e CPFs para nuvens de terceiros).
- **`spoken_text`:**
  > O portal oficial e o Dê Ésse Pê já resolvem a consulta individual no mapa e publicam pacotes estaduais no Seaweed Ésse Três. Mas persiste o abismo do tudo ou nada: quem precisa de recortes filtrados, geometrias TRACES N-T ou triagem de carteiras enfrenta bloqueios contra robôs, baixa estados inteiros, cruza seis órgãos na mão — ou precisa subir carteira e CPF para nuvens proprietárias caras, deixando de fora mais de mil e oitocentas cooperativas brasileiras.
- **`caption_text`:**
  > Slide A — Hoje: consulta.car.gov.br (dsp-*) resolve 1-a-1 WMS e pacotes S3, mas cria o abismo do tudo-ou-nada: WAF/CAPTCHA, downloads monolíticos, 6 bases federais isoladas e soluções enterprise que exigem upload de carteira/CPF — excluindo > 1.800 cooperativas.

---

### `P03_slide_arquitetura_claraterra` (`0:49–1:19` · `30s`)
- **Direção visual (Slide B SVG Full-Screen — `Arquitetura Claraterra · 4 Camadas + Zero-Data-Egress`):** 4 camadas vetoriais sobre o `SeaweedFS S3` oficial (`read-only`): (01) **27 UFs em `3,40 GiB` ZSTD** (`GeoParquet 1.1` validado em `PyQGIS 4.4.1 / GDAL 3.13.3 · EPSG:4674`); (02) **HTTP `206` Range GETs + BBOX** (`SeaweedFS 4.58` real: `18` GETs `206`, só **`3,31%`** lido; Serra do Navio/AP: **`6,76 MB → 13,2 KB`**, `-99,8%`); (03) **DuckDB Pool + Cache LRU + OGC `/ogc` + NLP Offline** (`36,58 ms` em 40 consultas; `5.571` municípios IBGE com `0` LLM); (04) **Moat `Zero-Data-Egress` (`claraterra_local`)**: fluxo invertido via HTTP `206` rodando localmente com `--mte-csv` (**`0 bytes` de carteira e `0 CPFs` transmitidos pela rede** — LGPD + LC 105/2001).
- **`spoken_text`:**
  > O Claraterra acopla em quatro camadas, somente leitura, sobre o próprio Seaweed Ésse Três oficial. Vinte e sete partições Geo Parquê um ponto um em três vírgula quatro gigabytes, lendo apenas três vírgula trinta e um por cento do objeto via HTTP duzentos e seis — reduzindo o recorte de Serra do Navio de seis vírgula setenta e seis megabytes para treze vírgula dois kilobytes — e respondendo quarenta consultas em trinta e seis vírgula seis milissegundos. E no modo Zero Data Egress, bancos e cooperativas cruzam carteiras e Lista Suja do M-T-E na própria máquina: zero bytes de carteira e zero CPFs enviados pela rede.
- **`caption_text`:**
  > Slide B — 4 Camadas + Zero-Data-Egress (read-only no SeaweedFS S3): GeoParquet 1.1 (3,40 GiB · PyQGIS/GDAL) · HTTP 206 Range (3,31% lido · AP 6,76 MB → 13,2 KB) · DuckDB Pool (36,58 ms / 40 cons.) · CLI claraterra_local: 0 bytes de carteira e 0 CPFs na rede (LGPD + LC 105/2001).

---

### `P04_sete_camadas_e_bonus` (`1:19–1:47` · `28s`)
- **Direção visual (Slide C Editorial — `27/27 UFs × 7/7 Camadas Federais + Modo Bônus Verde`):** Painel com os números reais do sidecar `assessment_v2` (**`266,41 MiB` ZSTD · `EPSG:6933` · `< 37 ms` em DuckDB**): IBAMA Embargos (`97.629`), FUNAI TI (`19.867`), ICMBio UC (`187.845`), INCRA Quilombolas (`19.979`), SFB CNFP-B (`282.188`), INPE PRODES 6 biomas (`1,24M` ≥ 2019 · `972,8k` ≥ 2021) + **Camada 7 `OpenASV-SINAFLOR`** (`1,19M` interseções → **`127.504` imóveis com `asv_federal_publicada`**, postura neutra *Do No Harm*). Selos de motor `Rule-as-Code` YAML + SHA-256: **CMN 5.193 · CMN 5.267 (`>300 ha`) · CMN 5.303 · EUDR TRACES NT · Filtro *Sliver* (`< 0,5 ha` e `< 1%`) · Modo Bônus Verde (`≤ 4 MF`, Triagem Nível 1 → Agro Brasil + Sustentável / Serpro)**.
- **`spoken_text`:**
  > Além do cadastro, já pré-cruzamos todos os oito vírgula quarenta e cinco milhões de imóveis contra sete camadas federais oficiais em duzentos e sessenta e seis megabytes, consultáveis em menos de trinta e sete milissegundos: IBAMA, FUNAI, ICMBio, Quilombolas, Florestas Tipo B, PRODES dos seis biomas e a Camada Sete Open A-S-V SINAFLOR — que já identifica de forma neutra cento e vinte e sete vírgula cinco mil imóveis com autorização federal publicada, sem rótulos acusatórios. Nosso motor em YAML separa erros de borda para proteger a agricultura familiar e alimenta o Agro Brasil Mais Sustentável do Serpro como triagem nível um.
- **`caption_text`:**
  > Sidecar Nacional assessment_v2 (27/27 UFs · 266,41 MiB · < 37 ms · EPSG:6933): 7/7 camadas federais + OpenASV-SINAFLOR neutra (127.504 com asv_federal_publicada). Rule-as-Code YAML (CMN 5.193/5.267/5.303 + TRACES NT) + Sliver (< 0,5 ha e < 1%) + Bônus Verde Nível 1 → Serpro AB+S.

---

### `P05_dpg_global_colombia` (`1:47–2:09` · `22s`)
- **Direção visual (Slide D Editorial — `Prova Real UN DPGA · Colômbia · 0 Linhas Alteradas`):** Mapa estilizado Brasil → Colômbia + selo **9 Indicadores UN DPGA** + cards reais verificados (`data/dpg_international/demo_results.json`): **`9.260` Unidades Agrícolas Familiares (ANT · 24,08M ha · 25 deptos.)** × **`1.941` RUNAP (PNN)** × **`989` Resguardos Indígenas (ANT)** em **`52,54 MiB` (`CC BY-SA 4.0`)** cruzados em **`4,15 segundos`** (`75,7 ms`/parcela em Leticia) → **`6.551` elegíveis**, **`518` slivers salvos** de bloqueio injusto, **`2.191` impedimentos materiais** — badge gigante: **`0 linhas de código alteradas no motor`**.
- **`spoken_text`:**
  > E provamos que o Claraterra é um Bem Público Digital global nos nove indicadores da U-N D-P-G-A. Sem alterar uma única linha de código do motor, carregamos cinquenta e dois megabytes de dados públicos oficiais da Colômbia: nove mil duzentas e sessenta unidades agrícolas familiares cruzadas contra parques nacionais e resguardos indígenas em quatro vírgula quinze segundos — salvando quinhentas e dezoito propriedades familiares de bloqueios indevidos por ruído de borda.
- **`caption_text`:**
  > Prova Real UN DPGA (9 indicadores · 0 linhas alteradas no motor): Colômbia (CC BY-SA 4.0 · 52,54 MiB) — 9.260 UAFs (ANT · 24,08M ha) × 1.941 RUNAP (PNN) × 989 Resguardos (ANT) em 4,15 s (75,7 ms/parcela em Leticia) · 6.551 elegíveis · 518 slivers salvos.

---

### `P06_negocio_tco_cta` (`2:09–2:32` · `23s`)
- **Direção visual (Motion Editorial Escuro — `#0D1B16`):** 3 cards limpos: (1) **`GPL-3.0-or-later` · TCO Governo `R$ 49,5 mil` Ano 1** (`0` GPU · `0` LLM · aderente à Cláusula 12 e `dsp-*`); (2) **Modelo Red Hat · Cauda Longa (`> 1.100` agro + `> 700` crédito):** **Dossiê PIX `R$ 149–199`** + **Managed Service `R$ 1,5k–6k/mês`** (margem infra `~90%` / op. `55–65%` · **breakeven `14` cooperativas**) + **ACT/CPSI OEMAs (2º sem/2027)**; (3) **57 Testes Verdes · Plano 90 Dias Fase 2** (`3–5 pilotos cooperativas · 1 ACT OEMA · DuckDB-WASM & OGC TEAM Engine · Registro UN DPGA`). CTA final: **`https://proposal.contardi.dev/`** + **`github.com/urielcontardi/claraterra`** + ponte explícita para o Vídeo 2.
- **`spoken_text`:**
  > Tudo sob licença aberta Gê Pê Éle três — aderente à Cláusula doze e ao modelo D-P-G — com cinquenta e sete testes automatizados e TCO piloto governo de quarenta e nove mil e quinhentos reais no primeiro ano. No modelo Red Hat, o núcleo é gratuito; monetizamos Dossiê Expresso via PIX e operação gerenciada para cooperativas, atingindo equilíbrio com catorze clientes e margem operacional acima de cinquenta e cinco por cento. Teste em proposal ponto contardi ponto dev — e no vídeo do Protótipo, veja o Claraterra rodando ao vivo na tela.
- **`caption_text`:**
  > GPL-3.0-or-later (Cláusula 12 & DPG) · 57 testes · TCO governo R$ 49,5 mil/Ano 1 · Modelo Red Hat: Dossiê PIX (R$ 149–199) + Managed Service Cooperativas (R$ 1,5k–6k/mês · breakeven 14 clientes · margem op. 55–65%) + ACT/CPSI OEMAs. https://proposal.contardi.dev/ — No Vídeo do Protótipo, veja o Claraterra ao vivo!

---

## Registro da Renderização Verificada (`Claraterra` — Etapa B2)
- **Resolução e codec:** `1920×1080` · 30 fps · H.264 (`+faststart`) · AAC estéreo 48 kHz.
- **Métricas finais:** **`02:42.28` (`162,28 s`)** · **`14,59 MiB` (`15.294.324 B`)** · SHA-256 **`da8bebbb35e9f9d6ca4e34fe634cdd2551107a95e4262e50f991b453108094f2`**.
- **Stems limpos:** `video/stems/claraterra_pitch_no_voice.mp4` (`12,16 MiB`), `video/stems/claraterra_pitch_bgm.wav` (`27,63 MiB`) e `video/stems/claraterra_pitch_voice_only.wav` (`27,30 MiB`).
- **Auditoria visual:** 6 keyframes (`P01`–`P06`) inspecionados — marca única **Claraterra**, 0 ocorrências de marca legada, 0 menções a normas CMN revogadas, 0 rótulos acusatórios e 0 segundos de repetição de capturas do Vídeo 2.
