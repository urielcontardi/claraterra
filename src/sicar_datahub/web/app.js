/* CAR-ZeroLoad Frontend v4 — Cartographic Monochrome + Forest Editorial UX */

const ESG_COLORS = { A: "#166534", B: "#475569", C: "#B45309", D: "#B91C1C" };
const STATUS_COLORS = { AT: "#166534", PE: "#475569", SU: "#B45309", CA: "#B91C1C" };
const STATUS_LABELS = { AT: "Ativo", PE: "Pendente", SU: "Suspenso", CA: "Cancelado" };
const TIPO_LABELS = { IRU: "Imóvel Rural", AST: "Assentamento", PCT: "Comunidade Tradicional" };
const CLUSTER_COLORS = ["#166534", "#2E6A4A", "#475569", "#B45309", "#B91C1C"];
const FUNNEL_PALETTE = ["#166534", "#285F3F", "#3B6452", "#4F6A64", "#64748B", "#8593A3"];

function clusterBarColor(c, idx) {
  const name = String(c.name || "").toLowerCase();
  if (name.includes("risco") || Number(c.avg_overlap_pct || 0) >= 40) return "#B91C1C";
  if (name.includes("cancelad") || name.includes("inativ")) return "#64748B";
  if (name.includes("fila")) return "#B45309";
  if (name.includes("prontid")) return "#166534";
  if (name.includes("médias") || name.includes("grandes")) return "#475569";
  return CLUSTER_COLORS[idx % CLUSTER_COLORS.length];
}

const SCREENING_LABELS = { A: "Triagem inicial", B: "Acompanhar cadastro", C: "Revisão cadastral recomendada", D: "Atenção cadastral prioritária" };

function shortStageLabel(stage) {
  const s = String(stage || "").trim();
  const low = s.toLowerCase();
  if (low === "aguardando analise") return "Aguardando análise";
  if (low.includes("aguardando atendimento")) return "Aguardando notificação";
  if (low.includes("com ativos ambientais")) return "Conforme (c/ ativos ambientais)";
  if (low.includes("em conformidade")) return "Conforme Lei 12.651/2012";
  if (low.includes("regularizacao ambiental")) return "Aguardando regularização";
  if (low.includes("cancelado por decisao")) return "Cancelado (decisão adm.)";
  return s.length > 34 ? `${s.slice(0, 33)}…` : s;
}

function fmtAxisTick(v) {
  const n = Number(v || 0);
  if (n === 0) return "0";
  if (n >= 1_000_000) {
    const m = n / 1_000_000;
    return `${Number.isInteger(m) ? m : m.toFixed(1).replace(".", ",")}M`;
  }
  if (n >= 1_000) return `${Math.round(n / 1_000)}k`;
  return fmtInt(n);
}
const FILTER_FIELD_IDS = [
  "f-uf",
  "f-status",
  "f-esg",
  "f-overlap",
  "f-municipio",
  "f-max-mf",
  "f-iru-small",
  "f-condicao",
  "f-updated-since",
  "f-updated-before",
];

function updateActiveFilterBadge() {
  const badge = document.getElementById("active-filter-count");
  if (!badge) return;
  let count = 0;
  FILTER_FIELD_IDS.forEach((id) => {
    const el = document.getElementById(id);
    if (el && String(el.value || "").trim() !== "") count += 1;
  });
  badge.textContent = count === 1 ? "1 ativo" : `${count} ativos`;
  badge.classList.toggle("has-active", count > 0);
}

const SICAR_PORTAL_URL = "https://consulta.car.gov.br/";
const SICAR_WFS_BASE_URL = "https://geoserver.car.gov.br/geoserver/sicar/wfs";
const SOURCE_COOP_URL = "https://source.coop/tristangruppwri/cadastral";
const DATASET_MAX_DATE = "2026-07-01";

