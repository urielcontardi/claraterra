# Roteiro Final — Vídeo 2: Demonstração Técnica do Protótipo (`CAR-ZeroLoad`)

- **Evento:** InovaCAR · Ciclo 1 · Fase 1 · Desafio 3 (Ampliando o acesso aos dados do CAR)
- **Marca única:** **CAR-ZeroLoad** · **Demo ao vivo:** `https://proposal.contardi.dev/`
- **Formato alvo:** `1920×1080` · 30 fps · H.264 (`yuv420p`) · MP4 `+faststart` · Narração em português brasileiro natural + legendas técnicas sincronizadas
- **Duração alvo:** **`158–164s` (`~2m41s`)** — estritamente **`< 172s`** (margem segura abaixo do teto de `3:00` do Edital nº 299/2026)
- **Princípio de direção:** **~94% de tela real do sistema ao vivo de ponta a ponta** (apenas 5s de abertura e 5s de encerramento). Cursor suave visível, cliques com ripple nítido e 100% aderente aos rótulos verificáveis da interface.

---

## Mapa de Cenas e Cronometragem

| Cena ID | Janela | Duração | Captura / Tela ao Vivo | Funcionalidades Demonstradas |
|---|---|---:|---|---|
| `D01_abertura` | `0:00–0:05` | `5s` | Cartela curta Remotion | **CAR-ZeroLoad · Demonstração Técnica ao Vivo** |
| `D02_mapa_satelite` | `0:05–0:36` | `31s` | Aba `Mapa & Busca` (ao vivo) | 27 UFs (`8,45M`) → MT → Satélite `z14` → imóvel vermelho (`Nota D`, `98,8%`, 0 CPF, link SICAR) |
| `D03_piloto_mt` | `0:36–1:03` | `27s` | Inspetor Lateral + Sidecar MT (ao vivo) | Piloto Ambiental Real MT (`9.943 imóveis`) × **IBAMA / FUNAI / ICMBio** (`EPSG:6933`) + pré-triagem |
| `D04_nlp_datas_sql` | `1:03–1:30` | `27s` | Barra NLP + `Filtros do recorte` (ao vivo) | Busca em português (5.571 municípios IBGE) + filtro `Desde 2024` + **SQL auditável offline** |
| `D05_export_ogc_lote` | `1:30–2:02` | `32s` | Exportação + `/ogc` + Aba `Pré-triagem` | **GeoParquet 1.1** (validado PyQGIS/GDAL `EPSG:4674`) + `/ogc` + Simulador em Lote (`0 CPF`, 5 casos) |
| `D06_gargalos_bench` | `2:02–2:36` | `34s` | Abas `Gargalos do CAR` & `Velocidade & Guia` | Painel 27 UFs (`6,27M` fila) + clique ao vivo `⚡ Medir consulta MG` + frio/warm + SeaweedFS Range |
| `D07_encerramento` | `2:36–2:41` | `5s` | Cartela curta Remotion | `CAR-ZeroLoad` · `GPL-3.0` · `https://proposal.contardi.dev/` |
| **TOTAL** | **`0:00–2:41`** | **`161s`** | — | **~151s de tela real + 10s de abertura/encerramento (`< 172s`)** |

---

## Roteiro Detalhado por Cena (`spoken_text` + `caption_text` + Cues de Gravação)

### `D01_abertura` (`0:00–0:05` · `5s`)
- **Direção visual (Remotion):** Cartela limpa de 5 segundos cortando direto para a interface real em `1920×1080`: **CAR-ZeroLoad · Demonstração Técnica ao Vivo · `proposal.contardi.dev`**.
- **`spoken_text`:**
  > Esta é a demonstração técnica ao vivo do CAR Zero Load.
- **`caption_text`:**
  > Demonstração técnica ao vivo do CAR-ZeroLoad (proposal.contardi.dev).

---

### `D02_mapa_satelite` (`0:05–0:36` · `31s`)
- **Cues de gravação (Playwright na aba `Mapa & Busca`):**
  1. `0:05–0:10`: Visão nacional com 27 bolhas (`8.453.552 imóveis`) → hover em MG (`1,17M`) → clique em **MT (`217k`)**.
  2. `0:10–0:20`: Zoom suave `z10 → z12 → z13` em Sorriso/MT → clica em **`Satélite`** (`#base-sat`) → zoom **`z14`**.
  3. `0:20–0:36`: Clique no imóvel vermelho **`MT-5107925-A1B3A7F0670C45C495217AE053D081B5`** (`Nota D`, `277,8 ha`, `Ativo`, `98,8%` sobreposição). Abre `#inspector`, destaca `Resposta sem campo de CPF`, `GeoID` e rola até o link oficial do SICAR.
