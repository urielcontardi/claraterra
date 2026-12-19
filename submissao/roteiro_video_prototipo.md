# Roteiro Cronometrado — Vídeo do Protótipo (`MP4`, alvo: `2m45s`, limite Edital: `3m00s`)

> **Atenção à Cláusula 6.3 do Edital nº 299/2026:** Se o vídeo ultrapassar 3 minutos, os avaliadores podem parar de assistir exatamente no minuto 3. Por isso este roteiro foi calibrado para **2m45s (165 segundos)** com ritmo objetivo, tela real em funcionamento e métricas comprovadas.

---

## Checklist Técnico Antes de Gravar
- Resolução: `1920x1080` (Full HD), 30 fps, áudio limpo, formato `.mp4` (H.264 + AAC).
- Servidor local rodando em `http://localhost:8000` (já populado com dados reais DF + AP e benchmarks gravados).
- Deixar abertas em abas limpas do navegador (zoom 100%, barra de favoritos oculta):
  1. `http://localhost:8000/` (CAR-ZeroLoad)
  2. `http://localhost:8000/docs` (Swagger / OpenAPI)
  3. `http://localhost:8000/ogc` (OGC API - Features)

---

## Script Cena a Cena

### **0:00 – 0:22 | Abertura & A Dor Real do SICAR / RER-DSP**
- **Tela:** Mostrar rapidamente o diagrama de arquitetura no `README.md` (lado a lado: gargalo atual no `geoserver-download` do RER-DSP vs `CAR-ZeroLoad` lendo GeoParquet direto do SeaweedFS S3 via DuckDB Spatial).
- **Narração:**
  > "O SICAR reúne mais de 8 milhões de imóveis rurais em vários terabytes de dados. Mesmo na nova Data Sharing Platform (RER-DSP), downloads geoespaciais ainda sobrecarregam o GeoServer WFS, forçando pesquisadores, fiscais e bancos a baixar bases estaduais inteiras para consultas pontuais. Apresento o **CAR-ZeroLoad**: um módulo 100% open-source, licença GPL-3.0, plug-and-play no RER-DSP, que resolve esse gargalo na raiz."

### **0:22 – 1:05 | Aba 1 — Explorar, Filtros Pré-Download, Banda Economizada & OGC API**
- **Tela:** Aba **1. Explorar & Filtrar no Mapa** com polígonos reais do **DF (Cerrado)** carregados.
  1. Trocar UF para **AP (Amazônia Legal)**, marcar `Status = AT`, `Mód. Fiscais Máx = 4`, `Sobreposição = Com sobreposição` e clicar **Aplicar Filtros**.
  2. Apontar para o card verde de telemetria ao vivo (**latência em ms** e **redução >99% de banda vs WFS integral**).
  3. Clicar em um polígono real no mapa → abrir o **Raio-X do imóvel** (mostrando **Passaporte GeoID anônimo**, sobreposição real detectada via `STRtree`, Qualidade **ISO 19157**, Nota **ESG** e histórico).
  4. Clicar em **Exportar GeoParquet** (mostrando o recorte enxuto sendo baixado) e dar um flash de 3s na aba `/ogc` (OGC API - Features 1.0 pronto para QGIS).
- **Narração:**
  > "Aqui estamos rodando sobre dezenas de milhares de imóveis reais do SICAR em dois biomas — Distrito Federal e Amapá — particionados em GeoParquet 1.1 com ordenação espacial e lidos em milissegundos pelo DuckDB Spatial. Ao filtrar apenas imóveis ativos da agricultura familiar com sobreposição na Amazônia Legal, a resposta vem em milissegundos, economizando mais de 99% de tráfego em comparação ao download estadual integral. O usuário exporta só o recorte em GeoJSON, CSV ou GeoParquet — ou conecta direto no QGIS via OGC API Features, padrão adotado pela Kartverket da Noruega."

### **1:05 – 1:38 | Aba 4 — Passaporte GeoID (FAO/AgStack), Crédito Verde & Clusters ML**
- **Tela:** Aba **4. Inteligência ESG, GeoID & Clusters**.
  1. Clicar em **Carregar 5 Imóveis Reais** → **Verificar Lote ESG**.
  2. Destacar o tempo de resposta em milissegundos, o **Passaporte GeoID** (zero dados pessoais — LGPD), recomendação de crédito e os gráficos/tabelas de **Clusterização K-Means** e **Top Sobreposições Reais**.
- **Narração:**
  > "Para bancos de crédito verde e rastreabilidade EUDR, implementamos o **Passaporte GeoID** — inspirado nos padrões abertos da ONU/FAO e Linux Foundation AgStack. Em milissegundos, verificamos um lote de imóveis com parecer explicável, detecção real de sobreposições geométricas, pontuação ISO 19157 compatível com o plugin `geo-dataset-readiness` do MGI e clusterização automática de perfis territoriais — sem nunca expor CPF ou dados pessoais, em total conformidade com a LGPD."

### **1:38 – 2:10 | Aba 3 (Linha do Tempo MGI/SFB) + Aba 2 (Busca em Linguagem Natural)**
- **Tela:**
  1. Abrir Aba **3. Linha do Tempo & Gargalos (MGI/SFB)** — mostrar KPIs, gráfico de evolução anual de cadastros/atualizações, funil de análise e tabela de gargalos por porte (`≤ 4 MF` vs `> 4 MF`).
  2. Abrir Aba **2. Busca em Linguagem Natural** — clicar no exemplo *"Imóveis ativos até 4 módulos fiscais no DF atualizados desde 2024 com sobreposição"* → mostrar a resposta instantânea + **SQL Espacial auditável gerado offline** → clicar **Aplicar Filtros no Mapa**.
- **Narração:**
  > "Para os gestores do MGI e SFB, o Dashboard de Linha do Tempo expõe onde a fila trava por estágio, município e porte do imóvel. Já o pesquisador ou fiscal pode consultar em português natural: nosso motor open-source traduz a pergunta offline para SQL espacial auditável, sem custo de API paga, e joga o recorte direto no mapa."

### **2:10 – 2:45 | Aba 5 — Benchmark Real, Hub de Conhecimento & Fechamento DPG**
- **Tela:** Aba **5. Hub de Conhecimento & Benchmarks**.
  1. Destacar a tabela de **Benchmarks Reais** (redução de banda até 99,9%, aceleração >100x, compressão ZSTD).
  2. Rolar brevemente pelo **Dicionário de Dados Vivo**, guias QGIS/Python/RER-DSP e legislação.
  3. Fechar mostrando `docker-compose.yml` + resultado verde do `pytest`.
- **Narração:**
  > "Na aba de Hub de Conhecimento reunimos dicionário de dados vivo, guias técnicos, legislação e nossos benchmarks reais medidos: até 99,9% menos banda e respostas dezenas a centenas de vezes mais rápidas que o fluxo tradicional. Tudo empacotado em Docker, testado automaticamente, licença GPL-3.0 e pronto para escalar os 8 milhões de imóveis do Brasil e outros países no CAR DPG. Obrigado!"