function formatIsoDate(dateObj) {
  const y = dateObj.getUTCFullYear();
  const m = String(dateObj.getUTCMonth() + 1).padStart(2, "0");
  const d = String(dateObj.getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function getPresetRefDate() {
  const todayIso = new Date().toISOString().slice(0, 10);
  const capped = todayIso > DATASET_MAX_DATE ? DATASET_MAX_DATE : todayIso;
  return new Date(`${capped}T00:00:00Z`);
}

function applyDatePreset(preset) {
  const sinceEl = document.getElementById("f-updated-since");
  const beforeEl = document.getElementById("f-updated-before");
  if (!sinceEl || !beforeEl) return;

  const ref = getPresetRefDate();
  if (preset === "30d") {
    const start = new Date(ref.getTime());
    start.setUTCDate(start.getUTCDate() - 30);
    sinceEl.value = formatIsoDate(start);
    beforeEl.value = formatIsoDate(ref);
  } else if (preset === "1y") {
    const start = new Date(ref.getTime());
    start.setUTCFullYear(start.getUTCFullYear() - 1);
    sinceEl.value = formatIsoDate(start);
    beforeEl.value = formatIsoDate(ref);
  } else if (preset === "2024") {
    sinceEl.value = "2024-01-01";
    beforeEl.value = "";
  }

  document.querySelectorAll(".date-pill").forEach((b) => {
    b.classList.toggle("active", b.dataset.datePreset === preset);
  });
  document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
  document.getElementById("nl-banner").classList.add("hidden");
  updateActiveFilterBadge();
  runMapSearch(false);
}

function buildSicarWfsUrl(uf, codImovel) {
  const ufLower = String(uf || String(codImovel || "").slice(0, 2)).trim().toLowerCase();
  const safeCod = String(codImovel || "").replace(/'/g, "''").trim();
  const cql = encodeURIComponent(`cod_imovel='${safeCod}'`).replace(/'/g, "%27");
  return `${SICAR_WFS_BASE_URL}?service=WFS&version=2.0.0&request=GetFeature&typeNames=sicar:sicar_imoveis_${encodeURIComponent(ufLower)}&CQL_FILTER=${cql}&outputFormat=application/json`;
}

async function copyTextToClipboard(text) {
  if (navigator.clipboard && window.isSecureContext) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch (_) {}
  }
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.setAttribute("readonly", "");
  ta.style.position = "fixed";
  ta.style.opacity = "0";
  document.body.appendChild(ta);
  ta.select();
  let ok = false;
  try {
    ok = document.execCommand("copy");
  } catch (_) {}
  document.body.removeChild(ta);
  return ok;
}

// 5 imóveis REAIS selecionados para demonstrar toda a escala (notas A a D)
const DIVERSE_BANK_SAMPLE = [
  "DF-5300108-55C4AFA04B744596A6DAABCF647B5A98", // Nota A · Brasília/DF · 4.402 ha · 0% sobreposição
  "AP-1600808-582A020EF4C742E7907C0200B3434C3D", // Nota A · Vitória do Jari/AP · 48,7 ha · 0% sobreposição
  "AP-1600279-01AD45C84E654381AF23CDFCE14A58AC", // Nota B · Laranjal do Jari/AP · 14,8% sobreposição moderada
  "DF-5300108-537ECEE37414455495659C1C3CE2316D", // Nota C · Brasília/DF · 83,3 ha · 100% sobreposição crítica
  "AP-1600808-18F80A5FB9EF41DD8559DE49F7E44579", // Nota D · Vitória do Jari/AP · 363,8 ha · Cancelado por duplicidade
];

const UF_NAMES = {
  AC: "Acre (Amazônia)", AL: "Alagoas", AM: "Amazonas (Amazônia)", AP: "Amapá (Amazônia)",
  BA: "Bahia", CE: "Ceará", DF: "Distrito Federal (Cerrado)", ES: "Espírito Santo",
  GO: "Goiás", MA: "Maranhão", MG: "Minas Gerais", MS: "Mato Grosso do Sul",
  MT: "Mato Grosso", PA: "Pará (Amazônia)", PB: "Paraíba", PE: "Pernambuco",
  PI: "Piauí", PR: "Paraná", RJ: "Rio de Janeiro", RN: "Rio Grande do Norte",
  RO: "Rondônia (Amazônia)", RR: "Roraima (Amazônia)", RS: "Rio Grande do Sul",
  SC: "Santa Catarina", SE: "Sergipe", SP: "São Paulo", TO: "Tocantins",
};

async function initNationalMetadata() {
  try {
    const [tel, tl] = await Promise.all([
      fetch("/api/v1/telemetry").then((r) => r.json()),
      fetch("/api/v1/timeline").then((r) => r.json()),
    ]);
    const ufs = tel.ufs_loaded || [];
    const total = tl.kpis?.total_imoveis || 0;
    const scaleEl = document.getElementById("brand-scale");
    if (scaleEl) scaleEl.textContent = `${fmtInt(total)} registros no snapshot · ${ufs.length} UFs`;
    const cTitle = document.getElementById("credit-scale-title");
    if (cTitle) cTitle.textContent = `Panorama de ${fmtInt(total)} registros no snapshot (${ufs.length} UFs)`;

    const fUf = document.getElementById("f-uf");
    const tlUf = document.getElementById("tl-uf");
    const optsHtml = ufs
      .map((u) => `<option value="${u}">${u} — ${UF_NAMES[u] || u}</option>`)
      .join("");
    const selectedUf = fUf.value;
    fUf.innerHTML = `<option value="">Brasil inteiro (${ufs.length} UFs)</option>${optsHtml}`;
    tlUf.innerHTML = `<option value="">Brasil inteiro (${ufs.length} UFs)</option>${optsHtml}`;
    fUf.value = ufs.includes(selectedUf) ? selectedUf : "";
  } catch (_) {}
}
let map, canvasRenderer, clusterLayer, geoLayer, highlightLayer, cleanTiles, satTiles;
let charts = {};
let lastItems = [];
let lastClusters = [];
let stateClustersMap = {};
let moveEndTimer = null;
let suppressMoveEnd = false;
let suppressResetTimer = null;
let pendingImmediateViewportLoad = false;
let pendingFlyFallbackTimer = null;
let activeMapFetchController = null;
let appliedMapResult = null;
let pendingViewportFilters = null;

const AUTO_POLYGON_ZOOM = 9;
const MAX_MAP_POLYGONS = 600;
const BRAZIL_BOUNDS = [
  [-33.8, -73.9],
  [5.3, -34.8],
];

const fmtInt = (n) => Number(n || 0).toLocaleString("pt-BR");
const fmtNum = (n, d = 1) =>
  Number(n || 0).toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
const fmtCompact = (n) => {
  const v = Number(n || 0);
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(2).replace(".", ",")}M`;
  if (v >= 1_000) return `${Math.round(v / 1_000)}k`;
  return fmtInt(v);
};
const fmtBytes = (b) => {
  if (b >= 1024 * 1024) return `${(b / (1024 * 1024)).toFixed(1).replace(".", ",")} MB`;
  if (b >= 1024) return `${(b / 1024).toFixed(1).replace(".", ",")} KB`;
  return `${b} B`;
};

function suppressNextMoveEnd() {
  suppressMoveEnd = true;
  if (suppressResetTimer) clearTimeout(suppressResetTimer);
  suppressResetTimer = setTimeout(() => {
    suppressMoveEnd = false;
  }, 750);
}

function setLegendTip(text) {
  const el = document.getElementById("legend-tip");
  if (el) el.textContent = text;
}

function switchView(viewId) {
  document.querySelectorAll(".nav-pill").forEach((b) => {
    const active = b.dataset.view === viewId;
    b.classList.toggle("active", active);
    b.setAttribute("aria-selected", active ? "true" : "false");
  });
  document.querySelectorAll(".view").forEach((v) => {
    v.classList.toggle("active", v.id === `view-${viewId}`);
  });
  if (viewId === "map" && map) setTimeout(() => map.invalidateSize(), 80);
  if (viewId === "credit") loadCreditView();
  if (viewId === "bottlenecks") loadBottlenecksView();
  if (viewId === "speed") loadSpeedView();
}

function initMap() {
  canvasRenderer = L.canvas({ padding: 0.5 });
  map = L.map("map", {
    zoomControl: false,
    preferCanvas: true,
    renderer: canvasRenderer,
  }).setView([-14.6, -54.0], 4);
  L.control.zoom({ position: "bottomright" }).addTo(map);

  cleanTiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap | Dados Reais CAR",
  }).addTo(map);

  satTiles = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    {
      maxZoom: 18,
      attribution: "Satélite &copy; Esri | Dados Reais CAR",
    }
  );

  clusterLayer = L.layerGroup().addTo(map);
  geoLayer = L.layerGroup().addTo(map);
  highlightLayer = L.layerGroup().addTo(map);

  map.on("moveend", () => {
    if (suppressMoveEnd) {
      suppressMoveEnd = false;
      if (suppressResetTimer) clearTimeout(suppressResetTimer);
      return;
    }

    if (pendingImmediateViewportLoad) {
      pendingImmediateViewportLoad = false;
      if (pendingFlyFallbackTimer) clearTimeout(pendingFlyFallbackTimer);
      if (moveEndTimer) clearTimeout(moveEndTimer);
      runMapSearch(true, { filters: pendingViewportFilters || appliedMapResult?.filters || new URLSearchParams() });
      return;
    }

    if (moveEndTimer) clearTimeout(moveEndTimer);
    moveEndTimer = setTimeout(() => {
      const filters = appliedMapResult?.filters || new URLSearchParams();
      if (map.getZoom() >= AUTO_POLYGON_ZOOM) {
        runMapSearch(true, { filters });
      } else if (!filters.has("uf") && !filters.has("municipio") && !filters.has("cod_municipio_ibge")) {
        loadNationalClusters({ filters });
      }
    }, 350);
  });
}

function fitBrazilView() {
  if (!map) return;
  suppressNextMoveEnd();
  if (window.innerWidth >= 1200) {
    // Centraliza o Brasil inteiro em zoom 5 compensando o painel flutuante à esquerda
    map.setView([-14.6, -56.5], 5, { animate: true });
  } else {
    const padLeft = window.innerWidth > 960 ? 415 : 20;
    map.fitBounds(BRAZIL_BOUNDS, {
      paddingTopLeft: [padLeft, 28],
      paddingBottomRight: [24, 28],
      maxZoom: 5,
      animate: true,
    });
  }
}

function clusterColorsFor(c, mode) {
  if (mode === "overlap") {
    if (c.overlap_pct >= 72) return { bg: "#B91C1C", glow: "rgba(185, 28, 28, 0.2)" };
    if (c.overlap_pct >= 55) return { bg: "#B45309", glow: "rgba(180, 83, 9, 0.18)" };
    if (c.overlap_pct >= 30) return { bg: "#475569", glow: "rgba(71, 85, 105, 0.18)" };
    return { bg: "#166534", glow: "rgba(22, 101, 52, 0.18)" };
  }
  if (c.avg_esg_score >= 70) return { bg: "#166534", glow: "rgba(22, 101, 52, 0.18)" };
  if (c.avg_esg_score >= 58) return { bg: "#475569", glow: "rgba(71, 85, 105, 0.18)" };
  if (c.avg_esg_score >= 46) return { bg: "#B45309", glow: "rgba(180, 83, 9, 0.18)" };
  return { bg: "#B91C1C", glow: "rgba(185, 28, 28, 0.2)" };
}

function renderNationalClusters(clusters) {
  geoLayer.clearLayers();
  clusterLayer.clearLayers();
  const mode = document.getElementById("f-colorby").value;
  const maxCount = Math.max(...clusters.map((c) => Number(c.total_imoveis || 0)), 1);

  clusters.forEach((c) => {
    const ratio = Math.sqrt(Number(c.total_imoveis || 0) / maxCount);
    const size = Math.round(36 + ratio * 26); // 36px .. 62px
    const { bg, glow } = clusterColorsFor(c, mode);
    const isLarge = size >= 52 ? "is-large" : "";

    const icon = L.divIcon({
      className: "uf-bubble-icon",
      html: `<div class="uf-bubble ${isLarge}" style="--bubble-bg:${bg};--bubble-glow:${glow}">
        <span class="uf-bubble-code">${c.uf}</span>
        <span class="uf-bubble-count">${fmtCompact(c.total_imoveis)}</span>
      </div>`,
      iconSize: [size, size],
      iconAnchor: [Math.round(size / 2), Math.round(size / 2)],
    });

    const marker = L.marker([c.centroid_lat, c.centroid_lon], {
      icon,
      zIndexOffset: Math.round(ratio * 250),
    });

    marker.bindTooltip(
      `<strong>${UF_NAMES[c.uf] || c.uf} (${c.uf})</strong><br/>
       <strong>${fmtInt(c.total_imoveis)}</strong> imóveis · ${fmtNum(c.area_total_ha / 1e6, 1)}M ha<br/>
       Média da pontuação legada: <strong>${fmtNum(c.avg_esg_score, 1)}</strong> · Sobreposição: ${fmtNum(c.overlap_pct, 1)}%<br/>
       <span style="color:#86efac">Clique para dar zoom e ver polígonos reais →</span>`,
      {
        direction: "top",
        offset: [0, -Math.round(size / 2) - 4],
        className: "uf-tooltip",
      }
    );

    marker.on("click", () => zoomIntoState(c.uf));
    marker.addTo(clusterLayer);
  });

  setLegendTip("Clique em um estado ou dê zoom (≥ 9)");
}

function beginMapRequest() {
  activeMapFetchController?.abort();
  clearTimeout(moveEndTimer);
  clearTimeout(pendingFlyFallbackTimer);
  pendingImmediateViewportLoad = false;
  pendingViewportFilters = null;
  activeMapFetchController = new AbortController();
  return activeMapFetchController;
}

function rememberMapResult(filters, params, items, sample = false) {
  const download = new URLSearchParams(params);
  download.delete("include_geometry");
  download.delete("simplify");
  appliedMapResult = { filters, download };
  document.querySelectorAll("[data-export]").forEach((btn) => {
    btn.disabled = items.length === 0;
  });
  document.getElementById("export-scope").textContent = items.length
    ? sample ? `Baixar a amostra da visão geral (${fmtInt(items.length)}):`
      : `Baixar o último recorte exibido (${fmtInt(items.length)}):`
    : "Não há registros para baixar.";
}

function bindExportButtons() {
  document.querySelectorAll("[data-export]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (btn.disabled || !appliedMapResult) return;
      const params = new URLSearchParams(appliedMapResult.download);
      params.set("format", btn.dataset.export);
      window.location.href = `/api/v1/export?${params.toString()}`;
    });
  });
}

async function loadNationalClusters({ fitBrazil = false, filters = getFilterParams() } = {}) {
  const controller = beginMapRequest();
  const metricsEl = document.getElementById("map-metrics");
  const sampleParams = new URLSearchParams(filters);
  sampleParams.set("include_geometry", "false");
  sampleParams.set("limit", "30");
  let data, sample;
  try {
    const [clustersResp, sampleResp] = await Promise.all([
      fetch(`/api/v1/map/clusters?${filters.toString()}`, { signal: controller.signal }),
      fetch(`/api/v1/imoveis?${sampleParams.toString()}`, { signal: controller.signal }),
    ]);
    if (!clustersResp.ok || !sampleResp.ok) throw new Error("Falha na visão geral.");
    [data, sample] = await Promise.all([clustersResp.json(), sampleResp.json()]);
  } catch (_) {
    if (!controller.signal.aborted) metricsEl.textContent = "Não foi possível atualizar a visão geral.";
    return;
  }
  if (controller.signal.aborted) return;

  lastClusters = data.clusters || [];
  if (!filters.toString()) {
    stateClustersMap = {};
    lastClusters.forEach((c) => { stateClustersMap[c.uf] = c; });
  }
  lastItems = [];
  updateNavTelemetry(data.telemetry);
  renderNationalClusters(lastClusters);
  if (fitBrazil) fitBrazilView();

  metricsEl.innerHTML = `
    <strong>${fmtInt(data.total_imoveis)} registros em ${data.total_ufs} UFs</strong> (visão geral do snapshot)<br/>
    Clique em uma bolha ou dê zoom (≥ 9) para ver polígonos
  `;
  const items = sample.items || [];
  renderTable(items, sample.total_matched);
  rememberMapResult(filters, sampleParams, items, true);
}

function zoomIntoState(ufCode) {
  if (!ufCode) {
    loadNationalClusters({ fitBrazil: true });
    return;
  }
  const fUf = document.getElementById("f-uf");
  if (fUf) fUf.value = ufCode;
  updateActiveFilterBadge();

  const c = stateClustersMap[ufCode];
  const filters = getFilterParams();

  if (c && map) {
    const metricsEl = document.getElementById("map-metrics");
    metricsEl.textContent = `Voando para ${UF_NAMES[ufCode] || ufCode} (${fmtInt(c.total_imoveis)} imóveis)...`;
    beginMapRequest();
    pendingImmediateViewportLoad = true;
    pendingViewportFilters = filters;
    const targetZoom = ufCode === "AM" ? 9 : 10;
    map.flyTo([c.centroid_lat, c.centroid_lon], targetZoom, { duration: 0.85 });
    pendingFlyFallbackTimer = setTimeout(() => {
      if (pendingImmediateViewportLoad) {
        pendingImmediateViewportLoad = false;
        runMapSearch(true, { filters });
      }
    }, 1200);
  } else {
    runMapSearch(false, { fitBounds: true, allowClusters: false });
  }
}

function featureColor(item, mode) {
  if (mode === "status_imovel") return STATUS_COLORS[item.status_imovel] || "#475569";
  if (mode === "overlap") {
    if (item.overlap_pct >= 25) return "#B91C1C";
    if (item.overlap_pct >= 5) return "#B45309";
    if (item.overlap_pct > 0) return "#856A3D";
    return "#166534";
  }
  if (mode === "cluster") return CLUSTER_COLORS[(item.cluster_id || 0) % CLUSTER_COLORS.length];
  return ESG_COLORS[item.esg_grade] || "#475569";
}

function getFilterParams() {
  const params = new URLSearchParams();
  const fields = {
    uf: "f-uf",
    status_imovel: "f-status",
    esg_grade: "f-esg",
    has_overlap: "f-overlap",
    municipio: "f-municipio",
    max_mf: "f-max-mf",
    iru_ate_4_mf: "f-iru-small",
    condicao: "f-condicao",
    updated_since: "f-updated-since",
    updated_before: "f-updated-before",
  };
  Object.entries(fields).forEach(([k, id]) => {
    const v = document.getElementById(id).value.trim();
    if (v === "") return;
    const field = document.getElementById(id);
    const code = k === "municipio" && field.dataset.municipioLabel === v ? field.dataset.codMunicipioIbge : "";
    if (code) params.set("cod_municipio_ibge", code);
    else params.set(k, v);
  });
  return params;
}

function setViewportBbox(params) {
  if (map) {
    const b = map.getBounds();
    params.set(
      "bbox",
      `${b.getWest().toFixed(5)},${b.getSouth().toFixed(5)},${b.getEast().toFixed(5)},${b.getNorth().toFixed(5)}`
    );
  }
}

function updateNavTelemetry(tel) {
  if (!tel) return;
  if (tel.latency_ms != null) {
    const lat = Number(tel.latency_ms);
    document.getElementById("nav-speed").textContent = lat < 0.1 ? "< 0,1 ms" : `${fmtNum(lat, 1)} ms`;
  }
}

async function runMapSearch(useMapBbox = false, options = {}) {
  const { fitBounds = !useMapBbox, allowClusters = !useMapBbox, filters = getFilterParams() } = options;

  if (allowClusters && !useMapBbox && !filters.has("uf") && !filters.has("municipio") &&
      !filters.has("cod_municipio_ibge") && map && map.getZoom() < AUTO_POLYGON_ZOOM) {
    return loadNationalClusters({ filters });
  }

  const controller = beginMapRequest();
  const params = new URLSearchParams(filters);
  if (useMapBbox) setViewportBbox(params);
  params.set("include_geometry", "true");
  params.set("simplify", "true");
  params.set("limit", String(MAX_MAP_POLYGONS));

  const metricsEl = document.getElementById("map-metrics");
  metricsEl.textContent = useMapBbox
    ? "Carregando polígonos reais da área visível..."
    : "Consultando imóveis reais...";

  let data;
  try {
    const resp = await fetch(`/api/v1/imoveis?${params.toString()}`, {
      signal: controller.signal,
    });
    if (!resp.ok) throw new Error("Falha na consulta.");
    data = await resp.json();
  } catch (_) {
    if (controller.signal.aborted) return;
    metricsEl.textContent = "Não foi possível carregar os polígonos agora.";
    return;
  }

  if (controller.signal.aborted) return;
  lastItems = data.items || [];
  updateNavTelemetry(data.telemetry);

  const tel = data.telemetry || {};
  const scopeLabel = useMapBbox ? "registros no recorte do mapa" : "registros encontrados";
  const moreHint =
    data.total_matched > data.returned
      ? ` (exibindo ${fmtInt(data.returned)} — aproxime para detalhar)`
      : ` (exibindo todos os ${fmtInt(data.returned)} polígonos)`;
  metricsEl.innerHTML = `
    <strong>${fmtInt(data.total_matched)} ${scopeLabel}</strong>${moreHint}<br/>
    Motor: <strong>${fmtNum(tel.latency_ms, 1)} ms</strong> · corpo dos dados estimado: <strong>${fmtBytes(tel.bytes_served)}</strong>
  `;

  renderPolygons(lastItems, { fitBounds });
  renderTable(lastItems, data.total_matched);
  rememberMapResult(filters, params, lastItems);
}

function renderPolygons(items, { fitBounds = true } = {}) {
  clusterLayer.clearLayers();
  geoLayer.clearLayers();
  const mode = document.getElementById("f-colorby").value;
  const bounds = [];

  items.forEach((item) => {
    if (!item.geometry) return;
    const color = featureColor(item, mode);
    const layer = L.geoJSON(item.geometry, {
      renderer: canvasRenderer,
      style: { color, weight: 1.5, fillColor: color, fillOpacity: 0.36 },
    });
    layer.on("click", () => openInspector(item.cod_imovel));
    layer.bindTooltip(
      `<strong>${item.municipio} (${item.uf})</strong><br/>Nota de triagem: ${item.esg_grade} · ${STATUS_LABELS[item.status_imovel] || item.status_imovel}<br/>${fmtNum(item.area, 1)} ha · Sobreposição: ${fmtNum(item.overlap_pct, 1)}%`,
      { sticky: true }
    );
    layer.addTo(geoLayer);
    if (fitBounds) {
      try {
        bounds.push(layer.getBounds());
      } catch (_) {}
    }
  });

  setLegendTip("Arraste ou dê zoom · clique em qualquer propriedade");

  if (fitBounds && bounds.length > 0) {
    let all = bounds[0];
    for (let i = 1; i < bounds.length; i++) all = all.extend(bounds[i]);
    if (all.isValid()) {
      suppressNextMoveEnd();
      const padLeft = window.innerWidth > 960 ? 430 : 24;
      map.fitBounds(all, {
        paddingTopLeft: [padLeft, 70],
        paddingBottomRight: [40, 70],
        maxZoom: 13,
      });
    }
  }
}

function renderTable(items, total) {
  const tableItems = items.slice(0, 45);
  document.getElementById("table-count").textContent = `Tabela: ${tableItems.length} de ${fmtInt(total)} registros — clique em uma linha para abrir no mapa`;
  document.getElementById("results-tbody").innerHTML = tableItems
    .map(
      (i) => `
      <tr onclick="focusProperty('${i.cod_imovel}')">
        <td><strong>${i.municipio} (${i.uf})</strong><br/><span class="mono muted-sm">${i.cod_imovel}</span></td>
        <td><span class="pill pill-${i.status_imovel}">${STATUS_LABELS[i.status_imovel] || i.status_imovel}</span></td>
        <td>${i.condicao || "—"}</td>
        <td class="num">${fmtNum(i.area, 1)}</td>
        <td class="num">${i.overlap_pct > 0 ? `<strong style="color:#B91C1C">${fmtNum(i.overlap_pct, 1)}%</strong>` : `<span style="color:#166534">0%</span>`}</td>
        <td class="num">${i.iso19157_score}/100</td>
        <td><span class="pill pill-${i.esg_grade}">Nota ${i.esg_grade}</span></td>
      </tr>`
    )
    .join("");
}

const ASSESSMENT_THEMES = {
  ibama_embargo: "IBAMA · embargos poligonais",
  funai_ti: "FUNAI · terras indígenas poligonais",
  icmbio_uc: "ICMBio · unidades de conservação federais",
  overlap_iru_iru: "CAR · IRU × IRU",
  overlap_iru_ast_pct: "CAR · IRU × assentamentos e territórios tradicionais",
};
const ASSESSMENT_STATES = {
  intersecao: "Interseção detectada",
  sem_intersecao: "Sem interseção no recorte consultado",
  nao_avaliado: "Não avaliado",
};
const ASSESSMENT_SCREENING = {
  revisao_sugerida: "Revisão sugerida",
  dados_insuficientes: "Dados insuficientes",
  consulta_indicativa: "Consulta indicativa",
};

function assessmentText(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function renderAssessment(assessment, compact = false) {
  const provenance = assessment?.provenance;
  const matched = assessment?.matched && provenance;
  const summary = ASSESSMENT_SCREENING[assessment?.pre_triagem_status] || "Dados insuficientes";
  const rows = Object.entries(ASSESSMENT_THEMES).map(([key, label]) => {
    const metric = assessment?.themes?.[key];
    const coverage = metric?.coverage === "coberto" ? "recorte coberto" : "sem cobertura";
    const status = ASSESSMENT_STATES[metric?.status] || "Não avaliado";
    const measured = metric?.status === "intersecao" && metric?.area_ha != null
      ? ` · ${fmtNum(metric.area_ha, 4)} ha · ${fmtNum(metric.pct, 4)}% · ${fmtInt(metric.count)} feições` : "";
    const source = provenance?.sources?.[key];
    const layer = source?.layer ? `<br><small>${assessmentText(source.layer)} · ${assessmentText(source.retrieved_at_utc || "coleta não registrada")}</small>` : "";
    return `<li><strong>${label}:</strong> ${status} (${coverage})${measured}${layer}</li>`;
  }).join("");
  const scope = matched
    ? `Recorte offline de ${assessmentText(provenance.uf)} · bbox (lon/lat) ${assessmentText(provenance.bbox_crs84.join(", "))} · processado em ${assessmentText(provenance.generated_at_utc)} · área em ${assessmentText(provenance.area_crs)} · SHA-256 ${assessmentText(provenance.assessment_sha256.slice(0, 12))}…`
    : "Não avaliado: sidecar não configurado ou sem registro aplicável ao imóvel neste recorte.";
  return `<details class="assessment-summary" ${compact ? "" : "open"}>
    <summary>Cruzamentos da Fase 2 · ${summary}</summary>
    <p class="muted-sm">${scope}</p><ul>${rows}</ul>
    <p class="muted-sm">Resultado cartográfico do recorte, não nacional. Não atesta regularidade nem elegibilidade a crédito.</p>
  </details>`;
}

async function openInspector(cod, flyTo = false) {
  const resp = await fetch(`/api/v1/imoveis/${encodeURIComponent(cod)}`);
  if (!resp.ok) return;
  const d = await resp.json();

  document.getElementById("insp-title").textContent = `${d.municipio} (${d.uf})`;
  document.getElementById("insp-code").textContent = d.cod_imovel;

  const verdict = SCREENING_LABELS[d.esg_grade] || "Sem classificação";

  document.getElementById("insp-body").innerHTML = `
    <div class="insp-grade-banner grade-${d.esg_grade}">
      <div>
        <div class="insp-grade-eyebrow">${d.score_scope === "heuristica_legada" ? "Nota cadastral histórica" : "Sem nota cadastral"}</div>
        <div class="insp-grade-verdict">${verdict}</div>
      </div>
      <div class="insp-grade-badge" aria-label="Nota cadastral">${d.score_scope === "heuristica_legada" ? d.esg_grade : "—"}</div>
    </div>

    <div class="insp-geoid-bar">
      <span class="insp-field-label">Identificador do polígono (sem CPF)</span>
      <strong class="mono insp-geoid-val">${d.geoid}</strong>
    </div>

    <div class="insp-kv-grid">
      <div class="insp-kv"><span>Situação no CAR</span><strong>${STATUS_LABELS[d.status_imovel] || d.status_imovel}</strong></div>
      <div class="insp-kv"><span>Tipo de Imóvel</span><strong>${TIPO_LABELS[d.tipo_imovel] || d.tipo_imovel}</strong></div>
      <div class="insp-kv"><span>Área Declarada</span><strong class="mono">${fmtNum(d.area, 1)} ha</strong></div>
      <div class="insp-kv"><span>Módulos Fiscais</span><strong class="mono">${fmtNum(d.m_fiscal, 2)} MF</strong></div>
      <div class="insp-kv"><span>Sobreposição da base CAR</span><strong class="mono" >${d.overlap_pct == null ? "Não avaliado" : `${fmtNum(d.overlap_pct, 1)}% (${d.overlap_count} viz.)`}</strong></div>
      <div class="insp-kv"><span>Qualidade cadastral (heurística)</span><strong class="mono">${d.iso19157_score}/100</strong></div>
    </div>

    <div class="insp-notes">
      <div class="insp-note-row">
        <span class="insp-field-label">Condição no snapshot</span>
        <strong>${d.condicao || "—"}</strong>
      </div>
      <div class="insp-note-row">
        <span class="insp-field-label">Critérios da triagem</span>
        <p>${d.esg_reason}</p>
      </div>
      <div class="insp-note-row">
        <span class="insp-field-label">Perfil territorial</span>
        <strong>${d.cluster_name}</strong>
      </div>
    </div>

    ${renderAssessment(d.assessment)}

    <section class="insp-provenance" aria-label="Fonte cadastral e rastreabilidade">
      <div class="insp-prov-head">
        <span class="insp-prov-title">Fonte cadastral &amp; rastreabilidade</span>
      </div>
      <div class="insp-prov-split">
        <div class="insp-prov-row">
          <span class="prov-badge prov-official">Fonte declarada: SICAR (snapshot)</span>
          <p>Código CAR, área, situação, etapa e polígono.</p>
        </div>
        <div class="insp-prov-row">
          <span class="prov-badge prov-derived">Análise CAR-ZeroLoad</span>
          <p>GeoID, sobreposição e heurísticas de qualidade e pré-triagem.</p>
        </div>
      </div>
      <div class="insp-prov-actions">
        <button type="button" id="btn-copy-car" class="btn-copy-car">
          <span>Copiar código CAR</span>
        </button>
        <div class="insp-prov-links">
          <a class="prov-link" href="${SICAR_PORTAL_URL}" target="_blank" rel="noopener noreferrer" title="Abra o portal oficial do CAR e cole o código copiado">
            <span>Abrir no Portal Oficial do CAR</span>
            <span class="prov-arrow" aria-hidden="true">↗</span>
          </a>
          <a class="prov-link" href="${buildSicarWfsUrl(d.uf, d.cod_imovel)}" target="_blank" rel="noopener noreferrer" title="Consultar feição GeoJSON filtrada no GeoServer oficial do SICAR">
            <span>Ver feição no GeoServer Oficial (SICAR WFS)</span>
            <span class="prov-arrow" aria-hidden="true">↗</span>
          </a>
          <a class="prov-link prov-link-muted" href="${SOURCE_COOP_URL}" target="_blank" rel="noopener noreferrer" title="Dataset público em GeoParquet espelhado pelo WRI na Source Cooperative">
            <span>Base espelho Cloud-Native (Source.coop / WRI)</span>
            <span class="prov-arrow" aria-hidden="true">↗</span>
          </a>
        </div>
      </div>
    </section>
  `;

  const copyBtn = document.getElementById("btn-copy-car");
  if (copyBtn) {
    let resetTimer = null;
    copyBtn.addEventListener("click", async () => {
      const ok = await copyTextToClipboard(d.cod_imovel);
      if (!ok) return;
      copyBtn.classList.add("copied");
      copyBtn.innerHTML = `<span>✓ Copiado!</span>`;
      if (resetTimer) clearTimeout(resetTimer);
      resetTimer = setTimeout(() => {
        copyBtn.classList.remove("copied");
        copyBtn.innerHTML = `<span>Copiar código CAR</span>`;
      }, 2000);
    });
  }

  document.getElementById("inspector").classList.remove("hidden");

  if (d.geometry) {
    highlightLayer.clearLayers();
    const col = ESG_COLORS[d.esg_grade] || "#166534";
    const layer = L.geoJSON(d.geometry, {
      renderer: canvasRenderer,
      style: { color: "#111D18", weight: 3, fillColor: col, fillOpacity: 0.48 },
    }).addTo(highlightLayer);
    if (flyTo) {
      clusterLayer.clearLayers();
      pendingImmediateViewportLoad = true;
      try {
        map.fitBounds(layer.getBounds(), {
          paddingTopLeft: [420, 80],
          paddingBottomRight: [400, 80],
          maxZoom: 14,
        });
      } catch (_) {}
    }
  }
}

window.focusProperty = function (cod) {
  switchView("map");
  window.scrollTo({ top: 0, behavior: "smooth" });
  setTimeout(() => openInspector(cod, true), 120);
};

async function runNaturalQuery(question) {
  const banner = document.getElementById("nl-banner");
  const ansEl = document.getElementById("nl-answer-text");
  const sqlWrap = document.getElementById("nl-sql-wrap");
  banner.classList.remove("hidden");
  ansEl.textContent = "Interpretando sua pergunta...";

  const resp = await fetch("/api/v1/nl-query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  const data = await resp.json();
  ansEl.innerHTML = `${data.answer.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")} <span class="mono" style="opacity:0.75">(${fmtNum(data.latency_ms, 1)} ms)</span>`;

  if (data.sql) {
    sqlWrap.classList.remove("hidden");
    document.getElementById("nl-sql-code").textContent = data.sql;
  } else {
    sqlWrap.classList.add("hidden");
  }

  if (data.map_filters && Object.keys(data.map_filters).length > 0) {
    const f = data.map_filters;
    document.getElementById("f-uf").value = f.uf || "";
    document.getElementById("f-status").value = f.status_imovel || "";
    document.getElementById("f-esg").value = f.esg_grade || "";
    const municipioField = document.getElementById("f-municipio");
    municipioField.value = f.municipio || String(f.cod_municipio_ibge || "");
    municipioField.dataset.municipioLabel = municipioField.value;
    municipioField.dataset.codMunicipioIbge = String(f.cod_municipio_ibge || "");
    document.getElementById("f-max-mf").value = f.max_mf ?? "";
    document.getElementById("f-iru-small").value = f.iru_ate_4_mf ? "true" : "";
    document.getElementById("f-condicao").value = "";
    document.getElementById("f-overlap").value =
      f.has_overlap === true ? "true" : f.has_overlap === false ? "false" : "";
    document.getElementById("f-updated-since").value = f.updated_since || "";
    document.getElementById("f-updated-before").value = f.updated_before || "";
    document.querySelectorAll(".date-pill").forEach((b) => b.classList.remove("active"));
    updateActiveFilterBadge();
    runMapSearch(false);
  }
}

function applyScenario(key) {
  document.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c.dataset.scenario === key));
  document.getElementById("nl-banner").classList.add("hidden");
  FILTER_FIELD_IDS.forEach(
    (id) => { const field = document.getElementById(id); field.value = ""; delete field.dataset.codMunicipioIbge; }
  );
  document.querySelectorAll(".date-pill").forEach((b) => b.classList.remove("active"));

  if (key === "amapa-overlap") {
    document.getElementById("f-uf").value = "AP";
    document.getElementById("f-status").value = "AT";
    document.getElementById("f-max-mf").value = "4";
    document.getElementById("f-overlap").value = "true";
    document.getElementById("f-colorby").value = "overlap";
  } else if (key === "df-ready") {
    document.getElementById("f-uf").value = "DF";
    document.getElementById("f-esg").value = "A";
    document.getElementById("f-overlap").value = "false";
    document.getElementById("f-colorby").value = "esg_grade";
  } else if (key === "family-queue") {
    document.getElementById("f-uf").value = "DF";
    document.getElementById("f-iru-small").value = "true";
    document.getElementById("f-condicao").value = "aguardando an";
    document.getElementById("f-colorby").value = "esg_grade";
  } else if (key === "canceled") {
    document.getElementById("f-status").value = "CA";
    document.getElementById("f-colorby").value = "status_imovel";
  }
  updateActiveFilterBadge();
  runMapSearch(false);
}

// VIEW 2: PRÉ-TRIAGEM CADASTRAL
let creditLoaded = false;
async function loadCreditView() {
  if (!creditLoaded) {
    document.getElementById("esg-codes").value = DIVERSE_BANK_SAMPLE.join("\n");
    creditLoaded = true;
    runEsgBatch();
  }
  const resp = await fetch("/api/v1/intelligence");
  const d = await resp.json();

  if (charts.esg) charts.esg.destroy();
  charts.esg = new Chart(document.getElementById("chart-esg"), {
    type: "doughnut",
    data: {
      labels: d.esg_distribution.map((e) => `Nota ${e.grade} (${fmtInt(e.count)})`),
      datasets: [
        {
          data: d.esg_distribution.map((e) => e.count),
          backgroundColor: d.esg_distribution.map((e) => ESG_COLORS[e.grade] || "#475569"),
          borderWidth: 2,
          borderColor: "#ffffff",
          hoverOffset: 4,
        },
      ],
    },
    options: {
      cutout: "66%",
      plugins: {
        legend: {
          position: "bottom",
          labels: {
            boxWidth: 10,
            boxHeight: 10,
            usePointStyle: true,
            pointStyle: "circle",
            padding: 14,
            color: "#3C4D45",
            font: { family: "DM Sans", size: 12, weight: 600 },
          },
        },
      },
    },
  });

  const totalC = d.clusters.reduce((s, c) => s + c.count, 0) || 1;
  document.getElementById("cluster-bars").innerHTML = d.clusters
    .map((c, idx) => {
      const pct = ((c.count / totalC) * 100).toFixed(1);
      const col = clusterBarColor(c, idx);
      return `
        <div class="cluster-row">
          <div class="cluster-head">
            <span>${c.name}</span>
            <span class="mono">${fmtInt(c.count)} (${pct.replace(".", ",")}%)</span>
          </div>
          <div class="cluster-track"><div class="cluster-fill" style="width:${pct}%;background:${col}"></div></div>
          <div class="cluster-meta">Área média ${fmtNum(c.avg_area_ha, 1)} ha · Sobreposição ${fmtNum(c.avg_overlap_pct, 1)}% · Qualidade ${fmtNum(c.avg_iso19157, 1)}/100</div>
        </div>`;
    })
    .join("");

  document.getElementById("overlaps-tbody").innerHTML = d.top_overlaps
    .slice(0, 10)
    .map(
      (o) => `
      <tr onclick="focusProperty('${o.cod_imovel}')">
        <td><strong>${o.municipio} (${o.uf})</strong><br/><span class="mono muted-sm">${o.cod_imovel}</span></td>
        <td class="mono muted-sm">${o.geoid}</td>
        <td class="num">${fmtNum(o.area, 1)}</td>
        <td class="num">${o.overlap_count}</td>
        <td class="num"><strong style="color:#b91c1c">${fmtNum(o.overlap_pct, 1)}%</strong></td>
        <td><span class="pill pill-${o.esg_grade}">Nota ${o.esg_grade}</span></td>
      </tr>`
    )
    .join("");
}

async function runEsgBatch() {
  const raw = document.getElementById("esg-codes").value.trim();
  const codes = raw.split(/[\n,;]+/).map((s) => s.trim()).filter(Boolean);
  if (!codes.length) return;

  const resp = await fetch("/api/v1/esg-check/batch", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ codes }),
  });
  const d = await resp.json();
  document.getElementById("esg-latency-badge").textContent = `${d.found} imóveis · ${fmtNum(d.telemetry.latency_ms, 1)} ms · sem campo de CPF`;

  // Ordena na mesma ordem que o usuário colou
  const byCode = Object.fromEntries(d.results.map((r) => [r.cod_imovel, r]));
  const ordered = codes.map((c) => byCode[c]).filter(Boolean);
  const items = ordered.length ? ordered : d.results;

  document.getElementById("esg-result").innerHTML = items
    .map(
      (r) => `
      <article class="esg-item g-${r.esg_grade}">
        <div class="esg-item-top">
          <div>
            <div class="esg-item-loc">${r.municipio} (${r.uf}) · <span class="mono">${fmtNum(r.area, 1)} ha</span></div>
            <div class="esg-item-verdict">${SCREENING_LABELS[r.esg_grade] || "Sem classificação"}</div>
          </div>
          <span class="pill pill-${r.esg_grade}">${r.score_scope === "heuristica_legada" ? `Nota histórica ${r.esg_grade} · ${r.esg_score}/100` : "Sem nota cadastral"}</span>
        </div>
        <p class="esg-item-reason">${r.esg_reason}</p>
        ${renderAssessment(r.assessment, true)}
        <div class="esg-item-foot">
          <div class="esg-item-meta mono">GeoID: ${r.geoid} · Sobreposição da base CAR: <strong>${r.overlap_pct == null ? "Não avaliado" : fmtNum(r.overlap_pct, 1) + "%"}</strong></div>
          <div class="esg-item-actions">
            <button type="button" class="btn-map-jump" onclick="focusProperty('${r.cod_imovel}')">Ver no mapa →</button>
          </div>
        </div>
      </article>`
    )
    .join("");
}

