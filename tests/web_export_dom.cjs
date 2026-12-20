// DOM e Leaflet mínimos; app.js, handlers e fetch da API são reais.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const [, , origin, source] = process.argv;
const elements = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, {
    value: "", dataset: {}, classList: { add() {}, remove() {}, toggle() {} },
    addEventListener(event, fn) { this[event] = fn; },
  });
  return elements.get(id);
}
const buttons = ["geojson", "csv", "geoparquet"].map((format) =>
  Object.assign(element(format), { dataset: { export: format }, disabled: true }));
const window = element("window");
window.location = {};
let bbox = [-51.3, -0.1, -50.9, 0.3];
let zoom = 10;
const fakeMap = element("map");
Object.assign(fakeMap, {
  on(event, fn) { this[event] = fn; },
  setView() { return this; },
  fitBounds() { this.moveend(); },
  getZoom: () => zoom,
  getBounds: () => Object.fromEntries(
    ["getWest", "getSouth", "getEast", "getNorth"].map((method, idx) => [method, () => bbox[idx]])),
});
const layer = () => ({
  addTo() { return this; }, on() {}, bindTooltip() {}, clearLayers() {},
});
let hold;
const context = vm.createContext({
  window, URLSearchParams, AbortController, setTimeout, clearTimeout, console,
  document: {
    getElementById: element,
    querySelectorAll: (selector) => selector === "[data-export]" ? buttons : [],
  },
  L: {
    canvas() {}, map: () => fakeMap, control: { zoom: layer }, tileLayer: layer,
    layerGroup: layer, geoJSON: layer, divIcon() {}, marker: layer,
  },
  fetch: async (path, options) => {
    const gate = hold;
    if (gate && path.startsWith("/api/v1/imoveis?")) await gate;
    return fetch(origin + path, options);
  },
});
const run = (code) => vm.runInContext(code, context);
run(fs.readFileSync(source, "utf8"));
run(`
  var done;
  var currentRenderedIds = [];
  initNationalMetadata = async () => {};
  const originalRenderTable = renderTable;
  renderTable = (items, total) => {
    currentRenderedIds = items.map((item) => item.cod_imovel);
    originalRenderTable(items, total);
  };
  const originalMapSearch = runMapSearch;
  runMapSearch = (...args) => done = originalMapSearch(...args);
  const originalClusters = loadNationalClusters;
  loadNationalClusters = (...args) => done = originalClusters(...args);
`);

const tick = (ms = 0) => new Promise((resolve) => setTimeout(resolve, ms));
function downloads(ids, filters, expectedBbox, limit) {
  const urls = buttons.map((button) => {
    assert.equal(button.disabled, false);
    button.click();
    return window.location.href;
  });
  for (const url of urls) {
    const params = new URL(url, origin).searchParams;
    const expected = new URLSearchParams({ ...filters, limit, format: params.get("format") });
    if (expectedBbox) expected.set("bbox", expectedBbox);
    params.sort();
    expected.sort();
    assert.equal(params.toString(), expected.toString());
  }
  return { ids, urls };
}

(async () => {
  window.DOMContentLoaded();
  assert.ok(buttons.every((b) => b.disabled));
  await tick();
  await run("done");

  Object.entries({
    uf: "AP", status: "AT", esg: "A", overlap: "false", municipio: "Macapá",
    "max-mf": "2", "iru-small": "true", condicao: "aguardando an",
    "updated-since": "2025-01-01", "updated-before": "2025-12-31",
  }).forEach(([id, value]) => { element("f-" + id).value = value; });
  Object.assign(element("f-municipio").dataset, { municipioLabel: "Macapá", codMunicipioIbge: "1600303" });
  const filters = {
    uf: "AP", status_imovel: "AT", esg_grade: "A", has_overlap: "false", cod_municipio_ibge: "1600303",
    max_mf: "2", iru_ate_4_mf: "true", condicao: "aguardando an",
    updated_since: "2025-01-01", updated_before: "2025-12-31",
  };
  element("btn-bbox").click();
  await run("done");
  const first = downloads(run("currentRenderedIds"), filters, "-51.30000,-0.10000,-50.90000,0.30000", "600");

  // Zoom/pan sozinho não aplica o rascunho; download preserva o resultado
  // anterior até a resposta da nova BBOX ser renderizada.
  element("f-status").value = "CA";
  bbox = [-49.3, -0.1, -48.9, 0.3];
  let release;
  hold = new Promise((resolve) => { release = resolve; });
  const previous = run("done");
  fakeMap.moveend();
  for (let i = 0; i < 100 && run("done") === previous; i++) await tick(10);
  assert.notEqual(run("done"), previous);
  assert.deepEqual(downloads(run("currentRenderedIds"), filters, "-51.30000,-0.10000,-50.90000,0.30000", "600"), first);
  release();
  hold = null;
  await run("done");
  const second = downloads(run("currentRenderedIds"), filters, "-49.30000,-0.10000,-48.90000,0.30000", "600");

  // Um 422 não troca os dados aplicados.
  element("f-max-mf").value = "inválido";
  element("btn-bbox").click();
  await run("done");
  assert.deepEqual(downloads(run("currentRenderedIds"), filters, "-49.30000,-0.10000,-48.90000,0.30000", "600"), second);

  // Aplicar a mesma combinação fora do modo viewport não carrega BBOX antiga.
  element("f-max-mf").value = "2";
  element("f-status").value = "AT";
  element("btn-apply").click();
  await run("done");
  const withoutBbox = downloads(run("currentRenderedIds"), filters, undefined, "600");
  assert.deepEqual(withoutBbox.ids, first.ids);

  // Reset troca de visualização; a exportação é a amostra, sem BBOX antiga.
  zoom = 4;
  element("btn-reset").click();
  await run("done");
  const third = downloads(run("currentRenderedIds"), {}, undefined, "30");
  assert.match(element("export-scope").textContent, /amostra/);
  process.stdout.write(JSON.stringify([first, second, third, withoutBbox]));
})().catch((error) => { console.error(error); process.exitCode = 1; });
