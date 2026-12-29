# Prova Internacional de Bem Público Digital (UN DPGA) — Colômbia (`CO-EUDR`)

Este documento comprova na prática que o mesmo motor **GeoParquet 1.1 + DuckDB Spatial (`EPSG:6933`) + Rule-as-Code (YAML)** do **Claraterra** opera integralmente fora do Brasil — sobre dados oficiais públicos e abertos da **República da Colômbia** (país florestal tropical prioritário para a cooperação climática internacional e o Regulamento Europeu Antidesmatamento — EUDR) — **com 0 linhas de código alteradas no motor (`src/sicar_datahub/`)**.

Para migrar a pilha de análise espacial de Brasil (`SICAR / ICMBio / FUNAI`) para a Colômbia (`ANT UAF / PNN RUNAP / ANT Resguardos Indígenas`), bastou fornecer:
1. Arquivos **GeoParquet 1.1** (`EPSG:4326`, WKB, compressão ZSTD) gerados a partir de APIs públicas oficiais colombianas sob licença aberta **`CC BY-SA 4.0`**;
2. Um arquivo declarativo **Rule-as-Code** específico da jurisdição: [international_eudr_demo.yaml](../rules/international_eudr_demo.yaml).

---

## 1. Evidência de Conformidade com o UN DPGA — Digital Public Goods Standard (9 Indicadores)

