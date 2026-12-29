# Claraterra — Fontes Oficiais e Checklist de Submissão (InovaCAR)

**Conferido em 28/12/2026 · Inscrição: Ciclo 1 · Fase 1 · Desafio 3 (Ampliando o acesso aos dados do CAR) · Pacote `Claraterra + OpenASV-SINAFLOR + Colômbia UN DPGA`.**

---

## 1. Documentos Oficiais da Chamada

| Fonte Primária | Pontos-Chave Verificados |
|---|---|
| [Plataforma Desafios — InovaCAR](https://desafios.enap.gov.br/desafios/inova-car/) | Canal oficial de inscrição, comunicados e documentos vigentes. |
| [Edital Enap nº 299/2026 (SEI 1046444)](https://repositorio.enap.gov.br/server/api/core/bitstreams/4ff759b6-0cfb-42b5-8d6e-caca04c64ff5/content) | §4 elegibilidade e representação (incluindo §4.4 para eventual 2ª inscrição em desafio distinto); §6 regras de inscrição e vídeos; §§7.10–7.12 critérios, pesos e desempate; §11 uso de imagem e voz; **Cláusula 12 (§§12.1 e 12.5)** — propriedade intelectual 100% do autor (sem participação econômica dos promotores) e Termo de Cessão de Uso gratuito opcional ao poder público. |
| [Cronograma atualizado (08/12/2026)](https://repositorio.enap.gov.br/server/api/core/bitstreams/ba3092a1-1ec5-44d1-aeb0-cf3bd777f007/content) | Prazo oficial de inscrição até **22/01/2027** *(meta interna de protocolo: **20/01/2027**, 48 h de margem)*; aceleração Fase 2 de `08/03/2027` a `18/06/2027`; **Demoday em `10/06/2027`**. |
| [Manual do Participante v3](https://desafios.enap.gov.br/docs/923/InovaCAR___Manual_do_Participante_v3.pdf) | Instruções de preenchimento, upload obrigatório dos dois MP4, declarações de veracidade e dinâmica da aceleração. |
| [Briefing Oficial — Desafio 3](https://repositorio.enap.gov.br/server/api/core/bitstreams/61b61be7-bdfd-4ab6-b982-3c6661319b30/content#page=11) | Foco em acesso granular, pré-filtragem antes do download, redução de carga, compreensão da informação, diretriz de código aberto / Bem Público Digital (DPG) e **protótipo funcional**. |

---

## 2. Regras de Avaliação, Licenciamento e Envio (§§6–7 e Cláusula 12)

- **Entregáveis obrigatórios (§§6.1–6.2):** respostas estruturadas aos 5 critérios + **dois vídeos MP4 distintos e 100% complementares** (1. **Pitch Executivo**; 2. **Demonstração do Protótipo**), com duração máxima de **3:00 cada** (ambos planejados `< 172 s`, `< 48 MB`, mantendo margem segura abaixo de `180 s` contra o corte do §6.3 e **0% de repetição** de cenas).
- **Pesos e desempate (§§7.10–7.12, notas 1 a 5 — teto 35 pontos):**
  1. **Aderência ao desafio** — Peso 2 (1º critério de desempate);
  2. **Capacidade de desenvolvimento** — Peso 2 (2º critério de desempate);
  3. **Criatividade e inovação** — Peso 1 (3º critério de desempate);
  4. **Potencial de escala** — Peso 1;
  5. **Viabilidade financeira** — Peso 1.
- **Propriedade intelectual e modelo de negócio sem contradição (Cláusula 12 §§12.1 e 12.5 + Briefing Oficial):** o código próprio do **Claraterra** é integralmente licenciado sob **`GPL-3.0-or-later`** ([`LICENSE`](../LICENSE)), preservando a PI 100% dos autores (§12.1), mantendo compatibilidade total com `Rural-Environmental-Registry/dsp-*`, com o Termo de Cessão de Uso gratuito opcional ao poder público (§12.5) e com o padrão **UN DPGA**. A sustentabilidade comercial segue o **modelo Red Hat** (serviços gerenciados, conveniência Dossiê Expresso PIX, SLA cooperativas e ACT/CPSI estadual) sem fechar nenhuma linha do núcleo aberto e sem depender de compromisso de contratação pública.

---

## 3. Atribuição Completa de Dados Oficiais, Normas e Padrões Abertos

### 3.1 Base Nacional do CAR e Ecossistema Público Brasileiro
- **Demonstração ao vivo (24/7 · Oracle Cloud Always Free `sa-saopaulo-1`):** [https://claraterra.contardi.dev/](https://claraterra.contardi.dev/) *(espelho: `proposal.contardi.dev` · apoio à avaliação; não substitui o upload dos dois MP4 no formulário Enap)*.
- **Repositório público:** [https://github.com/urielcontardi/claraterra](https://github.com/urielcontardi/claraterra) (`GPL-3.0-or-later`).
- **Snapshot Nacional do CAR (27/27 UFs):** camada *Área do Imóvel* do **Serviço Florestal Brasileiro (SICAR)** via [espelho GeoParquet público na Source Cooperative](https://source.coop/tristangruppwri/cadastral) (referência 16/07/2026) — **8.453.552 imóveis** (`840,6M ha`, `3,40 GiB` ZSTD).
- **Ecossistema CAR DPG & Programas Complementares (sem afiliação):** [`Rural-Environmental-Registry`](https://github.com/Rural-Environmental-Registry) (`dsp-core`, `dsp-backend`, `dsp-job-geo-file-generation`), [Catálogo Conecta — Ambiental](https://www.gov.br/conecta/catalogo/sistemas/ambiental) e **Agro Brasil + Sustentável (MAPA/Serpro)**. Ver [`auditoria_dsp_vs_claraterra.md`](auditoria_dsp_vs_claraterra.md).

### 3.2 As 7 Fontes Federais Oficiais do Sidecar Nacional `assessment_v2` (`data/assessment_v2/manifest_v2.json` · 25–26/12/2026)
1. **IBAMA — Termos de Embargo:** [Catálogo Dados Abertos IBAMA](https://dadosabertos.ibama.gov.br/pt_BR/dataset/termos-de-embargo) · endpoint `pamgia.ibama.gov.br/.../SISCOM/publico/MapServer/3` (`81.635` polígonos · `97.629` imóveis).
2. **FUNAI — Terras Indígenas:** [Geoprocessamento FUNAI](https://www.gov.br/funai/pt-br/atuacao/terras-indigenas/geoprocessamento-e-mapas/geprocessamento) · endpoint `pamgia.ibama.gov.br/.../lim_terra_indigena_a/MapServer/12` (`627` polígonos · `19.867` imóveis).
3. **ICMBio — Unidades de Conservação Federais:** [Dados Geoespaciais ICMBio](https://www.gov.br/icmbio/pt-br/dados-icmbio/dados_geoespaciais/dados_geoespaciais) · endpoint WFS INDE `geoservicos.inde.gov.br/geoserver/ICMBio/ows` (`351` polígonos · `187.845` imóveis).
4. **INCRA — Territórios Quilombolas:** [Acervo Fundiário INCRA](https://certificacao.incra.gov.br/csv_shp/export_shp.py) · endpoint `pamgia.ibama.gov.br/.../lim_quilombos_incra_a/MapServer/0` (`441` polígonos · `19.979` imóveis).
5. **SFB — CNFP Tipo B (Florestas Públicas Não Destinadas):** [SNIF / Florestas Públicas (SFB)](https://snif.florestal.gov.br/pt-br/florestas-publicas) · endpoint `pamgia.ibama.gov.br/.../lim_area_nao_destinada_a/MapServer/6` (`tipo='TIPO B'`, `1.716` polígonos · `282.188` imóveis).
6. **INPE — PRODES (Todos os 6 Biomas Brasileiros):** [TerraBrasilis Downloads (INPE)](https://terrabrasilis.dpi.inpe.br/downloads/) — Amazônia (`358.147`), Caatinga (`419.991`), Cerrado (`513.989`), Mata Atlântica (`153.063`), Pampa (`46.280`) e Pantanal (`9.413`), totalizando `1.500.883` polígonos `≥ 2019` (`1.235.112` imóveis) e `1.093.482` polígonos `≥ 2021` (`972.769` imóveis).
7. **IBAMA — Camada 7 `OpenASV-SINAFLOR`:** endpoint oficial [PAMGIA / SINAFLORGEO (`sinaflor_proj_externo_merge_a/MapServer/6`)](https://pamgia.ibama.gov.br/server/rest/services/SINAFLORGEO/sinaflor_proj_externo_merge_a/MapServer/6) (`67.895` autorizações emitidas/retificadas · `1.185.943` imóveis; reconciliação neutra *Do No Harm* com `127.504` em `asv_federal_publicada`).

### 3.3 Fontes Oficiais da Prova Internacional UN DPGA — Colômbia (`CC BY-SA 4.0` · 25/12/2026)
- **ANT Colômbia — *Unidad Agrícola Familiar (UAF)* (`9.260` parcelas · `24,08M ha` · 25 departamentos):** [Catálogo ArcGIS ANT](https://www.arcgis.com/home/item.html?id=e69b4c3567704b7e8c80301ad36da98b) (`CC BY-SA 4.0`, `43,80 MiB` ZSTD).
- **PNN / MADS Colômbia — *RUNAP (Registro Único Nacional de Áreas Protegidas)* (`1.941` áreas protegidas):** [Catálogo PNN RUNAP](https://www.arcgis.com/home/item.html?id=620037873af947a591aec16b40eb027a) (`CC BY-SA 4.0`, `4,28 MiB` ZSTD).
- **ANT Colômbia — *Resguardo Indígena Formalizado* (`989` resguardos):** [Catálogo ANT Resguardos](https://www.arcgis.com/home/item.html?id=8944116ccfd34a7189c4bc44b8e19186) (`CC BY-SA 4.0`, `4,46 MiB` ZSTD).
- **Documentação & Matriz UN DPGA (9 Indicadores):** [`docs/dpg_international_proof.md`](../docs/dpg_international_proof.md) e [Digital Public Goods Standard (DPGA)](https://digitalpublicgoods.net/standard/).

### 3.4 Marco Regulatório Vigente e Padrões Abertos Adotados
- **Normas Brasileiras e Europeias:** **Resolução CMN nº 5.193/2024 (MCR 2-9)**; **Resolução CMN nº 5.267/2025 (MCR 2-7, `> 300 ha`, vigente `01/03/2026`)**; **Resolução CMN nº 5.303/2026** (`04/01/2027` `>15 MF` · `01/07/2027` `>4–15 MF` · `03/01/2028` `≤4 MF`); **EUDR — Regulamento (UE) 2023/1115 alterado pelo Regulamento (UE) 2025/2650** (`30/12/2026` médios/grandes · `30/06/2027` micro/pequenos · TRACES NT); **LGPD (Lei 13.709/2018)**; **Sigilo Bancário (LC 105/2001)**; **Convenção 169 da OIT (CLPI/FPIC)**.
- **Padrões Geoespaciais e Dicionários:** [GeoParquet 1.1](https://geoparquet.org/releases/v1.1.0/), [OGC API Features Core](https://docs.ogc.org/is/17-069r4/17-069r4.html), [RFC 7946 (GeoJSON)](https://datatracker.ietf.org/doc/html/rfc7946), [EPSG:4326](https://epsg.io/4326), [EPSG:4674 (SIRGAS 2000)](https://epsg.io/4674), [EPSG:6933](https://epsg.io/6933) e [API de Localidades IBGE](https://servicodados.ibge.gov.br/api/docs/localidades) (`5.571` municípios em `ibge_municipios.tsv`).

---

## 4. Status dos Vídeos e Stems (Identidade `Claraterra`)

| Entregável de Vídeo | Roteiro | Duração / Tamanho / SHA-256 Verificados | URL Pública (`HTTP 200`) |
|---|---|---|---|
| **Vídeo 1 — Pitch Executivo (`Claraterra_Pitch_Final_3min.mp4`)** | [`roteiro_video_pitch.md`](roteiro_video_pitch.md) | **`02:42.28`** (`14,59 MiB` · 6 cenas SVG/editoriais · 0% repetição) · SHA-256 `da8bebbb...08094f2` | [Link público `?v=claraterra`](https://claraterra.contardi.dev/static/Claraterra_Pitch_Final_3min.mp4?v=claraterra) |
| **Vídeo 2 — Protótipo ao Vivo (`Claraterra_Prototipo_Final_3min.mp4`)** | [`roteiro_video_prototipo.md`](roteiro_video_prototipo.md) | **`02:19.95`** (`33,25 MiB` · ~91,3% tela cheia 1080p ao vivo) · SHA-256 `8c29fadd...f3bc69d` | [Link público `?v=claraterra`](https://claraterra.contardi.dev/static/Claraterra_Prototipo_Final_3min.mp4?v=claraterra) |

- **Stems limpos:** exportados em `video/stems/` (`claraterra_pitch_no_voice.mp4`, `claraterra_pitch_bgm.wav`, `claraterra_pitch_voice_only.wav`, `claraterra_prototipo_no_voice.mp4`, `claraterra_prototipo_bgm.wav`, `claraterra_prototipo_voice_only.wav`) para permitir eventual gravação da narração em voz humana do proponente antes do upload final.

---

## 5. Checklist Final de Blindagem Antes do Protocolo (`20/01/2027`)

- [x] **Base Nacional + Sidecar `assessment_v2` (27/27 UFs × 7/7 Camadas Federais):** `8.453.552` imóveis cruzados em `EPSG:6933` (`266,41 MiB` ZSTD, consulta DuckDB `< 37 ms`, `127.504` com `asv_federal_publicada`, manifesto SHA-256 verificado).
- [x] **Motor `Rule-as-Code` + Prova Forense *Zero-Data-Egress* + TRACES NT + Prova UN DPGA Colômbia + Integração Claraterra:** **57 testes automatizados** (`55` nativos passando em `uv run pytest -q` + `2` opt-in SeaweedFS 4.58 / PyQGIS 4.4.1).
- [x] **Higiene Regulatória & *Do No Harm* em `submissao/`:** **0** menções a normas CMN revogadas; **0** rótulos acusatórios na Camada 7 `OpenASV-SINAFLOR`; aviso obrigatório Lista Suja MTE + flag `--mte-csv`; Modo Bônus Verde explicitamente delimitado como **Triagem Nível 1 → Agro Brasil + Sustentável (Serpro)** (não substitui APP/RL 5 m).
- [x] **Licença & Negócio Sem Contradição (Cláusula 12 §§12.1 e 12.5 + Briefing Oficial):** núcleo 100% `GPL-3.0-or-later` + modelo Red Hat (PIX `R$ 149–199` + Managed Service `R$ 1,5k–6k/mês`, breakeven 14 cooperativas, margem operacional 55–65%) + TCO piloto governo `R$ 49.500` Ano 1.
- [x] **Re-renderização dos 2 Vídeos MP4 `Claraterra` + Stems + Publicação GitHub (Etapa B2):** `Claraterra_Pitch_Final_3min.mp4` (`02:42.28`, `14,59 MiB`) e `Claraterra_Prototipo_Final_3min.mp4` (`02:19.95`, `33,25 MiB`) renderizados + 6 stems `video/stems/claraterra_*` + 14 keyframes auditados + repositório público `https://github.com/urielcontardi/claraterra`.
- [ ] **Dados do proponente:** preencher todos os campos `[PREENCHER PELO PROPONENTE: ...]` diretamente no formulário oficial da Enap (elegibilidade §4, equipe e disponibilidade ≥ 60% na Fase 2).
- [ ] **Revisão humana final & protocolo oficial:** assistir aos dois MP4 finais na íntegra (ou substituir pela voz humana usando `video/stems/`), subir ambos no formulário autenticado da Enap até **`20/01/2027`** (48 h antes do prazo oficial de **`22/01/2027`**) e arquivar o recibo.