- **`spoken_text`:**
  > Começamos na visão nacional: oito vírgula quarenta e cinco milhões de imóveis nos vinte e sete estados em três vírgula quatro gigabytes particionados. Entramos em Mato Grosso e ativamos o modo satélite no zoom catorze, alinhando as divisas sobre lavouras e matas. Clicando nesse imóvel vermelho em Sorriso, o inspetor mostra na hora: nota D, noventa e oito vírgula oito por cento de sobreposição, código sem CPF e link oficial do SICAR.
- **`caption_text`:**
  > Visão nacional: 8,45 milhões de imóveis (27 UFs · 3,40 GiB ZSTD). Em MT, o Satélite (z14) encaixa divisas sobre lavouras e matas. Clique no imóvel vermelho em Sorriso (Nota D · 98,8% sobreposição): GeoID sem CPF e link oficial SICAR.

---

### `D03_piloto_mt` (`0:36–1:03` · `27s`)
- **Cues de gravação (Playwright com `CAR_ASSESSMENT_DIR=data/raw/phase2-pilot-mt-20261219`):**
  1. `0:36–0:44`: Abre imóvel real do piloto no noroeste de MT (`bbox [-59.4, -10.6, -57.7, -8.9]`, ex.: ponto `(-59.3484, -10.5840)` com match no sidecar `assessment.parquet`).
  2. `0:44–1:03`: Foco nos temas independentes em **`EPSG:6933`** — **IBAMA (embargos)**, **FUNAI (Terras Indígenas)**, **ICMBio (UCs federais)** e sobreposições **IRU×IRU / IRU×AST-PCT** — mostrando `Interseção detectada`, `Sem interseção no recorte`, proveniência SHA-256 e rótulo honesto **`Revisão sugerida`**.
- **`spoken_text`:**
  > Agora abrimos um imóvel do nosso piloto ambiental real no noroeste de Mato Grosso: nove mil novecentos e quarenta e três imóveis cruzados em projeção equivalente EPSG seis nove três três contra bases públicas do IBAMA, FUNAI e ICMBio, com manifesto SHA duzentos e cinquenta e seis. A tela diferencia interseção detectada, ausência no recorte e dado não avaliado, emitindo pré-triagem de revisão sugerida — nunca decisão automática de crédito.
- **`caption_text`:**
  > Piloto Ambiental Real MT (9.943 imóveis · EPSG:6933): cruzamento com IBAMA (989), FUNAI (29) e ICMBio (72) com manifesto SHA-256. Estados explícitos e pré-triagem cadastral honesta ("Revisão sugerida") — sem substituir parecer oficial.

---

### `D04_nlp_datas_sql` (`1:03–1:30` · `27s`)
- **Cues de gravação (Playwright na aba `Mapa & Busca`):**
  1. `1:03–1:11`: Digita em `#nl-input`: **`imóveis ativos em Alfenas até 4 módulos fiscais`** e clica em **`Buscar`**.
  2. `1:11–1:20`: Expande **`Ver consulta técnica auditável`** (`#nl-sql-wrap`) mostrando o código IBGE `3101607` e o SQL gerado offline.
  3. `1:20–1:30`: Abre **`Filtros do recorte`** (`#filter-group`), clica em **`Desde 2024`** (`[data-date-preset="2024"]`) e **`Aplicar no mapa`** (`#btn-apply`), filtrando instantaneamente.
- **`spoken_text`:**
  > Na busca em português natural, digitamos: imóveis ativos em Alfenas até quatro módulos fiscais. Nosso interpretador determinístico, cem por cento offline sobre os cinco mil quinhentos e setenta e um municípios do IBGE, resolve o código oficial sem nenhum modelo pago de IA e expõe o SQL para auditoria. Aplicando o atalho desde dois mil e vinte e quatro, o mapa recorta os imóveis instantaneamente.
- **`caption_text`:**
  > Busca em português 100% offline (5.571 municípios IBGE · zero LLM pago): resolve Alfenas (IBGE 3101607) e exibe SQL auditável. Atalho de data "Desde 2024" filtra o mapa instantaneamente antes do download.

---

### `D05_export_ogc_lote` (`1:30–2:02` · `32s`)
- **Cues de gravação (Playwright — Exportação, `/ogc` e Aba `Pré-triagem`):**
  1. `1:30–1:40`: Clica em **`GeoParquet`** (`[data-export="geoparquet"]`) com badge discreto `GeoParquet 1.1 (WKB + EPSG:4674) · validado em PyQGIS 4.4.1 / GDAL 3.13.3`.
  2. `1:40–1:47`: Abre **`/ogc`** (link `API geográfica`) exibindo a coleção `imoveis` em `OGC API Features`.
  3. `1:47–2:02`: Entra na aba **`Pré-triagem`** (`[data-view="credit"]`), clica em **`Testar carteira real (5 casos A → D)`** (`#btn-run-diverse-demo`) e mostra os 5 imóveis reais analisados em lote sem CPF, com latência em `#esg-latency-badge`.
