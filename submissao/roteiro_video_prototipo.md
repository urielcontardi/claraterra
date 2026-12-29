# Roteiro Final — Vídeo 2: Demonstração Técnica do Protótipo (`Claraterra`)

- **Evento:** InovaCAR · Ciclo 1 · Fase 1 · Desafio 3 (Ampliando o acesso aos dados do CAR)
- **Marca única:** **Claraterra** — *Acesso sub-segundo ao CAR e triagem socioambiental aberta para crédito verde (CMN) e exportação (EUDR)* · **Demo ao vivo:** `https://proposal.contardi.dev/` · **GitHub:** `https://github.com/urielcontardi/claraterra`
- **Arquivo renderizado:** `Claraterra_Prototipo_Final_3min.mp4` (`1920×1080` · 30 fps · H.264 `yuv420p`, `+faststart` · AAC estéreo · **`02:19.95` / `139,95 s`** · **`33,25 MiB` / `34.862.243 B`** · SHA-256 `8c29fadd7183072d34007755f47c472979e35e7788e2101526c92d276f3bc69d` · stems limpos em `video/stems/claraterra_prototipo_no_voice.mp4`, `claraterra_prototipo_bgm.wav` e `claraterra_prototipo_voice_only.wav`)
- **Duração verificada:** **`02:19.95` (`139,95 s` · 4.198 frames @ 30 fps)** — **`40,0 s` de folga** abaixo do teto de `3:00` (`180 s`) do Edital nº 299/2026
- **Princípio de direção:** **~91,3% de tela cheia ao vivo do sistema real funcionando de ponta a ponta** (`127,82 s` de captura real em 4 clipes 1080p Playwright + `11,42 s` de cartelas curtas de abertura/encerramento). Cursor suave visível, cliques com ripple nítido e 100% aderente aos dados reais verificados.
- **Zero repetição com o Pitch:** enquanto o Vídeo 1 apresenta tese, arquitetura SVG e modelo de negócio, este vídeo mostra **exclusivamente o software Claraterra rodando ao vivo** — mapa nacional, 7 camadas federais, `OpenASV-SINAFLOR`, Dossiê 1-Clique, TRACES NT, Modo Bônus Verde, CLI *Zero-Data-Egress*, Aba **DPG Global (Colômbia)**, `Rule-as-Code` YAML, Gargalos e Benchmark.

---

## Mapa de Cenas e Cronometragem Alvo (`Claraterra`)

