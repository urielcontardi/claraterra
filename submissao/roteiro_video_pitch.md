# Roteiro Final — Vídeo 1: Pitch Executivo Desduplicado (`CAR-ZeroLoad`)

- **Evento:** InovaCAR · Ciclo 1 · Fase 1 · Desafio 3 (Ampliando o acesso aos dados do CAR)
- **Marca única:** **CAR-ZeroLoad** · **Demo ao vivo:** `https://proposal.contardi.dev/`
- **Formato entregue:** `1920×1080` · 30 fps · H.264 (`+faststart`) · AAC estéreo · Narração `pt-BR-AntonioNeural` (`rate=+17%`) + legendas técnicas sincronizadas
- **Duração final verificada:** **`2m36,7s` (`156,72s` · `4.701 frames`)** — estritamente `< 170s` (**23,3s de folga** abaixo do teto de `3:00` do Edital nº 299/2026)
- **Tamanho / SHA-256:** **`14,18 MB`** (`14.870.828 bytes`) · `cf8ba1099f914ec49988952ec42b0fbad3b261aa856dce9604c61ba9bbdd7fa4`
- **Complementaridade 100% (ZERO repetição com o Vídeo 2):** este vídeo é um **Pitch Executivo + Arquitetura + Impacto + Negócio** puro em **6 cenas editoriais/SVG**, com **0 segundos de repetição** das capturas de tela ao vivo do Vídeo 2 (`CAR-ZeroLoad_Prototipo_Final_3min.mp4`), encerrando com ponte direta para a demonstração prática.
- **Regra editorial:** 100% verdade verificável no código e em `data/benchmarks/benchmark_results.json` (rodada final de 20/12/2026 15:22 UTC). Reconhece com precisão o que `consulta.car.gov.br` (`dsp-*`) já entrega e evita qualquer exagero sem lastro.

---

## Mapa de Cenas e Cronometragem (Final Medida)

| Cena ID | Janela | Duração | Tipo Visual | Objetivo Estratégico |
|---|---|---:|---|---|
| `P01_gancho` | `0:00–0:20` | `19,53s` | Motion Editorial Escuro (`#0D1B16`) | Escala real: `8.453.552` imóveis · `27` UFs · `840,6M ha` · `6,27M` na fila (`7,9 anos`) |
| `P02_dor_real` | `0:20–0:39` | `19,43s` | Comparativo Editorial (`#F6F8F5`) | Honestidade sobre `consulta.car.gov.br` (`dsp-*`) vs. **abismo do tudo-ou-nada** |
| `P03_slide_hoje` | `0:39–0:56` | `17,06s` | **Slide A SVG Full-Screen** | Fluxo atual sem exageros: WMS 1-a-1 (WAF/CAPTCHA) vs. `.gpkg/.csv` monolítico no S3 + GeoServer WFS + filtro na ponta |
| `P04_slide_arquitetura` | `0:56–1:33` | `37,17s` | **Slide B SVG Full-Screen (4 Camadas)** | SeaweedFS S3 (`3,40 GiB`) · GeoParquet 1.1 (`PyQGIS/GDAL · EPSG:4674`) · HTTP Range `206` (`3,31%` lido · AP `6,76 MB → 13,2 KB`) · DuckDB Pool + Cache LRU (`36,58 ms` / `0,72 ms/req`) + OGC + Piloto MT |
| `P05_impacto_ecossistema` | `1:33–2:05` | `31,31s` | **Slide Visual — Impacto nos 3 Públicos** | 3 cards editoriais + fluxos de valor: Governo (`9.943` imóveis MT · IBAMA `989`, FUNAI `29`, ICMBio `72`), Pesquisa & GIS (`5.571` IBGE offline + SQL), Bancos & Cadeias (`0 CPF` · `374,27 ms` · HMAC · CMN 5.081 / EUDR) |
| `P06_tco_escala_cta` | `2:05–2:37` | `31,51s` | Motion Editorial Escuro (`#0D1B16`) | `GPL-3.0`, TCO Ano 1 ref. `R$ 49,5 mil`, modelo gratuito + SLA/conectores, roteiro Fase 2 (`12 semanas`), CTA `proposal.contardi.dev` e ponte para o Vídeo do Protótipo |
| **TOTAL** | **`0:00–2:37`** | **`156,72s`** | **0% sobreposição c/ Vídeo 2** | **Folga de `23,3s` abaixo do limite de `3:00` (`180s`)** |