- **`spoken_text`:**
  > Com o recorte pronto, exportamos em CSV, GeoJSON ou Geo Parquê um ponto um — validado em PyQGIS quatro ponto quatro e GDAL três ponto treze com SIRGAS dois mil. Também servimos a coleção em padrão OGC API Features na rota barra ogc. Na aba Pré-triagem, bancos e cooperativas analisam carteiras em lote — cinco imóveis reais de uma vez, sem expor nenhum CPF.
- **`caption_text`:**
  > Exportação seletiva em GeoParquet 1.1 (validado em PyQGIS 4.4.1 / GDAL 3.13.3 · EPSG:4674) + OGC API Features (`/ogc`). Aba Pré-triagem: simulador de carteira em lote (5 imóveis A→D) com 0 CPF na resposta.

---

### `D06_gargalos_bench` (`2:02–2:36` · `34s`)
- **Cues de gravação (Playwright — Abas `Gargalos do CAR` e `Velocidade & Guia`):**
  1. `2:02–2:14`: Abre **`Gargalos do CAR`** (`[data-view="bottlenecks"]`): KPIs das 27 UFs (`8,45M` imóveis · `6,27M` aguardando análise · `7,89 anos` de idade média), gráficos e municípios críticos.
  2. `2:14–2:36`: Abre **`Velocidade & Guia`** (`[data-view="speed"]`), clica ao vivo em **`⚡ Medir consulta MG no navegador`** (`#btn-live-bench`), mostra o banner real no navegador + cards do benchmark reproduzível (frio `103,87 ms`; 40 consultas `984,44 → 33,68 ms` warm; SeaweedFS 4.58 real `18 GETs 206 · 3,31%` lido; Serra do Navio `6,76 MB → 13,2 KB`) e Dicionário/Guias.
- **`spoken_text`:**
  > Em Gargalos do CAR, gestores públicos acompanham os vinte e sete estados: seis vírgula vinte e sete milhões de imóveis na fila, idade média de quase oito anos e os municípios prioritários. Por fim, em Velocidade e Guia, medimos uma consulta em Minas Gerais ao vivo no navegador, junto ao benchmark reproduzível: quarenta consultas caindo de novecentos e oitenta e quatro para trinta e três milissegundos no cache aquecido, e leitura parcial de três vírgula trinta e um por cento no Seaweed Ésse Três.
- **`caption_text`:**
  > Gargalos do CAR (27 UFs): 6,27M aguardando análise · 7,89 anos idade média. Velocidade & Guia: medição ao vivo em MG + benchmark reproduzível (40 consultas: 984,4 ms frio → 33,7 ms cache LRU) + SeaweedFS 4.58 real (18 GETs 206 · 3,31% lido).

---

### `D07_encerramento` (`2:36–2:41` · `5s`)
- **Direção visual (Remotion):** Cartela limpa de 5 segundos: **CAR-ZeroLoad · GPL-3.0 · `https://proposal.contardi.dev/` · InovaCAR · Desafio 3**.
- **`spoken_text`:**
  > CAR Zero Load: código aberto GPL três, ao vivo em proposal ponto contardi ponto dev.
- **`caption_text`:**
  > CAR-ZeroLoad · GPL-3.0 · Ao vivo em https://proposal.contardi.dev/ · InovaCAR · Desafio 3.

---

## Checklist Técnico de Gravação para Onda 2
1. **Backend com sidecar ambiental real de MT habilitado:**
   ```bash
   CAR_ASSESSMENT_DIR="$PWD/data/raw/phase2-pilot-mt-20261219" \
     .venv/bin/uvicorn sicar_datahub.api.main:app --host 127.0.0.1 --port 8501
   ```
2. **Qualidade visual:** Playwright em `1920×1080`, `device_scale_factor=1`, 30 fps, cursor suave com ripple verde visível e pausas curtas antes dos cliques.
3. **Orçamento de fala calibrado:** ~375 palavras faladas → **~150–162s** incluindo aberturas/pausas (`< 172s`, folga real para o limite de `3:00`).
4. **Higiene visual:** marca única **CAR-ZeroLoad**, rótulos honestos de pré-triagem cadastral, zero alegação de certificação OGC formal e tela limpa sem barra de favoritos.