| Cena ID | Janela | Duração | Captura / Tela Cheia ao Vivo | Funcionalidades Demonstradas |
|---|---|---:|---|---|
| `D01_abertura` | `0:00–0:05` | `5s` | Cartela curta Remotion | **Claraterra · Demonstração Técnica ao Vivo** |
| `D02_mapa_satelite_sorriso` | `0:05–0:29` | `24s` | Aba `Mapa & Busca` (ao vivo) | 27 UFs (`8,45M`) → MT → Satélite `z14` em Sorriso → imóvel vermelho (`Nota D`, `98,8%`, `0 CPF`, link SICAR) |
| `D03_inspetor_7_camadas_openasv` | `0:29–0:59` | `30s` | Inspetor Lateral + Sidecar Nacional `assessment_v2` (ao vivo) | **7/7 Camadas Federais (`EPSG:6933` · `< 37 ms`)**: IBAMA, FUNAI, ICMBio, Quilombola, CNFP-B, PRODES 6 biomas + **Camada 7 `OpenASV-SINAFLOR`** neutra *Do No Harm* + filtro *Border-Sliver* |
| `D04_dossie_traces_bonus_cli` | `0:59–1:38` | `39s` | Dossiê 1-Clique + TRACES NT + Bônus Verde + Terminal CLI (ao vivo) | **Dossiê 1-Clique** (CMN 5.193/5.267/5.303/EUDR + aviso MTE + SHA-256) + download **GeoJSON TRACES NT** + **Modo Bônus Verde (`≤ 4 MF` → Serpro AB+S)** + **CLI `claraterra_local` (`0 bytes` carteira / `0 CPFs` na rede)** |
| `D05_dpg_global_colombia_yaml` | `1:38–2:09` | `31s` | Aba `DPG Global (Colômbia)` + Visualizador `Rule-as-Code` YAML (ao vivo) | Mapa real Colômbia (**9.260 UAFs × 1.941 RUNAP × 989 Resguardos** · `52,54 MiB`) · zoom Leticia (`75,7 ms` · `518` slivers salvos) + abertura do `international_eudr_demo.yaml` (**0 linhas alteradas no motor**) |
| `D06_nlp_gargalos_benchmark` | `2:09–2:36` | `27s` | NLP Offline + `Gargalos do CAR` + `Velocidade & Guia` (ao vivo) | Busca em português offline (`5.571` IBGE + SQL auditável) · Gargalos 27 UFs (`6,27M` fila) · clique ao vivo `⚡ Medir consulta MG` + cards (`36,58 ms`, `SeaweedFS 3,31%`, `57` testes) |
| `D07_encerramento` | `2:36–2:42` | `6s` | Cartela curta Remotion | `Claraterra` · `GPL-3.0-or-later` · `UN DPGA` · `https://proposal.contardi.dev/` · `github.com/urielcontardi/claraterra` |
| **TOTAL** | **`0:00–2:42`** | **`162s`** | — | **`151s` de tela real (`93,2%` ao vivo) + `11s` de cartelas (`< 180s`)** |

---

## Roteiro Detalhado por Cena (`spoken_text` + `caption_text` + Cues de Gravação)

### `D01_abertura` (`0:00–0:05` · `5s`)
- **Direção visual (Remotion):** Cartela limpa de 5 segundos cortando imediatamente para a tela cheia real em `1920×1080`: **Claraterra · Demonstração Técnica ao Vivo · `proposal.contardi.dev`**.
- **`spoken_text`:**
  > Esta é a demonstração ao vivo do Claraterra.
- **`caption_text`:**
  > Demonstração técnica ao vivo do Claraterra (proposal.contardi.dev).

---

### `D02_mapa_satelite_sorriso` (`0:05–0:29` · `24s`)
- **Cues de gravação (Playwright na aba `Mapa & Busca`):**
  1. `0:05–0:10`: Visão nacional com 27 bolhas (**`8.453.552` imóveis · `3,40 GiB` ZSTD**) → hover em MG (`1,17M`) → clique em **MT (`217k`)**.
  2. `0:10–0:18`: Zoom suave `z10 → z13` em Sorriso/MT → ativa **`Satélite`** (`#base-sat`) → zoom **`z14`**.
  3. `0:18–0:29`: Clique no imóvel vermelho **`MT-5107925-A1B3A7F0670C45C495217AE053D081B5`** (`Nota D`, `277,8 ha`, `Ativo`, `98,8%` sobreposição). Mostra `#inspector` com `0 CPF`, `GeoID` e link direto oficial do SICAR.
- **`spoken_text`:**
  > Começamos no mapa nacional: oito milhões, quatrocentos e cinquenta e três mil imóveis nos vinte e sete estados em três vírgula quatro gigabytes. Entramos em Mato Grosso, ativamos satélite no zoom catorze em Sorriso e clicamos nesse imóvel vermelho nota D: o inspetor abre na hora com noventa e oito vírgula oito por cento de sobreposição, zero CPF e link oficial do SICAR.
- **`caption_text`:**
  > Mapa nacional: 8.453.552 imóveis (27 UFs · 3,40 GiB ZSTD). Zoom satélite (z14) em Sorriso/MT → imóvel vermelho Nota D (98,8% sobreposição), 0 CPF e link oficial SICAR.

---

