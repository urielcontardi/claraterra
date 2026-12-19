# Roteiro Cronometrado — Vídeo de Pitch (`MP4`, alvo: `2m45s`, limite Edital: `3m00s`)

> **Foco estratégico:** O Pitch precisa convencer a **Comissão Julgadora** (especialistas em gestão pública, tecnologia, empreendedorismo e inovação) nos **5 critérios do Edital**, dando ênfase redobrada aos dois critérios de **peso 2** (*Aderência ao Desafio* e *Capacidade de Desenvolvimento*).

---

## Estrutura de Slides (6 slides limpos, alto contraste, máx. 15 palavras por slide)

1. **Slide 1 (0:00–0:25) — A Dor Real (Fernando Carvalho + Infraestrutura do SICAR)**
   - **Visual:** Foto/ícone do ecossistema (Pesquisador + Fiscal + Banco Crédito Verde) todos batendo em "Download de 1 estado inteiro" → servidor GeoServer em vermelho.
   - **Fala:**
     > "O CAR é uma das maiores bases ambientais do planeta: mais de 8 milhões de imóveis e terabytes de dados. Hoje, quando um pesquisador, um fiscal ou um banco precisa verificar imóveis para crédito verde, enfrenta burocracia, dicionários precários e downloads estaduais gigantescos que sobrecarregam os servidores do SICAR. Até no novo RER-DSP open-source do MGI, consultas e downloads espaciais ainda pesam sobre o GeoServer WFS."

2. **Slide 2 (0:25–0:55) — A Solução: `CAR-ZeroLoad` (Plug-and-Play no RER-DSP)**
   - **Visual:** Arquitetura simples em 3 blocos: `RER-DSP (PostGIS / SeaweedFS S3)` → `CAR-ZeroLoad (GeoParquet + DuckDB Spatial + OGC API)` → `Usuários (<50ms, -99% banda)`.
   - **Fala:**
     > "Criamos o **CAR-ZeroLoad**, um módulo 100% código aberto — na mesma licença GPL-3.0 do `Rural-Environmental-Registry` — que se acopla ao SeaweedFS S3 já existente no RER-DSP. Trazemos para o CAR o padrão **Cloud-Native Geospatial** usado por iniciativas globais como Overture Maps e Source Cooperative: GeoParquet particionado por UF com ordenação espacial e DuckDB Spatial. O usuário filtra antes de baixar — por município, BBOX, coordenada, módulo fiscal ou data — e recebe apenas os kilobytes que precisa, sem derrubar o servidor central."

3. **Slide 3 (0:55–1:30) — Inovação Internacional + Inteligência Real**
   - **Visual:** 4 cards com badges: `Passaporte GeoID (ONU/FAO + LGPD)` | `Qualidade ISO 19157 + Sobreposição STRtree` | `Linha do Tempo MGI/SFB` | `NL-to-SQL Offline + Hub Vivo`.
   - **Fala:**
     > "Mas acesso rápido não basta: o dado precisa ser compreensível, seguro e acionável. Por isso integramos três referências internacionais inéditas no SICAR: primeiro, o **Passaporte GeoID** inspirado na ONU/FAO e Linux Foundation AgStack, que permite verificação bancária de crédito verde e EUDR em lote com **zero exposição de CPF** — 100% LGPD. Segundo, detecção espacial real de sobreposições, qualidade cadastral **ISO 19157** alinhada ao plugin `geo-dataset-readiness` do MGI e clusterização automática por perfil territorial. Terceiro, um Dashboard em Linha do Tempo para o MGI e SFB enxergarem gargalos da fila, aliado a busca em linguagem natural auditável e Hub de Conhecimento vivo."

4. **Slide 4 (1:30–2:00) — Capacidade Comprovada (Protótipo Real + Benchmark)**
   - **Visual:** Print real do mapa + card grande com os números reais medidos: **38.649 imóveis reais (8,38M ha — DF + AP)** | **-99,98% de banda (39,1 MB → 8,1 KB)** | **32,7 ms consulta pontual (1.011x)** | **20,7 ms lote 50 imóveis ESG (1.602x)** | **7/7 testes pytest**.
   - **Fala:**
     > "Isso não é uma ideia no papel: nosso protótipo já está rodando em Docker com **38.649 imóveis reais do SICAR** em dois biomas — Cerrado (DF) e Amazônia Legal (Amapá), somando **8,38 milhões de hectares** —, com suite completa de testes automatizados e compatibilidade OGC API Features com o QGIS. Nos nossos benchmarks reais, uma consulta que exigia baixar **39 megabytes** em 33 segundos caiu para **8 kilobytes em 32 milissegundos** — **99,98% menos banda e mais de mil vezes mais rápido**. Um lote bancário de 50 imóveis ESG responde em **20 milissegundos**."

5. **Slide 5 (2:00–2:25) — Escala Nacional, CAR DPG Internacional e Viabilidade Financeira**
   - **Visual:** Mapa Brasil (8M imóveis) → Mapa Global (América Latina, África, Sudeste Asiático) + selo "Zero Vendor Lock-in".
   - **Fala:**
     > "Por operar sobre arquivos estáticos em Object Storage S3 e padrões abertos (e-PING, OGC, GeoParquet), o **CAR-ZeroLoad** escala horizontalmente para os 8 milhões de imóveis do Brasil com custo marginal mínimo — e pode ser empacotado direto no **CAR DPG** para outros países tropicais. Sem licenças proprietárias, sem dependência de API paga de IA e com sustentabilidade viável via modelo open-core de implantação e suporte B2G."

6. **Slide 6 (2:25–2:45) — Encerramento & Chamada para Aceleração**
   - **Visual:** Nome da equipe + `CAR-ZeroLoad` + link do repositório + "Aceleração Fase 2: Piloto Real sobre o `dsp-core` com MGI, FBDS e Bancos".
   - **Fala:**
     > "Na aceleração do InovaCAR, queremos plugar o **CAR-ZeroLoad** diretamente no `dsp-core` com o MGI, a FBDS e instituições de crédito sustentável, destravando o acesso aberto ao CAR com alta performance e transparência. Muito obrigado!"
