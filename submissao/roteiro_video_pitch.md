# Roteiro Final — Vídeo 1: Pitch Executivo (`CAR-ZeroLoad`)

- **Evento:** InovaCAR · Ciclo 1 · Fase 1 · Desafio 3 (Ampliando o acesso aos dados do CAR)
- **Marca única:** **CAR-ZeroLoad** · **Demo ao vivo:** `https://proposal.contardi.dev/`
- **Formato alvo:** `1920×1080` · 30 fps · H.264 (`yuv420p`) · MP4 `+faststart` · Narração em português brasileiro natural + legendas técnicas sincronizadas
- **Duração alvo:** **`158–164s` (`~2m40s`)** — estritamente **`< 172s`** (margem segura abaixo do teto de `3:00` do Edital nº 299/2026)
- **Regra editorial:** 100% verdade verificável no código e nos relatórios. Reconhecer com precisão o que `consulta.car.gov.br` (`dsp-*`) já entrega (mapa WMS 1-a-1 + pacotes estaduais no SeaweedFS S3) e focar na dor real do Desafio 3.

---

## Mapa de Cenas e Cronometragem

| Cena ID | Janela | Duração | Tipo Visual | Objetivo Estratégico |
|---|---|---:|---|---|
| `P01_abertura` | `0:00–0:16` | `16s` | Motion Remotion (Hero nacional) | Impacto imediato: 8,45M imóveis · 27 UFs · Desafio 3 |
| `P02_gargalo_real` | `0:16–0:39` | `23s` | Motion comparativo honesto | O que `dsp-*` já entrega vs. dor real (WAF/CAPTCHA, recortes, lotes sem CPF) |
| `P03_demo_relampago` | `0:39–1:09` | `30s` | Tela real (Playwright 1080p) | 27 UFs → MT Satélite `z14` → clique imóvel vermelho Nota D (`98,8%`) + Piloto MT |
| `P04_slide_hoje` | `1:09–1:24` | `15s` | **Slide A — Hoje · O Gargalo** | Muro entre consulta 1-a-1 (WAF/CAPTCHA) e pacotes estaduais inteiros no S3 |
| `P05_slide_arquitetura` | `1:24–1:51` | `27s` | **Slide B — Arquitetura 4 Camadas** | GeoParquet 1.1 + Range GETs em SeaweedFS (`3,31%` lido) + Serra do Navio (`6,76 MB → 13,2 KB`) |
| `P06_valor_ecossistema` | `1:51–2:19` | `28s` | Tela real (cortes dinâmicos) | Pré-Triagem em lote (0 CPF) + Gargalos nacionais + PyQGIS/GDAL + NLP 5.571 municípios |
| `P07_escala_tco_cta` | `2:19–2:40` | `21s` | Motion Remotion (Escala + TCO + CTA) | GPL-3.0, zero lock-in, R$ 49,5 mil/ano ref., sustentabilidade + `proposal.contardi.dev` |
| **TOTAL** | **`0:00–2:40`** | **`160s`** | — | **Folga de 20s para o limite de 3:00 (`180s`)** |

---

## Roteiro Detalhado por Cena (`spoken_text` + `caption_text`)

### `P01_abertura` (`0:00–0:16` · `16s`)
- **Direção visual (Remotion):** Fundo verde-floresta profundo (`#0E1A15`) com silhueta cartográfica das 27 UFs. Contadores animados: **`8.453.552 imóveis`** · **`27 estados`** · **`840,6 milhões de hectares`**. Selo superior: `InovaCAR · Ciclo 1 · Desafio 3`. Entra logotipo **CAR-ZeroLoad**.
- **`spoken_text`:**
  > O Cadastro Ambiental Rural reúne oito vírgula quarenta e cinco milhões de imóveis nos vinte e sete estados — oitocentos e quarenta milhões de hectares. Para o Desafio Três do Inova CAR, criamos o CAR Zero Load: consulta seletiva, aberta e em milissegundos.
- **`caption_text`:**
  > O CAR reúne 8,45 milhões de imóveis nas 27 UFs — 840,6 milhões de hectares. Para o Desafio 3 do InovaCAR, criamos o CAR-ZeroLoad: consulta seletiva, aberta e em milissegundos.

---

### `P02_gargalo_real` (`0:16–0:39` · `23s`)
- **Direção visual (Remotion):** Split-screen editorial. À esquerda: `consulta.car.gov.br (dsp-*)` — *Mapa WMS 1-a-1* + *Pacotes Estaduais no SeaweedFS S3*. À direita: 3 bloqueios reais — `1. WAF / CAPTCHA no acesso programático`, `2. Download territorial inteiro para recortes multi-atributo`, `3. Sem lote bancário (0 CPF) nem GeoParquet / OGC`.
- **`spoken_text`:**
  > O portal oficial e o projeto open source Dê Ésse Pê já entregam mapa um a um e pacotes estaduais no Seaweed Ésse Três. A dor está no meio: acesso programático sem bloqueio de robô, recortes por município, data e área, e lotes sem CPF ainda exigem baixar pacotes inteiros.