| # | Indicador do DPG Standard (UN DPGA) | Evidência concreta no Claraterra + Prova Colômbia |
| :-: | :--- | :--- |
| **1** | **Relevance to Sustainable Development Goals (SDGs)** | Contribui diretamente para o **ODS 15** (*Vida Terrestre — combate ao desmatamento e proteção de áreas protegidas*), **ODS 13** (*Ação contra a Mudança Global do Clima*), **ODS 2** (*Agricultura sustentável e pequenos produtores — UAF / Agricultura Familiar*) e **ODS 16** (*Instituições eficazes e transparência fundiária*). |
| **2** | **Use of Approved Open Licenses** | Código-fonte sob **GNU GPL-3.0-or-later** ([LICENSE](../LICENSE)); dados oficiais colombianos ingeridos nesta prova sob **Creative Commons Attribution-ShareAlike 4.0 International (`CC BY-SA 4.0`)**, licença aberta aprovada pela Digital Public Goods Alliance. |
| **3** | **Clear Ownership** | Propriedade do software claramente declarada no repositório aberto ([`https://github.com/urielcontardi/claraterra`](https://github.com/urielcontardi/claraterra)), e autoria institucional explícita das bases governamentais colombianas (**Agencia Nacional de Tierras — ANT** e **Parques Nacionales Naturales de Colombia — PNN/MADS**) registrada em [manifest.json](../data/dpg_international/manifest.json). |
| **4** | **Platform Independence** | 100% independente de fornecedor proprietário (*vendor-neutral*): utiliza exclusivamente padrões abertos (**Apache Parquet / GeoParquet 1.1**, **EPSG:4326 / EPSG:6933**, **DuckDB Spatial**, **YAML**, **Python/PyArrow/Shapely**), executando tanto localmente quanto em qualquer nuvem compatível com S3/HTTP. |
| **5** | **Documentation** | Arquitetura, limites metodológicos, contrato offline, regras declarativas e reprodução passo a passo documentados em Markdown aberto ([README.md](../README.md), [phase2-offline.md](phase2-offline.md), [rules/README.md](../rules/README.md) e este relatório). |
| **6** | **Mechanism for Extracting Data** | Todos os dados de entrada e saída são abertos, auditáveis e exportáveis em formatos padrão (**GeoParquet 1.1**, **GeoJSON RFC 7946**, **JSON**, **CSV**) sem *lock-in*; script reproduzível [fetch_dpg_tropical_demo.py](../scripts/fetch_dpg_tropical_demo.py) reexecuta a ingestão e a análise online ou 100% offline (`--offline`). |
| **7** | **Adherence to Privacy and Applicable Laws** | *Privacy by Design* (**Zero PII**): nenhuma coluna de dado pessoal (CPF, *cédula*, nome de proprietário ou titular) é ingerida ou exposta nos GeoParquets ou nos resultados. Regras declarativas separam triagem cartográfica preliminar de decisão jurídica e respeitam a **Convenção 169 da OIT (FPIC)** para Resguardos Indígenas. |
| **8** | **Adherence to Standards & Best Practices** | Adoção estrita de **GeoParquet 1.1.0**, **OGC Simple Features (WKB)**, projeção equivalente global **EPSG:6933** (WGS 84 / NSIDC EASE-Grid 2.0 Global), **RFC 7946** (TRACES NT EUDR), versionamento SemVer em regras YAML com hash **SHA-256** e testes automatizados em `pytest` ([test_dpg_international.py](../tests/test_dpg_international.py)). |
| **9** | **Do No Harm by Design** | Regra explícita de separação **Impedimento Material vs. Sliver Cartográfico de Borda** (`< 0,5 ha` **e** `< 1,0%` → `alerta_borda_revisao`), que evitou o bloqueio automático cego de **518 unidades agrícolas familiares** da Colômbia por ruído de borda entre escalas oficiais; todas as classificações trazem rotas neutras de verificação/desbloqueio e *disclaimers* explícitos. |

---

## 2. Proveniência, Licença e Integridade Criptográfica (Dados Reais — Colômbia)

Todos os arquivos abaixo foram baixados em **25/12/2026** diretamente das APIs REST públicas e sancionadas do Governo da Colômbia (sem contorno de autenticação, sem dados sintéticos), normalizados para **GeoParquet 1.1 (`EPSG:4326`, WKB, ZSTD)** e ordenados espacialmente por curva de Morton para *Row Group BBOX Predicate Pushdown*.

| Camada (GeoParquet 1.1) | Instituição Oficial (Colômbia) | Licença | Polígonos Válidos | Tamanho ZSTD | SHA-256 |
| :--- | :--- | :---: | ---: | ---: | :--- |
| `colombia_parcels.parquet` | **ANT** — *Unidad Agrícola Familiar (UAF)* *(unidades homogêneas de zoneamento agrário; não parcelas prediais individuais do IGAC/Catastro Multipropósito)* ([Catálogo](https://www.arcgis.com/home/item.html?id=e69b4c3567704b7e8c80301ad36da98b)) | `CC BY-SA 4.0` | **9.260** *(de 9.265; 1.399 reparados, 5 descartados)* | 43,80 MiB | `d431518c2a8be81b8023d034c28343dbdbaeb0b8b0a0f050c2467bec4120cb14` |
| `colombia_protected_areas.parquet` | **PNN / MADS** — *RUNAP (Registro Único Nacional de Áreas Protegidas)* ([Catálogo](https://www.arcgis.com/home/item.html?id=620037873af947a591aec16b40eb027a)) | `CC BY-SA 4.0` | **1.941** *(100% da base; 191 reparados, 0 descartados)* | 4,28 MiB | `d05c50d343a3cef876e5af32585cf494e620a3431f3f27d9db9eef54319f13b4` |
| `colombia_indigenous_reserves.parquet` | **ANT** — *Resguardo Indígena Formalizado* ([Catálogo](https://www.arcgis.com/home/item.html?id=8944116ccfd34a7189c4bc44b8e19186)) | `CC BY-SA 4.0` | **989** *(100% da base; 43 reparados, 0 descartados)* | 4,46 MiB | `790932c4633711f6391d5d07011daf99f8a3a5be3fc7db2137adc52007baddc6` |
| **Total do pacote nacional** | **República da Colômbia (25 departamentos)** | **`CC BY-SA 4.0`** | **12.190 polígonos** | **52,54 MiB** | Manifesto: [manifest.json](../data/dpg_international/manifest.json) |

### Endpoints oficiais consultados
- **ANT UAF (Unidades Homogêneas de Zoneamento Agrário — *Unidad Agrícola Familiar*, não parcelas prediais individuais do IGAC/Catastro Multipropósito):**
  `https://utility.arcgis.com/usrsvcs/servers/e69b4c3567704b7e8c80301ad36da98b/rest/services/DatosAbiertos/Unidad_Agricola_Familiar/FeatureServer/0`
- **PNN RUNAP (Áreas Protegidas Nacionais e Regionais):**
  `https://mapas.parquesnacionales.gov.co/arcgis/rest/services/pnn/runap/FeatureServer/0`
- **ANT Resguardos Indígenas Formalizados:**
  `https://utility.arcgis.com/usrsvcs/servers/8944116ccfd34a7189c4bc44b8e19186/rest/services/DatosAbiertos/Resguardo_Indigena_Formalizado/FeatureServer/0`

### Transparência metodológica
- **Natureza das `9.260` feições ANT (`UAF`):** as `9.260` feições ingeridas da **Agencia Nacional de Tierras (ANT)** representam **unidades homogêneas de zoneamento agrário (`UAF` — *Unidad Agrícola Familiar*)** — e **não** parcelas prediais individuais do **IGAC / Catastro Multipropósito**. Elas comprovam a portabilidade nacional do motor sobre geometrias oficiais reais da Colômbia; a ingestão de polígonos prediais individuais (ou de cooperativas/produtores via CLI local) utiliza exatamente o mesmo contrato GeoParquet 1.1.
- **Parâmetros de extração:** `outSR=4326`, `geometryPrecision=6` (~11 cm) e generalização vetorial controlada no servidor REST (`maxAllowableOffset=0.0001`° ≈ 11 m nas camadas ANT; `0.0002`° ≈ 22 m no RUNAP) para manter o pacote nacional compacto (`52,54 MiB` total em ZSTD).
- **Reparo topológico auditado:** geometrias com auto-interseção na fonte oficial foram reparadas com `shapely.make_valid` (1.399 em UAF, 191 em RUNAP, 43 em Resguardos) e 5 registros não-poligonais/área nula em UAF foram descartados; toda a contagem está auditada em `manifest.json`.
- **Escopo EUDR e Evolução na Fase 2 (`IDEAM SMBYC`):** a prova da Fase 1 cruza as `9.260` UAFs contra **Áreas Protegidas (RUNAP)** e **Resguardos Indígenas Formalizados (ANT)** sob o corte **EUDR (`2020-12-31`, Reg. UE 2025/2650)** e o pacote [international_eudr_demo.yaml](../rules/international_eudr_demo.yaml) (`SHA-256: 9658c3053fd3cf452c0ef9e63c99de0fa04f2628f81ce777c323d3a3170fa450`). A inclusão da camada oficial de perda florestal **`IDEAM SMBYC` pós-31/12/2020** está planejada para a **Fase 2**; como explicitado no *disclaimer* do YAML, a emissão completa de DDS no TRACES NT requer adicionalmente essa camada de desmatamento pós-31/12/2020 e comprovação documental de legalidade.

---

## 3. Resultados Reais do Cruzamento Espacial em DuckDB Spatial (`EPSG:6933`)

O cruzamento foi executado integralmente pelo mesmo pool `sicar_datahub.engine.storage.DuckDBPool` (**0 linhas alteradas em `src/`**), calculando áreas de interseção em projeção equivalente global **`EPSG:6933`** (`ST_Area(ST_Transform(ST_Intersection(p.geometry, l.geometry), 'EPSG:4326', 'EPSG:6933', always_xy := true)) / 10000.0`) e aplicando as regras declarativas de `rules/international_eudr_demo.yaml`.

### 3.1 Síntese Nacional (Colômbia — 9.260 UAFs, 24.085.079,72 ha)

| Classificação (`CO_EUDR_DPG_DEMO v1.0.0`) | Parcelas UAF | Participação | Critério Declarativo (YAML) |
| :--- | ---: | ---: | :--- |
| **`elegivel_pre_triagem_eudr`** | **6.551** | **70,75%** | Zero interseção (> 10⁻⁶ m²) em RUNAP e Resguardos Indígenas + geometria válida `EPSG:4326` |
| **`alerta_borda_revisao`** *(Sliver)* | **518** | **5,59%** | Interseção exclusivamente de borda (`< 0,5 ha` **e** `< 1,0%` da área da parcela) |
| **`impedimento_material`** | **2.191** | **23,66%** | Interseção material (`>= 0,5 ha` **ou** `>= 1,0%`) em RUNAP e/ou Resguardos Indígenas |
| **Total analisado** | **9.260** | **100,00%** | **24.085.079,72 ha** em 25 departamentos da Colômbia |

### 3.2 Detalhamento por Camada Oficial de Restrição

| Camada Ambiental / Fundiária | Polígonos na Camada | Parcelas com Interseção | Impedimentos Materiais | Slivers de Borda (`<0,5 ha` e `<1%`) | Área Total Sobreposta (`EPSG:6933`) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **RUNAP — Áreas Protegidas (PNN)** | 1.941 | 2.170 | 1.854 | 316 | 3.990.999,66 ha |
| **Resguardos Indígenas (ANT)** | 989 | 802 | 473 | 329 | 2.017.754,31 ha |

### 3.3 Exemplos Reais na Amazônia Colombiana (Tríplice Fronteira Leticia / Putumayo)

| Parcela Real (ANT) | Departamento / Município | Área (`EPSG:6933`) | RUNAP (ha) | Resguardo Indígena (ha) | Classificação Rule-as-Code |
| :--- | :--- | ---: | ---: | ---: | :--- |
| `CO-ANT-UAF-6704` | Amazonas / Leticia | 449,43 ha | 0,0000 | 0,0000 | **`elegivel_pre_triagem_eudr`** |
| `CO-ANT-UAF-6708` | Amazonas / Leticia | 34,20 ha | 0,0000 | 0,0025 *(25 m²)* | **`alerta_borda_revisao`** *(sliver)* |
| `CO-ANT-UAF-6712` | Amazonas / Leticia | 102,86 ha | 0,0301 *(sliver)* | 2,1199 *(2,06%)* | **`impedimento_material`** |
| `CO-ANT-UAF-6706` | Amazonas / Leticia | 4.813,10 ha | 0,0000 | 935,8264 *(19,44%)* | **`impedimento_material`** |

### 3.4 Benchmarks Reais de Latência (DuckDB Spatial sobre GeoParquet 1.1)

| Cenário de Consulta (DuckDB Spatial, `EPSG:6933`) | Escopo Real Medido | p50 (ms) | Min (ms) | Max (ms) |
| :--- | :--- | ---: | ---: | ---: |
| **Triagem EUDR individual (`parcel_id` + área exata em `EPSG:6933`)** | `CO-ANT-UAF-6712` × 1.941 RUNAP + 989 Resguardos | **75,69 ms** | 71,80 ms | 83,37 ms |
| **Consulta *Point-in-Polygon* + cruzamento simultâneo** | Ponto `(-69.9722, -4.1877)` em Leticia × 3 GeoParquets | **84,03 ms** | 79,05 ms | 102,87 ms |
| **Recorte regional BBOX (Arco Amazônico — Caquetá)** | 150 parcelas em `[-76.0, 0.5, -74.5, 2.0]` × 1.941 RUNAP | **163,91 ms** | 122,94 ms | 169,23 ms |
| **Cruzamento nacional completo (Batch Full-Country)** | **Todas as 9.260 UAFs × 1.941 RUNAP × 989 Resguardos** | **4.152,61 ms** *(4,15 s)* | — | — |

---

## 4. Por que isso prova a Portabilidade Internacional (0 Linhas Alteradas)

| Componente do `Claraterra` | Brasil (SICAR / CMN / EUDR) | Colômbia (ANT / PNN / EUDR) | Alteração em `src/` |
| :--- | :--- | :--- | :---: |
| **Formato de armazenamento** | GeoParquet 1.1 (WKB, ZSTD, Morton) | GeoParquet 1.1 (WKB, ZSTD, Morton) | **0 linhas** |
| **Motor de consulta espacial** | `sicar_datahub.engine.storage.DuckDBPool` (`LOAD spatial`) | `sicar_datahub.engine.storage.DuckDBPool` (`LOAD spatial`) | **0 linhas** |
| **Projeção equivalente de área** | `EPSG:6933` (Global Cylindrical Equal Area) | `EPSG:6933` (Global Cylindrical Equal Area) | **0 linhas** |
| **Regras normativas (`Rule-as-Code`)** | `rules/cmn_5193_2024.yaml` / `rules/eudr_2025_2650.yaml` | `rules/international_eudr_demo.yaml` | **0 linhas** |
| **Separação Material vs. Sliver** | `< 0,5 ha` **e** `< 1,0%` | `< 0,5 ha` **e** `< 1,0%` | **0 linhas** |

---

## 5. Como Reproduzir

```bash
# Re-executar 100% offline sobre os GeoParquets 1.1 verificados por SHA-256:
uv run python scripts/fetch_dpg_tropical_demo.py --offline

# Ou re-baixar os dados oficiais diretamente das APIs da ANT e PNN (Colômbia):
uv run python scripts/fetch_dpg_tropical_demo.py

# Validar integridade dos Parquets, manifesto, YAML e latência DuckDB (< 100 ms):
uv run pytest tests/test_dpg_international.py -q
```