### `D03_inspetor_7_camadas_openasv` (`0:29–0:59` · `30s`)
- **Cues de gravação (Playwright no Inspetor Lateral com sidecar nacional `data/assessment_v2` ativo):**
  1. `0:29–0:44`: Rola o painel **7 Camadas Federais (`EPSG:6933` · `< 37 ms`)** mostrando todas as 7 camadas com status, área em hectares, percentual e selo SHA-256: **IBAMA Embargos**, **FUNAI TI**, **ICMBio UC**, **INCRA Quilombolas**, **SFB CNFP Tipo B**, **INPE PRODES (`≥ 2019` CMN e `≥ 2021` EUDR — 6 biomas)** e **Camada 7 `OpenASV-SINAFLOR`**.
  2. `0:44–0:59`: Destaca o selo neutro *Do No Harm* (`asv_federal_publicada` — um dos `127.504` imóveis nacionais com ASV federal cobrindo ≥ 85% do PRODES — ou `sem_poligono_federal_conferencia_estadual` com aviso de conferência estadual / TCA / PRA / PRAD) e mostra o badge **Material vs. Border-Sliver (`< 0,5 ha` e `< 1%`)**.
- **`spoken_text`:**
  > No mesmo inspetor, o sidecar nacional de duzentos e sessenta e seis megabytes consulta em menos de trinta e sete milissegundos todas as sete camadas federais em EPSG seis nove três três: IBAMA, FUNAI, ICMBio, Quilombolas, Florestas Tipo B, PRODES dos seis biomas e a Camada Sete Open A-S-V SINAFLOR. O status é estritamente neutro: aponta se há autorização federal publicada ou se recomenda conferência estadual e Termo de Compromisso, separando sobreposição material de ruído de borda.
- **`caption_text`:**
  > Sidecar Nacional assessment_v2 (27/27 UFs · 266,41 MiB · < 37 ms · EPSG:6933): 7/7 camadas federais + OpenASV-SINAFLOR neutra (Do No Harm · 127.504 com asv_federal_publicada) + filtro Material vs. Border-Sliver (< 0,5 ha e < 1%).

---

### `D04_dossie_traces_bonus_cli` (`0:59–1:38` · `39s`)
- **Cues de gravação (Playwright — Dossiê 1-Clique + TRACES NT + Bônus Verde + Terminal CLI):**
  1. `0:59–1:14`: Clica em **`Gerar Dossiê 1-Clique`** → abre o dossiê executivo (`dossier.html` / `dossier.json`) exibindo: enquadramento **CMN 5.193/2024**, gatilho `> 300 ha` **CMN 5.267/2025** (Manifesto STAC/DETER), faixa **CMN 5.303/2026**, aviso obrigatório **Lista Suja MTE**, hashes SHA-256 das regras YAML e clique em **`Exportar GeoJSON TRACES NT`** (mostrando badge `EPSG:4326 · ≥ 6 casas · corte 4 ha · Area float · ≤ 25 MB`).
  2. `1:14–1:28`: Seleciona um imóvel da agricultura familiar (**`IRU`, `≤ 4 MF`, `AT`, limpo**) e destaca o card **`Modo Bônus Verde — Triagem Nível 1`**, com encaminhamento para **`Agro Brasil + Sustentável` (MAPA/Serpro, 0,5 p.p.)**, PRONAF, EUDR e PSA — destacando o aviso explícito: *não substitui análise estadual de APP/RL 5 m*.
  3. `1:28–1:38`: Corte limpo (10s) para terminal rodando `python -m sicar_datahub.cli.claraterra_local --mte-csv ...` em lote local: exibe na tela `HTTP 206 Range GETs` + `portfolio_bytes_uploaded: 0` + `cpf_fields_transmitted: 0` + geração de `privacy_receipt.json` com SHA-256.