---

## Roteiro Detalhado por Cena (`spoken_text` + `caption_text`)

### `P01_gancho` (`0:00–0:20` · `19,53s`)
- **Direção visual (Remotion — `#0D1B16`):** Abertura tipográfica de alto contraste com 4 cards animados: **`8.453.552`** imóveis rurais reais (27 UFs · `3,40 GiB` ZSTD), **`840,6M ha`**, **`6,27M`** cadastros na fila (média `7,9 anos` / `7,89 anos`) e **`CAR-ZeroLoad`** (`GPL-3.0 · Desafio 3`).
- **`spoken_text`:**
  > O CAR reúne oito milhões, quatrocentos e cinquenta e três mil imóveis reais nos vinte e sete estados — oitocentos e quarenta vírgula seis milhões de hectares e seis vírgula vinte e sete milhões na fila, com média de sete vírgula nove anos. Para o Desafio Três do Inova CAR, criamos o CAR Zero Load: consulta seletiva, aberta e em milissegundos.
- **`caption_text`:**
  > O CAR reúne 8.453.552 imóveis reais nas 27 UFs — 840,6M ha e 6,27M na fila (média de 7,9 anos). Para o Desafio 3 do InovaCAR, criamos o CAR-ZeroLoad: consulta seletiva, aberta e em milissegundos.

---

### `P02_dor_real` (`0:20–0:39` · `19,43s`)
- **Direção visual (Remotion — `#F6F8F5`):** Comparativo editorial em 3 colunas: `O que já funciona hoje` (`consulta.car.gov.br` / `dsp-*`: mapa amarelo WMS 1-a-1 + pacotes estaduais no SeaweedFS S3), `O abismo do tudo-ou-nada` (WAF/CAPTCHA na automação, download integral da UF, sem lote `0 CPF`, sem GeoParquet/OGC) e `Ponte CAR-ZeroLoad` (read-only sobre o SeaweedFS S3 oficial).
- **`spoken_text`:**
  > O portal oficial e a base aberta Dê Ésse Pê já resolvem a consulta humana um a um no mapa amarelo e publicam pacotes estaduais no Seaweed Ésse Três. O problema é o abismo do tudo ou nada: quem precisa de recortes filtrados, análise em lote, Quê Gis e Ó Gê Cê ou acesso programático ainda enfrenta bloqueio contra robôs ou precisa baixar o estado inteiro.
- **`caption_text`:**
  > O consulta.car.gov.br (dsp-*) já resolve a consulta humana 1-a-1 no mapa amarelo WMS e publica pacotes estaduais no SeaweedFS S3. Mas cria o abismo do tudo-ou-nada: recortes filtrados, análise em lote, QGIS/OGC e acesso programático esbarram em WAF/CAPTCHA ou no download integral da UF.

---

### `P03_slide_hoje` (`0:39–0:56` · `17,06s`)
- **Direção visual (Slide A SVG Full-Screen — `Hoje · O Gargalo Real`):** 4 diagramas vetoriais limpos sem exageros: (01) `WMS 1-a-1 vs. Lote` (`WAF/CAPTCHA`), (02) `Pacote Estadual S3` (`.gpkg/.csv` monolítico + `GeoServer WFS`), (03) `Filtro na Ponta` (download integral da UF → `> 99%` descartado localmente; exemplo AP `6,76 MB` para 41 imóveis), (04) `Tudo-ou-Nada` (sem pré-filtragem, sem lote `0 CPF`, sem GeoParquet/OGC).
- **`spoken_text`:**
  > Hoje o fluxo oscila entre dois extremos. No portal um a um, proteções contra automação travam rotinas técnicas e carteiras. Nos pacotes estaduais monolíticos no Ésse Três e no Géo Sérver, extrair um único município ou lote obriga transferir e filtrar milhões de registros excedentes.