// VIEW 3: GARGALOS DO CAR
async function loadBottlenecksView() {
  const uf = document.getElementById("tl-uf").value;
  const resp = await fetch(`/api/v1/timeline${uf ? `?uf=${uf}` : ""}`);
  const d = await resp.json();
  const k = d.kpis;

  document.getElementById("tl-kpis").innerHTML = `
    <div class="metric-card"><div class="m-lbl">Imóveis monitorados</div><div class="m-val">${fmtInt(k.total_imoveis)}</div><div class="m-sub">${fmtNum(k.area_total_ha, 0)} hectares reais</div></div>
    <div class="metric-card accent-green"><div class="m-lbl">IRU · 0 &lt; MF ≤ 4</div><div class="m-val">${fmtNum(k.iru_ate_4_mf_pct, 1)}%</div><div class="m-sub">${fmtInt(k.iru_ate_4_mf)} de ${fmtInt(k.total_iru)} registros IRU</div></div>
    <div class="metric-card"><div class="m-lbl">Parados esperando análise</div><div class="m-val">${fmtInt(k.awaiting_analysis)}</div><div class="m-sub">Pela condição informada no CAR</div></div>
    <div class="metric-card accent-crimson"><div class="m-lbl">Com sobreposição de terras</div><div class="m-val">${fmtInt(k.with_overlap)}</div><div class="m-sub">${fmtInt(k.critical_overlap)} conflitos críticos (≥ 25%)</div></div>
  `;

  if (charts.timeline) charts.timeline.destroy();
  charts.timeline = new Chart(document.getElementById("chart-timeline"), {
    type: "line",
    data: {
      labels: d.timeline.years,
      datasets: [
        {
          label: "Novos cadastros",
          data: d.timeline.created,
          borderColor: "#475569",
          backgroundColor: "rgba(71, 85, 105, 0.08)",
          borderWidth: 2,
          pointRadius: 2.5,
          pointHoverRadius: 4,
          pointBackgroundColor: "#475569",
          fill: true,
          tension: 0.3,
        },
        {
          label: "Atualizações",
          data: d.timeline.updated,
          borderColor: "#166534",
          backgroundColor: "rgba(22, 101, 52, 0.07)",
          borderWidth: 2.2,
          pointRadius: 2.5,
          pointHoverRadius: 4,
          pointBackgroundColor: "#166534",
          fill: false,
          tension: 0.3,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: {
        legend: {
          position: "bottom",
          labels: {
            usePointStyle: true,
            pointStyle: "circle",
            boxWidth: 8,
            padding: 16,
            color: "#3C4D45",
            font: { family: "DM Sans", size: 12, weight: 600 },
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          border: { color: "#E0E5E1" },
          ticks: { color: "#64756D", font: { family: "JetBrains Mono", size: 11 } },
        },
        y: {
          grid: { color: "#E8EDE9" },
          border: { display: false },
          ticks: {
            color: "#64756D",
            font: { family: "JetBrains Mono", size: 11 },
            callback: (v) => fmtAxisTick(v),
          },
        },
      },
    },
  });

  if (charts.funnel) charts.funnel.destroy();
  const topF = d.lifecycle_funnel.slice(0, 6);
  charts.funnel = new Chart(document.getElementById("chart-funnel"), {
    type: "bar",
    data: {
      labels: topF.map((f) => shortStageLabel(f.stage)),
      datasets: [
        {
          label: "Imóveis",
          data: topF.map((f) => f.count),
          backgroundColor: topF.map((_, idx) => FUNNEL_PALETTE[idx % FUNNEL_PALETTE.length]),
          borderRadius: 4,
          barThickness: 18,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        x: {
          grid: { color: "#E8EDE9" },
          border: { display: false },
          ticks: {
            color: "#64756D",
            font: { family: "JetBrains Mono", size: 11 },
            maxRotation: 0,
            callback: (v) => fmtAxisTick(v),
          },
        },
        y: {
          grid: { display: false },
          border: { color: "#E0E5E1" },
          ticks: { color: "#3C4D45", font: { family: "DM Sans", size: 11.5, weight: 600 } },
        },
      },
    },
  });

  document.getElementById("tl-size-tbody").innerHTML = d.bottlenecks_by_size
    .map(
      (r) => `<tr><td><strong>${r.porte}</strong></td><td class="num">${fmtInt(r.total)}</td><td class="num">${fmtInt(r.aguardando_analise)}</td><td class="num">${fmtInt(r.com_sobreposicao)}</td><td class="num">${fmtNum(r.anos_sem_atualizacao, 1)} anos</td></tr>`
    )
    .join("");

  document.getElementById("tl-muni-tbody").innerHTML = d.top_municipios
    .slice(0, 10)
    .map(
      (r) => `<tr><td><strong>${r.municipio}</strong> (${r.uf})</td><td class="num">${fmtInt(r.total)}</td><td class="num">${fmtInt(r.aguardando)}</td><td class="num">${fmtInt(r.sobreposicoes)}</td><td class="num">${r.avg_iso19157}/100</td></tr>`
    )
    .join("");
}

// VIEW 4: VELOCIDADE & GUIA
function renderLocalBenchmark(report) {
  const cards = document.getElementById("bench-cards");
  const meta = document.getElementById("bench-meta");
  if (report?.schema_version !== 2 || report.kind !== "local_same_snapshot" ||
      report.status !== "measured" || !report.concurrency?.verified_equal) {
    cards.innerHTML = "";
    meta.textContent = "Nenhum relatório local validado disponível.";
    return;
  }
  const scenarioNames = {
    analytical_mg: "Recorte analítico · MG",
    spatial_mt: report.assessment_bundle ? "Ponto em polígono + sidecar · recorte MT" : "Ponto em polígono · MT",
    batch_50: "Lote cadastral · 50 imóveis / 3 UFs",
  };
  meta.textContent =
    `Medição local de ${new Date(report.generated_at).toLocaleString("pt-BR")} · revisão ${report.revision.git_head.slice(0, 12)} · ${fmtInt(report.runtime.repeats)} repetições · resultados conferidos contra SQL direto.`;
  cards.innerHTML = report.scenarios
    .filter((x) => Object.hasOwn(scenarioNames, x.id) && x.verified_equal)
    .map((x) => `
      <article class="bench-card">
        <h4>${scenarioNames[x.id]}</h4>
        <p><strong>${fmtInt(x.returned)}</strong> registros · ${fmtBytes(x.canonical_json_bytes)} de JSON normalizado</p>
        <div class="bench-bar-row"><div class="bar-lbl"><span>SQL direto (mediana)</span><span class="mono">${fmtNum(x.direct_sql.median_ms, 2)} ms</span></div></div>
        <div class="bench-bar-row"><div class="bar-lbl"><span>CAR-ZeroLoad sem cache de resultado (mediana)</span><span class="mono">${fmtNum(x.engine_cold.median_ms, 2)} ms</span></div></div>
        <p class="muted-sm">Parquet CAR local: ${fmtBytes(x.local_input_file_bytes)} em disco.</p>
        ${report.assessment_bundle && ["spatial_mt", "batch_50"].includes(x.id)
          ? `<p class="muted-sm">Sidecar offline: ${fmtInt(x.id === "spatial_mt" ? report.assessment_bundle.spatial_rows_matched : report.assessment_bundle.batch_rows_matched)} correspondências no recorte MT. Não mede ETL nem cobertura nacional.</p>`
          : ""}
      </article>`)
    .join("");
  const { distinct_queries, workers, phases } = report.concurrency;
  const phaseNames = {
    direct_sql_first: "SQL direto, primeira onda",
    direct_sql_repeat: "SQL direto, repetição sem cache de resultados",
    engine_cold: "Motor, cache de resultados vazio",
    engine_warm: "Motor, mesmos filtros com cache aquecido",
  };
  cards.insertAdjacentHTML("beforeend", `
    <article class="bench-card">
      <h4>${fmtInt(distinct_queries)} filtros distintos · ${fmtInt(workers)} clientes em voo</h4>
      ${Object.entries(phaseNames).map(([key, label]) => {
        const phase = phases[key];
        const cache = phase.cache_hits == null ? "" : ` · ${fmtInt(phase.cache_hits)}/${fmtInt(phase.request.samples)} acertos`;
        return `<p><strong>${label}</strong><br>
          ${fmtNum(phase.wave_wall.median_ms, 2)} ms por onda (mediana) ·
          ${fmtNum(phase.request.p95_ms, 2)} ms por consulta (p95)${cache}</p>`;
      }).join("")}
      <p class="muted-sm">“Frio” refere-se ao cache de resultados do motor, não à memória do sistema operacional.</p>
    </article>`);
}

async function loadSpeedView() {
  const bench = fetch("/api/v1/benchmarks", { cache: "no-store" })
    .then((r) => r.ok ? r.json() : null)
    .then(renderLocalBenchmark)
    .catch(() => renderLocalBenchmark(null));
  let d;
  try {
    const resp = await fetch("/api/v1/knowledge");
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    d = await resp.json();
  } catch {
    document.getElementById("guides-box").textContent = "Guias indisponíveis no momento.";
    await bench;
    return;
  }

  document.getElementById("dict-list").innerHTML = d.data_dictionary
    .slice(0, 8)
    .map((f) => `<div class="list-row"><code>${f.field}</code> — ${f.description}<div class="muted-sm" style="margin-top:3px">Privacidade: ${f.lgpd}</div></div>`)
    .join("");

  document.getElementById("guides-box").innerHTML = d.quick_guides
    .map((g) => `<div class="list-row"><strong>${g.title}</strong><pre>${g.snippet}</pre></div>`)
    .join("");

  document.getElementById("faq-box").innerHTML = d.faq
    .map((f, idx) => `<details ${idx === 0 ? "open" : ""}><summary>${f.q}</summary><p>${f.a}</p></details>`)
    .join("");
}

async function runLiveBenchmarkNow() {
  const el = document.getElementById("live-bench-result");
  const button = document.getElementById("btn-live-bench");
  el.classList.remove("hidden");
  el.textContent = "Medindo o recorte analítico de MG...";
  button.disabled = true;
  const started = performance.now();
  try {
    const response = await fetch(
      "/api/v1/imoveis?uf=MG&cod_municipio_ibge=3101607&status_imovel=AT&max_mf=4&limit=100",
      { cache: "no-store" },
    );
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const body = await response.arrayBuffer();
    const { returned, telemetry } = JSON.parse(new TextDecoder().decode(body));
    if (!(returned > 0)) throw new Error("Recorte vazio");
    const elapsed = performance.now() - started;
    const cache = telemetry?.cache_hit === true ? "acerto"
      : telemetry?.cache_hit === false ? "não encontrado" : "não informado";
    el.textContent = `MG: ${fmtInt(returned)} registros em ${fmtNum(elapsed, 1)} ms no navegador · ${fmtBytes(body.byteLength)} no corpo recebido após descompressão · cache de resultado: ${cache}.`;
  } catch {
    el.textContent = "Não foi possível medir o recorte de MG nesta instalação.";
  } finally {
    button.disabled = false;
  }
}

window.addEventListener("DOMContentLoaded", () => {
  initMap();

  document.querySelectorAll(".nav-pill").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  // Basemap toggle (Mapa limpo vs Satélite real)
  document.getElementById("base-clean").addEventListener("click", () => {
    document.getElementById("base-clean").classList.add("active");
    document.getElementById("base-sat").classList.remove("active");
    if (map.hasLayer(satTiles)) map.removeLayer(satTiles);
    cleanTiles.addTo(map);
  });
  document.getElementById("base-sat").addEventListener("click", () => {
    document.getElementById("base-sat").classList.add("active");
    document.getElementById("base-clean").classList.remove("active");
    if (map.hasLayer(cleanTiles)) map.removeLayer(cleanTiles);
    satTiles.addTo(map);
  });

  document.getElementById("nl-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const q = document.getElementById("nl-input").value.trim();
    if (q) runNaturalQuery(q);
  });

  document.querySelectorAll(".chip").forEach((c) => {
    c.addEventListener("click", () => applyScenario(c.dataset.scenario));
  });

  document.getElementById("btn-apply").addEventListener("click", () => {
    const uf = document.getElementById("f-uf").value.trim();
    const muni = document.getElementById("f-municipio").value.trim();
    if (uf === "" && muni === "" && map && map.getZoom() < AUTO_POLYGON_ZOOM) {
      loadNationalClusters({ fitBrazil: false });
    } else {
      runMapSearch(false, { fitBounds: true, allowClusters: false });
    }
  });
  document.getElementById("btn-bbox").addEventListener("click", () =>
    runMapSearch(true, { fitBounds: false, allowClusters: false })
  );
  document.getElementById("btn-reset").addEventListener("click", () => {
    document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    document.querySelectorAll(".date-pill").forEach((b) => b.classList.remove("active"));
    document.getElementById("nl-banner").classList.add("hidden");
    document.getElementById("nl-input").value = "";
    FILTER_FIELD_IDS.forEach(
      (id) => { const field = document.getElementById(id); field.value = ""; delete field.dataset.codMunicipioIbge; }
    );
    updateActiveFilterBadge();
    highlightLayer.clearLayers();
    document.getElementById("inspector").classList.add("hidden");
    loadNationalClusters({ fitBrazil: true });
  });

  const btnBrazil = document.getElementById("btn-brazil-view");
  if (btnBrazil) {
    btnBrazil.addEventListener("click", () => {
      document.getElementById("f-uf").value = "";
      document.getElementById("f-municipio").value = "";
      delete document.getElementById("f-municipio").dataset.codMunicipioIbge;
      updateActiveFilterBadge();
      highlightLayer.clearLayers();
      loadNationalClusters({ fitBrazil: true });
    });
  }

  document.getElementById("f-municipio").addEventListener("input", (e) => {
    delete e.target.dataset.codMunicipioIbge;
  });
  document.getElementById("f-uf").addEventListener("change", (e) => {
    delete document.getElementById("f-municipio").dataset.codMunicipioIbge;
    const val = e.target.value.trim();
    document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    updateActiveFilterBadge();
    if (val === "") {
      loadNationalClusters({ fitBrazil: true });
    } else {
      zoomIntoState(val);
    }
  });

  FILTER_FIELD_IDS.forEach((id) => {
    const el = document.getElementById(id);
    if (!el || id === "f-uf") return;
    el.addEventListener("change", updateActiveFilterBadge);
    el.addEventListener("input", updateActiveFilterBadge);
  });

  document.querySelectorAll(".date-pill").forEach((btn) => {
    btn.addEventListener("click", () => applyDatePreset(btn.dataset.datePreset));
  });
  ["f-updated-since", "f-updated-before"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) {
      el.addEventListener("change", () => {
        document.querySelectorAll(".date-pill").forEach((b) => b.classList.remove("active"));
      });
    }
  });
  document.getElementById("f-colorby").addEventListener("change", () => {
    if (clusterLayer && clusterLayer.getLayers().length > 0 && lastClusters.length > 0) {
      renderNationalClusters(lastClusters);
    } else {
      renderPolygons(lastItems, { fitBounds: false });
    }
  });
  document.getElementById("btn-close-insp").addEventListener("click", () => {
    document.getElementById("inspector").classList.add("hidden");
    if (highlightLayer) highlightLayer.clearLayers();
  });

  bindExportButtons();

  document.getElementById("btn-esg-check").addEventListener("click", runEsgBatch);
  document.getElementById("btn-esg-diverse").addEventListener("click", () => {
    document.getElementById("esg-codes").value = DIVERSE_BANK_SAMPLE.join("\n");
    runEsgBatch();
  });
  document.getElementById("btn-run-diverse-demo").addEventListener("click", () => {
    document.getElementById("esg-codes").value = DIVERSE_BANK_SAMPLE.join("\n");
    runEsgBatch();
  });

  document.getElementById("tl-uf").addEventListener("change", loadBottlenecksView);
  document.getElementById("btn-live-bench").addEventListener("click", runLiveBenchmarkNow);

  // Carrega metadados nacionais (27 UFs) e abre na visão nacional com bolhas proporcionais
  updateActiveFilterBadge();
  initNationalMetadata().then(() => {
    if (!activeMapFetchController) loadNationalClusters({ fitBrazil: true });
  });
});