- **`caption_text`:**
  > O portal oficial (consulta.car.gov.br / dsp-*) já entrega mapa WMS 1-a-1 e pacotes estaduais no SeaweedFS S3. A dor real está no meio: acesso programático sem WAF/CAPTCHA, recortes multi-atributo/espaciais e lotes sem CPF ainda exigem baixar pacotes inteiros.

---

### `P03_demo_relampago` (`0:39–1:09` · `30s`)
- **Direção visual (Captura real Playwright 1920×1080 de `CAR-ZeroLoad`):**
  - `0:39–0:46`: Visão nacional 27 bolhas (`8,45M`) → clique em **MT (`217k`)** → zoom `z10 → z13`.
  - `0:46–0:55`: Modo **Satélite** + **`z14`** em Sorriso/MT → clique no imóvel vermelho (**Nota D · 277,8 ha · 98,8% sobreposição**), abrindo o Inspetor Lateral (`Resposta sem campo de CPF`, `GeoID`, link SICAR).
  - `0:55–1:09`: Corte limpo para o **Piloto Ambiental Real em MT (`9.943 imóveis`)**: cruzamento real em **`EPSG:6933`** com **IBAMA (989)**, **FUNAI (29)** e **ICMBio (72)** + selo `Pré-triagem: Revisão sugerida`.
- **`spoken_text`:**
  > Veja no sistema real. Dos vinte e sete estados, vamos a Mato Grosso até o satélite sobre as divisas. No imóvel vermelho em Sorriso, o inspetor mostra: nota D, noventa e oito vírgula oito por cento de sobreposição, código sem CPF e link do SICAR. E no piloto ambiental de Mato Grosso, nove mil novecentos e quarenta e três imóveis cruzaram com IBAMA, FUNAI e ICMBio — pré-triagem explicável sem substituir a análise oficial.
- **`caption_text`:**
  > Sistema real: das 27 UFs ao Satélite (z14) em MT. Clique no imóvel vermelho em Sorriso (Nota D · 98,8% sobreposição): GeoID sem CPF + link oficial SICAR. Piloto Ambiental MT: 9.943 imóveis cruzados (EPSG:6933) com IBAMA (989), FUNAI (29) e ICMBio (72) — pré-triagem explicável.

---

### `P04_slide_hoje` (`1:09–1:24` · `15s`)
- **Direção visual (Slide A — Remotion `Hoje · O Gargalo`):**
  - Fluxograma horizontal limpo: `SICAR / dsp-job` → `SeaweedFS S3 (CSV/GPKG estaduais)` dividindo em: (topo) `Portal Web WMS 1-a-1 [WAF/CAPTCHA]` e (base) `Download integral do estado → Filtro manual no GIS`.
- **`spoken_text`:**
  > Hoje, o acesso oscila entre dois extremos: consulta web um a um, protegida contra automação, ou download de pacotes estaduais inteiros no Ésse Três. Para um simples recorte municipal, transfere-se e processa-se um volume enorme de registros excedentes.
- **`caption_text`:**
  > Slide A — Hoje · O Gargalo: dois extremos — consulta web 1-a-1 sujeita a WAF/CAPTCHA ou download de pacotes estaduais inteiros no SeaweedFS S3 para filtrar localmente milhões de registros excedentes.

---

### `P05_slide_arquitetura` (`1:24–1:51` · `27s`)
- **Direção visual (Slide B — Remotion `Nossa Arquitetura · 4 Camadas sobre o SeaweedFS S3 Oficial`):**
  - Pilha de 4 camadas `read-only` acoplada ao `SeaweedFS S3` oficial:
    1. **Partições por UF:** 27 estados em **3,40 GiB** ZSTD;
    2. **GeoParquet 1.1 (`EPSG:4674`):** colunar + índices BBOX;
    3. **DuckDB Spatial + HTTP Range (`206`):** selo **`SeaweedFS 4.58 real: 18 Range GETs · só 3,31% lido`**;
    4. **API Aberta + OGC (`/ogc`) + Pool concorrente + LGPD v2 (HMAC).**
  - Selo de prova controlada no rodapé: `Serra do Navio/AP: mesmo CSV (41 imóveis) · corpo ASGI 6,76 MB → 13,2 KB (-99,8%)`.