- **`caption_text`:**
  > Slide A — Hoje · O Gargalo Real: dois extremos sem meio-termo. Na consulta web 1-a-1 WMS, barreiras WAF/CAPTCHA travam automação e carteiras. Nos pacotes estaduais monolíticos (.gpkg/.csv) no S3 e no GeoServer WFS, transfere-se e filtra-se milhões de registros excedentes.

---

### `P04_slide_arquitetura` (`0:56–1:33` · `37,17s`)
- **Direção visual (Slide B SVG Full-Screen — `Nossa Arquitetura · 4 Camadas sobre o SeaweedFS S3 Oficial`):** 4 diagramas vetoriais grandes: (01) `SeaweedFS S3` (`27 UFs · 3,40 GiB ZSTD`, read-only), (02) `GeoParquet 1.1` (`PyQGIS/GDAL · EPSG:4674`, leitura colunar), (03) `HTTP Range 206 + BBOX` (`SeaweedFS 4.58 real: 18 GETs 206 · só 3,31% lido` · `Serra do Navio/AP: 6,76 MB → 13,2 KB`), (04) `DuckDB Pool + Cache LRU` (`36,58 ms` em 40 consultas · `0,72 ms/req` + `/ogc` + Piloto MT). Rodapé sincronizado com a rodada final de 20/12 (`MG 104,53 ms · MT 38,75 ms · Lote 374,27 ms · 40 cons.: 1.035,54 ms → 36,58 ms`).
- **`spoken_text`:**
  > O CAR Zero Load acopla em quatro camadas, somente leitura, sobre o Seaweed Ésse Três oficial. Um: vinte e sete partições estaduais em três vírgula quatro gigabytes. Dois: Geo Parquê um ponto um colunar em SIRGAS dois mil, validado no Pi Quê Gis e Gê Dal. Três: HTTP Range duzentos e seis com índice espacial, lendo só três vírgula trinta e um por cento no Seaweed real — em Serra do Navio, o CSV caiu de seis vírgula setenta e seis megabytes para treze vírgula dois kilobytes. Quatro: pool Dâck Dê Bê com cache respondendo quarenta consultas em trinta e seis vírgula cinquenta e oito milissegundos, mais Ó Gê Cê e piloto ambiental.
- **`caption_text`:**
  > Slide B — Arquitetura 4 Camadas (read-only no SeaweedFS S3): 1) 27 UFs em 3,40 GiB ZSTD; 2) GeoParquet 1.1 (PyQGIS/GDAL · EPSG:4674); 3) HTTP Range 206 + BBOX (3,31% lido em SeaweedFS 4.58 real · Serra do Navio/AP: 6,76 MB → 13,2 KB); 4) DuckDB Pool + Cache LRU (36,58 ms em 40 consultas · 0,72 ms/req) + OGC (/ogc) + Piloto IBAMA/FUNAI/ICMBio.

---

### `P05_impacto_ecossistema` (`1:33–2:05` · `31,31s`)
- **Direção visual (Remotion — Slide Visual dos 3 Públicos, 0 clipes repetidos):** 3 cards editoriais com glifos SVG, KPIs verificados, selos de prova e micro-fluxos de valor:
  1. **Governo (MGI / SFB / OEMAs):** `9.943 imóveis` (Piloto MT `EPSG:6933` · IBAMA `989`, FUNAI `29`, ICMBio `72`), menos egress no S3 (`3,31%`), painel Gargalos nas 27 UFs (`6,27M` na fila · `7,89 anos`).
  2. **Pesquisa & GIS:** `5.571 IBGE` (NLP determinístico offline · `0 LLM`), GeoParquet 1.1 validado em `PyQGIS 4.4.1 / GDAL 3.13.3` (`EPSG:4674`), SQL auditável, MG `104,53 ms` / MT `38,75 ms`.
  3. **Bancos, Cooperativas & Cadeias:** `0 CPF · 374,27 ms` (lote 50 imóveis / 3 UFs), `GeoID` geométrico auxiliar, log LGPD v2 com `HMAC-SHA256`, base pronta para conectores `CMN 5.081` e `EUDR`.
