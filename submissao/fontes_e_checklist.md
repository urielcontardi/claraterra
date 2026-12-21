# CAR-ZeroLoad — Fontes Oficiais e Checklist de Submissão (InovaCAR)

**Conferido em 21/12/2026 · Inscrição: Ciclo 1 · Fase 1 · Desafio 3 (Ampliando o acesso aos dados do CAR).**

---

## 1. Documentos Oficiais da Chamada

| Fonte Primária | Pontos-Chave Verificados |
|---|---|
| [Plataforma Desafios — InovaCAR](https://desafios.enap.gov.br/desafios/inova-car/) | Canal oficial de inscrição, comunicados e documentos vigentes. |
| [Edital Enap nº 299/2026 (SEI 1046444)](https://repositorio.enap.gov.br/server/api/core/bitstreams/4ff759b6-0cfb-42b5-8d6e-caca04c64ff5/content) | §4 elegibilidade e representação; §6 regras de inscrição e vídeos; §§7.10–7.12 critérios, pesos e desempate; §§11–13 imagem, voz, propriedade intelectual e Termo de Cessão de Uso. |
| [Cronograma atualizado (08/12/2026)](https://repositorio.enap.gov.br/server/api/core/bitstreams/ba3092a1-1ec5-44d1-aeb0-cf3bd777f007/content) | Prazo de inscrição até **22/01/2027** (confirmar horário exato de corte na plataforma e protocolar com antecedência). |
| [Manual do Participante v3](https://desafios.enap.gov.br/docs/923/InovaCAR___Manual_do_Participante_v3.pdf) | Instruções de preenchimento, upload dos dois MP4, declarações de veracidade e dinâmica da aceleração. |
| [Briefing Oficial — Desafio 3](https://repositorio.enap.gov.br/server/api/core/bitstreams/61b61be7-bdfd-4ab6-b982-3c6661319b30/content#page=11) | Foco em acesso granular, pré-filtragem antes do download, redução de carga, organização/compreensão da informação e **protótipo funcional**. |

---

## 2. Regras de Avaliação e Envio (§§6–7 e §§11–13)

- **Entregáveis obrigatórios (§§6.1–6.2):** respostas estruturadas aos critérios + **dois vídeos MP4 distintos e 100% complementares** (1. **Pitch Executivo**; 2. **Demonstração do Protótipo**), com duração máxima de **3:00 cada** (nossas entregas finais têm **`2m36,7s` / `156,72s`** e **`2m41,9s` / `161,88s`**, estritamente `< 180s`, garantindo folga segura contra o corte aos 3:00 previsto no §6.3 e zero repetição de cenas entre Pitch e Protótipo).
- **Pesos e desempate (§§7.10–7.12, notas 1 a 5):**
  1. **Aderência ao desafio** — Peso 2 (1º critério de desempate);
  2. **Capacidade de desenvolvimento** — Peso 2 (2º critério de desempate);
  3. **Criatividade e inovação** — Peso 1 (3º critério de desempate);
  4. **Potencial de escala** — Peso 1;
  5. **Viabilidade financeira** — Peso 1.
- **Propriedade intelectual e licenciamento (§12):** o código próprio do **CAR-ZeroLoad** é licenciado sob **`GPL-3.0-or-later`** (integralmente presente em [`LICENSE`](../LICENSE)), compatível com os repositórios do CAR DPG (`Rural-Environmental-Registry/dsp-*`) e com a opção de Termo de Cessão de Uso gratuito ao poder público (§12.5). Dados públicos, mapas-base e dependências seguem suas respectivas licenças e atribuições.
- **Formulário oficial:** o link indicado pela Enap redireciona ao formulário autenticado (acesso exige login). Conferir diretamente no navegador autenticado todos os campos obrigatórios, limites de caracteres, limite de tamanho dos MP4 e aceites antes da submissão final.

---

## 3. Atribuição de Dados, Padrões e Links Técnicos

- **Demonstração ao vivo:** [https://proposal.contardi.dev/](https://proposal.contardi.dev/) *(link complementar de apoio à avaliação; **não** substitui o upload obrigatório dos dois MP4 no formulário)*.
- **Snapshot nacional do CAR no protótipo:** camada *Área do Imóvel* do **Serviço Florestal Brasileiro (SICAR)**, obtida via [espelho GeoParquet público na Source Cooperative](https://source.coop/tristangruppwri/cadastral) (referência publicada 16/07/2026), totalizando **8.453.552 imóveis nas 27 UFs** (3,40 GiB ZSTD).
- **Piloto ambiental de Mato Grosso (`docs/phase2-pilot-mt.json`):** camadas públicas oficiais coletadas em 19/12/2026 com manifesto SHA-256:
  - [IBAMA — Termos de Embargo (PAMGIA)](https://dadosabertos.ibama.gov.br/pt_BR/dataset/termos-de-embargo);
  - [FUNAI — Terras Indígenas Poligonais](https://www.gov.br/funai/pt-br/atuacao/terras-indigenas/geoprocessamento-e-mapas/geprocessamento);
  - [ICMBio/INDE — Unidades de Conservação Federais](https://www.gov.br/icmbio/pt-br/dados-icmbio/dados_geoespaciais/dados_geoespaciais).
- **Ecossistema CAR DPG (referência pública de integração, sem afiliação):** [`Rural-Environmental-Registry`](https://github.com/Rural-Environmental-Registry) (`dsp-core`, `dsp-backend`, `dsp-job-geo-file-generation`) e [Catálogo Conecta — Ambiental](https://www.gov.br/conecta/catalogo/sistemas/ambiental). Ver [`auditoria_dsp_vs_zeroload.md`](auditoria_dsp_vs_zeroload.md).
- **Padrões e dicionários abertos:** [GeoParquet 1.1](https://geoparquet.org/releases/v1.1.0/), [OGC API Features Core](https://docs.ogc.org/is/17-069r4/17-069r4.html), [EPSG:4674 (SIRGAS 2000)](https://epsg.io/4674), [EPSG:6933](https://epsg.io/6933) e [API de Localidades do IBGE](https://servicodados.ibge.gov.br/api/docs/localidades) (5.571 municípios no dicionário offline `ibge_municipios.tsv`).

---

## 4. Vídeos Finais Verificados e Stems (Cláusula 13.1)

Os dois arquivos MP4 finais estão renderizados, verificados e disponíveis localmente em `submissao/` (ignorados no Git para manter o repositório leve) e via link direto de pré-visualização:

| Vídeo Final | Duração | Tamanho | Especificação Técnica | SHA-256 | Pré-visualização (Preview) |
|---|---|---|---|---|---|
| **`CAR-ZeroLoad_Pitch_Final_3min.mp4`** | **`2m36,7s`** (`156,72s`) | **`14,18 MB`** (`14.870.828 B`) | 1920×1080 · 30 fps · H.264 · AAC estéreo | `cf8ba109...bbdd7fa4` | [CAR-ZeroLoad_Pitch_Final_3min.mp4](https://proposal.contardi.dev/static/CAR-ZeroLoad_Pitch_Final_3min.mp4) |
| **`CAR-ZeroLoad_Prototipo_Final_3min.mp4`** | **`2m41,9s`** (`161,88s`) | **`57,08 MB`** (`59.854.870 B`) | 1920×1080 · 30 fps · H.264 · AAC estéreo | `30c6dc50...96b35113` | [CAR-ZeroLoad_Prototipo_Final_3min.mp4](https://proposal.contardi.dev/static/CAR-ZeroLoad_Prototipo_Final_3min.mp4) |

- **Stems limpos para eventual regravação em voz humana (Cláusula 13.1):** caso o proponente prefira substituir a locução TTS pela própria voz humana antes do upload oficial na plataforma da Enap, os stems sem voz e trilhas separadas estão prontos localmente em `video/stems/`:
  - `video/stems/pitch_no_voice.mp4` e `video/stems/pitch_bgm.wav`
  - `video/stems/prototipo_no_voice.mp4` e `video/stems/prototipo_bgm.wav`

---

## 5. Checklist Final Antes do Protocolo

- [x] **Marca única `CAR-ZeroLoad`:** verificada em 100% dos textos, slides, legendas e nomes de arquivo finais.
- [ ] **Dados do proponente:** todos os blocos `[PREENCHER PELO PROPONENTE: ...]` preenchidos diretamente no formulário oficial (elegibilidade §4, equipe, experiência, disponibilidade ≥ 60% na Fase 2 e URL do repositório GitHub se aplicável).
- [x] **Vídeo 1 — Pitch Executivo (`CAR-ZeroLoad_Pitch_Final_3min.mp4`):** produzido a partir de [`roteiro_video_pitch.md`](roteiro_video_pitch.md) em 6 cenas editoriais/SVG 100% desduplicadas do Protótipo (`2m36,7s` / `156,72s` · `14,18 MB` · 1920×1080 30fps · AAC estéreo · SHA-256 `cf8ba109...bbdd7fa4` · preview em `https://proposal.contardi.dev/static/CAR-ZeroLoad_Pitch_Final_3min.mp4`).
- [x] **Vídeo 2 — Demonstração Técnica (`CAR-ZeroLoad_Prototipo_Final_3min.mp4`):** produzido a partir de [`roteiro_video_prototipo.md`](roteiro_video_prototipo.md), mostrando o produto ao vivo de ponta a ponta (`2m41,9s` / `161,88s` · `57,08 MB` · 1920×1080 30fps · AAC estéreo · preview em `https://proposal.contardi.dev/static/CAR-ZeroLoad_Prototipo_Final_3min.mp4`).
- [ ] **Revisão final de áudio e direitos (§§11–13 / Cláusula 13.1):** revisar os dois MP4 na íntegra; opcionalmente substituir a locução TTS pela voz humana do proponente usando os stems em `video/stems/` (`pitch_no_voice.mp4`, `prototipo_no_voice.mp4`, `*_bgm.wav`), e confirmar créditos de mapas-base (OSM / Esri World Imagery) e dados públicos oficiais.
- [x] **Demo ao vivo (`https://proposal.contardi.dev/`):** operacional (`/health` HTTP 200) e vídeos acessíveis em `/static/CAR-ZeroLoad_*_Final_3min.mp4`; conferir visualmente no navegador antes do envio.
- [ ] **Protocolo com antecedência:** fazer upload dos dois MP4 no formulário autenticado da Enap antes de **22/01/2027**, conferir recibo de envio e arquivar cópia exata da versão submetida.