- **`spoken_text`:**
  > Com um clique, geramos o Dossiê Auditável completo com hash SHA duzentos e cinquenta e seis das regras: C-M-N cinco mil cento e noventa e três, gatilho acima de trezentos hectares da cinco mil duzentos e sessenta e sete, cronograma da cinco mil trezentos e três, aviso da Lista Suja do M-T-E e exportação estrita em GeoJSON TRACES N-T para a E-U-D-R. Em imóveis até quatro módulos fiscais, acende o Modo Bônus Verde — triagem nível um para encaminhar ao Agro Brasil Mais Sustentável do Serpro, deixando claro que não substitui a análise estadual de APP e Reserva Legal. E para bancos e cooperativas, o C-L-I Zero Data Egress cruza carteiras e M-T-E localmente via Range GETs: zero bytes de carteira e zero CPFs enviados pela rede.
- **`caption_text`:**
  > Dossiê 1-Clique (CMN 5.193 / 5.267 >300 ha / 5.303 / EUDR + aviso MTE + SHA-256) + GeoJSON TRACES NT (EPSG:4326 · ≥6 casas · ≤25 MB) + Bônus Verde ≤ 4 MF (Triagem Nível 1 → Serpro AB+S; não substitui APP/RL 5 m) + CLI claraterra_local (0 bytes carteira · 0 CPFs na rede).

---

### `D05_dpg_global_colombia_yaml` (`1:38–2:09` · `31s`)
- **Cues de gravação (Playwright na aba `DPG Global (Colômbia)`):**
  1. `1:38–1:50`: Clica na aba **`DPG Global (Colômbia)`** → carrega o mapa real da Colômbia com as **9.260 parcelas UAF (ANT)**, **1.941 RUNAP (PNN)** e **989 Resguardos Indígenas (ANT)** (`52,54 MiB` · `CC BY-SA 4.0`) + KPIs reais (`4,15 s` cruzamento nacional · `6.551` elegíveis · `518` slivers salvos · `2.191` impedimentos).
  2. `1:50–2:00`: Zoom na Amazônia colombiana (**Leticia**): clica em `CO-ANT-UAF-6712` (`75,7 ms` p50 em `EPSG:6933`) e em `CO-ANT-UAF-6708` (`alerta_borda_revisao` — apenas `0,0025 ha` / `25 m²`, salvo de bloqueio cego).
  3. `2:00–2:09`: Clica em **`Ver Regra YAML (Rule-as-Code)`**, exibindo `rules/international_eudr_demo.yaml` + SHA-256 + badge **`0 linhas de código alteradas no motor`** + matriz dos **9 indicadores UN DPGA**.
- **`spoken_text`:**
  > Agora trocamos para a aba D-P-G Global Colômbia. Sem mudar uma linha de código do motor, o mesmo mapa e o mesmo DuckDB cruzam nove mil duzentas e sessenta parcelas oficiais da Colômbia contra parques RUNAP e resguardos indígenas em quatro vírgula quinze segundos. Em Letícia, na Amazônia colombiana, cada parcela responde em setenta e cinco milissegundos — salvando quinhentos e dezoito casos de borda — guiados apenas por este arquivo declarativo em YAML, cumprindo os nove indicadores da U-N D-P-G-A.
- **`caption_text`:**
  > Aba DPG Global (Colômbia · CC BY-SA 4.0 · 52,54 MiB): 9.260 UAFs × 1.941 RUNAP × 989 Resguardos em 4,15 s (Leticia: 75,7 ms · 518 slivers salvos). Regra declarativa international_eudr_demo.yaml (SHA-256) · 0 linhas alteradas · 9 indicadores UN DPGA.

---

### `D06_nlp_gargalos_benchmark` (`2:09–2:36` · `27s`)
- **Cues de gravação (Playwright — Busca NLP + Abas `Gargalos do CAR` e `Velocidade & Guia`):**
  1. `2:09–2:16`: Rápido retorno à busca NLP offline: **`imóveis ativos em Alfenas até 4 módulos fiscais`** → resolve IBGE `3101607` offline (`5.571` municípios, `0` LLM) e mostra SQL auditável + export GeoParquet 1.1 (validado PyQGIS 4.4.1 / GDAL 3.13.3) e `/ogc`.
  2. `2:16–2:24`: Abre **`Gargalos do CAR`**: painel das 27 UFs (`6,27M` aguardando análise · `7,89 anos` de idade média · municípios prioritários).
  3. `2:24–2:36`: Abre **`Velocidade & Guia`**, clica ao vivo em **`⚡ Medir consulta MG no navegador`** e mostra o resultado em tempo real + cards do benchmark reproduzível (`40` consultas: `1.035,5 ms → 36,58 ms`; `SeaweedFS 4.58` real: `18` GETs `206`, `3,31%` lido; `assessment_v2 < 37 ms`; **`57` testes automatizados**).