- **`spoken_text`:**
  > O impacto atinge três públicos com provas medidas. Governo: menos carga no Ésse Três, painel de gargalos nas vinte e sete UFs e piloto ambiental em Mato Grosso cruzando nove mil novecentos e quarenta e três imóveis com IBAMA, FUNAI e ICMBio. Pesquisa e GIS: Geo Parquê pronto para Quê Gis e busca offline nos cinco mil quinhentos e setenta e um municípios do IBGE com Ésse Quê Éle auditável. Bancos e cadeias: pré-triagem em lote com zero CPF, auditoria H-MAC e base pronta para C M N cinco mil e oitenta e um e E-U-D-R.
- **`caption_text`:**
  > Impacto nos 3 públicos: Governo (MGI/SFB/OEMAs) — menos egress S3, Gargalos 27 UFs e Piloto MT (9.943 imóveis × IBAMA 989, FUNAI 29, ICMBio 72 · EPSG:6933). Pesquisa & GIS — GeoParquet 1.1 (PyQGIS/GDAL), NLP offline (5.571 municípios IBGE) + SQL auditável. Bancos & Cadeias — pré-triagem em lote (0 CPF), log LGPD v2 (HMAC-SHA256) e base CMN 5.081 / EUDR.

---

### `P06_tco_escala_cta` (`2:05–2:37` · `31,51s`)
- **Direção visual (Remotion — `#0D1B16`):** 3 cards executivos (`GPL-3.0 · R$ 49,5 mil` Ano 1 ref. / `R$ 37,8 mil` recorrente, `Núcleo Gratuito + SLA` corporativo, `34 Testes · 36,58 ms`) + trilha horizontal do **Roteiro de 12 Semanas na Fase 2** (`Sem. 1–4 Piloto S3 Oficial` → `Sem. 5–8 Docker & Certificação OGC` → `Sem. 9–12 Escala Socioambiental`) + CTA **`https://proposal.contardi.dev/`** e ponte direta para o Vídeo 2.
- **`spoken_text`:**
  > Código cem por cento aberto Gê Pê Éle três — mesma licença do Rural Environmental Registry — com TCO de referência de quarenta e nove mil e quinhentos reais no primeiro ano, zero lock-in e zero API paga de IA. Núcleo público gratuito sustentado por conectores e SLA corporativos. Na Fase Dois, em doze semanas: piloto no ambiente oficial, certificação Ó Gê Cê e escala ambiental. Teste em proposal ponto contardi ponto dev. No vídeo do Protótipo, veja tudo isso funcionando ao vivo na tela.
- **`caption_text`:**
  > GPL-3.0 (compatível Rural-Environmental-Registry) · TCO Ano 1 ref.: R$ 49,5 mil (0 lock-in · 0 API paga de IA) · 34 testes (32 nativos + 2 opt-in). Núcleo público gratuito + conectores/SLA corporativos · Fase 2 (12 semanas): piloto oficial, certificação OGC e escala ambiental. https://proposal.contardi.dev/ — No vídeo do Protótipo, veja tudo isso funcionando ao vivo na tela.

---

## Artefatos Gerados e Stems (Cláusula 13.1)
- **MP4 final:** `CAR-ZeroLoad_Pitch_Final_3min.mp4` (`2m36,7s` / `156,72s` · `14,18 MB` · SHA-256 `cf8ba1099f914ec49988952ec42b0fbad3b261aa856dce9604c61ba9bbdd7fa4`)
- **Stems sem voz:** `video/stems/pitch_no_voice.mp4` (`11,84 MB`) + `video/stems/pitch_bgm.wav` (`26,70 MB`)
- **Higiene de evidência:** 100% sincronizado com [`data/benchmarks/benchmark_results.json`](../data/benchmarks/benchmark_results.json) e [`ficha_evidencias_e_pendencias.md`](ficha_evidencias_e_pendencias.md).
