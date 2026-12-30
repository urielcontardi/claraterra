<div align="center">

# Claraterra

Consulte qualquer imóvel rural do Brasil no mapa e verifique em segundos a situação ambiental para crédito rural e exportação.

**[Abrir Demo ao Vivo](https://claraterra.contardi.dev/)** · **[Guia Técnico & Instalação](docs/TECHNICAL.md)** · **[Documentação](docs/)** · [`GPL-3.0-or-later`](LICENSE)

<br />

<a href="https://claraterra.contardi.dev/">
  <img src="docs/assets/claraterra-hero.png" alt="Mapa interativo do Claraterra mostrando um imóvel rural em Brasília com selo de pré-triagem e botão para baixar o dossiê completo" width="100%" />
</a>

</div>

---

## O que você faz em segundos

- **Explore 8,45 milhões de imóveis rurais no mapa:** busque por código do imóvel, município ou navegue livremente pelos 27 estados sem precisar baixar arquivos gigantes.
- **Confira 7 bases ambientais federais de uma só vez:** veja em uma única tela se há embargos, sobreposição com terras indígenas, quilombos, unidades de conservação, florestas públicas, alertas de desmatamento ou autorizações de supressão.
- **Analise carteiras inteiras e baixe o dossiê pronto:** valide dezenas de propriedades em lote, identifique pendências por imóvel e gere o relatório imprimível para crédito rural e exportação.
- **Proteja dados sensíveis por padrão:** a ferramenta online não pede nem guarda CPF; quem precisa cruzar dados privados de produtores pode rodar a análise localmente, sem enviar nada pela rede.

## Veja em ação

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="https://claraterra.contardi.dev/">
        <img src="docs/assets/claraterra-carteira.png" alt="Análise de carteira em lote com resumo de quatro imóveis e status por propriedade" width="100%" />
      </a>
      <p align="center"><sub><strong>Análise de carteira em lote</strong> — valide múltiplos imóveis de uma vez com resumo claro de aptidão e pendências.</sub></p>
    </td>
    <td width="50%" valign="top">
      <a href="https://claraterra.contardi.dev/">
        <img src="docs/assets/claraterra-panorama.png" alt="Panorama nacional da regularização ambiental no Brasil com indicadores e gráficos dos 27 estados" width="100%" />
      </a>
      <p align="center"><sub><strong>Panorama nacional</strong> — acompanhe o ritmo de cadastros, a fila estadual e os perfis territoriais nos 27 estados.</sub></p>
    </td>
  </tr>
</table>

---

## Como o Claraterra une as 8 bases oficiais

O governo publica os dados em portais separados (SICAR, PAMGIA/IBAMA, INPE TerraBrasilis, FUNAI, ICMBio, INCRA e SFB). O Claraterra integra esses snapshots com hash `SHA-256`, cruza em área equivalente (`EPSG:6933`) e devolve mapa WebGL, veredito explicável, dossiê EUDR e contraprova ao vivo em milissegundos:

<a href="https://claraterra.contardi.dev/static/arquitetura-fontes-claraterra.png">
  <img src="docs/assets/arquitetura-fontes-claraterra.png" alt="Como o Claraterra une as 8 bases oficiais do governo em um motor aberto read-only para entregar mapa WebGL 60 FPS, veredito explicável e dossiê auditável em menos de 37 ms" width="100%" />
</a>

---

## Para desenvolvedores e órgãos públicos

- [Guia Técnico, Quick Start e API](docs/TECHNICAL.md) — instalação local, Docker, modo offline, arquitetura e endpoints.
- [Prova Internacional — Colômbia](docs/dpg_international_proof.md) — reuso do mesmo motor em dados rurais fora do Brasil.
- [Benchmarks e Documentação Completa](docs/benchmarks.md) — medições reproduzíveis, padrões abertos e metodologia.

> **Aviso de escopo:** o Claraterra é um projeto independente de código aberto para consulta e pré-triagem em bases públicas. Ele não substitui certidões oficiais, a análise ambiental dos órgãos estaduais e federais nem o registro formal em sistemas governamentais ou de exportação.

Distribuído sob licença **GNU General Public License v3.0 ou posterior** ([`GPL-3.0-or-later`](LICENSE)).