- **`spoken_text`:**
  > Na busca em português, cem por cento offline sobre os cinco mil quinhentos e setenta e um municípios do IBGE, consultamos Alfenas com SQL auditável e exportação Geo Parquê e O-G-C. Em Gargalos do CAR, gestores públicos monitoram a fila de seis vírgula vinte e sete milhões de imóveis nos vinte e sete estados. E em Velocidade e Guia, medimos Minas Gerais ao vivo no navegador junto aos nossos benchmarks reproduzíveis e cinquenta e sete testes automatizados.
- **`caption_text`:**
  > NLP offline (5.571 IBGE · 0 LLM + SQL) · GeoParquet 1.1 (PyQGIS/GDAL) + /ogc · Gargalos 27 UFs (6,27M fila · 7,89 anos) · Benchmark ao vivo MG + 40 consultas em 36,58 ms + SeaweedFS 3,31% + 57 testes automatizados.

---

### `D07_encerramento` (`2:36–2:42` · `6s`)
- **Direção visual (Remotion):** Cartela limpa de 6 segundos: **Claraterra · `GPL-3.0-or-later` · UN DPGA · `https://proposal.contardi.dev/` · `github.com/urielcontardi/claraterra` · InovaCAR · Desafio 3**.
- **`spoken_text`:**
  > Claraterra: código aberto Gê Pê Éle três, ao vivo em proposal ponto contardi ponto dev.
- **`caption_text`:**
  > Claraterra · GPL-3.0-or-later · UN DPGA · Ao vivo em https://proposal.contardi.dev/ · InovaCAR · Desafio 3.

---

## Checklist Técnico de Gravação (`Claraterra` — Etapa B2)
1. **Backend com sidecar nacional `assessment_v2` + prova internacional Colômbia habilitados:**
   ```bash
   CAR_ASSESSMENT_V2_DIR="$PWD/data/assessment_v2" \
     .venv/bin/uvicorn sicar_datahub.api.main:app --host 127.0.0.1 --port 8501
   ```
2. **Qualidade visual:** Playwright em `1920×1080`, `device_scale_factor=1`, 30 fps, cursor suave com ripple verde visível, pausa curta antes dos cliques e terminal de alto contraste para a demonstração do CLI `claraterra_local`.
3. **Métricas finais verificadas:** **`02:19.95` (`139,95 s`)** · **`33,25 MiB` (`34.862.243 B`)** · SHA-256 **`8c29fadd7183072d34007755f47c472979e35e7788e2101526c92d276f3bc69d`**, com **~91,3% de tela cheia ao vivo** e `40,0 s` de folga abaixo do teto de `3:00`.
4. **Stems limpos:** `video/stems/claraterra_prototipo_no_voice.mp4` (`33,25 MiB`), `video/stems/claraterra_prototipo_bgm.wav` (`23,88 MiB`) e `video/stems/claraterra_prototipo_voice_only.wav` (`23,54 MiB`).
5. **Auditoria visual e editorial:** 8 keyframes (`D01`–`D06`) inspecionados — marca única **Claraterra**, 0 ocorrências de marca legada, zero menção a normas CMN revogadas, zero rótulo acusatório em `OpenASV-SINAFLOR`, aviso explícito de que o Modo Bônus Verde não substitui APP/RL 5 m e zero alegação de certificação formal OGC TEAM Engine ainda.