- **`spoken_text`:**
  > O CAR Zero Load acopla em quatro camadas, somente leitura, no Ésse Três oficial: partições por estado em três vírgula quatro gigabytes; Geo Parquê um ponto um com índices espaciais; Dâck Dê Bê com Range GET lendo só três vírgula trinta e um por cento no Seaweed real; e API aberta, OGC e auditoria H-MAC. Em Serra do Navio, o mesmo CSV caiu de seis vírgula setenta e seis megabytes para treze vírgula dois kilobytes.
- **`caption_text`:**
  > Slide B — Arquitetura 4 Camadas (read-only no SeaweedFS S3): 1) 27 UFs em 3,40 GiB ZSTD; 2) GeoParquet 1.1 (EPSG:4674) + BBOX; 3) DuckDB Spatial + HTTP Range (SeaweedFS 4.58 real: 18 GETs 206, só 3,31% lido); 4) API + OGC (`/ogc`) + LGPD v2 (HMAC). Serra do Navio/AP: mesmo CSV, corpo ASGI 6,76 MB → 13,2 KB (-99,8%).

---

### `P06_valor_ecossistema` (`1:51–2:19` · `28s`)
- **Direção visual (Montagem rápida de 3 telas reais da UI + selos):**
  - `1:51–2:00`: Aba **Pré-triagem** → carteira de 5 imóveis reais (A→D) sem CPF, rótulos de revisão cadastral.
  - `2:00–2:09`: Aba **Gargalos do CAR** → `6,27 milhões` na fila · `7,89 anos` idade média (27 UFs).
  - `2:09–2:19`: Busca em português offline (5.571 municípios IBGE + **SQL auditável**) + badge **`GeoParquet 1.1 validado em PyQGIS 4.4.1 / GDAL 3.13.3 (EPSG:4674)`**.
- **`spoken_text`:**
  > Na prática, toda a cadeia ganha. Bancos e cooperativas fazem pré-triagem em lote sem CPF. Gestores públicos monitoram seis vírgula vinte e sete milhões de cadastros na fila nos vinte e sete estados. E pesquisadores consultam em português nos cinco mil quinhentos e setenta e um municípios do IBGE, com SQL auditável offline e Geo Parquê já validado no QGIS em SIRGAS dois mil.
- **`caption_text`:**
  > Pré-triagem em lote (0 CPF) · Painel Gargalos do CAR (6,27M na fila · 7,89 anos · 27 UFs) · Busca em português 100% offline (5.571 municípios IBGE + SQL auditável) · GeoParquet 1.1 validado em PyQGIS 4.4.1 / GDAL 3.13.3 (EPSG:4674) + OGC (`/ogc`).

---

### `P07_escala_tco_cta` (`2:19–2:40` · `21s`)
- **Direção visual (Remotion — Cartela Final):**
  - 4 cards objetivos: `GPL-3.0 (compatível CAR DPG)` · `TCO Ano 1: R$ 49,5 mil (zero lock-in · 0 LLM pago)` · `30+ testes automatizados · 40 consultas em 33,7 ms (cache)` · `Sustentabilidade: Núcleo gratuito + conectores EUDR/CMN 5.081`.
  - CTA central: **`https://proposal.contardi.dev/`** · **`CAR-ZeroLoad · InovaCAR · Desafio 3`**.
- **`spoken_text`:**
  > Cem por cento código aberto GPL três, compatível com o Bem Público Digital do CAR, sem dependência de fornecedor e com TCO de referência de quarenta e nove mil e quinhentos reais no primeiro ano. Núcleo gratuito para o governo e sustentabilidade via conectores corporativos. Teste ao vivo em proposal ponto contardi ponto dev. CAR Zero Load.
- **`caption_text`:**
  > 100% GPL-3.0 (compatível CAR DPG) · Zero vendor lock-in · TCO Ano 1: R$ 49,5 mil (ref.) · Núcleo público gratuito + conectores/SLA (EUDR · CMN 5.081). 30+ testes automatizados · 27 UFs no ar: https://proposal.contardi.dev/ — CAR-ZeroLoad.

---

## Notas de Produção para Onda 2 (Remotion + Narração)
- **Voz sugerida:** `pt-BR-AntonioNeural` (ou locução humana autorizada), taxa `+12%` a `+14%`.
- **Orçamento de fala calibrado:** ~390 palavras faladas → **~150–162s** incluindo respiros entre cenas (`< 172s`, folga real de ~18–25s para o teto de 3:00).
- **Higiene de evidência:** manter apenas números auditados em [`ficha_evidencias_e_pendencias.md`](ficha_evidencias_e_pendencias.md), rótulos honestos de pré-triagem e marca única **CAR-ZeroLoad**.
