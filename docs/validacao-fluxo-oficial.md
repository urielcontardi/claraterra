# Recorte Rural: pacote público do SICAR e exportação do protótipo

**Resultado de 20/12/2026:** foi possível medir o fluxo **WFS oficial → pacote municipal → filtro local → CSV**. O portal web bloqueou a visita. O protótipo exportou os mesmos **41** códigos do controle independente sobre seu próprio snapshot. A coleta WFS retornou **87** códigos para a mesma regra de seleção, mas apenas **7** em comum com o protótipo. **Não há paridade entre as fontes nem evidência de ganho frente ao portal ou ao WFS.**

## Recorte e fontes

- **Serra do Navio/AP (IBGE 1600055)**, BBOX em longitude/latitude `[-52.05, 0.87, -51.93, 1.00]`, status cadastral ativo (`AT`), última atualização de `2025-01-01T00:00:00Z` até `2025-12-31T23:59:59Z`, inclusive. Data é **última atualização**, não inscrição nem histórico de eventos. “Área” aqui é espaço geográfico, não tamanho declarado em hectares. A seleção usa cruzamento **dos envelopes**, com bordas inclusivas: não testa interseção exata nem corta polígonos. O entregável comparável é o CSV ordenado cuja única coluna é `cod_imovel`.
- **Portal [Consulta Pública](https://consulta.car.gov.br/):** Chrome gerenciado (skill `browser-automation`), rota pública `/`, viewport real 780 × 493. A abertura apresentou “Acesso negado”, antes dos filtros. Não testamos download, navegação por teclado ou layout responsivo; não houve revisão de UI. Não houve nova tentativa de acesso ou contorno. A [Dataprev documenta downloads filtrados](https://www.dataprev.gov.br/central-de-conteudos/noticias/nova-plataforma-amplia-consulta-dados-publicos-do-car); a negativa deste ambiente **não** demonstra ausência de filtros no portal.
- **WFS:** o [MMA documenta acesso pelo GeoServer do SICAR](https://www.gov.br/mma/pt-br/assuntos/controle-ao-desmatamento-queimadas-e-ordenamento-ambiental-territorial/controle-do-desmatamento-1/NotaExplicativaManualdeCreditoRural_MMA_02_02_2026.pdf#page=2), um canal público distinto da UI. `GetCapabilities` e `DescribeFeatureType` confirmaram a camada corrente `sicar:sicar_imoveis_ap` (não a histórica), o CRS nativo EPSG:4674 e os campos solicitados. Foi feito um `hits` de planejamento em Macapá (3.786; nenhum pacote baixado); escolheu-se Serra do Navio, menor, com resultado positivo no controle. Na execução medida, fez-se um `hits` e um único `GetFeature` com filtro de município e projeção só de código, IBGE, status, data e geometria. Sem paginação, autenticação, retries ou redirecionamento. A coleta solicitou CRS84; o GeoJSON rotulou EPSG:4326 e suas coordenadas foram lidas e verificadas em ordem longitude/latitude (o controle usa os envelopes EPSG:4674 armazenados, sem reprojeção). O WFS deu `timeStamp` de resposta `2026-12-20T03:29:53.821Z`; isso **não** é data de atualização de toda a base nem identificação de revisão no servidor. O pacote salvo e seu hash identificam a entrada usada.
- **Protótipo/controle local:** partição existente `data/enriched/uf=AP/data.parquet` (17.633 registros), vinda do [GeoParquet nacional da Source Cooperative](https://source.coop/tristangruppwri/cadastral), cujo catálogo informa referência de 16/07/2026. O manifesto local registra processamento em 19/12/2026 às 13:09:12 UTC; essa data também não é a data do snapshot cadastral de origem. A partição medida tem SHA-256 `5a2b56e322906ce750d1de05881ae567861a98f67d03a25d868d7edb281a0a42`.

## Medição até o arquivo

Execução única, em 20/12/2026 às 00:29 BRT, no host Linux com Xeon E5-2680 v4. Evidência com URLs exatas, respostas, versões e hashes em [`recorte_rural_fluxo_oficial.json`](../scripts/fixtures/recorte_rural_fluxo_oficial.json), seções `live_capture` e `offline_replay`.

**WFS oficial + seleção local:** `hits` (278,95 ms, 784 bytes) confirmou 352 feições; `GetFeature` (297,14 ms, 264.023 bytes) entregou as 352. O cliente mediu **693,88 ms até o CSV**, incluindo abertura do cliente, verificação e download, gravação do pacote, leitura e parsing do GeoJSON (11,04 ms), cálculo dos envelopes e filtro (41,54 ms) e gravação do CSV (0,53 ms). O arquivo comparável tem **87 códigos, 3.839 bytes**. Os corpos das duas respostas somam **264.807 bytes** sem compressão HTTP, excluídos cabeçalhos e overhead de rede. As sondagens exploratórias prévias não entram nesse tempo. O método de pacote + filtro foi escolhido para comparar o mesmo predicado de envelope; não mede um WFS com todos os filtros aplicados no servidor, nem implica que esse serviço só possa filtrar por município.

**Controle local (não oficial):** cópia integral da partição AP (**6.762.662 bytes em disco**, 8,47 ms), projeção e carga por PyArrow (50,65 ms), seleção em Python (1,00 ms), gravação do CSV de IDs (0,35 ms). Tempos por etapa da captura; não é download e não é medição de I/O físico. O replay também registra o tempo de parede deste fluxo.

**Protótipo local:** `GET /api/v1/export?format=csv` via FastAPI TestClient (ASGI, sem TCP, navegador, deploy ou rede). Motor iniciado antes do cronômetro (20,88 ms à parte, 1 conexão/2 threads). Corpo recebido em 406,73 ms; CSV nativo em disco em **406,97 ms** (**13.209 bytes**, mais colunas); projeção ordenada para o mesmo CSV comparável, em **408,15 ms** (**1.815 bytes**). Listagem `/api/v1/imoveis` aferida fora do cronômetro. Cache de disco/SO não foi limpo. Os tempos incluem componentes diferentes: uma amostra externa não equivale a uma chamada ASGI local. Não calcule razão de tempo ou economia de banda desses números.

## IDs e reprodução

O controle independente, a listagem (inclusive `total_matched`) e o CSV do protótipo devolveram os mesmos 41 códigos sem repetição e abaixo do limite de 600. O CSV canônico do protótipo e o do controle também têm SHA-256 idêntico. Entre os pacotes municipais, **346** códigos aparecem nos dois (348 local; 352 WFS). No recorte final, 34 são exclusivos do resultado local: no WFS todos estão no pacote, mas 31 falham na data e 3 na data e no status. Dos 80 exclusivos do resultado WFS, todos estão no pacote local: 13 falham na data e 67 na data e no status. Nenhuma dessas diferenças decorre do teste de envelope para os registros comparados. A seleção é operacionalmente comparável, mas os arquivos **não** retratam o mesmo estado cadastral.

Rode no checkout com a partição existente e o ambiente do projeto, inclusive a extensão DuckDB Spatial já instalada. O script não instala nada. Os caminhos de saída devem ser novos.

```bash
# Controle e produto, sem rede:
.venv/bin/python -m scripts.validar_fluxo_oficial --out "$(mktemp -d)/recorte-local"

# Replay do pacote coletado, sem rede (substitua pelo caminho privado do artefato):
.venv/bin/python -m scripts.validar_fluxo_oficial \
  --out "$(mktemp -d)/recorte-replay" --replay-wfs /caminho/pacote-wfs.geojson

# Nova coleta pública, só quando necessária; o conteúdo pode mudar:
.venv/bin/python -m scripts.validar_fluxo_oficial --out "$(mktemp -d)/recorte-wfs" --wfs
```

O replay foi executado e reproduziu os hashes dos CSVs comparáveis. O pacote exato de replay tem SHA-256 `ff358adf1fa9d5fd05b7dde8105da14a06dd5a51efe54631910319d1123bed4b`; ele e os CSVs contendo IDs ficam fora do Git. O arquivo de evidência contém só metadados e resultados agregados. A opção viva para após bloqueio, erro ou estouro de teto (menos de 600 feições, ≤ 3 MiB de GeoJSON aceito), sem tentar outro caminho para a mesma resposta. A execução padrão, sem `--wfs`, não depende do serviço público.

Para medir vantagem externa, ainda será preciso fixar **o mesmo snapshot** nos dois lados, exigir a mesma seleção e projeção, executar o portal em ambiente com acesso normal e medir repetidamente até o mesmo arquivo sob condições de rede/cache comparáveis.

## Adendo: experimento controlado com o mesmo snapshot local

Em 20/12/2026, repetimos o recorte de Serra do Navio com a **mesma partição AP**
(SHA-256 acima) nos dois braços, **sem novas chamadas externas**. A captura WFS
acima não compõe esta comparação. Reutilizamos o snapshot, os parâmetros, o
predicado de referência e a rota real de exportação; os tempos foram medidos
novamente porque agora ambos os braços usam o mesmo transporte e entregável.

1. **Pacote completo → filtro no cliente.** Rota de teste adicionada apenas no
   processo do runner devolve o Parquet da UF inteiro (17.633 linhas). O cliente
   grava o pacote, lê por PyArrow as cinco colunas finais e quatro de envelope,
   aplica UF/IBGE, status, data e BBOX em Python e grava o CSV. “Completo” refere-se
   à partição AP, não ao Brasil nem ao pacote municipal do WFS.
2. **Filtro no servidor → exportação.** A rota real `/api/v1/export` filtra a mesma
   partição em DuckDB. O cliente grava o CSV nativo, lê e projeta os mesmos
   cinco campos e grava o CSV final. O CSV nativo tem colunas adicionais; não
   simulamos um endpoint que devolva apenas a projeção comum.

O arquivo final usa UTF-8/LF e as colunas `cod_imovel,uf,cod_municipio_ibge,status_imovel,data_atualizacao`,
ordenadas **por código** (as colunas seguem a sequência acima). Foram verificados
**41 registros únicos, mesmos campos e valores e 3.303 bytes idênticos** em cada
rodada, incluindo o aquecimento e o replay. SHA-256:
`0a80aafe9fcb7c9f2efdb182197da525c0b18ebab4e77895f1662685d1eb6ac1`.
A listagem confirmou IDs e cardinalidade fora do cronômetro; origem e pacote
transferido também foram validados por hash.

Ambos os fluxos usaram o mesmo app, cliente e middleware via **ASGI no mesmo
processo**, sem TCP, TLS, compressão ou navegador. Cronômetro de parede: do
início da chamada até o fechamento do CSV comum, incluindo gravação do arquivo
intermediário e trabalho do cliente, sem `fsync`. Foram oito pares alternados
por execução, após um par de aquecimento, com uma conexão DuckDB e duas threads.
O cache do SO não foi limpo; não são tempos de disco frio. Snapshot, startup
e conferências de integridade ficam fora do cronômetro. As medianas por etapa
e amostras individuais estão no [relatório das duas execuções](../scripts/fixtures/recorte_rural_comparacao_local.json).

- **Pacote completo:** 6.762.662 bytes no corpo da resposta; mediana **63,59 ms**
  até o CSV (mín.–máx. 57,26–74,23 ms); replay **61,73 ms** (57,68–72,38 ms).
  Na primeira série: receber 14,16 ms, gravar pacote 4,24 ms, ler/projetar 41,94 ms,
  filtrar 3,89 ms, gravar CSV comum 0,52 ms (medianas separadas).
- **Protótipo:** 13.209 bytes no corpo da resposta; mediana **37,23 ms**
  (35,52–41,13 ms); replay **35,83 ms** (25,47–41,52 ms). Na primeira série:
  receber a exportação 35,68 ms, gravar CSV nativo 0,25 ms, ler 0,74 ms, gravar
  CSV comum 0,60 ms (medianas separadas).
- **Primeiro par (fora das medianas):** pacote 100,19 ms e protótipo 686,99 ms;
  no replay, 81,34 ms e 359,33 ms. Startup anterior ao par foi de 18,91/18,85 ms.
  Portanto, neste teste, a primeira exportação do protótipo foi mais lenta
  apesar do corpo menor.

Os bytes são **corpos ASGI**, sem cabeçalhos; não são tráfego de rede ou bytes
lidos do storage. O resultado de latência vale para este fluxo repetido e
aquecido, com cada execução baixando sua entrada novamente; não mede um cliente
que reaproveite um pacote já baixado para vários recortes. Não representa
desempenho, economia de tráfego ou comportamento do SICAR.

Replay sem rede, em novo processo e sem substituir a evidência:

```bash
.venv/bin/python -m scripts.comparar_recorte_local \
  --out "$(mktemp -d)/recorte-controlado" --repeats 8
```

Use a mesma partição e extensão DuckDB Spatial já instaladas. O script falha
se os CSVs divergirem e mantém os arquivos com códigos fora do Git; o JSON de
evidência registra medidas, versões e hashes, não os códigos.
