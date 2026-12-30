/* Claraterra Frontend — Editorial Restraint, Human Verdicts & Progressive Disclosure */

const ESG_COLORS = { A: "#166534", B: "#475569", C: "#C27803", D: "#B91C1C" };
const VERDICT_COLORS = { ok: "#166534", warn: "#C27803", danger: "#B91C1C", block: "#B91C1C" };
const VERDICT_LABELS = { ok: "Regular", warn: "Atenção", danger: "Impedimento", block: "Impedimento" };
const HIGH_CAR_OVERLAP_PCT = 25.0;
const STATUS_COLORS = { AT: "#166534", PE: "#475569", SU: "#C27803", CA: "#B91C1C" };
const STATUS_LABELS = { AT: "Ativo", PE: "Pendente", SU: "Suspenso", CA: "Cancelado" };
const TIPO_LABELS = { IRU: "Imóvel Rural", AST: "Assentamento", PCT: "Comunidade Tradicional" };
const CLUSTER_COLORS = ["#166534", "#2E6A4A", "#475569", "#B45309", "#B91C1C"];
const FUNNEL_PALETTE = ["#166534", "#285F3F", "#3B6452", "#4F6A64", "#64748B", "#8593A3"];

const CAR_CODE_REGEX = /^[A-Z]{2}-\d{7}-[A-F0-9]{10,}$/i;

const EXAMPLE_PROPERTIES = {
  "df-regular": "DF-5300108-0F88030695E54BA9BBB63E722493CB10",
  "mt-alerta-asv": "MT-5104807-5F213999E3384BFFAC2B3DE7D65367CD",
  "pa-embargo": "PA-1500602-AD21F6F3E99E4C1797347C6D1EA55DFE",
};

const DIVERSE_BANK_SAMPLE = [
  "DF-5300108-0F88030695E54BA9BBB63E722493CB10",
  "MT-5104807-5F213999E3384BFFAC2B3DE7D65367CD",
  "GO-5201504-DF117DDF7C1548D995E50FBE6A35BABC",
  "PA-1500602-AD21F6F3E99E4C1797347C6D1EA55DFE",
];

const SCREENING_LABELS = {
  A: "Regular (nota histórica A)",
  B: "Acompanhar cadastro (nota B)",
  C: "Revisão cadastral recomendada (nota C)",
  D: "Atenção cadastral prioritária (nota D)",
};

const ASV_RECON_LABELS = {
  nao_aplicavel: "Não aplicável (sem alerta PRODES recente).",
  asv_federal_publicada: "Autorização federal (ASV) localizada no SINAFLOR — recomenda-se conferência documental.",
  sobreposicao_parcial_revisao_humana: "Sobreposição parcial entre alerta PRODES e autorização federal no SINAFLOR — requer revisão humana.",
  sem_poligono_federal_conferencia_estadual: "Sem polígono federal localizado no SINAFLOR — conferir autorização estadual (OEMA), TCA, PRA, PRAD ou laudo.",
  nao_avaliado: "Não avaliado nesta base.",
};

const NORM_STATUS_SHORT = {
  sem_impedimento_material_triagem: "Conforme triagem",
  impedimento_material: "Impedimento material",
  alerta_borda_revisao: "Alerta de borda",
  dados_insuficientes: "Dados insuficientes",
  monitoramento_continuo_obrigatorio: "Monitoramento >300 ha",
  dispensado_ate_300_ha: "≤ 300 ha (sem gatilho)",
  monitoramento_nao_obrigatorio_faixa: "≤ 300 ha (sem gatilho)",
  conforme_triagem_prodes: "Sem PRODES ≥ 2019",
  revisao_documental_asv_localizada: "ASV localizada (revisão)",
  impedimento_escalonado_prodes: "PRODES ≥ 2019 (escalonado)",
  apto_triagem_eudr: "Apto triagem EUDR",
  elegivel_pre_triagem_eudr: "Apto triagem EUDR",
  revisao_geometria_traces_nt: "Revisar geometria TRACES",
  impedimento_desmatamento_pos_2020: "PRODES pós-2020",
  elegivel_triagem_nivel_1: "Elegível Nível 1 (≤ 4 MF)",
  elegivel_triagem_nivel_1_com_alerta_borda: "Elegível c/ alerta borda",
  fora_recorte_agricultura_familiar: "Acima de 4 MF / fora",
  nao_elegivel_triagem_nivel_1: "Não elegível (pendência)",
  nao_elegivel_porte_ou_tipo: "Acima de 4 MF / tipo",
  nao_elegivel_impedimento_material: "Com impedimento",
  nao_elegivel_dados_insuficientes: "Dados insuficientes",
};

const UF_NAMES = {
  AC: "Acre", AL: "Alagoas", AM: "Amazonas", AP: "Amapá",
  BA: "Bahia", CE: "Ceará", DF: "Distrito Federal", ES: "Espírito Santo",
  GO: "Goiás", MA: "Maranhão", MG: "Minas Gerais", MS: "Mato Grosso do Sul",
  MT: "Mato Grosso", PA: "Pará", PB: "Paraíba", PE: "Pernambuco",
  PI: "Piauí", PR: "Paraná", RJ: "Rio de Janeiro", RN: "Rio Grande do Norte",
  RO: "Rondônia", RR: "Roraima", RS: "Rio Grande do Sul",
  SC: "Santa Catarina", SE: "Sergipe", SP: "São Paulo", TO: "Tocantins",
};

const FILTER_FIELD_IDS = [
  "f-uf", "f-status", "f-esg", "f-overlap", "f-municipio",
  "f-max-mf", "f-iru-small", "f-condicao", "f-updated-since", "f-updated-before",
];

const SICAR_PORTAL_URL = "https://consulta.car.gov.br/";
const SICAR_WFS_BASE_URL = "https://geoserver.car.gov.br/geoserver/sicar/ows";
const SOURCE_COOP_URL = "https://source.coop/tristangruppwri/cadastral";
const DATASET_MAX_DATE = "2026-07-01";
const VECTOR_POLYGON_MIN_ZOOM = 6.5;
const AUTO_POLYGON_ZOOM = 6.5;
const MAX_MAP_POLYGONS = 600;
const BRAZIL_BOUNDS_LONLAT = [[-73.9, -33.8], [-34.8, 5.3]];
const BRAZIL_BOUNDS = [[-33.8, -73.9], [5.3, -34.8]];

const VECTOR_SOURCE_ID = "car-brasil";
const VECTOR_SOURCE_LAYER = "imoveis";
const OFFICIAL_VECTOR_SOURCE_ID = "camadas-oficiais";
const FALLBACK_SOURCE_ID = "imoveis-fallback";
const SELECTED_SOURCE_ID = "selected-imovel";

const OFFICIAL_LAYER_ORDER = [
  "sfb_cnfp_b",
  "icmbio_uc",
  "funai_ti",
  "incra_quilombola",
  "openasv_sinaflor",
  "inpe_prodes",
  "ibama_embargo",
];

const OFFICIAL_OVERLAY_ALIASES = {
  "inpe-prodes": "inpe_prodes",
  "ibama-embargo": "ibama_embargo",
  "openasv-sinaflor": "openasv_sinaflor",
  "icmbio-uc": "icmbio_uc",
  "funai-ti": "funai_ti",
  "incra-quilombola": "incra_quilombola",
  "sfb-cnfp-b": "sfb_cnfp_b",
};

const OFFICIAL_OVERLAYS = {
  inpe_prodes: {
    sourceLayer: "inpe_prodes",
    fillLayerId: "official-inpe_prodes-fill",
    lineLayerId: "official-inpe_prodes-line",
    wmsSourceId: "wms-inpe-prodes",
    wmsLayerId: "wms-inpe-prodes-layer",
    checkboxId: "lyr-inpe_prodes",
    shortName: "PRODES",
    swatch: "#F59E0B",
    fillColor: "#F59E0B",
    lineColorClean: "#B45309",
    lineColorSat: "#FDE047",
    fillOpacityClean: 0.38,
    fillOpacitySat: 0.44,
    lineWidth: 1.4,
    wmsTiles: [
      "https://terrabrasilis.dpi.inpe.br/geoserver/wms?service=WMS&version=1.1.1&request=GetMap&layers=prodes-amazon-nb:yearly_deforestation_biome,prodes-cerrado-nb:yearly_deforestation,prodes-caatinga-nb:yearly_deforestation,prodes-mata-atlantica-nb:yearly_deforestation,prodes-pampa-nb:yearly_deforestation,prodes-pantanal-nb:yearly_deforestation&bbox={bbox-epsg-3857}&width=256&height=256&srs=EPSG:3857&format=image/png&transparent=true&CQL_FILTER=year%3E%3D2019;year%3E%3D2019;year%3E%3D2019;year%3E%3D2019;year%3E%3D2019;year%3E%3D2019",
    ],
    wmsOpacity: 0.78,
  },
  ibama_embargo: {
    sourceLayer: "ibama_embargo",
    fillLayerId: "official-ibama_embargo-fill",
    lineLayerId: "official-ibama_embargo-line",
    wmsSourceId: "wms-ibama-embargo",
    wmsLayerId: "wms-ibama-embargo-layer",
    checkboxId: "lyr-ibama_embargo",
    shortName: "Embargo IBAMA",
    swatch: "#EF4444",
    fillColor: "#EF4444",
    lineColorClean: "#B91C1C",
    lineColorSat: "#FCA5A5",
    fillOpacityClean: 0.36,
    fillOpacitySat: 0.42,
    lineWidth: 1.6,
    wmsTiles: [
      "https://pamgia.ibama.gov.br/server/rest/services/SISCOM/publico/MapServer/export?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=256,256&layers=show:3&format=png32&transparent=true&f=image",
    ],
    wmsOpacity: 0.78,
  },
  openasv_sinaflor: {
    sourceLayer: "openasv_sinaflor",
    fillLayerId: "official-openasv_sinaflor-fill",
    lineLayerId: "official-openasv_sinaflor-line",
    wmsSourceId: "wms-openasv-sinaflor",
    wmsLayerId: "wms-openasv-sinaflor-layer",
    checkboxId: "lyr-openasv_sinaflor",
    shortName: "ASV SINAFLOR",
    swatch: "#0284C7",
    fillColor: "#0284C7",
    lineColorClean: "#0369A1",
    lineColorSat: "#38BDF8",
    fillOpacityClean: 0.30,
    fillOpacitySat: 0.36,
    lineWidth: 1.5,
    wmsTiles: [
      "https://pamgia.ibama.gov.br/server/rest/services/SINAFLORGEO/sinaflor_proj_externo_merge_a/MapServer/export?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=256,256&layers=show:6&format=png32&transparent=true&f=image",
    ],
    wmsOpacity: 0.72,
  },
  icmbio_uc: {
    sourceLayer: "icmbio_uc",
    fillLayerId: "official-icmbio_uc-fill",
    lineLayerId: "official-icmbio_uc-line",
    wmsSourceId: "wms-icmbio-uc",
    wmsLayerId: "wms-icmbio-uc-layer",
    checkboxId: "lyr-icmbio_uc",
    shortName: "UC ICMBio",
    swatch: "#0F766E",
    fillColor: "#0F766E",
    lineColorClean: "#115E59",
    lineColorSat: "#2DD4BF",
    fillOpacityClean: 0.22,
    fillOpacitySat: 0.26,
    lineWidth: 1.6,
    wmsTiles: [
      "https://geoservicos.inde.gov.br/geoserver/ICMBio/wms?service=WMS&version=1.1.1&request=GetMap&layers=ICMBio:limiteucsfederais_a&bbox={bbox-epsg-3857}&width=256&height=256&srs=EPSG:3857&format=image/png&transparent=true",
    ],
    wmsOpacity: 0.56,
  },
  funai_ti: {
    sourceLayer: "funai_ti",
    fillLayerId: "official-funai_ti-fill",
    lineLayerId: "official-funai_ti-line",
    wmsSourceId: "wms-funai-ti",
    wmsLayerId: "wms-funai-ti-layer",
    checkboxId: "lyr-funai_ti",
    shortName: "TI FUNAI",
    swatch: "#7C3AED",
    fillColor: "#7C3AED",
    lineColorClean: "#5B21B6",
    lineColorSat: "#C4B5FD",
    fillOpacityClean: 0.24,
    fillOpacitySat: 0.28,
    lineWidth: 1.6,
    wmsTiles: [
      "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/lim_terra_indigena_a/MapServer/export?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=256,256&layers=show:12&format=png32&transparent=true&f=image",
    ],
    wmsOpacity: 0.60,
  },
  incra_quilombola: {
    sourceLayer: "incra_quilombola",
    fillLayerId: "official-incra_quilombola-fill",
    lineLayerId: "official-incra_quilombola-line",
    wmsSourceId: "wms-incra-quilombola",
    wmsLayerId: "wms-incra-quilombola-layer",
    checkboxId: "lyr-incra_quilombola",
    shortName: "Quilombo INCRA",
    swatch: "#DB2777",
    fillColor: "#DB2777",
    lineColorClean: "#9D174D",
    lineColorSat: "#F9A8D4",
    fillOpacityClean: 0.26,
    fillOpacitySat: 0.32,
    lineWidth: 1.6,
    wmsTiles: [
      "https://pamgia.ibama.gov.br/server/rest/services/BasesSincronizadas/lim_quilombos_incra_a/MapServer/export?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=256,256&layers=show:0&format=png32&transparent=true&f=image",
    ],
    wmsOpacity: 0.62,
  },
  sfb_cnfp_b: {
    sourceLayer: "sfb_cnfp_b",
    fillLayerId: "official-sfb_cnfp_b-fill",
    lineLayerId: "official-sfb_cnfp_b-line",
    wmsSourceId: "wms-sfb-cnfp-b",
    wmsLayerId: "wms-sfb-cnfp-b-layer",
    checkboxId: "lyr-sfb_cnfp_b",
    shortName: "Floresta Pública SFB",
    swatch: "#15803D",
    fillColor: "#15803D",
    lineColorClean: "#166534",
    lineColorSat: "#4ADE80",
    fillOpacityClean: 0.20,
    fillOpacitySat: 0.24,
    lineWidth: 1.5,
    lineDasharray: [3, 2],
    wmsTiles: [
      "https://pamgia.ibama.gov.br/server/rest/services/01_Publicacoes_Bases/lim_area_nao_destinada_a/MapServer/export?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=256,256&layers=show:6&format=png32&transparent=true&f=image",
    ],
    wmsOpacity: 0.54,
  },
};

let map, canvasRenderer, clusterLayer, geoLayer, highlightLayer, cleanTiles, satTiles;
let mapIsMapLibre = false;
let mapStyleLoaded = false;
let pmtilesProtocolRegistered = false;
let pmtilesActive = false;
let officialPmtilesActive = false;
let officialPmtilesLayers = [];
let officialHoverShowing = false;
let currentBasemapMode = "clean";
let ufMarkers = [];
let ufMarkersVisible = true;
let hoverPopup = null;
let hoveredFeatureId = null;
let pendingGpuFilters = null;
let pendingGpuMunicipio = "";
let pendingSelectedFeature = null;
let activeOverlays = {
  inpe_prodes: false,
  ibama_embargo: false,
  openasv_sinaflor: false,
  icmbio_uc: false,
  funai_ti: false,
  incra_quilombola: false,
  sfb_cnfp_b: false,
};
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

let lastDossierJson = null;
let lastDossierCodes = [];
let creditLoaded = false;
let intelligenceCache = null;
let aboutCoreLoaded = false;
let colombiaLoaded = false;
let dpgMap = null;
let dpgMapLoaded = false;
let dpgPendingFeatureCollection = null;
let dpgHoverPopup = null;
let loadedRulesList = [];
let currentInspCode = "";
let currentInspData = null;
let assessmentSourcesCache = null;
let assessmentSourcesPromise = null;

const fmtInt = (n) => Number(n || 0).toLocaleString("pt-BR");
const fmtNum = (n, d = 1) =>
  Number(n || 0).toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });

function formatOverlapPct(pct) {
  const p = Number(pct);
  if (!Number.isFinite(p) || p <= 0) return "0%";
  if (p < 0.1) return "< 0,1%";
  return `${fmtNum(p, 1)}%`;
}

function formatOverlapArea(areaHa, pct = null, isIntersection = false) {
  const a = Number(areaHa);
  const pctProvided = pct !== null && pct !== undefined && pct !== "" && Number.isFinite(Number(pct));
  const p = pctProvided ? Number(pct) : null;

  if (!Number.isFinite(a) || a <= 0) {
    if (isIntersection) {
      if (pctProvided) {
        const pctStr = p <= 0 || p < 0.1 ? "< 0,1%" : `${fmtNum(p, 1)}%`;
        return `< 0,05 ha (${pctStr})`;
      }
      return "< 0,05 ha";
    }
    return "0 ha";
  }

  const showPct = pctProvided && (p > 0 || isIntersection);
  const pctStr = showPct ? (p <= 0 || p < 0.1 ? "< 0,1%" : `${fmtNum(p, 1)}%`) : "";

  if (a < 0.05) {
    const m2 = Math.round(a * 10000);
    if (m2 > 0) {
      return showPct ? `${fmtInt(m2)} m² (< 0,05 ha · ${pctStr})` : `${fmtInt(m2)} m² (< 0,05 ha)`;
    }
    return showPct ? `< 0,05 ha (${pctStr})` : "< 0,05 ha";
  }
  const areaStr = `${fmtNum(a, 1)} ha`;
  return showPct ? `${areaStr} (${pctStr})` : areaStr;
}

function formatSnapshotDateBr(isoStr) {
  if (!isoStr) return "Não carregado";
  const raw = String(isoStr).trim();
  const match = raw.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (match) return `${match[3]}/${match[2]}/${match[1]}`;
  return raw;
}

async function ensureAssessmentSources() {
  if (assessmentSourcesCache) return assessmentSourcesCache;
  if (!assessmentSourcesPromise) {
    assessmentSourcesPromise = fetch("/api/v1/assessment/sources")
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data && Array.isArray(data.sources)) {
          assessmentSourcesCache = data;
        }
        return assessmentSourcesCache;
      })
      .catch(() => null)
      .finally(() => {
        assessmentSourcesPromise = null;
      });
  }
  return assessmentSourcesPromise;
}

window.formatOverlapArea = formatOverlapArea;
window.formatOverlapPct = formatOverlapPct;
window.featureColor = featureColor;
window.computeHumanVerdict = computeHumanVerdict;
window.batchEntryVerdict = batchEntryVerdict;
window.resolveItemVerdictLevel = resolveItemVerdictLevel;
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

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function clusterBarColor(c, idx) {
  const name = String(c.name || "").toLowerCase();
  if (name.includes("risco") || Number(c.avg_overlap_pct || 0) >= 40) return "#B91C1C";
  if (name.includes("cancelad") || name.includes("inativ")) return "#64748B";
  if (name.includes("fila")) return "#B45309";
  if (name.includes("prontid")) return "#166534";
  if (name.includes("médias") || name.includes("grandes")) return "#475569";
  return CLUSTER_COLORS[idx % CLUSTER_COLORS.length];
}

function shortStageLabel(stage) {
  const s = String(stage || "").trim();
  const low = s.toLowerCase();
  if (low === "aguardando analise") return "Aguardando análise";
  if (low.includes("aguardando atendimento")) return "Aguardando notificação";
  if (low.includes("com ativos ambientais")) return "Conforme (c/ ativos)";
  if (low.includes("em conformidade")) return "Conforme Lei 12.651/2012";
  if (low.includes("regularizacao ambiental")) return "Aguardando regularização";
  if (low.includes("cancelado por decisao")) return "Cancelado (decisão adm.)";
  return s.length > 34 ? `${s.slice(0, 33)}…` : s;
}

function updateActiveFilterBadge() {
  const badge = document.getElementById("active-filter-count");
  if (!badge) return;
  let count = 0;
  FILTER_FIELD_IDS.forEach((id) => {
    const el = document.getElementById(id);
    if (el && String(el.value || "").trim() !== "") count += 1;
  });
  badge.textContent = count === 1 ? "1 ativo" : `${count} ativos`;
  if (badge.classList) badge.classList.toggle("has-active", count > 0);
}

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
  document.querySelectorAll(".example-btn").forEach((c) => c.classList.remove("active"));
  const banner = document.getElementById("nl-banner");
  if (banner) banner.classList.add("hidden");
  updateActiveFilterBadge();
  runMapSearch(false);
}

function buildSicarWfsUrl(uf, codImovel) {
  const ufLower = String(uf || String(codImovel || "").slice(0, 2)).trim().toLowerCase();
  const safeCod = String(codImovel || "").replace(/'/g, "''").trim();
  const cql = encodeURIComponent(`cod_imovel='${safeCod}'`).replace(/'/g, "%27");
  return `${SICAR_WFS_BASE_URL}?service=WFS&version=2.0.0&request=GetFeature&typeNames=sicar:sicar_imoveis_${encodeURIComponent(ufLower)}&cql_filter=${cql}&propertyName=cod_imovel,status_imovel,dat_criacao,area,condicao,uf,municipio,cod_municipio_ibge,m_fiscal,tipo_imovel&outputFormat=application/json`;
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

/* ============================================================================
   CONSOLIDATED HUMAN VERDICT LOGIC (7 FEDERAL BASES + CAR OVERLAP -> 1 SIGNAL)
   ============================================================================ */
function isMaterialHit(metric) {
  if (!metric || metric.status !== "intersecao") return false;
  return Number(metric.area_ha || 0) >= 0.5 || Number(metric.pct || 0) >= 1.0;
}

function isBorderSliver(metric) {
  if (!metric || metric.status !== "intersecao") return false;
  return !isMaterialHit(metric);
}

function formatNeighborLabel(overlapCount) {
  const n = Number(overlapCount);
  if (!Number.isFinite(n) || n <= 0) return "imóveis vizinhos";
  return n === 1 ? "1 imóvel vizinho" : `${fmtInt(n)} imóveis vizinhos`;
}

function resolveItemVerdictLevel(item) {
  const explicit = String(item?.verdict_level || "").trim().toLowerCase();
  if (explicit === "ok" || explicit === "warn" || explicit === "danger") return explicit;
  if (explicit === "block") return "danger";
  const st = String(item?.status_imovel || item?.ind_status || "").trim().toUpperCase();
  if (st === "CA" || st === "SU") return "danger";
  if (st === "PE" || Number(item?.overlap_pct || 0) >= HIGH_CAR_OVERLAP_PCT) return "warn";
  return "ok";
}

function buildCarOverlapWarnVerdict(overlapPct, overlapCount, federalClean = true) {
  const pctLabel = formatOverlapPct(overlapPct);
  const neighborLabel = formatNeighborLabel(overlapCount);
  return {
    level: "warn",
    verdictLevel: "warn",
    icon: "!",
    title: "Atenção cadastral (sobreposição com vizinho)",
    summary: federalClean
      ? `Limpo nas 7 bases federais, mas há sobreposição de ${pctLabel} com ${neighborLabel} no CAR — requer conferência ou retificação cadastral.`
      : `Sobreposição de ${pctLabel} com ${neighborLabel} no CAR — requer conferência ou retificação cadastral.`,
    pillText: "Atenção",
    extraAction: `Conferir divisa e retificar a sobreposição de ${pctLabel} com ${neighborLabel} no SICAR/CAR estadual.`,
    isCarOverlapWarn: true,
  };
}

function computeHumanVerdict(dataOrV2, ruleEvalArg, statusImovelArg, legacyGradeArg, overlapPctArg, overlapCountArg) {
  const isPropertyObj =
    dataOrV2 &&
    typeof dataOrV2 === "object" &&
    ("assessment_v2" in dataOrV2 || "status_imovel" in dataOrV2 || "ind_status" in dataOrV2 || "cod_imovel" in dataOrV2);

  const v2 = isPropertyObj ? dataOrV2.assessment_v2 : dataOrV2;
  const ruleEval = isPropertyObj ? dataOrV2.rule_evaluation : ruleEvalArg;
  const statusRaw = isPropertyObj
    ? (dataOrV2.status_imovel ?? dataOrV2.ind_status)
    : statusImovelArg;
  const statusImovel = String(statusRaw || "").trim().toUpperCase();
  const overlapPct = Number(isPropertyObj ? (dataOrV2.overlap_pct ?? 0) : (overlapPctArg ?? 0));
  const overlapCount = isPropertyObj ? dataOrV2.overlap_count : overlapCountArg;
  const hasHighCarOverlap = Number.isFinite(overlapPct) && overlapPct >= HIGH_CAR_OVERLAP_PCT;

  const sem = ruleEval?.semaphore_4_normas || {};
  const themes = v2?.themes || {};
  const asvStatus = v2?.asv_reconciliation_status || sem.cmn_5303_2026?.openasv_status || "nao_avaliado";
  const badCarStatus = statusImovel === "CA" || statusImovel === "SU";

  if (v2 && v2.matched) {
    const hardKeys = ["ibama_embargo", "funai_ti", "icmbio_uc", "quilombola", "cnfp_b"];
    const hasHardMaterial = hardKeys.some((k) => isMaterialHit(themes[k]));
    const hasHardSliver = hardKeys.some((k) => isBorderSliver(themes[k]));
    const hasProdesMaterial = isMaterialHit(themes.prodes_2019) || isMaterialHit(themes.prodes_2021);
    const hasProdesSliver = isBorderSliver(themes.prodes_2019) || isBorderSliver(themes.prodes_2021);
    const hasFederalAsv = asvStatus === "asv_federal_publicada" || asvStatus === "sobreposicao_parcial_revisao_humana";

    if (hasHardMaterial || badCarStatus || (hasProdesMaterial && !hasFederalAsv)) {
      return {
        level: "block",
        verdictLevel: "danger",
        icon: "✕",
        title: "Impedimento encontrado",
        summary: badCarStatus && !hasHardMaterial && !hasProdesMaterial
          ? "Cadastro rural suspenso ou cancelado no CAR — requer regularização cadastral antes de avançar."
          : "Sobreposição relevante com embargo ambiental, área protegida ou desmatamento recente.",
        pillText: "Impedimento",
      };
    }

    if (hasProdesMaterial && hasFederalAsv) {
      return {
        level: "warn",
        verdictLevel: "warn",
        icon: "!",
        title: "Requer conferência",
        summary: "Há alerta ou borda para revisar; verifique a autorização ou os detalhes abaixo.",
        pillText: "Atenção",
      };
    }

    if (
      hasHardSliver ||
      hasProdesSliver ||
      statusImovel === "PE" ||
      sem.cmn_5193_2024?.semaphore === "amarelo" ||
      sem.cmn_5303_2026?.semaphore === "amarelo" ||
      sem.eudr_2025_2650?.semaphore === "amarelo"
    ) {
      return {
        level: "warn",
        verdictLevel: "warn",
        icon: "!",
        title: "Requer conferência",
        summary: "Há alerta ou borda para revisar; verifique a autorização ou os detalhes abaixo.",
        pillText: "Atenção",
      };
    }

    if (hasHighCarOverlap) {
      return buildCarOverlapWarnVerdict(overlapPct, overlapCount, true);
    }

    return {
      level: "ok",
      verdictLevel: "ok",
      icon: "✓",
      title: "Apto na pré-triagem",
      summary: "Nenhum embargo, área protegida ou desmatamento recente encontrado nas 7 bases federais.",
      pillText: "Regular",
    };
  }

  if (badCarStatus) {
    return {
      level: "block",
      verdictLevel: "danger",
      icon: "✕",
      title: "Impedimento encontrado",
      summary: "Situação cadastral restritiva (Suspenso ou Cancelado) no CAR.",
      pillText: "Impedimento",
    };
  }
  if (statusImovel === "PE") {
    return {
      level: "warn",
      verdictLevel: "warn",
      icon: "!",
      title: "Requer conferência",
      summary: "Imóvel com situação Pendente no CAR — requer conferência nos detalhes abaixo.",
      pillText: "Atenção",
    };
  }
  if (hasHighCarOverlap) {
    return buildCarOverlapWarnVerdict(overlapPct, overlapCount, false);
  }
  return {
    level: "ok",
    verdictLevel: "ok",
    icon: "✓",
    title: "Apto na pré-triagem",
    summary: "Sem impedimento identificado na consulta disponível.",
    pillText: "Regular",
  };
}

function buildEnquadramentoLabel(areaHa, mFiscal, tipoImovel, sem) {
  if (sem?.bonus_verde_af?.eligible) {
    return "Elegível ao Bônus Verde (≤ 4 MF)";
  }
  if (Number(areaHa || 0) > 300 || sem?.cmn_5267_2025_hooks?.continuous_monitoring_required) {
    return "Acima de 300 ha · monitoramento";
  }
  if (Number(mFiscal || 0) > 0 && Number(mFiscal || 0) <= 4 && tipoImovel === "IRU") {
    return "Pequeno imóvel rural (≤ 4 MF)";
  }
  return TIPO_LABELS[tipoImovel] || tipoImovel || "Imóvel Rural";
}

/* ============================================================================
   NATIONAL METADATA & VIEW ROUTING
   ============================================================================ */
async function initNationalMetadata() {
  try {
    const [tel, tl] = await Promise.all([
      fetch("/api/v1/telemetry").then((r) => r.json()),
      fetch("/api/v1/timeline").then((r) => r.json()),
    ]);
    const ufs = tel.ufs_loaded || [];
    const total = tl.kpis?.total_imoveis || 0;
    const scaleEl = document.getElementById("brand-scale");
    if (scaleEl && ufs.length) {
      scaleEl.textContent = `CAR Brasil · ${ufs.length} UFs`;
    }
    const cTitle = document.getElementById("credit-scale-title");
    if (cTitle && total > 0) {
      cTitle.textContent = `Distribuição cadastral histórica (${fmtInt(total)} imóveis)`;
    }

    const fUf = document.getElementById("f-uf");
    const tlUf = document.getElementById("tl-uf");
    const optsHtml = ufs
      .map((u) => `<option value="${u}">${u} — ${UF_NAMES[u] || u}</option>`)
      .join("");
    if (fUf) {
      const selectedUf = fUf.value;
      fUf.innerHTML = `<option value="">Brasil inteiro (${ufs.length} UFs)</option>${optsHtml}`;
      fUf.value = ufs.includes(selectedUf) ? selectedUf : "";
    }
    if (tlUf) {
      tlUf.innerHTML = `<option value="">Brasil inteiro (${ufs.length} UFs)</option>${optsHtml}`;
    }
  } catch (_) {}
}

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

function switchView(viewId, options = {}) {
  document.querySelectorAll(".nav-pill").forEach((b) => {
    const active = b.dataset.view === viewId;
    b.classList.toggle("active", active);
    if (b.setAttribute) b.setAttribute("aria-selected", active ? "true" : "false");
  });
  const aboutBtn = document.getElementById("nav-about-btn");
  if (aboutBtn && aboutBtn.classList) {
    aboutBtn.classList.toggle("active", viewId === "about");
  }
  document.querySelectorAll(".view").forEach((v) => {
    v.classList.toggle("active", v.id === `view-${viewId}`);
  });
  if (viewId === "map" && map) {
    setTimeout(() => {
      if (typeof map.resize === "function") map.resize();
      else if (typeof map.invalidateSize === "function") map.invalidateSize();
    }, 80);
  }
  if (viewId === "credit") loadCreditView();
  if (viewId === "bottlenecks") loadBottlenecksView();
  if (viewId === "about") loadAboutView(options);
}

/* ============================================================================
   MAP INITIALIZATION (MAPLIBRE GL JS 60 FPS WEBGL + PMTILES + WMS OVERLAYS)
   ============================================================================ */
function ensurePmtilesProtocol() {
  if (pmtilesProtocolRegistered) return;
  if (typeof maplibregl !== "undefined" && typeof pmtiles !== "undefined" && pmtiles.Protocol) {
    const protocol = new pmtiles.Protocol();
    maplibregl.addProtocol("pmtiles", protocol.tile);
    pmtilesProtocolRegistered = true;
  }
}

function emptyFeatureCollection() {
  return { type: "FeatureCollection", features: [] };
}

function buildBaseMapStyle(includeSat = true, attrib = "&copy; OpenStreetMap | CAR Brasil") {
  const sources = {
    "basemap-clean": {
      type: "raster",
      tiles: [
        "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
      ],
      tileSize: 256,
      maxzoom: 19,
      attribution: attrib,
    },
  };
  const layers = [
    {
      id: "basemap-clean-layer",
      type: "raster",
      source: "basemap-clean",
      layout: { visibility: "visible" },
      paint: {
        "raster-saturation": -0.28,
        "raster-brightness-min": 0.06,
      },
    },
  ];
  if (includeSat) {
    sources["basemap-sat"] = {
      type: "raster",
      tiles: [
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      ],
      tileSize: 256,
      maxzoom: 18,
      attribution: "Satélite &copy; Esri | CAR Brasil",
    };
    sources[FALLBACK_SOURCE_ID] = {
      type: "geojson",
      data: emptyFeatureCollection(),
    };
    sources[SELECTED_SOURCE_ID] = {
      type: "geojson",
      data: emptyFeatureCollection(),
    };
    layers.push(
      {
        id: "basemap-sat-layer",
        type: "raster",
        source: "basemap-sat",
        layout: { visibility: "none" },
      },
      {
        id: "imoveis-fallback-fill",
        type: "fill",
        source: FALLBACK_SOURCE_ID,
        paint: {
          "fill-color": ["coalesce", ["get", "_color"], "#166534"],
          "fill-opacity": 0.34,
        },
      },
      {
        id: "imoveis-fallback-line",
        type: "line",
        source: FALLBACK_SOURCE_ID,
        paint: {
          "line-color": ["coalesce", ["get", "_color"], "#166534"],
          "line-width": 1.4,
        },
      },
      {
        id: "selected-imovel-fill",
        type: "fill",
        source: SELECTED_SOURCE_ID,
        paint: {
          "fill-color": ["coalesce", ["get", "_color"], "#166534"],
          "fill-opacity": 0.24,
        },
      },
      {
        id: "selected-imovel-halo",
        type: "line",
        source: SELECTED_SOURCE_ID,
        paint: {
          "line-color": "#ffffff",
          "line-width": 5,
          "line-opacity": 0.88,
        },
      },
      {
        id: "selected-imovel-line",
        type: "line",
        source: SELECTED_SOURCE_ID,
        paint: {
          "line-color": "#111D18",
          "line-width": 2.6,
        },
      }
    );
  }
  return { version: 8, sources, layers };
}

function getMapColorExpression(mode = "verdict") {
  if (mode === "status_imovel" || mode === "status") {
    return [
      "match",
      ["get", "ind_status"],
      "AT", "#166534",
      "PE", "#C27803",
      "SU", "#64748b",
      "CA", "#B91C1C",
      "#475569",
    ];
  }
  if (mode === "overlap") {
    return [
      "step",
      ["coalesce", ["get", "overlap_pct"], 0],
      "#166534",
      5, "#C27803",
      25, "#B91C1C",
    ];
  }
  if (mode === "cluster") {
    return [
      "match",
      ["get", "esg_grade"],
      "A", "#166534",
      "B", "#475569",
      "C", "#C27803",
      "D", "#B91C1C",
      "#475569",
    ];
  }
  return [
    "match",
    ["get", "verdict_level"],
    "ok", "#166534",
    "warn", "#C27803",
    "danger", "#B91C1C",
    "#64748b",
  ];
}

function updateVectorPaintMode() {
  if (!mapIsMapLibre || !map || !mapStyleLoaded) return;
  const colorByEl = document.getElementById("f-colorby");
  const mode = colorByEl ? colorByEl.value : "verdict";
  const colorExpr = getMapColorExpression(mode);
  const isSat = currentBasemapMode === "sat";

  if (map.getLayer("imoveis-fill")) {
    map.setPaintProperty("imoveis-fill", "fill-color", colorExpr);
    map.setPaintProperty("imoveis-fill", "fill-opacity", [
      "case",
      ["boolean", ["feature-state", "hover"], false],
      isSat ? 0.44 : 0.56,
      isSat ? 0.22 : 0.34,
    ]);
  }
  if (map.getLayer("imoveis-line")) {
    map.setPaintProperty("imoveis-line", "line-color", [
      "case",
      ["boolean", ["feature-state", "hover"], false],
      isSat ? "#ffffff" : "#111D18",
      colorExpr,
    ]);
  }
}

function buildGpuVectorFilter(filters, canonicalMunicipio = "") {
  if (!filters || typeof filters.get !== "function") return null;
  const clauses = [];

  const uf = String(filters.get("uf") || "").trim().toUpperCase();
  if (uf) clauses.push(["==", ["get", "uf"], uf]);

  const status = String(filters.get("status_imovel") || "").trim().toUpperCase();
  if (status) clauses.push(["==", ["get", "ind_status"], status]);

  const esg = String(filters.get("esg_grade") || "").trim().toUpperCase();
  if (esg) clauses.push(["==", ["get", "esg_grade"], esg]);

  const hasOverlap = String(filters.get("has_overlap") || "").trim().toLowerCase();
  if (hasOverlap === "true") {
    clauses.push([">", ["coalesce", ["get", "overlap_pct"], 0], 0]);
  } else if (hasOverlap === "false") {
    clauses.push(["<=", ["coalesce", ["get", "overlap_pct"], 0], 0]);
  }

  const maxMfRaw = filters.get("max_mf");
  if (maxMfRaw !== null && String(maxMfRaw).trim() !== "") {
    const maxMf = Number(maxMfRaw);
    if (Number.isFinite(maxMf) && maxMf >= 0) {
      clauses.push(["<=", ["coalesce", ["get", "m_fiscal"], 999999], maxMf]);
    }
  }

  if (String(filters.get("iru_ate_4_mf") || "").trim().toLowerCase() === "true") {
    clauses.push([">", ["coalesce", ["get", "m_fiscal"], 0], 0]);
    clauses.push(["<=", ["coalesce", ["get", "m_fiscal"], 999999], 4]);
  }

  const muniTarget = String(canonicalMunicipio || filters.get("municipio") || "").trim();
  if (muniTarget) {
    clauses.push(["==", ["downcase", ["get", "municipio"]], muniTarget.toLowerCase()]);
  }

  if (!clauses.length) return null;
  return clauses.length === 1 ? clauses[0] : ["all", ...clauses];
}

function applyGpuVectorFilter(filters = null, canonicalMunicipio = "") {
  pendingGpuFilters = filters ? new URLSearchParams(filters) : null;
  pendingGpuMunicipio = canonicalMunicipio || "";
  if (!mapIsMapLibre || !map || !pmtilesActive || !mapStyleLoaded) return;
  const expr = buildGpuVectorFilter(pendingGpuFilters, pendingGpuMunicipio);
  if (map.getLayer("imoveis-fill")) map.setFilter("imoveis-fill", expr);
  if (map.getLayer("imoveis-line")) map.setFilter("imoveis-line", expr);
}

function syncOfficialLayersBasemapFooter() {
  const switchSatBtn = document.getElementById("btn-layers-switch-sat");
  const satStatus = document.getElementById("layers-sat-status");
  const isSat = currentBasemapMode === "sat";
  if (switchSatBtn && switchSatBtn.classList) {
    switchSatBtn.classList.toggle("hidden", isSat);
  }
  if (satStatus && satStatus.classList) {
    satStatus.classList.toggle("hidden", !isSat);
  }
}

function setBasemapMode(mode) {
  currentBasemapMode = mode === "sat" ? "sat" : "clean";
  const baseClean = document.getElementById("base-clean");
  const baseSat = document.getElementById("base-sat");
  if (baseClean && baseClean.classList) baseClean.classList.toggle("active", currentBasemapMode === "clean");
  if (baseSat && baseSat.classList) baseSat.classList.toggle("active", currentBasemapMode === "sat");
  syncOfficialLayersBasemapFooter();

  if (mapIsMapLibre && map && mapStyleLoaded) {
    if (map.getLayer("basemap-clean-layer")) {
      map.setLayoutProperty("basemap-clean-layer", "visibility", currentBasemapMode === "clean" ? "visible" : "none");
    }
    if (map.getLayer("basemap-sat-layer")) {
      map.setLayoutProperty("basemap-sat-layer", "visibility", currentBasemapMode === "sat" ? "visible" : "none");
    }
    updateVectorPaintMode();
    updateOfficialVectorPaintMode();
  } else if (map && !mapIsMapLibre) {
    if (currentBasemapMode === "sat") {
      if (map.hasLayer && cleanTiles && map.hasLayer(cleanTiles)) map.removeLayer(cleanTiles);
      if (satTiles) satTiles.addTo(map);
    } else {
      if (map.hasLayer && satTiles && map.hasLayer(satTiles)) map.removeLayer(satTiles);
      if (cleanTiles) cleanTiles.addTo(map);
    }
  }
}

function updateOfficialLayersBadge() {
  const count = Object.values(activeOverlays).filter(Boolean).length;
  const badge = document.getElementById("official-layers-badge");
  const btn = document.getElementById("btn-official-layers");
  const clearBtn = document.getElementById("btn-clear-official-layers");
  if (badge) {
    badge.textContent = String(count);
    if (badge.classList) badge.classList.toggle("hidden", count === 0);
  }
  if (btn && btn.classList) {
    btn.classList.toggle("is-active", count > 0);
  }
  if (clearBtn && clearBtn.classList) {
    clearBtn.classList.toggle("hidden", count === 0);
  }
  Object.entries(OFFICIAL_OVERLAYS).forEach(([key, cfg]) => {
    const enabled = Boolean(activeOverlays[key]);
    const cb = document.getElementById(cfg.checkboxId);
    if (cb && cb.setAttribute) {
      cb.setAttribute("aria-checked", enabled ? "true" : "false");
    }
    if (typeof document.querySelector === "function") {
      const row = document.querySelector(`[data-overlay-row="${key}"]`);
      if (row && row.classList) {
        row.classList.toggle("is-checked", enabled);
      }
    }
  });
}

function clampOfficialLayersPopover() {
  const popover = document.getElementById("official-layers-popover");
  if (!popover || !popover.style || typeof popover.getBoundingClientRect !== "function") return;
  if (popover.classList && typeof popover.classList.contains === "function" && popover.classList.contains("hidden")) {
    return;
  }
  const vw = typeof window !== "undefined" && Number.isFinite(window.innerWidth) ? window.innerWidth : 1440;
  if (vw < 960) {
    popover.style.setProperty("--popover-shift-x", "0px");
    return;
  }

  popover.style.setProperty("--popover-shift-x", "0px");
  const rect = popover.getBoundingClientRect();
  if (!rect || rect.width === 0) return;

  let safeLeft = 12;
  let safeRight = vw - 12;

  const leftPanel = typeof document.querySelector === "function" ? document.querySelector(".floating-panel") : null;
  if (leftPanel && typeof leftPanel.getBoundingClientRect === "function") {
    const lp = leftPanel.getBoundingClientRect();
    if (lp.width > 0 && lp.right < vw - 360) {
      safeLeft = Math.max(safeLeft, lp.right + 12);
    }
  }

  const inspEl = document.getElementById("inspector");
  const inspVisible =
    inspEl &&
    inspEl.classList &&
    typeof inspEl.classList.contains === "function" &&
    !inspEl.classList.contains("hidden") &&
    typeof inspEl.getBoundingClientRect === "function";
  if (inspVisible) {
    const ir = inspEl.getBoundingClientRect();
    if (ir.width > 0) {
      safeRight = Math.min(safeRight, ir.left - 12);
    }
  }

  let shift = 0;
  if (rect.right > safeRight) {
    shift += safeRight - rect.right;
  }
  if (rect.left + shift < safeLeft) {
    const needed = safeLeft - (rect.left + shift);
    const maxAllowed = safeRight - (rect.right + shift);
    shift += Math.min(needed, Math.max(0, maxAllowed));
  }
  if (rect.left + shift < 12) {
    shift = 12 - rect.left;
  }
  popover.style.setProperty("--popover-shift-x", `${Math.round(shift)}px`);
}

function setOfficialLayersPopoverOpen(isOpen, options = {}) {
  const popover = document.getElementById("official-layers-popover");
  const btn = document.getElementById("btn-official-layers");
  const backdrop = document.getElementById("official-layers-backdrop");
  const controls = document.getElementById("map-floating-controls");
  const open = Boolean(isOpen);

  if (popover && popover.classList) popover.classList.toggle("hidden", !open);
  if (backdrop && backdrop.classList) backdrop.classList.toggle("hidden", !open);
  if (controls && controls.classList) controls.classList.toggle("popover-open", open);
  if (btn && btn.setAttribute) btn.setAttribute("aria-expanded", open ? "true" : "false");

  if (open) {
    syncOfficialLayersBasemapFooter();
    updateOfficialLayersProvenance();
    if (!assessmentSourcesCache) {
      ensureAssessmentSources().then((src) => {
        if (src) updateOfficialLayersProvenance(src);
      });
    }
    clampOfficialLayersPopover();
    if (typeof requestAnimationFrame === "function") {
      requestAnimationFrame(() => clampOfficialLayersPopover());
    }
  } else if (options.restoreFocus && btn && typeof btn.focus === "function") {
    btn.focus();
  }
}

function setInspectorOpen(isOpen) {
  const open = Boolean(isOpen);
  const inspEl = document.getElementById("inspector");
  if (inspEl && inspEl.classList) {
    inspEl.classList.toggle("hidden", !open);
  }
  const mapStage =
    document.getElementById("map-stage") ||
    (typeof document.querySelector === "function" ? document.querySelector(".map-stage") : null);
  if (mapStage && mapStage.classList) {
    mapStage.classList.toggle("has-inspector", open);
  }
  clampOfficialLayersPopover();
  setTimeout(clampOfficialLayersPopover, 200);
}

function normalizeOverlayKey(key) {
  if (!key) return "";
  return OFFICIAL_OVERLAY_ALIASES[key] || key;
}

function updateOfficialLayersProvenance(sourcesPayload = assessmentSourcesCache) {
  const el = document.getElementById("official-layers-provenance");
  if (!el) return;
  if (!officialPmtilesActive) {
    el.textContent = "Consultadas direto nos servidores públicos (WMS)";
    return;
  }
  let latestIso = "";
  const list = Array.isArray(sourcesPayload?.sources) ? sourcesPayload.sources : [];
  list.forEach((s) => {
    const iso = String(s?.retrieved_at_utc || "");
    if (iso && iso > latestIso) latestIso = iso;
  });
  if (!latestIso && sourcesPayload?.generated_at_utc) {
    latestIso = String(sourcesPayload.generated_at_utc);
  }
  if (latestIso) {
    el.textContent = `Snapshot oficial · ${formatSnapshotDateBr(latestIso)} · 60 FPS local`;
  } else {
    el.textContent = "7 bases federais · 60 FPS local";
  }
}

function updateOfficialVectorPaintMode() {
  if (!mapIsMapLibre || !map || !mapStyleLoaded || !officialPmtilesActive) return;
  const isSat = currentBasemapMode === "sat";
  OFFICIAL_LAYER_ORDER.forEach((key) => {
    const cfg = OFFICIAL_OVERLAYS[key];
    if (!cfg) return;
    if (map.getLayer(cfg.fillLayerId)) {
      map.setPaintProperty(
        cfg.fillLayerId,
        "fill-opacity",
        isSat ? cfg.fillOpacitySat : cfg.fillOpacityClean
      );
    }
    if (map.getLayer(cfg.lineLayerId)) {
      map.setPaintProperty(
        cfg.lineLayerId,
        "line-color",
        isSat ? cfg.lineColorSat : cfg.lineColorClean
      );
    }
  });
}

function registerOfficialVectorLayers(pmtilesUrl, availableLayers = null) {
  if (!mapIsMapLibre || !map || !mapStyleLoaded) return;
  if (!map.getSource(OFFICIAL_VECTOR_SOURCE_ID)) {
    map.addSource(OFFICIAL_VECTOR_SOURCE_ID, {
      type: "vector",
      url: pmtilesUrl,
    });
  }
  const layerSet =
    Array.isArray(availableLayers) && availableLayers.length
      ? new Set(availableLayers)
      : new Set(OFFICIAL_LAYER_ORDER);
  const beforeId = map.getLayer("selected-imovel-fill") ? "selected-imovel-fill" : undefined;
  const isSat = currentBasemapMode === "sat";

  OFFICIAL_LAYER_ORDER.forEach((key) => {
    const cfg = OFFICIAL_OVERLAYS[key];
    if (!cfg || !layerSet.has(cfg.sourceLayer)) return;
    const vis = activeOverlays[key] ? "visible" : "none";
    if (!map.getLayer(cfg.fillLayerId)) {
      map.addLayer(
        {
          id: cfg.fillLayerId,
          type: "fill",
          source: OFFICIAL_VECTOR_SOURCE_ID,
          "source-layer": cfg.sourceLayer,
          layout: { visibility: vis },
          paint: {
            "fill-color": cfg.fillColor,
            "fill-opacity": isSat ? cfg.fillOpacitySat : cfg.fillOpacityClean,
          },
        },
        beforeId
      );
    }
    if (!map.getLayer(cfg.lineLayerId)) {
      const linePaint = {
        "line-color": isSat ? cfg.lineColorSat : cfg.lineColorClean,
        "line-width": [
          "interpolate",
          ["linear"],
          ["zoom"],
          4, Math.max(0.8, cfg.lineWidth * 0.6),
          10, cfg.lineWidth,
          14, cfg.lineWidth + 0.6,
        ],
        "line-opacity": 0.92,
      };
      if (cfg.lineDasharray) {
        linePaint["line-dasharray"] = cfg.lineDasharray;
      }
      map.addLayer(
        {
          id: cfg.lineLayerId,
          type: "line",
          source: OFFICIAL_VECTOR_SOURCE_ID,
          "source-layer": cfg.sourceLayer,
          layout: { visibility: vis },
          paint: linePaint,
        },
        beforeId
      );
    }
  });
}

function applyOfficialOverlayLayer(rawKey, enabled) {
  const key = normalizeOverlayKey(rawKey);
  const cfg = OFFICIAL_OVERLAYS[key];
  if (!cfg || !mapIsMapLibre || !map || !mapStyleLoaded) return;

  if (officialPmtilesActive && map.getLayer(cfg.fillLayerId)) {
    const vis = enabled ? "visible" : "none";
    map.setLayoutProperty(cfg.fillLayerId, "visibility", vis);
    if (map.getLayer(cfg.lineLayerId)) {
      map.setLayoutProperty(cfg.lineLayerId, "visibility", vis);
    }
    return;
  }

  // Fallback gracioso para WMS caso camadas_oficiais.pmtiles não esteja disponível
  if (!cfg.wmsTiles || !cfg.wmsTiles.length) return;
  if (enabled) {
    if (!map.getSource(cfg.wmsSourceId)) {
      map.addSource(cfg.wmsSourceId, {
        type: "raster",
        tiles: cfg.wmsTiles,
        tileSize: 256,
        maxzoom: 18,
      });
    }
    if (!map.getLayer(cfg.wmsLayerId)) {
      const beforeId = map.getLayer("selected-imovel-fill") ? "selected-imovel-fill" : undefined;
      map.addLayer(
        {
          id: cfg.wmsLayerId,
          type: "raster",
          source: cfg.wmsSourceId,
          layout: { visibility: "visible" },
          paint: { "raster-opacity": cfg.wmsOpacity || 0.72 },
        },
        beforeId
      );
    } else {
      map.setLayoutProperty(cfg.wmsLayerId, "visibility", "visible");
    }
  } else if (map.getLayer(cfg.wmsLayerId)) {
    map.setLayoutProperty(cfg.wmsLayerId, "visibility", "none");
  }
}

function setOfficialOverlay(rawKey, enabled) {
  const key = normalizeOverlayKey(rawKey);
  const cfg = OFFICIAL_OVERLAYS[key];
  if (!cfg) return;
  activeOverlays[key] = Boolean(enabled);
  const cb = document.getElementById(cfg.checkboxId);
  if (cb) cb.checked = activeOverlays[key];
  updateOfficialLayersBadge();
  applyOfficialOverlayLayer(key, activeOverlays[key]);
}

function formatOfficialFeatureSummary(layerKey, props = {}) {
  const cfg = OFFICIAL_OVERLAYS[layerKey];
  if (!cfg) return null;
  const label = String(props.label || props.name || "").trim();
  const areaNum = Number(props.area_ha);
  const areaTxt = Number.isFinite(areaNum) && areaNum > 0
    ? (areaNum < 0.05 ? " · < 0,05 ha" : ` · ${fmtNum(areaNum, 1)} ha`)
    : "";

  if (layerKey === "inpe_prodes") {
    const yr = props.year ? ` ${props.year}` : " ≥ 2019";
    const biome = props.biome ? ` · ${props.biome}` : "";
    return { color: cfg.swatch, text: `PRODES${yr}${biome}${areaTxt}` };
  }
  if (layerKey === "ibama_embargo") {
    const extra = label ? ` · ${label}` : props.municipio ? ` · ${props.municipio}` : "";
    return { color: cfg.swatch, text: `Embargo IBAMA${extra}${areaTxt}` };
  }
  if (layerKey === "openasv_sinaflor") {
    const extra = label ? ` · ${label}` : props.municipio ? ` · ${props.municipio}` : "";
    return { color: cfg.swatch, text: `ASV SINAFLOR${extra}${areaTxt}` };
  }
  if (layerKey === "icmbio_uc") {
    return { color: cfg.swatch, text: label ? `UC ICMBio · ${label}` : `UC ICMBio${areaTxt}` };
  }
  if (layerKey === "funai_ti") {
    const phase = props.status ? ` (${props.status})` : "";
    return { color: cfg.swatch, text: label ? `TI FUNAI · ${label}${phase}` : `TI FUNAI${areaTxt}` };
  }
  if (layerKey === "incra_quilombola") {
    return { color: cfg.swatch, text: label ? `Quilombo INCRA · ${label}` : `Quilombo INCRA${areaTxt}` };
  }
  if (layerKey === "sfb_cnfp_b") {
    return { color: cfg.swatch, text: label ? `Floresta Pública SFB · ${label}` : `Floresta Pública SFB${areaTxt}` };
  }
  return { color: cfg.swatch, text: `${cfg.shortName}${label ? ` · ${label}` : ""}` };
}

function queryOfficialFeaturesAtPoint(point) {
  if (!mapIsMapLibre || !map || !mapStyleLoaded || !officialPmtilesActive || !point) return [];
  const activeFillLayers = [];
  for (let i = OFFICIAL_LAYER_ORDER.length - 1; i >= 0; i -= 1) {
    const key = OFFICIAL_LAYER_ORDER[i];
    const cfg = OFFICIAL_OVERLAYS[key];
    if (activeOverlays[key] && cfg && map.getLayer(cfg.fillLayerId)) {
      activeFillLayers.push(cfg.fillLayerId);
    }
  }
  if (!activeFillLayers.length) return [];

  let feats = [];
  try {
    feats = map.queryRenderedFeatures(point, { layers: activeFillLayers }) || [];
  } catch (_) {
    return [];
  }
  const seen = new Set();
  const hits = [];
  for (let i = 0; i < feats.length && hits.length < 3; i += 1) {
    const f = feats[i];
    const layerKey = f?.sourceLayer || String(f?.layer?.id || "").replace(/^official-/, "").replace(/-fill$/, "");
    const item = formatOfficialFeatureSummary(layerKey, f?.properties || {});
    if (!item) continue;
    const dedupKey = `${layerKey}:${item.text}`;
    if (seen.has(dedupKey)) continue;
    seen.add(dedupKey);
    hits.push(item);
  }
  return hits;
}

function buildOfficialHoverLinesHtml(hits, standalone = false) {
  if (!hits || !hits.length) return "";
  const lines = hits
    .map(
      (h) =>
        `<div class="popup-official-line"><span class="popup-official-dot" style="background:${escapeHtml(h.color)}"></span><span>${escapeHtml(h.text)}</span></div>`
    )
    .join("");
  if (standalone) return lines;
  return `<div class="popup-official-block">${lines}</div>`;
}

function computeGeoJsonBbox(geometryOrItems) {
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  const visitCoords = (node) => {
    if (!Array.isArray(node)) return;
    if (node.length >= 2 && typeof node[0] === "number" && typeof node[1] === "number") {
      const x = node[0], y = node[1];
      if (Number.isFinite(x) && Number.isFinite(y)) {
        if (x < minX) minX = x;
        if (y < minY) minY = y;
        if (x > maxX) maxX = x;
        if (y > maxY) maxY = y;
      }
      return;
    }
    for (let i = 0; i < node.length; i++) visitCoords(node[i]);
  };
  if (Array.isArray(geometryOrItems)) {
    geometryOrItems.forEach((it) => {
      if (it?.geometry?.coordinates) visitCoords(it.geometry.coordinates);
      else if (Array.isArray(it?.bbox) && it.bbox.length === 4) {
        visitCoords([[it.bbox[0], it.bbox[1]], [it.bbox[2], it.bbox[3]]]);
      }
    });
  } else if (geometryOrItems?.coordinates) {
    visitCoords(geometryOrItems.coordinates);
  }
  if (!Number.isFinite(minX) || !Number.isFinite(minY)) return null;
  return [minX, minY, maxX, maxY];
}

function setSelectedPropertyHighlight(geometry, color) {
  if (!mapIsMapLibre) {
    if (!highlightLayer) return;
    highlightLayer.clearLayers();
    if (geometry && typeof L !== "undefined") {
      L.geoJSON(geometry, {
        renderer: canvasRenderer,
        style: { color: "#111D18", weight: 3, fillColor: color, fillOpacity: 0.45 },
      }).addTo(highlightLayer);
    }
    return;
  }

  pendingSelectedFeature = geometry
    ? {
        type: "FeatureCollection",
        features: [{ type: "Feature", properties: { _color: color }, geometry }],
      }
    : emptyFeatureCollection();

  if (map && mapStyleLoaded && map.getSource(SELECTED_SOURCE_ID)) {
    map.getSource(SELECTED_SOURCE_ID).setData(pendingSelectedFeature);
  }
}

function clearSelectedPropertyHighlight() {
  setSelectedPropertyHighlight(null, "#166534");
}

function clearUfMarkers() {
  if (mapIsMapLibre) {
    ufMarkers.forEach((m) => m.remove());
    ufMarkers = [];
    if (hoverPopup) hoverPopup.remove();
  } else if (clusterLayer) {
    clusterLayer.clearLayers();
  }
}

function setUfMarkersVisibility(visible) {
  ufMarkersVisible = Boolean(visible);
  if (!mapIsMapLibre) return;
  ufMarkers.forEach((m) => {
    const el = m.getElement();
    if (el) el.style.display = ufMarkersVisible ? "" : "none";
  });
  if (!ufMarkersVisible && hoverPopup) hoverPopup.remove();
}

function syncUfMarkersForZoom() {
  if (!mapIsMapLibre || !map) return;
  const z = map.getZoom();
  const hasScopedFilter = Boolean(
    pendingGpuFilters &&
      (pendingGpuFilters.has("uf") ||
        pendingGpuFilters.has("municipio") ||
        pendingGpuFilters.has("cod_municipio_ibge"))
  );
  const showClusters = z < VECTOR_POLYGON_MIN_ZOOM && !hasScopedFilter && ufMarkers.length > 0;
  setUfMarkersVisibility(showClusters);
  if (z >= VECTOR_POLYGON_MIN_ZOOM) {
    setLegendTip("Clique em qualquer imóvel no mapa");
  } else if (showClusters) {
    setLegendTip("Clique em um estado para aproximar");
  }
}

function buildFeatureHoverHtml(props) {
  const muni = props.municipio || "Município";
  const uf = props.uf || "";
  const vLevel = resolveItemVerdictLevel({
    verdict_level: props.verdict_level,
    status_imovel: props.status_imovel || props.ind_status,
    overlap_pct: props.overlap_pct,
  });
  const vLabel = props.verdict_label || VERDICT_LABELS[vLevel] || "Regular";
  const stCode = props.ind_status || props.status_imovel || "";
  const stLabel = STATUS_LABELS[stCode] || stCode || "CAR";
  const areaVal = Number(props.area || 0);
  const areaStr = areaVal > 0 && areaVal < 0.05 ? formatOverlapArea(areaVal) : `${fmtNum(areaVal, 1)} ha`;
  return `<strong>${escapeHtml(muni)} · ${escapeHtml(uf)}</strong><br/>${escapeHtml(vLabel)} · ${escapeHtml(stLabel)} · ${escapeHtml(areaStr)}<br/><span style="color:#86efac">Clique para verificar situação ambiental</span>`;
}

function attachVectorInteractionHandlers(layerId, isVectorPmtiles) {
  if (!map || !mapIsMapLibre) return;

  map.on("mousemove", layerId, (e) => {
    const feat = e.features && e.features[0];
    if (!feat) return;
    map.getCanvas().style.cursor = "pointer";

    if (isVectorPmtiles) {
      const fid = feat.id ?? feat.properties?.cod_imovel;
      if (fid !== undefined && fid !== null && fid !== hoveredFeatureId) {
        if (hoveredFeatureId !== null) {
          try {
            map.setFeatureState(
              { source: VECTOR_SOURCE_ID, sourceLayer: VECTOR_SOURCE_LAYER, id: hoveredFeatureId },
              { hover: false }
            );
          } catch (_) {}
        }
        hoveredFeatureId = fid;
        try {
          map.setFeatureState(
            { source: VECTOR_SOURCE_ID, sourceLayer: VECTOR_SOURCE_LAYER, id: hoveredFeatureId },
            { hover: true }
          );
        } catch (_) {}
      }
    }

    if (hoverPopup) {
      const officialHits = queryOfficialFeaturesAtPoint(e.point);
      const html = `${buildFeatureHoverHtml(feat.properties || {})}${buildOfficialHoverLinesHtml(officialHits, false)}`;
      officialHoverShowing = false;
      hoverPopup
        .setLngLat(e.lngLat)
        .setHTML(html)
        .addTo(map);
    }
  });

  map.on("mouseleave", layerId, () => {
    map.getCanvas().style.cursor = "";
    if (isVectorPmtiles && hoveredFeatureId !== null) {
      try {
        map.setFeatureState(
          { source: VECTOR_SOURCE_ID, sourceLayer: VECTOR_SOURCE_LAYER, id: hoveredFeatureId },
          { hover: false }
        );
      } catch (_) {}
      hoveredFeatureId = null;
    }
    if (hoverPopup) hoverPopup.remove();
  });

  map.on("click", layerId, (e) => {
    const feat = e.features && e.features[0];
    const cod = feat?.properties?.cod_imovel;
    if (cod) openInspector(cod, false);
  });
}

function handleMapMoveEnd() {
  if (suppressMoveEnd) {
    suppressMoveEnd = false;
    if (suppressResetTimer) clearTimeout(suppressResetTimer);
    syncUfMarkersForZoom();
    return;
  }

  syncUfMarkersForZoom();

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
}

function initMapLibre() {
  ensurePmtilesProtocol();
  mapIsMapLibre = true;
  mapStyleLoaded = false;

  const tilesStatusPromise = fetch("/api/v1/tiles/status")
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);

  map = new maplibregl.Map({
    container: "map",
    style: buildBaseMapStyle(true),
    center: [-55.0, -14.5],
    zoom: 3.8,
    minZoom: 3,
    maxZoom: 18,
    attributionControl: true,
  });

  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");

  hoverPopup = new maplibregl.Popup({
    closeButton: false,
    closeOnClick: false,
    className: "claraterra-popup",
    offset: 14,
  });

  map.on("load", async () => {
    mapStyleLoaded = true;
    const status = await tilesStatusPromise;
    const canUsePmtiles = Boolean(
      status && status.tiles_available && typeof pmtiles !== "undefined" && pmtilesProtocolRegistered
    );

    if (canUsePmtiles) {
      const tilesPath = status.tiles_url || "/tiles/car_brasil.pmtiles";
      const pmtilesUrl = `pmtiles://${window.location.origin}${tilesPath}`;
      map.addSource(VECTOR_SOURCE_ID, {
        type: "vector",
        url: pmtilesUrl,
        promoteId: "cod_imovel",
      });

      const colorByEl = document.getElementById("f-colorby");
      const mode = colorByEl ? colorByEl.value : "verdict";
      const colorExpr = getMapColorExpression(mode);

      map.addLayer(
        {
          id: "imoveis-fill",
          type: "fill",
          source: VECTOR_SOURCE_ID,
          "source-layer": VECTOR_SOURCE_LAYER,
          minzoom: VECTOR_POLYGON_MIN_ZOOM,
          paint: {
            "fill-color": colorExpr,
            "fill-opacity": [
              "case",
              ["boolean", ["feature-state", "hover"], false],
              0.56,
              0.34,
            ],
          },
        },
        "selected-imovel-fill"
      );

      map.addLayer(
        {
          id: "imoveis-line",
          type: "line",
          source: VECTOR_SOURCE_ID,
          "source-layer": VECTOR_SOURCE_LAYER,
          minzoom: VECTOR_POLYGON_MIN_ZOOM,
          paint: {
            "line-color": [
              "case",
              ["boolean", ["feature-state", "hover"], false],
              "#111D18",
              colorExpr,
            ],
            "line-width": [
              "interpolate",
              ["linear"],
              ["zoom"],
              6.5, ["case", ["boolean", ["feature-state", "hover"], false], 1.8, 0.45],
              10, ["case", ["boolean", ["feature-state", "hover"], false], 2.4, 1.0],
              14, ["case", ["boolean", ["feature-state", "hover"], false], 3.0, 1.75],
            ],
            "line-opacity": 0.9,
          },
        },
        "selected-imovel-fill"
      );

      pmtilesActive = true;
      attachVectorInteractionHandlers("imoveis-fill", true);
      applyGpuVectorFilter(pendingGpuFilters, pendingGpuMunicipio);
    } else {
      pmtilesActive = false;
      attachVectorInteractionHandlers("imoveis-fallback-fill", false);
    }

    const canUseOfficialPmtiles = Boolean(
      status &&
        status.official_tiles_available &&
        status.official_tiles_url &&
        typeof pmtiles !== "undefined" &&
        pmtilesProtocolRegistered
    );
    if (canUseOfficialPmtiles) {
      officialPmtilesActive = true;
      officialPmtilesLayers = Array.isArray(status.official_layers) ? status.official_layers : OFFICIAL_LAYER_ORDER;
      const officialUrl = `pmtiles://${window.location.origin}${status.official_tiles_url}`;
      registerOfficialVectorLayers(officialUrl, officialPmtilesLayers);
      map.on("mousemove", (e) => {
        if (!officialPmtilesActive || !hoverPopup) return;
        const anyOfficialOn = Object.values(activeOverlays).some(Boolean);
        if (!anyOfficialOn) {
          if (officialHoverShowing) {
            officialHoverShowing = false;
            hoverPopup.remove();
          }
          return;
        }
        // Se estiver sobre imóvel CAR, o handler da camada de imóveis já exibe o tooltip enriquecido
        const carLayer = pmtilesActive ? "imoveis-fill" : "imoveis-fallback-fill";
        let carHits = [];
        if (map.getLayer(carLayer)) {
          try {
            carHits = map.queryRenderedFeatures(e.point, { layers: [carLayer] }) || [];
          } catch (_) {
            carHits = [];
          }
        }
        if (carHits.length > 0) return;
        const officialHits = queryOfficialFeaturesAtPoint(e.point);
        if (officialHits.length > 0) {
          officialHoverShowing = true;
          hoverPopup
            .setLngLat(e.lngLat)
            .setHTML(buildOfficialHoverLinesHtml(officialHits, true))
            .addTo(map);
        } else if (officialHoverShowing) {
          officialHoverShowing = false;
          hoverPopup.remove();
        }
      });
      map.on("mouseout", () => {
        if (officialHoverShowing && hoverPopup) {
          officialHoverShowing = false;
          hoverPopup.remove();
        }
      });
    } else {
      officialPmtilesActive = false;
      officialPmtilesLayers = [];
    }
    updateOfficialLayersProvenance();
    ensureAssessmentSources().then((src) => {
      if (src) updateOfficialLayersProvenance(src);
    });

    // Flush any pending basemap, overlays, or selected property highlight
    setBasemapMode(currentBasemapMode);
    Object.entries(activeOverlays).forEach(([k, on]) => {
      if (on) applyOfficialOverlayLayer(k, true);
    });
    if (pendingSelectedFeature && map.getSource(SELECTED_SOURCE_ID)) {
      map.getSource(SELECTED_SOURCE_ID).setData(pendingSelectedFeature);
    }
    syncUfMarkersForZoom();
  });

  map.on("zoomend", syncUfMarkersForZoom);
  map.on("moveend", handleMapMoveEnd);
}

function initLegacyLeafletShim() {
  // Compatibilidade estrita com harness Node minimalista (tests/web_export_dom.cjs)
  mapIsMapLibre = false;
  canvasRenderer = L.canvas({ padding: 0.5 });
  map = L.map("map", {
    zoomControl: false,
    preferCanvas: true,
    renderer: canvasRenderer,
  }).setView([-14.6, -54.0], 4);
  L.control.zoom({ position: "bottomright" }).addTo(map);
  cleanTiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19 }).addTo(map);
  satTiles = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    { maxZoom: 18 }
  );
  clusterLayer = L.layerGroup().addTo(map);
  geoLayer = L.layerGroup().addTo(map);
  highlightLayer = L.layerGroup().addTo(map);
  map.on("moveend", handleMapMoveEnd);
}

function initMap() {
  if (typeof maplibregl !== "undefined") {
    initMapLibre();
  } else if (typeof L !== "undefined") {
    initLegacyLeafletShim();
  }
}

function fitBrazilView() {
  if (!map) return;
  suppressNextMoveEnd();
  if (mapIsMapLibre) {
    const isWide = window.innerWidth >= 1200;
    const padLeft = window.innerWidth > 960 ? 370 : 12;
    map.flyTo({
      center: isWide ? [-53.5, -14.5] : [-52.5, -14.5],
      zoom: isWide ? 3.85 : 3.25,
      padding: { top: 18, bottom: 24, left: padLeft, right: 18 },
      duration: 650,
    });
    return;
  }
  if (window.innerWidth >= 1200 && typeof map.setView === "function") {
    map.setView([-14.6, -56.5], 5, { animate: true });
  } else if (typeof map.fitBounds === "function") {
    const padLeft = window.innerWidth > 960 ? 390 : 18;
    map.fitBounds(BRAZIL_BOUNDS, {
      paddingTopLeft: [padLeft, 24],
      paddingBottomRight: [24, 24],
      maxZoom: 5,
      animate: true,
    });
  }
}

function fitMapToBbox(bbox, { maxZoom = 13, includeInspectorPad = false, duration = 700 } = {}) {
  if (!map || !bbox || bbox.length !== 4) return;
  const [minLon, minLat, maxLon, maxLat] = bbox;
  if (![minLon, minLat, maxLon, maxLat].every(Number.isFinite)) return;
  if (mapIsMapLibre) {
    const isDesktop = window.innerWidth > 960;
    const padLeft = isDesktop ? 390 : 20;
    const padRight = isDesktop ? (includeInspectorPad ? 420 : 36) : 20;
    const padX = Math.max((maxLon - minLon) * 0.05, 0.0008);
    const padY = Math.max((maxLat - minLat) * 0.05, 0.0008);
    map.fitBounds(
      [
        [minLon - padX, minLat - padY],
        [maxLon + padX, maxLat + padY],
      ],
      {
        padding: { top: 68, bottom: 68, left: padLeft, right: padRight },
        maxZoom,
        duration,
      }
    );
  } else if (typeof map.fitBounds === "function") {
    const padLeft = window.innerWidth > 960 ? 395 : 24;
    const padRight = window.innerWidth > 960 ? (includeInspectorPad ? 420 : 36) : 24;
    map.fitBounds(
      [
        [minLat, minLon],
        [maxLat, maxLon],
      ],
      {
        paddingTopLeft: [padLeft, 64],
        paddingBottomRight: [padRight, 64],
        maxZoom,
      }
    );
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
  clearUfMarkers();
  const colorByEl = document.getElementById("f-colorby");
  const mode = colorByEl ? colorByEl.value : "verdict";
  const maxCount = Math.max(...clusters.map((c) => Number(c.total_imoveis || 0)), 1);

  if (mapIsMapLibre && map) {
    if (!pmtilesActive && mapStyleLoaded && map.getSource(FALLBACK_SOURCE_ID)) {
      map.getSource(FALLBACK_SOURCE_ID).setData(emptyFeatureCollection());
    }

    clusters.forEach((c) => {
      const ratio = Math.sqrt(Number(c.total_imoveis || 0) / maxCount);
      const size = Math.round(34 + ratio * 24);
      const { bg, glow } = clusterColorsFor(c, mode);
      const isLarge = size >= 50 ? "is-large" : "";

      const wrap = document.createElement("div");
      wrap.className = "uf-marker-wrap";
      wrap.style.width = `${size}px`;
      wrap.style.height = `${size}px`;
      wrap.setAttribute("role", "button");
      wrap.setAttribute("tabindex", "0");
      wrap.setAttribute("aria-label", `${UF_NAMES[c.uf] || c.uf} (${c.uf}): ${fmtInt(c.total_imoveis)} imóveis`);
      wrap.innerHTML = `<div class="uf-bubble ${isLarge}" style="--bubble-bg:${bg};--bubble-glow:${glow}">
        <span class="uf-bubble-code">${escapeHtml(c.uf)}</span>
        <span class="uf-bubble-count">${fmtCompact(c.total_imoveis)}</span>
      </div>`;

      const tooltipHtml = `<strong>${escapeHtml(UF_NAMES[c.uf] || c.uf)} (${escapeHtml(c.uf)})</strong><br/>
        <strong>${fmtInt(c.total_imoveis)}</strong> imóveis · ${fmtNum(c.area_total_ha / 1e6, 1)}M ha<br/>
        Sobreposição média no CAR: ${fmtNum(c.overlap_pct, 1)}%<br/>
        <span style="color:#86efac">Clique para aproximar →</span>`;

      wrap.addEventListener("mouseenter", () => {
        if (hoverPopup) {
          hoverPopup
            .setLngLat([c.centroid_lon, c.centroid_lat])
            .setHTML(tooltipHtml)
            .addTo(map);
        }
      });
      wrap.addEventListener("mouseleave", () => {
        if (hoverPopup) hoverPopup.remove();
      });
      wrap.addEventListener("click", (ev) => {
        if (ev && ev.stopPropagation) ev.stopPropagation();
        if (hoverPopup) hoverPopup.remove();
        zoomIntoState(c.uf);
      });
      wrap.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          zoomIntoState(c.uf);
        }
      });

      const marker = new maplibregl.Marker({ element: wrap, anchor: "center" })
        .setLngLat([c.centroid_lon, c.centroid_lat])
        .addTo(map);
      ufMarkers.push(marker);
    });

    setLegendTip("Clique em um estado para aproximar");
    return;
  }

  if (geoLayer) geoLayer.clearLayers();
  if (clusterLayer) clusterLayer.clearLayers();
  clusters.forEach((c) => {
    const ratio = Math.sqrt(Number(c.total_imoveis || 0) / maxCount);
    const size = Math.round(36 + ratio * 26);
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
    marker.on("click", () => zoomIntoState(c.uf));
    marker.addTo(clusterLayer);
  });
  setLegendTip("Clique em um estado para aproximar");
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
  const scopeEl = document.getElementById("export-scope");
  if (scopeEl) {
    scopeEl.textContent = items.length
      ? sample
        ? `Exportar amostra (${fmtInt(items.length)}):`
        : `Exportar recorte (${fmtInt(items.length)}):`
      : "Sem registros para exportar.";
  }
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
  applyGpuVectorFilter(filters);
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
    if (!controller.signal.aborted && metricsEl) {
      metricsEl.textContent = "Não foi possível carregar o mapa agora.";
    }
    return;
  }
  if (controller.signal.aborted) return;

  lastClusters = data.clusters || [];
  if (!filters.toString()) {
    stateClustersMap = {};
    lastClusters.forEach((c) => { stateClustersMap[c.uf] = c; });
  }
  lastItems = [];
  renderNationalClusters(lastClusters);
  if (fitBrazil) fitBrazilView();

  if (metricsEl) {
    const total = Number(data.total_imoveis || 0);
    const totalLabel = total >= 1_000_000
      ? `${(total / 1_000_000).toFixed(2).replace(".", ",")} milhões de imóveis`
      : `${fmtInt(total)} imóveis`;
    metricsEl.innerHTML = `<strong>${totalLabel}</strong> · ${data.total_ufs} estados · clique em um estado para aproximar`;
  }
  const items = sample.items || [];
  renderTable(items, sample.total_matched);
  rememberMapResult(filters, sampleParams, items, true);
}

function zoomIntoState(ufCode) {
  if (!ufCode) {
    applyGpuVectorFilter(new URLSearchParams());
    loadNationalClusters({ fitBrazil: true });
    return;
  }
  const fUf = document.getElementById("f-uf");
  if (fUf) fUf.value = ufCode;
  updateActiveFilterBadge();

  const c = stateClustersMap[ufCode];
  const filters = getFilterParams();
  applyGpuVectorFilter(filters);

  if (c && map && typeof map.flyTo === "function") {
    const metricsEl = document.getElementById("map-metrics");
    if (metricsEl) {
      metricsEl.textContent = `Aproximando em ${UF_NAMES[ufCode] || ufCode} (${fmtInt(c.total_imoveis)} imóveis)...`;
    }
    beginMapRequest();
    setUfMarkersVisibility(false);
    pendingImmediateViewportLoad = true;
    pendingViewportFilters = filters;
    const targetZoom = ufCode === "AM" ? 8.5 : 9.5;
    if (mapIsMapLibre) {
      map.flyTo({
        center: [c.centroid_lon, c.centroid_lat],
        zoom: targetZoom,
        duration: 850,
      });
    } else {
      map.flyTo([c.centroid_lat, c.centroid_lon], targetZoom, { duration: 0.75 });
    }
    pendingFlyFallbackTimer = setTimeout(() => {
      if (pendingImmediateViewportLoad) {
        pendingImmediateViewportLoad = false;
        runMapSearch(true, { filters });
      }
    }, 1250);
  } else {
    runMapSearch(false, { fitBounds: true, allowClusters: false });
  }
}

function featureColor(item, mode = "verdict") {
  if (mode === "status_imovel") return STATUS_COLORS[item.status_imovel] || "#475569";
  if (mode === "overlap") {
    if (Number(item.overlap_pct || 0) >= HIGH_CAR_OVERLAP_PCT) return "#C27803";
    if (Number(item.overlap_pct || 0) >= 5) return "#B45309";
    if (Number(item.overlap_pct || 0) > 0) return "#856A3D";
    return "#166534";
  }
  if (mode === "cluster") return CLUSTER_COLORS[(item.cluster_id || 0) % CLUSTER_COLORS.length];
  const level = resolveItemVerdictLevel(item);
  return VERDICT_COLORS[level] || "#475569";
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
    const field = document.getElementById(id);
    if (!field) return;
    const v = String(field.value || "").trim();
    if (v === "") return;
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
  if (metricsEl) {
    metricsEl.textContent = useMapBbox
      ? "Carregando imóveis na área visível..."
      : "Buscando imóveis...";
  }

  let data;
  try {
    const resp = await fetch(`/api/v1/imoveis?${params.toString()}`, {
      signal: controller.signal,
    });
    if (!resp.ok) throw new Error("Falha na consulta.");
    data = await resp.json();
  } catch (_) {
    if (controller.signal.aborted) return;
    if (metricsEl) metricsEl.textContent = "Não foi possível carregar os imóveis agora.";
    return;
  }

  if (controller.signal.aborted) return;
  lastItems = data.items || [];

  // Resolve canonical accented município name for exact GPU PMTiles filtering
  const canonicalMuni =
    (filters.has("municipio") || filters.has("cod_municipio_ibge")) && lastItems.length > 0
      ? String(lastItems[0].municipio || "")
      : "";
  applyGpuVectorFilter(filters, canonicalMuni);

  if (metricsEl) {
    const scopeLabel = useMapBbox ? "imóveis nesta área do mapa" : "imóveis encontrados";
    const moreHint = pmtilesActive
      ? " · renderização completa no mapa"
      : data.total_matched > data.returned
        ? ` · mostrando ${fmtInt(data.returned)} (aproxime para ver mais)`
        : "";
    metricsEl.innerHTML = `<strong>${fmtInt(data.total_matched)} ${scopeLabel}</strong>${moreHint}`;
  }

  renderPolygons(lastItems, { fitBounds });
  renderTable(lastItems, data.total_matched);
  rememberMapResult(filters, params, lastItems);
}

function renderPolygons(items, { fitBounds = true } = {}) {
  setUfMarkersVisibility(false);
  const colorByEl = document.getElementById("f-colorby");
  const mode = colorByEl ? colorByEl.value : "verdict";

  if (mapIsMapLibre && map) {
    if (!pmtilesActive && mapStyleLoaded && map.getSource(FALLBACK_SOURCE_ID)) {
      const features = items
        .filter((it) => it && it.geometry)
        .map((it) => ({
          type: "Feature",
          properties: {
            cod_imovel: it.cod_imovel,
            uf: it.uf,
            municipio: it.municipio,
            ind_status: it.status_imovel,
            verdict_level: resolveItemVerdictLevel(it),
            verdict_label: it.verdict_label,
            area: it.area,
            m_fiscal: it.m_fiscal,
            overlap_pct: it.overlap_pct,
            esg_grade: it.esg_grade,
            _color: featureColor(it, mode),
          },
          geometry: it.geometry,
        }));
      map.getSource(FALLBACK_SOURCE_ID).setData({ type: "FeatureCollection", features });
    } else if (pmtilesActive) {
      updateVectorPaintMode();
    }

    setLegendTip("Clique em qualquer imóvel no mapa");

    if (fitBounds && items.length > 0) {
      const bbox = computeGeoJsonBbox(items);
      if (bbox) {
        suppressNextMoveEnd();
        fitMapToBbox(bbox, { maxZoom: 13 });
      }
    }
    return;
  }

  if (clusterLayer) clusterLayer.clearLayers();
  if (geoLayer) geoLayer.clearLayers();
  const bounds = [];

  items.forEach((item) => {
    if (!item.geometry) return;
    const color = featureColor(item, mode);
    const layer = L.geoJSON(item.geometry, {
      renderer: canvasRenderer,
      style: { color, weight: 1.5, fillColor: color, fillOpacity: 0.36 },
    });
    layer.on("click", () => openInspector(item.cod_imovel));
    const vLevel = resolveItemVerdictLevel(item);
    const vLabel = item.verdict_label || VERDICT_LABELS[vLevel] || "Regular";
    layer.bindTooltip(
      `<strong>${escapeHtml(item.municipio)} · ${escapeHtml(item.uf)}</strong><br/>${escapeHtml(vLabel)} · ${STATUS_LABELS[item.status_imovel] || escapeHtml(item.status_imovel)} · ${fmtNum(item.area, 1)} ha<br/>Clique para verificar situação ambiental`,
      { sticky: true }
    );
    layer.addTo(geoLayer);
    if (fitBounds) {
      try {
        bounds.push(layer.getBounds());
      } catch (_) {}
    }
  });

  setLegendTip("Clique em qualquer imóvel no mapa");

  if (fitBounds && bounds.length > 0) {
    let all = bounds[0];
    for (let i = 1; i < bounds.length; i++) all = all.extend(bounds[i]);
    if (all.isValid()) {
      suppressNextMoveEnd();
      const padLeft = window.innerWidth > 960 ? 395 : 24;
      map.fitBounds(all, {
        paddingTopLeft: [padLeft, 64],
        paddingBottomRight: [36, 64],
        maxZoom: 13,
      });
    }
  }
}

function renderTable(items, total) {
  const tableItems = items.slice(0, 45);
  const countEl = document.getElementById("table-count");
  if (countEl) {
    countEl.textContent = `Mostrando ${tableItems.length} de ${fmtInt(total)} imóveis — clique em uma linha para abrir os detalhes`;
  }
  const tbody = document.getElementById("results-tbody");
  if (!tbody) return;
  tbody.innerHTML = tableItems
    .map((i) => {
      const vLevel = resolveItemVerdictLevel(i);
      const vLabel = i.verdict_label || VERDICT_LABELS[vLevel] || "Regular";
      const vPillCls = vLevel === "danger" ? "pill-block" : vLevel === "warn" ? "pill-warn" : "pill-ok";
      const ovPct = Number(i.overlap_pct || 0);
      const ovHtml = ovPct >= HIGH_CAR_OVERLAP_PCT
        ? `<strong style="color:#B45309">${formatOverlapPct(ovPct)}</strong>`
        : ovPct > 0
          ? `<span style="color:#64756D">${formatOverlapPct(ovPct)}</span>`
          : `<span style="color:#166534">0%</span>`;
      return `
      <tr onclick="focusProperty('${escapeHtml(i.cod_imovel)}')">
        <td><strong>${escapeHtml(i.municipio)} · ${escapeHtml(i.uf)}</strong><br/><span class="mono muted-sm">${escapeHtml(i.cod_imovel)}</span></td>
        <td><span class="pill pill-${escapeHtml(i.status_imovel)}">${STATUS_LABELS[i.status_imovel] || escapeHtml(i.status_imovel)}</span></td>
        <td>${escapeHtml(shortStageLabel(i.condicao) || "—")}</td>
        <td class="num">${fmtNum(i.area, 1)}</td>
        <td class="num">${ovHtml}</td>
        <td class="num">${i.iso19157_score}/100</td>
        <td><span class="pill ${vPillCls}">${escapeHtml(vLabel)}</span></td>
      </tr>`;
    })
    .join("");
}

/* ============================================================================
   INSPECTOR — HUMAN VERDICT FIRST, ZERO SCROLL FOR PRIMARY ACTION
   ============================================================================ */
function semChipHtml(title, normObj, extraClass = "") {
  if (!normObj) return "";
  const sem = normObj.semaphore || "neutro";
  const st = NORM_STATUS_SHORT[normObj.status] || normObj.status || "—";
  return `<div class="sem-chip sem-${escapeHtml(sem)} ${extraClass}">
    <span class="sem-chip-name">${escapeHtml(title)}</span>
    <span class="sem-chip-val">${escapeHtml(st)}</span>
  </div>`;
}

function renderFiveNormGrid(sem, compactInspector = false) {
  if (!sem) return "";
  const cls = compactInspector ? "insp-sem-grid" : "semaphore-ledger";
  const bvExtra = compactInspector ? "sem-span-2" : "";
  return `<div class="${cls}">
    ${semChipHtml("CMN 5.193", sem.cmn_5193_2024)}
    ${semChipHtml("CMN 5.267 (>300 ha)", sem.cmn_5267_2025_hooks)}
    ${semChipHtml("CMN 5.303", sem.cmn_5303_2026)}
    ${semChipHtml("EUDR 2025/2650", sem.eudr_2025_2650)}
    ${semChipHtml("Bônus Verde ≤ 4 MF", sem.bonus_verde_af, bvExtra)}
  </div>`;
}

function summarizeCombinedThemes(themes, keys) {
  let maxArea = 0;
  let maxPct = 0;
  let anyInter = false;
  let anyMaterial = false;
  let anyCovered = false;
  const hitParts = [];

  keys.forEach(({ key, label }) => {
    const m = themes?.[key];
    if (!m) return;
    if (m.coverage === "coberto") anyCovered = true;
    if (m.status === "intersecao") {
      anyInter = true;
      if (isMaterialHit(m)) anyMaterial = true;
      const a = Number(m.area_ha || 0);
      const p = Number(m.pct || 0);
      if (a > maxArea) maxArea = a;
      if (p > maxPct) maxPct = p;
      hitParts.push(`${label ? `${label}: ` : ""}${formatOverlapArea(a, p, true)}`);
    }
  });

  if (!anyCovered && !anyInter) {
    return { state: "neutral", icon: "–", detail: "Não avaliado nesta base", detailCls: "" };
  }
  if (!anyInter) {
    return { state: "ok", icon: "✓", detail: "Nenhuma sobreposição encontrada", detailCls: "" };
  }
  if (anyMaterial) {
    return {
      state: "hit",
      icon: "✕",
      detail: hitParts.join(" · "),
      detailCls: "is-hit",
    };
  }
  return {
    state: "warn",
    icon: "!",
    detail: `Alerta de borda (< 0,5 ha / < 1%): ${hitParts.join(" · ")}`,
    detailCls: "is-warn",
  };
}

function resolveSourcesMap(v2, sourcesPayload) {
  const byKey = {};
  const list = Array.isArray(sourcesPayload?.sources) ? sourcesPayload.sources : [];
  list.forEach((s) => {
    if (s && s.key) byKey[s.key] = s;
  });
  const provSources = v2?.provenance?.sources;
  if (provSources && typeof provSources === "object") {
    Object.entries(provSources).forEach(([k, v]) => {
      if (!byKey[k] && v && typeof v === "object") {
        byKey[k] = {
          key: k,
          label: k,
          agency: k.toUpperCase(),
          catalog_url: v.official_catalog || "",
          endpoint_url: v.endpoint || "",
          retrieved_at_utc: v.retrieved_at_utc || null,
          valid_polygons: v.features ?? null,
          sha256: v.sha256 || null,
        };
      }
    });
  }
  return { byKey, list };
}

function defaultDeepActionLabel(key) {
  if (key === "inpe_prodes") return "Ver ficha WFS oficial no INPE";
  if (key === "icmbio_uc") return "Ver ficha WFS oficial na INDE";
  if (key === "sicar_official") return "Ver ficha WFS oficial no SICAR";
  if (key === "mapbiomas_alerta") return "Ver imagens de satélite no MapBiomas Alerta";
  return "Ver registros desta área no IBAMA";
}

function renderAuditSourcesAccordion(sourcesPayload, v2, auditLinks = null, codImovel = "") {
  const { list } = resolveSourcesMap(v2, sourcesPayload);
  const linksMap = auditLinks && typeof auditLinks === "object" ? auditLinks : {};

  const sicarLink = linksMap.sicar_official;
  const sicarCardHtml = sicarLink?.url
    ? `
      <div class="audit-source-item audit-sicar-card">
        <div class="audit-source-top">
          <a class="audit-source-primary" href="${escapeHtml(sicarLink.url)}" target="_blank" rel="noopener noreferrer" title="Abrir ficha WFS JSON oficial do imóvel ${escapeHtml(codImovel)} no GeoServer do SICAR">
            <span class="audit-source-title">Ficha oficial no SICAR (GeoServer CAR)</span>
            <span class="audit-deep-action">${escapeHtml(sicarLink.action_label || "Ver ficha WFS oficial no SICAR")} ↗</span>
          </a>
          <span class="audit-agency-tag">SICAR</span>
        </div>
        ${codImovel ? `<div class="audit-source-meta"><span class="audit-meta-text mono">${escapeHtml(codImovel)}</span><span class="audit-live-tag">WFS JSON ao vivo</span></div>` : ""}
      </div>`
    : "";

  const themes = v2?.themes || {};
  const hasProdesAlert = themes.prodes_2019?.status === "intersecao" || themes.prodes_2021?.status === "intersecao";
  const mbLink = linksMap.mapbiomas_alerta;
  const mapbiomasCardHtml = hasProdesAlert && mbLink?.url
    ? `
      <div class="audit-source-item">
        <div class="audit-source-top">
          <a class="audit-source-primary" href="${escapeHtml(mbLink.url)}" target="_blank" rel="noopener noreferrer" title="Abrir imagens de satélite antes e depois no MapBiomas Alerta">
            <span class="audit-source-title">MapBiomas Alerta (visão complementar)</span>
            <span class="audit-deep-action">${escapeHtml(mbLink.action_label || "Ver imagens de satélite no MapBiomas Alerta")} ↗</span>
          </a>
          <span class="audit-agency-tag">SATÉLITE</span>
        </div>
        <div class="audit-source-meta">
          <span class="audit-meta-text">Imagens de satélite antes/depois para conferência visual do alerta PRODES</span>
        </div>
      </div>`
    : "";

  const sourcesHtml = list.length
    ? list
        .map((src) => {
          const deep = linksMap[src.key];
          const targetUrl = deep?.url || src.catalog_url || "#";
          const actionLabel = deep?.url
            ? (deep.action_label || defaultDeepActionLabel(src.key))
            : "Abrir portal institucional";
          const snapDate = formatSnapshotDateBr(src.retrieved_at_utc);
          const polyTxt = src.valid_polygons != null ? `${fmtInt(src.valid_polygons)} pol. válidos` : "Polígonos N/D";
          const shaFull = String(src.sha256 || "");
          const shaShort = shaFull ? shaFull.slice(0, 12) : "—";
          const shaControl = shaFull
            ? `<button type="button" class="audit-sha-btn" data-copy-sha="${escapeHtml(shaFull)}" title="Copiar SHA-256 completo: ${escapeHtml(shaFull)}">SHA ${escapeHtml(shaShort)}</button>`
            : `<span class="mono">SHA —</span>`;
          return `
            <div class="audit-source-item">
              <div class="audit-source-top">
                <a class="audit-source-primary" href="${escapeHtml(targetUrl)}" target="_blank" rel="noopener noreferrer" title="${escapeHtml(`${src.label || src.key} — ${actionLabel}`)}">
                  <span class="audit-source-title">${escapeHtml(src.label || src.key)}</span>
                  <span class="audit-deep-action">${escapeHtml(actionLabel)} ↗</span>
                </a>
                <span class="audit-agency-tag">${escapeHtml(src.agency || "Federal")}</span>
              </div>
              <div class="audit-source-meta">
                <span class="audit-meta-text">Snapshot <strong class="mono">${escapeHtml(snapDate)}</strong> · <span class="mono">${escapeHtml(polyTxt)}</span></span>
                ${shaControl}
              </div>
            </div>`;
        })
        .join("")
    : `<div class="audit-source-item"><div class="audit-source-meta">Metadados detalhados das 7 bases indisponíveis nesta sessão.</div></div>`;

  return `
    <details class="audit-sources-details" id="insp-audit-sources">
      <summary>
        <span>Auditar fontes, datas e cálculo das 7 bases</span>
        <span class="filter-chevron" aria-hidden="true">▾</span>
      </summary>
      <div class="audit-sources-body">
        <div class="audit-sources-list">${sicarCardHtml}${mapbiomasCardHtml}${sourcesHtml}</div>
        <p class="audit-method-note">
          Interseção geométrica real em área equivalente <code>EPSG:6933</code> com união de sobreposições; lascas &lt; 0,5 ha e &lt; 1% são sinalizadas como alerta de borda; reconciliação ASV/PRODES usa limiar de 85% de cobertura espacial.
        </p>
      </div>
    </details>`;
}

function renderHumanChecklist(v2, sourcesPayload = null, auditLinks = null, codImovel = "") {
  if (!v2 || !v2.matched) {
    return `<div class="insp-checklist-block">
      <div class="insp-block-title">Checagem ambiental</div>
      <div class="asv-neutral-box">Cruzamento completo das 7 bases federais indisponível para este recorte.</div>
    </div>`;
  }

  const t = v2.themes || {};
  const { byKey } = resolveSourcesMap(v2, sourcesPayload);
  const linksMap = auditLinks && typeof auditLinks === "object" ? auditLinks : {};
  const auditUrl = (key) => linksMap[key]?.url || byKey[key]?.catalog_url || "";
  const auditTitle = (key, fallbackTitle) => {
    const deep = linksMap[key];
    if (deep?.url) {
      return `${deep.action_label || defaultDeepActionLabel(key)} (${fallbackTitle})`;
    }
    return fallbackTitle;
  };

  const embargo = summarizeCombinedThemes(t, [{ key: "ibama_embargo", label: "" }]);
  const tiQuilombo = summarizeCombinedThemes(t, [
    { key: "funai_ti", label: "Terra Indígena" },
    { key: "quilombola", label: "Quilombola" },
  ]);
  const ucCnfp = summarizeCombinedThemes(t, [
    { key: "icmbio_uc", label: "UC Federal" },
    { key: "cnfp_b", label: "Floresta Pública" },
  ]);

  const prodes19 = t.prodes_2019;
  const prodes21 = t.prodes_2021;
  const asvStatus = v2.asv_reconciliation_status || "nao_avaliado";
  const hasFederalAsv = asvStatus === "asv_federal_publicada" || asvStatus === "sobreposicao_parcial_revisao_humana";
  let prodesRow;
  if (prodes19?.status === "intersecao" || prodes21?.status === "intersecao") {
    const mainProdes = (prodes21?.status === "intersecao" ? prodes21 : prodes19);
    const mat = isMaterialHit(prodes19) || isMaterialHit(prodes21);
    const areaTxt = formatOverlapArea(mainProdes.area_ha, mainProdes.pct, true);
    if (mat && !hasFederalAsv) {
      prodesRow = { state: "hit", icon: "✕", detail: `Alerta detectado: ${areaTxt}`, detailCls: "is-hit" };
    } else {
      prodesRow = {
        state: "warn",
        icon: "!",
        detail: hasFederalAsv ? `Alerta de ${areaTxt} com autorização federal para conferir` : `Alerta de borda: ${areaTxt}`,
        detailCls: "is-warn",
      };
    }
  } else {
    prodesRow = { state: "ok", icon: "✓", detail: "Sem alertas recentes (PRODES)", detailCls: "" };
  }

  const showAsvActive = prodes19?.status === "intersecao" || prodes21?.status === "intersecao" || t.openasv_sinaflor?.status === "intersecao";
  const asvArea = t.openasv_sinaflor?.status === "intersecao"
    ? ` (${formatOverlapArea(t.openasv_sinaflor.area_ha, null, true)})`
    : "";
  const sinaflorRow = showAsvActive
    ? {
        state: hasFederalAsv ? "warn" : "neutral",
        icon: hasFederalAsv ? "!" : "i",
        detail: `${ASV_RECON_LABELS[asvStatus] || asvStatus}${asvArea}`,
        detailCls: hasFederalAsv ? "is-warn" : "",
      }
    : {
        state: "ok",
        icon: "✓",
        detail: "Sem alerta PRODES recente (não aplicável)",
        detailCls: "",
      };

  const tiHit = t.funai_ti?.status === "intersecao";
  const quilomboHit = t.quilombola?.status === "intersecao";
  const tiQuilomboKey = (quilomboHit && (!tiHit || (isMaterialHit(t.quilombola) && !isMaterialHit(t.funai_ti))))
    ? "incra_quilombola"
    : "funai_ti";

  const ucHit = t.icmbio_uc?.status === "intersecao";
  const cnfpHit = t.cnfp_b?.status === "intersecao";
  const ucCnfpKey = (cnfpHit && (!ucHit || (isMaterialHit(t.cnfp_b) && !isMaterialHit(t.icmbio_uc))))
    ? "sfb_cnfp_b"
    : "icmbio_uc";

  const rows = [
    {
      key: "ibama_embargo",
      name: "Embargos do IBAMA",
      sourceUrl: auditUrl("ibama_embargo"),
      sourceTitle: auditTitle("ibama_embargo", "IBAMA Embargos"),
      ...embargo,
    },
    {
      key: tiQuilomboKey,
      name: "Terras Indígenas e Quilombolas",
      sourceUrl: auditUrl(tiQuilomboKey),
      sourceTitle: auditTitle(tiQuilomboKey, tiQuilomboKey === "incra_quilombola" ? "INCRA Quilombolas" : "FUNAI Terras Indígenas"),
      ...tiQuilombo,
    },
    {
      key: ucCnfpKey,
      name: "Unidades de Conservação e Florestas Públicas",
      sourceUrl: auditUrl(ucCnfpKey),
      sourceTitle: auditTitle(ucCnfpKey, ucCnfpKey === "sfb_cnfp_b" ? "SFB Florestas Públicas CNFP Tipo B" : "ICMBio Unidades de Conservação"),
      ...ucCnfp,
    },
    {
      key: "inpe_prodes",
      name: "Desmatamento recente (PRODES)",
      sourceUrl: auditUrl("inpe_prodes"),
      sourceTitle: auditTitle("inpe_prodes", "INPE TerraBrasilis PRODES"),
      ...prodesRow,
    },
    {
      key: "openasv_sinaflor",
      name: "Autorização de supressão (SINAFLOR)",
      sourceUrl: auditUrl("openasv_sinaflor"),
      sourceTitle: auditTitle("openasv_sinaflor", "IBAMA SINAFLOR OpenASV"),
      ...sinaflorRow,
    },
  ];

  return `<div class="insp-checklist-block">
    <div class="insp-block-title">Verificação nas 7 bases federais</div>
    <div class="check-list">
      ${rows.map((r) => `
        <div class="check-row" data-audit-key="${escapeHtml(r.key)}">
          <span class="check-mark ${r.state}" aria-hidden="true">${r.icon}</span>
          <div class="check-copy">
            <div class="check-head">
              <span class="check-name">${escapeHtml(r.name)}</span>
              ${r.sourceUrl ? `<a class="check-source-link" href="${escapeHtml(r.sourceUrl)}" target="_blank" rel="noopener noreferrer" title="${escapeHtml(r.sourceTitle)}">Auditar área ↗</a>` : ""}
            </div>
            <div class="check-detail ${r.detailCls}">${escapeHtml(r.detail)}</div>
          </div>
        </div>
      `).join("")}
    </div>
    ${renderAuditSourcesAccordion(sourcesPayload, v2, linksMap, codImovel)}
  </div>`;
}

function renderNextStepsBlock(verdict, ruleEval) {
  const routes = ruleEval?.unlocking_routes || [];
  if (verdict.level === "ok" && !routes.length) return "";
  if (verdict.level === "ok") {
    // Only operational monitoring trigger (e.g. >300 ha), keep concise
    const ops = routes.filter((r) => r.rule_id === "CMN_5267_2025_HOOKS");
    if (!ops.length) return "";
    return `<div class="next-steps-box">
      <h4>Observação operacional</h4>
      <ul><li>Imóvel acima de 300 ha: o crédito rural exige monitoramento contínuo de safra (CMN 5.267).</li></ul>
    </div>`;
  }
  const actionList = [];
  if (verdict.extraAction) actionList.push(verdict.extraAction);
  routes.forEach((r) => {
    if (r && r.action) actionList.push(r.action);
  });
  const items = actionList.length
    ? actionList.slice(0, 3).map((txt) => `<li>${escapeHtml(txt)}</li>`).join("")
    : `<li>Baixe o dossiê completo e confira a documentação oficial no órgão ambiental estadual ou federal.</li>`;
  return `<div class="next-steps-box">
    <h4>O que fazer agora</h4>
    <ul>${items}</ul>
  </div>`;
}

async function downloadTracesNtForCodes(codes, filename = "traces_nt_eudr.geojson") {
  if (!codes || !codes.length) return;
  const resp = await fetch("/api/v1/dossier/traces-nt", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ codes }),
  });
  if (!resp.ok) {
    alert("Não foi possível exportar o arquivo GeoJSON EUDR para este imóvel.");
    return;
  }
  const blob = await resp.blob();
  triggerBlobDownload(blob, filename);
}

function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function getRelevantOverlaysForProperty(d) {
  const t = d?.assessment_v2?.themes || {};
  const list = [];
  if (t.prodes_2019?.status === "intersecao" || t.prodes_2021?.status === "intersecao") {
    list.push("inpe_prodes");
  }
  if (t.ibama_embargo?.status === "intersecao") {
    list.push("ibama_embargo");
  }
  if (t.openasv_sinaflor?.status === "intersecao") {
    list.push("openasv_sinaflor");
  }
  if (t.icmbio_uc?.status === "intersecao") {
    list.push("icmbio_uc");
  }
  if (t.funai_ti?.status === "intersecao") {
    list.push("funai_ti");
  }
  if (t.quilombola?.status === "intersecao") {
    list.push("incra_quilombola");
  }
  if (t.cnfp_b?.status === "intersecao") {
    list.push("sfb_cnfp_b");
  }
  return list;
}

async function openInspector(cod, flyTo = false) {
  const [resp, sourcesPayload] = await Promise.all([
    fetch(`/api/v1/imoveis/${encodeURIComponent(cod)}`),
    ensureAssessmentSources(),
  ]);
  if (!resp.ok) return false;
  const d = await resp.json();
  currentInspCode = d.cod_imovel;
  currentInspData = d;

  const titleEl = document.getElementById("insp-title");
  const codeEl = document.getElementById("insp-code");
  if (titleEl) titleEl.textContent = `${d.municipio} · ${d.uf}`;
  if (codeEl) codeEl.textContent = d.cod_imovel;

  const sem = d.rule_evaluation?.semaphore_4_normas;
  const verdict = computeHumanVerdict(d);
  const enquadramento = buildEnquadramentoLabel(d.area, d.m_fiscal, d.tipo_imovel, sem);
  const overlapHigh = Number(d.overlap_pct || 0) >= HIGH_CAR_OVERLAP_PCT;
  const overlapText = d.overlap_pct == null
    ? "Não avaliado"
    : Number(d.overlap_pct) === 0
      ? "Sem sobreposição"
      : `${formatOverlapPct(d.overlap_pct)} (${d.overlap_count} viz.)`;
  const htmlUrl = `/api/v1/dossier/${encodeURIComponent(d.cod_imovel)}/html`;
  const ruleSha = sem?.cmn_5193_2024?.sha256 ? `${sem.cmn_5193_2024.sha256.slice(0, 16)}…` : "—";
  const relevantOverlays = getRelevantOverlaysForProperty(d);
  const satOverlayBtnHtml = relevantOverlays.length
    ? `<button type="button" class="insp-sat-overlay-btn" id="btn-insp-sat-overlay">
         Ver alertas oficiais no satélite
       </button>`
    : "";

  const bodyEl = document.getElementById("insp-body");
  if (bodyEl) {
    bodyEl.innerHTML = `
      <div class="verdict-card verdict-${verdict.level}">
        <div class="verdict-icon" aria-hidden="true">${verdict.icon}</div>
        <div>
          <div class="verdict-title">${escapeHtml(verdict.title)}</div>
          <p class="verdict-desc">${escapeHtml(verdict.summary)}</p>
        </div>
      </div>

      <div class="insp-primary-actions">
        <a class="insp-action-btn" href="${htmlUrl}" target="_blank" rel="noopener noreferrer">Baixar dossiê completo (PDF/HTML)</a>
        <button type="button" class="insp-action-btn secondary" id="btn-insp-traces-nt">Exportar área (EUDR)</button>
      </div>

      ${satOverlayBtnHtml}

      <div class="insp-kv-grid">
        <div class="insp-kv">
          <span>Situação no CAR</span>
          <strong>${escapeHtml(STATUS_LABELS[d.status_imovel] || d.status_imovel)}</strong>
        </div>
        <div class="insp-kv">
          <span>Área</span>
          <strong class="mono">${Number(d.area) > 0 && Number(d.area) < 0.05 ? formatOverlapArea(d.area) : `${fmtNum(d.area, 1)} ha`} · ${fmtNum(d.m_fiscal, 2)} MF</strong>
        </div>
        <div class="insp-kv">
          <span>Sobreposição no CAR</span>
          <strong${overlapHigh ? ' style="color:var(--amber)"' : ""}>${escapeHtml(overlapText)}</strong>
        </div>
        <div class="insp-kv">
          <span>Enquadramento</span>
          <strong>${escapeHtml(enquadramento)}</strong>
        </div>
      </div>

      ${renderHumanChecklist(d.assessment_v2, sourcesPayload, d.audit_links, d.cod_imovel)}

      ${renderNextStepsBlock(verdict, d.rule_evaluation)}

      <details class="tech-details">
        <summary>
          <span>Detalhes técnicos, normas e fontes oficiais</span>
          <span class="filter-chevron" aria-hidden="true">▾</span>
        </summary>
        <div class="tech-details-body">
          ${sem ? renderFiveNormGrid(sem, true) : ""}

          <div class="tech-meta-list">
            <div><strong>Nota cadastral histórica:</strong> Nota ${escapeHtml(d.esg_grade || "—")} (${escapeHtml(d.esg_reason || "heurística cadastral")})</div>
            <div><strong>GeoID:</strong> <code>${escapeHtml(d.geoid)}</code></div>
            <div><strong>Qualidade geométrica:</strong> <span class="mono">${d.iso19157_score}/100</span> · <strong>Projeção de área:</strong> <span class="mono">EPSG:6933</span></div>
            <div><strong>YAML SHA-256 (CMN 5.193):</strong> <code>${escapeHtml(ruleSha)}</code></div>
            <div><strong>Etapa no CAR:</strong> ${escapeHtml(d.condicao || "—")}</div>
            <div><strong>Privacidade:</strong> resposta pública sem CPF nem dados pessoais do titular.</div>
          </div>

          <div class="insp-prov-links">
            <a class="prov-link" href="${SICAR_PORTAL_URL}" target="_blank" rel="noopener noreferrer">
              <span>Consultar no Portal Oficial do CAR</span>
              <span aria-hidden="true">↗</span>
            </a>
            <a class="prov-link" href="${buildSicarWfsUrl(d.uf, d.cod_imovel)}" target="_blank" rel="noopener noreferrer">
              <span>Ficha WFS JSON no GeoServer Oficial (SICAR)</span>
              <span aria-hidden="true">↗</span>
            </a>
            <a class="prov-link" href="${SOURCE_COOP_URL}" target="_blank" rel="noopener noreferrer">
              <span>Base aberta GeoParquet (Source.coop / WRI)</span>
              <span aria-hidden="true">↗</span>
            </a>
          </div>
        </div>
      </details>
    `;
  }

  const inspTracesBtn = document.getElementById("btn-insp-traces-nt");
  if (inspTracesBtn) {
    inspTracesBtn.addEventListener("click", () =>
      downloadTracesNtForCodes([d.cod_imovel], `area_eudr_${d.cod_imovel}.geojson`)
    );
  }

  const satOverlayBtn = document.getElementById("btn-insp-sat-overlay");
  if (satOverlayBtn) {
    satOverlayBtn.addEventListener("click", () => {
      setBasemapMode("sat");
      relevantOverlays.forEach((key) => setOfficialOverlay(key, true));
      satOverlayBtn.classList.add("is-active");
      satOverlayBtn.textContent = "✓ Camadas oficiais ativas no satélite";
      if (window.innerWidth <= 640) {
        setInspectorOpen(false);
        const wrap = document.querySelector(".map-canvas-wrap");
        if (wrap && typeof wrap.scrollIntoView === "function") {
          wrap.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      }
      const propBbox = Array.isArray(d.bbox) && d.bbox.length === 4 ? d.bbox : computeGeoJsonBbox(d.geometry);
      if (propBbox) {
        suppressNextMoveEnd();
        fitMapToBbox(propBbox, { maxZoom: 14.5, includeInspectorPad: true, duration: 750 });
      }
    });
  }

  if (bodyEl && typeof bodyEl.querySelectorAll === "function") {
    bodyEl.querySelectorAll("[data-copy-sha]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const fullSha = btn.dataset.copySha || "";
        if (!fullSha) return;
        const ok = await copyTextToClipboard(fullSha);
        if (!ok) return;
        const prev = btn.textContent;
        btn.classList.add("copied");
        btn.textContent = "✓ copiado";
        setTimeout(() => {
          btn.classList.remove("copied");
          btn.textContent = prev;
        }, 1600);
      });
    });
  }

  setInspectorOpen(true);
  if (bodyEl) {
    bodyEl.scrollTop = 0;
    const inspHeader = document.querySelector("#inspector .insp-header");
    if (inspHeader && inspHeader.classList) {
      inspHeader.classList.remove("is-scrolled");
    }
  }

  if (d.geometry) {
    const col = verdict.level === "block" || verdict.level === "danger" ? "#B91C1C" : verdict.level === "warn" ? "#C27803" : "#166534";
    setSelectedPropertyHighlight(d.geometry, col);
    if (flyTo && map) {
      // Se um filtro de outra UF/município estiver ativo, limpa para exibir vizinhos ao redor deste imóvel
      const curUf = (document.getElementById("f-uf")?.value || "").trim().toUpperCase();
      const propUf = String(d.uf || "").trim().toUpperCase();
      if (curUf && propUf && curUf !== propUf) {
        FILTER_FIELD_IDS.forEach((id) => {
          const field = document.getElementById(id);
          if (!field) return;
          field.value = "";
          delete field.dataset.codMunicipioIbge;
        });
        updateActiveFilterBadge();
        applyGpuVectorFilter(new URLSearchParams());
        pendingViewportFilters = new URLSearchParams();
        if (appliedMapResult) appliedMapResult.filters = new URLSearchParams();
      }
      setUfMarkersVisibility(false);
      pendingImmediateViewportLoad = true;
      const propBbox = Array.isArray(d.bbox) && d.bbox.length === 4 ? d.bbox : computeGeoJsonBbox(d.geometry);
      if (propBbox) {
        fitMapToBbox(propBbox, { maxZoom: 14, includeInspectorPad: true, duration: 750 });
      }
    }
  }
  return true;
}

window.focusProperty = function (cod) {
  switchView("map");
  if (typeof window.scrollTo === "function") window.scrollTo({ top: 0, behavior: "smooth" });
  setTimeout(() => openInspector(cod, true), 100);
};

/* ============================================================================
   UNIFIED SEARCH (DIRECT CAR CODE OR NATURAL LANGUAGE)
   ============================================================================ */
async function runUnifiedSearch(query) {
  const trimmed = String(query || "").trim();
  if (!trimmed) return;

  document.querySelectorAll(".example-btn").forEach((b) => {
    const code = EXAMPLE_PROPERTIES[b.dataset.example];
    b.classList.toggle("active", Boolean(code && code.toUpperCase() === trimmed.toUpperCase()));
  });

  const banner = document.getElementById("nl-banner");
  const ansEl = document.getElementById("nl-answer-text");
  const sqlWrap = document.getElementById("nl-sql-wrap");

  if (CAR_CODE_REGEX.test(trimmed)) {
    const normalized = trimmed.toUpperCase();
    if (banner) {
      banner.classList.remove("hidden");
      banner.classList.remove("is-error");
    }
    if (sqlWrap) sqlWrap.classList.add("hidden");
    if (ansEl) ansEl.textContent = `Abrindo imóvel ${normalized}...`;

    const found = await openInspector(normalized, true);
    if (found) {
      if (banner) banner.classList.add("hidden");
    } else {
      if (banner) banner.classList.add("is-error");
      if (ansEl) ansEl.textContent = `Código ${normalized} não encontrado nesta base. Confira o código ou busque pelo município.`;
    }
    return;
  }

  if (banner) {
    banner.classList.remove("hidden");
    banner.classList.remove("is-error");
  }
  if (ansEl) ansEl.textContent = "Interpretando sua busca...";

  try {
    const resp = await fetch("/api/v1/nl-query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: trimmed }),
    });
    const data = await resp.json();
    if (ansEl) {
      ansEl.innerHTML = `${String(data.answer || "").replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")}`;
    }

    if (data.sql && sqlWrap) {
      sqlWrap.classList.remove("hidden");
      const sqlEl = document.getElementById("nl-sql-code");
      if (sqlEl) sqlEl.textContent = data.sql;
    } else if (sqlWrap) {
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
  } catch (_) {
    if (banner) banner.classList.add("is-error");
    if (ansEl) ansEl.textContent = "Não foi possível completar a busca agora. Tente novamente ou use os filtros avançados.";
  }
}

/* ============================================================================
   VIEW 2: ANALISAR CARTEIRA (SINGLE COLUMN)
   ============================================================================ */
function loadCreditView() {
  if (!creditLoaded) {
    const codesEl = document.getElementById("esg-codes");
    if (codesEl && !codesEl.value.trim()) {
      codesEl.value = DIVERSE_BANK_SAMPLE.join("\n");
    }
    creditLoaded = true;
    runDossierBatch();
  }
}

function parseCodesInput(raw) {
  const carMatches = raw.match(/[A-Z]{2}-\d{7}-[0-9A-Fa-f]{32}|GEOID-BR-[A-Z]{2}-[0-9A-Fa-f]{16}/g);
  if (carMatches && carMatches.length > 0) {
    return Array.from(new Set(carMatches)).slice(0, 200);
  }
  return Array.from(
    new Set(
      raw
        .split(/[\n,;\t]+/)
        .map((s) => s.trim())
        .filter((s) => s && !/^cod_?imovel$/i.test(s) && !/^car$/i.test(s))
    )
  ).slice(0, 200);
}

function batchEntryVerdict(entry) {
  const p = entry.property || {};
  const sem = entry.semaphore_4_normas || {};
  const statusImovel = String(p.status_imovel || p.ind_status || "").trim().toUpperCase();
  const asvStatus = entry.asv_reconciliation_status || sem.cmn_5303_2026?.openasv_status || "nao_avaliado";
  const hasFederalAsv = asvStatus === "asv_federal_publicada" || asvStatus === "sobreposicao_parcial_revisao_humana";
  const cmn5193Mat = sem.cmn_5193_2024?.material_impediments || [];
  const hardImpediments = cmn5193Mat.filter((k) => k !== "prodes_2019" && k !== "prodes_2021");
  const hasProdesMat = cmn5193Mat.includes("prodes_2019") || sem.eudr_2025_2650?.semaphore === "vermelho";
  const overlapPct = Number(p.overlap_pct ?? entry.overlap_pct ?? 0);
  const overlapCount = p.overlap_count ?? entry.overlap_count;

  if (hardImpediments.length > 0 || statusImovel === "CA" || statusImovel === "SU" || (hasProdesMat && !hasFederalAsv)) {
    return {
      level: "block",
      verdictLevel: "danger",
      sevCls: "sev-vermelho",
      pillCls: "pill-block",
      pillText: "Impedimento encontrado",
      desc: "Sobreposição relevante com embargo, área protegida ou desmatamento recente.",
    };
  }
  if (
    (hasProdesMat && hasFederalAsv) ||
    sem.cmn_5193_2024?.semaphore === "amarelo" ||
    sem.cmn_5303_2026?.semaphore === "amarelo" ||
    sem.eudr_2025_2650?.semaphore === "amarelo" ||
    statusImovel === "PE"
  ) {
    return {
      level: "warn",
      verdictLevel: "warn",
      sevCls: "sev-amarelo",
      pillCls: "pill-warn",
      pillText: "Requer conferência",
      desc: hasFederalAsv
        ? "Alerta de desmatamento com autorização federal (SINAFLOR) para conferência documental."
        : "Alerta de borda ou pendência cadastral para revisar.",
    };
  }
  if (Number.isFinite(overlapPct) && overlapPct >= HIGH_CAR_OVERLAP_PCT) {
    const pctLabel = formatOverlapPct(overlapPct);
    const neighborLabel = formatNeighborLabel(overlapCount);
    return {
      level: "warn",
      verdictLevel: "warn",
      sevCls: "sev-amarelo",
      pillCls: "pill-warn",
      pillText: "Atenção cadastral",
      desc: `Limpo nas 7 bases federais, mas há sobreposição de ${pctLabel} com ${neighborLabel} no CAR — requer conferência ou retificação cadastral.`,
      extraAction: `Conferir divisa e retificar a sobreposição de ${pctLabel} com ${neighborLabel} no SICAR/CAR estadual.`,
    };
  }
  return {
    level: "ok",
    verdictLevel: "ok",
    sevCls: "sev-verde",
    pillCls: "pill-ok",
    pillText: "Apto na pré-triagem",
    desc: "Nenhum embargo, área protegida ou desmatamento recente nas 7 bases federais.",
  };
}

async function runDossierBatch() {
  const codesEl = document.getElementById("esg-codes");
  const raw = codesEl ? codesEl.value.trim() : "";
  const codes = parseCodesInput(raw);
  if (!codes.length) return;

  const refDateEl = document.getElementById("dossier-ref-date");
  const refDate = refDateEl && refDateEl.value ? refDateEl.value : "2027-06-10";
  const badgeEl = document.getElementById("esg-latency-badge");
  const exportBar = document.getElementById("dossier-export-bar");
  const outEl = document.getElementById("esg-result");

  if (badgeEl) badgeEl.textContent = `Analisando ${codes.length} imóveis...`;

  try {
    const resp = await fetch("/api/v1/dossier", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ codes, reference_date: refDate }),
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      if (badgeEl) badgeEl.textContent = "";
      if (exportBar) exportBar.classList.add("hidden");
      if (outEl) {
        outEl.innerHTML = `<div class="list-row">${escapeHtml(err.detail || "Nenhum imóvel encontrado para os códigos informados.")}</div>`;
      }
      return;
    }
    const dossier = await resp.json();
    lastDossierJson = dossier;
    const items = dossier.items || [];
    lastDossierCodes = items.map((it) => it.property?.cod_imovel).filter(Boolean);

    let countOk = 0;
    let countWarn = 0;
    let countBlock = 0;

    const cardsHtml = items
      .map((entry) => {
        const p = entry.property || {};
        const sem = entry.semaphore_4_normas || {};
        const bv = sem.bonus_verde_af || {};
        const v = batchEntryVerdict(entry);
        if (v.level === "ok") countOk += 1;
        else if (v.level === "warn") countWarn += 1;
        else countBlock += 1;

        const asvKey = entry.asv_reconciliation_status || sem.cmn_5303_2026?.openasv_status || "nao_avaliado";
        const asvLabel = ASV_RECON_LABELS[asvKey] || asvKey;

        const bvRibbon = bv.eligible
          ? `<div class="bonus-verde-ribbon">
              <span>Elegível ao Bônus Verde (≤ 4 MF)</span>
              <small>Triagem inicial · não substitui análise estadual</small>
            </div>`
          : "";

        const routes = entry.unlocking_routes || [];
        const batchActions = [];
        if (v.extraAction) batchActions.push(v.extraAction);
        routes.forEach((r) => {
          if (r && r.action) batchActions.push(r.action);
        });
        const showRoutes = v.level !== "ok" && batchActions.length > 0;
        const routesHtml = showRoutes
          ? `<div class="next-steps-box">
              <h4>O que fazer agora</h4>
              <ul>${batchActions.slice(0, 2).map((txt) => `<li>${escapeHtml(txt)}</li>`).join("")}</ul>
            </div>`
          : "";

        const activeHits = (entry.layer_breakdown || []).filter((l) => l.status === "intersecao");
        const hitsHtml = activeHits.length
          ? `<div class="batch-hits-list">
              ${activeHits
                .map((l) => {
                  const isAsvLayer = l.layer === "openasv_sinaflor";
                  const cls = isAsvLayer
                    ? "is-neutral"
                    : l.classification === "alerta_borda_revisao"
                      ? "is-warn"
                      : "";
                  const areaFmt = isAsvLayer
                    ? formatOverlapArea(l.area_ha, null, true)
                    : formatOverlapArea(l.area_ha, l.pct, true);
                  return `<span class="batch-hit-pill ${cls}">${escapeHtml(l.label)}: ${escapeHtml(areaFmt)}</span>`;
                })
                .join("")}
            </div>`
          : "";

        const propAreaTxt = Number(p.area_ha) > 0 && Number(p.area_ha) < 0.05
          ? formatOverlapArea(p.area_ha)
          : `${fmtNum(p.area_ha, 1)} ha`;

        const htmlUrl = `/api/v1/dossier/${encodeURIComponent(p.cod_imovel)}/html?reference_date=${encodeURIComponent(refDate)}`;

        return `
          <article class="dossier-card ${v.sevCls}">
            <div class="esg-item-top">
              <div>
                <div class="esg-item-loc">${escapeHtml(p.municipio)} · ${escapeHtml(p.uf)} <span class="mono muted-sm">(${escapeHtml(propAreaTxt)} · ${fmtNum(p.m_fiscal, 2)} MF)</span></div>
                <div class="esg-item-verdict mono">${escapeHtml(p.cod_imovel)}</div>
              </div>
              <span class="pill ${v.pillCls}">${escapeHtml(v.pillText)}</span>
            </div>

            <p class="esg-item-reason">${escapeHtml(v.desc)}</p>
            ${hitsHtml}
            ${bvRibbon}
            ${asvKey !== "nao_aplicavel" && asvKey !== "nao_avaliado" ? `<div class="asv-neutral-box"><strong>SINAFLOR:</strong> ${escapeHtml(asvLabel)}</div>` : ""}
            ${routesHtml}

            <details class="norm-disclosure">
              <summary>Ver detalhamento por norma (CMN 5.193, 5.267, 5.303, EUDR)</summary>
              <div>${renderFiveNormGrid(sem, false)}</div>
            </details>

            <div class="esg-item-foot">
              <div class="esg-item-meta">${STATUS_LABELS[p.status_imovel] || escapeHtml(p.status_imovel)} · ${TIPO_LABELS[p.tipo_imovel] || escapeHtml(p.tipo_imovel)}</div>
              <div class="esg-item-actions">
                <a class="btn-map-jump" href="${htmlUrl}" target="_blank" rel="noopener noreferrer">Dossiê PDF/HTML</a>
                <button type="button" class="btn-map-jump" onclick="downloadTracesNtForCodes(['${escapeHtml(p.cod_imovel)}'], 'area_eudr_${escapeHtml(p.cod_imovel)}.geojson')">Exportar área</button>
                <button type="button" class="btn-map-jump" onclick="focusProperty('${escapeHtml(p.cod_imovel)}')">Ver no mapa →</button>
              </div>
            </div>
          </article>`;
      })
      .join("");

    const summaryEl = document.getElementById("dossier-summary-text");
    if (summaryEl) {
      summaryEl.textContent = `${items.length} imóveis analisados · ${countOk} aptos · ${countWarn} em conferência · ${countBlock} com impedimento`;
    }
    const shaEl = document.getElementById("dossier-sha256");
    if (shaEl) shaEl.textContent = dossier.dossier_sha256;
    if (exportBar) exportBar.classList.remove("hidden");
    if (badgeEl) badgeEl.textContent = "";
    if (outEl) outEl.innerHTML = cardsHtml;
  } catch (_) {
    if (badgeEl) badgeEl.textContent = "Não foi possível analisar a carteira agora. Tente novamente.";
  }
}

window.downloadTracesNtForCodes = downloadTracesNtForCodes;

async function runEsgBatch() {
  const raw = document.getElementById("esg-codes").value.trim();
  const codes = parseCodesInput(raw);
  if (!codes.length) return;

  const exportBar = document.getElementById("dossier-export-bar");
  if (exportBar) exportBar.classList.add("hidden");

  const resp = await fetch("/api/v1/esg-check/batch", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ codes }),
  });
  const d = await resp.json();
  const badgeEl = document.getElementById("esg-latency-badge");
  if (badgeEl) badgeEl.textContent = `Triagem cadastral legada: ${d.found} imóveis consultados.`;

  const byCode = Object.fromEntries(d.results.map((r) => [r.cod_imovel, r]));
  const ordered = codes.map((c) => byCode[c]).filter(Boolean);
  const items = ordered.length ? ordered : d.results;

  document.getElementById("esg-result").innerHTML = items
    .map(
      (r) => `
      <article class="esg-item g-${escapeHtml(r.esg_grade)}">
        <div class="esg-item-top">
          <div>
            <div class="esg-item-loc">${escapeHtml(r.municipio)} · ${escapeHtml(r.uf)} <span class="mono muted-sm">(${fmtNum(r.area, 1)} ha)</span></div>
            <div class="esg-item-verdict">${escapeHtml(SCREENING_LABELS[r.esg_grade] || "Sem classificação")}</div>
          </div>
          <span class="pill pill-${escapeHtml(r.esg_grade)}">Nota ${escapeHtml(r.esg_grade)}</span>
        </div>
        <p class="esg-item-reason">${escapeHtml(r.esg_reason)}</p>
        <div class="esg-item-foot">
          <div class="esg-item-meta mono">GeoID: ${escapeHtml(r.geoid)}</div>
          <div class="esg-item-actions">
            <button type="button" class="btn-map-jump" onclick="focusProperty('${escapeHtml(r.cod_imovel)}')">Ver no mapa →</button>
          </div>
        </div>
      </article>`
    )
    .join("");
}

/* ============================================================================
   VIEW 3: PANORAMA DO CAR (WITH LOADING SKELETON + NATIONAL CHARTS)
   ============================================================================ */
function renderIntelligenceSection(d) {
  if (!d) return;
  const esgCanvas = document.getElementById("chart-esg");
  if (esgCanvas && typeof Chart !== "undefined") {
    if (charts.esg) charts.esg.destroy();
    charts.esg = new Chart(esgCanvas, {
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
  }

  const clusterEl = document.getElementById("cluster-bars");
  if (clusterEl && Array.isArray(d.clusters)) {
    const totalC = d.clusters.reduce((s, c) => s + c.count, 0) || 1;
    clusterEl.innerHTML = d.clusters
      .map((c, idx) => {
        const pct = ((c.count / totalC) * 100).toFixed(1);
        const col = clusterBarColor(c, idx);
        return `
          <div class="cluster-row">
            <div class="cluster-head">
              <span>${escapeHtml(c.name)}</span>
              <span class="mono">${fmtInt(c.count)} (${pct.replace(".", ",")}%)</span>
            </div>
            <div class="cluster-track"><div class="cluster-fill" style="width:${pct}%;background:${col}"></div></div>
            <div class="cluster-meta">Área média ${fmtNum(c.avg_area_ha, 1)} ha · Sobreposição ${fmtNum(c.avg_overlap_pct, 1)}% · Qualidade ${fmtNum(c.avg_iso19157, 1)}/100</div>
          </div>`;
      })
      .join("");
  }

  const overlapsEl = document.getElementById("overlaps-tbody");
  if (overlapsEl && Array.isArray(d.top_overlaps)) {
    overlapsEl.innerHTML = d.top_overlaps
      .slice(0, 10)
      .map(
        (o) => `
        <tr onclick="focusProperty('${escapeHtml(o.cod_imovel)}')">
          <td><strong>${escapeHtml(o.municipio)} · ${escapeHtml(o.uf)}</strong><br/><span class="mono muted-sm">${escapeHtml(o.cod_imovel)}</span></td>
          <td class="mono muted-sm">${escapeHtml(o.geoid)}</td>
          <td class="num">${fmtNum(o.area, 1)}</td>
          <td class="num">${o.overlap_count}</td>
          <td class="num"><strong style="color:#b91c1c">${fmtNum(o.overlap_pct, 1)}%</strong></td>
          <td><span class="pill pill-${escapeHtml(o.esg_grade)}">Nota ${escapeHtml(o.esg_grade)}</span></td>
        </tr>`
      )
      .join("");
  }
}

async function loadBottlenecksView() {
  const loadingEl = document.getElementById("tl-loading");
  const contentEl = document.getElementById("tl-content");
  if (loadingEl) loadingEl.classList.remove("hidden");
  if (contentEl) contentEl.classList.add("hidden");

  const ufEl = document.getElementById("tl-uf");
  const uf = ufEl ? ufEl.value : "";

  try {
    const timelinePromise = fetch(`/api/v1/timeline${uf ? `?uf=${encodeURIComponent(uf)}` : ""}`).then((r) => r.json());
    const intelPromise = intelligenceCache
      ? Promise.resolve(intelligenceCache)
      : fetch("/api/v1/intelligence").then((r) => r.json()).then((res) => { intelligenceCache = res; return res; });

    const [d, intel] = await Promise.all([timelinePromise, intelPromise]);

    if (loadingEl) loadingEl.classList.add("hidden");
    if (contentEl) contentEl.classList.remove("hidden");

    const k = d.kpis;
    document.getElementById("tl-kpis").innerHTML = `
      <div class="metric-card"><div class="m-lbl">Imóveis cadastrados</div><div class="m-val">${fmtInt(k.total_imoveis)}</div><div class="m-sub">${fmtNum(k.area_total_ha, 0)} hectares declarados</div></div>
      <div class="metric-card accent-green"><div class="m-lbl">Pequenos imóveis (≤ 4 MF)</div><div class="m-val">${fmtNum(k.iru_ate_4_mf_pct, 1)}%</div><div class="m-sub">${fmtInt(k.iru_ate_4_mf)} de ${fmtInt(k.total_iru)} imóveis rurais</div></div>
      <div class="metric-card"><div class="m-lbl">Aguardando análise</div><div class="m-val">${fmtInt(k.awaiting_analysis)}</div><div class="m-sub">Na fila estadual do CAR</div></div>
      <div class="metric-card accent-crimson"><div class="m-lbl">Com sobreposição</div><div class="m-val">${fmtInt(k.with_overlap)}</div><div class="m-sub">${fmtInt(k.critical_overlap)} sobreposições críticas (≥ 25%)</div></div>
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
            labels: { usePointStyle: true, pointStyle: "circle", boxWidth: 8, padding: 16, color: "#3C4D45", font: { family: "DM Sans", size: 12, weight: 600 } },
          },
        },
        scales: {
          x: { grid: { display: false }, border: { color: "#E0E5E1" }, ticks: { color: "#64756D", font: { family: "JetBrains Mono", size: 11 } } },
          y: { grid: { color: "#E8EDE9" }, border: { display: false }, ticks: { color: "#64756D", font: { family: "JetBrains Mono", size: 11 }, callback: (v) => fmtAxisTick(v) } },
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
          x: { grid: { color: "#E8EDE9" }, border: { display: false }, ticks: { color: "#64756D", font: { family: "JetBrains Mono", size: 11 }, maxRotation: 0, callback: (v) => fmtAxisTick(v) } },
          y: { grid: { display: false }, border: { color: "#E0E5E1" }, ticks: { color: "#3C4D45", font: { family: "DM Sans", size: 11.5, weight: 600 } } },
        },
      },
    });

    document.getElementById("tl-size-tbody").innerHTML = d.bottlenecks_by_size
      .map(
        (r) => `<tr><td><strong>${escapeHtml(r.porte)}</strong></td><td class="num">${fmtInt(r.total)}</td><td class="num">${fmtInt(r.aguardando_analise)}</td><td class="num">${fmtInt(r.com_sobreposicao)}</td><td class="num">${fmtNum(r.anos_sem_atualizacao, 1)} anos</td></tr>`
      )
      .join("");

    document.getElementById("tl-muni-tbody").innerHTML = d.top_municipios
      .slice(0, 10)
      .map(
        (r) => `<tr><td><strong>${escapeHtml(r.municipio)}</strong> (${escapeHtml(r.uf)})</td><td class="num">${fmtInt(r.total)}</td><td class="num">${fmtInt(r.aguardando)}</td><td class="num">${fmtInt(r.sobreposicoes)}</td><td class="num">${r.avg_iso19157}/100</td></tr>`
      )
      .join("");

    renderIntelligenceSection(intel);
  } catch (_) {
    if (loadingEl) {
      loadingEl.innerHTML = `<div class="list-row">Não foi possível carregar o panorama nacional agora. Tente novamente.</div>`;
    }
  }
}

/* ============================================================================
   VIEW 4: SOBRE E DADOS ABERTOS (METHODOLOGY, CLI, COLOMBIA DPG, BENCHMARKS)
   ============================================================================ */
function selectRuleTab(idx) {
  const rule = loadedRulesList[idx];
  if (!rule) return;
  document.querySelectorAll(".rule-tab-btn").forEach((b, i) => {
    const active = i === idx;
    b.classList.toggle("active", active);
    if (b.setAttribute) b.setAttribute("aria-selected", active ? "true" : "false");
  });
  const bar = document.getElementById("rule-meta-bar");
  const viewer = document.getElementById("rule-yaml-viewer");
  if (bar) bar.textContent = `${rule.rule_id} · v${rule.version} · Jurisdição: ${rule.jurisdiction} · Corte: ${rule.cutoff_date} · SHA-256: ${rule.sha256}`;
  if (viewer) viewer.textContent = rule.yaml_content;
}

function renderLocalBenchmark(report) {
  const cards = document.getElementById("bench-cards");
  const meta = document.getElementById("bench-meta");
  if (!cards || !meta) return;
  if (report?.schema_version !== 2 || report.kind !== "local_same_snapshot" ||
      report.status !== "measured" || !report.concurrency?.verified_equal) {
    cards.innerHTML = "";
    meta.textContent = "Nenhum relatório local validado disponível.";
    return;
  }
  const scenarioNames = {
    analytical_mg: "Recorte analítico · MG",
    spatial_mt: report.assessment_bundle ? "Ponto em polígono + sidecar · MT" : "Ponto em polígono · MT",
    batch_50: "Lote cadastral · 50 imóveis / 3 UFs",
  };
  meta.textContent =
    `Medição local de ${new Date(report.generated_at).toLocaleString("pt-BR")} · revisão ${report.revision.git_head.slice(0, 12)} · ${fmtInt(report.runtime.repeats)} repetições · conferido contra SQL direto.`;
  cards.innerHTML = report.scenarios
    .filter((x) => Object.hasOwn(scenarioNames, x.id) && x.verified_equal)
    .map((x) => `
      <article class="bench-card">
        <h4>${scenarioNames[x.id]}</h4>
        <p style="margin:0"><strong>${fmtInt(x.returned)}</strong> registros · ${fmtBytes(x.canonical_json_bytes)}</p>
        <div class="bench-bar-row"><div class="bar-lbl"><span>SQL direto (mediana)</span><span class="mono">${fmtNum(x.direct_sql.median_ms, 2)} ms</span></div></div>
        <div class="bench-bar-row"><div class="bar-lbl"><span>Claraterra sem cache (mediana)</span><span class="mono">${fmtNum(x.engine_cold.median_ms, 2)} ms</span></div></div>
      </article>`)
    .join("");
}

async function runLiveBenchmarkNow() {
  const el = document.getElementById("live-bench-result");
  const button = document.getElementById("btn-live-bench");
  if (!el || !button) return;
  el.classList.remove("hidden");
  el.textContent = "Medindo consulta real em MG...";
  button.disabled = true;
  const started = performance.now();
  try {
    const response = await fetch(
      "/api/v1/imoveis?uf=MG&cod_municipio_ibge=3101607&status_imovel=AT&max_mf=4&limit=100",
      { cache: "no-store" }
    );
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const body = await response.arrayBuffer();
    const { returned, telemetry } = JSON.parse(new TextDecoder().decode(body));
    if (!(returned > 0)) throw new Error("Recorte vazio");
    const elapsed = performance.now() - started;
    const cache = telemetry?.cache_hit === true ? "cache aquecido" : "consulta direta";
    el.textContent = `MG: ${fmtInt(returned)} imóveis retornados em ${fmtNum(elapsed, 1)} ms (${fmtBytes(body.byteLength)}, ${cache}).`;
  } catch {
    el.textContent = "Não foi possível medir a consulta de MG nesta instalação.";
  } finally {
    button.disabled = false;
  }
}

function ensureDpgMap() {
  if (dpgMap || typeof maplibregl === "undefined") return;
  dpgMapLoaded = false;
  dpgMap = new maplibregl.Map({
    container: "dpg-map",
    style: buildBaseMapStyle(false, "&copy; OpenStreetMap | ANT &amp; PNN Colombia (CC BY-SA 4.0)"),
    center: [-73.5, 2.5],
    zoom: 5,
    minZoom: 3,
    maxZoom: 17,
  });
  dpgMap.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
  dpgHoverPopup = new maplibregl.Popup({
    closeButton: false,
    closeOnClick: false,
    className: "claraterra-popup",
    offset: 12,
  });

  dpgMap.on("load", () => {
    dpgMapLoaded = true;
    dpgMap.addSource("dpg-parcels", {
      type: "geojson",
      data: dpgPendingFeatureCollection || emptyFeatureCollection(),
    });
    dpgMap.addLayer({
      id: "dpg-parcels-fill",
      type: "fill",
      source: "dpg-parcels",
      paint: {
        "fill-color": ["coalesce", ["get", "_color"], "#166534"],
        "fill-opacity": 0.36,
      },
    });
    dpgMap.addLayer({
      id: "dpg-parcels-line",
      type: "line",
      source: "dpg-parcels",
      paint: {
        "line-color": ["coalesce", ["get", "_color"], "#166534"],
        "line-width": 1.6,
      },
    });

    dpgMap.on("mousemove", "dpg-parcels-fill", (e) => {
      const f = e.features && e.features[0];
      if (!f) return;
      dpgMap.getCanvas().style.cursor = "pointer";
      const p = f.properties || {};
      dpgHoverPopup
        .setLngLat(e.lngLat)
        .setHTML(
          `<strong>${escapeHtml(p.municipio)} (${escapeHtml(p.departamento)})</strong><br/>
           <span class="mono">${escapeHtml(p.parcel_id)}</span> · ${fmtNum(p.area_ha, 1)} ha<br/>
           RUNAP: <strong>${escapeHtml(p.runap_hits)}</strong> · Resguardos Indígenas: <strong>${escapeHtml(p.indigenous_hits)}</strong>`
        )
        .addTo(dpgMap);
    });
    dpgMap.on("mouseleave", "dpg-parcels-fill", () => {
      dpgMap.getCanvas().style.cursor = "";
      if (dpgHoverPopup) dpgHoverPopup.remove();
    });

    if (dpgPendingFeatureCollection && dpgPendingFeatureCollection.features.length > 0) {
      const bbox = computeGeoJsonBbox(dpgPendingFeatureCollection.features);
      if (bbox) {
        dpgMap.fitBounds([[bbox[0], bbox[1]], [bbox[2], bbox[3]]], { padding: 28, maxZoom: 11, duration: 500 });
      }
    }
  });
}

async function loadColombiaParcels(deptoOverride = null) {
  const selectEl = document.getElementById("dpg-depto-select");
  const depto = deptoOverride !== null ? deptoOverride : (selectEl ? selectEl.value : "Amazonas");
  const metaEl = document.getElementById("dpg-map-meta");
  const latEl = document.getElementById("dpg-query-latency");
  if (metaEl) metaEl.textContent = `Consultando parcelas da Colômbia (${depto || "todos"}) via DuckDB Spatial...`;

  const params = new URLSearchParams({ limit: "120", simplify: "true" });
  if (depto) params.set("departamento", depto);

  try {
    const resp = await fetch(`/api/v1/dpg/international/parcels?${params.toString()}`);
    if (!resp.ok) throw new Error("Falha ao consultar parcelas da Colômbia.");
    const data = await resp.json();

    if (selectEl && selectEl.options.length <= 1 && Array.isArray(data.departamentos)) {
      const opts = [
        `<option value="">Todos os departamentos (top 120 por área)</option>`,
        ...data.departamentos.map(
          (d) => `<option value="${escapeHtml(d.departamento)}">${escapeHtml(d.departamento)} (${fmtInt(d.count)} UAFs)</option>`
        ),
      ];
      selectEl.innerHTML = opts.join("");
      selectEl.value = depto || "Amazonas";
    }

    if (metaEl) {
      metaEl.textContent = `Exibindo ${fmtInt(data.returned)} de ${fmtInt(data.total_matched)} UAFs (ANT Colômbia) cruzadas ao vivo contra RUNAP e Resguardos Indígenas.`;
    }
    if (latEl) latEl.textContent = `DuckDB Spatial: ${fmtNum(data.latency_ms, 1)} ms`;

    ensureDpgMap();

    const features = (data.items || [])
      .filter((item) => item && item.geometry)
      .map((item) => {
        const isHit = item.screening_status === "sobreposicao_detectada";
        return {
          type: "Feature",
          properties: {
            parcel_id: item.parcel_id,
            municipio: item.municipio,
            departamento: item.departamento,
            area_ha: item.area_ha,
            runap_hits: item.runap_hits,
            indigenous_hits: item.indigenous_hits,
            screening_status: item.screening_status,
            _color: isHit ? "#B91C1C" : "#166534",
          },
          geometry: item.geometry,
        };
      });

    dpgPendingFeatureCollection = { type: "FeatureCollection", features };

    if (dpgMap && dpgMapLoaded && dpgMap.getSource("dpg-parcels")) {
      dpgMap.getSource("dpg-parcels").setData(dpgPendingFeatureCollection);
    }

    setTimeout(() => {
      if (dpgMap && typeof dpgMap.resize === "function") dpgMap.resize();
      const bbox = computeGeoJsonBbox(features);
      if (bbox && dpgMap) {
        dpgMap.fitBounds([[bbox[0], bbox[1]], [bbox[2], bbox[3]]], { padding: 28, maxZoom: 11, duration: 500 });
      }
    }, 100);
  } catch (_) {
    if (metaEl) metaEl.textContent = "Não foi possível carregar o recorte espacial da Colômbia agora.";
  }
}

async function ensureColombiaLoaded() {
  if (dpgMap && typeof dpgMap.resize === "function") setTimeout(() => dpgMap.resize(), 100);
  if (colombiaLoaded) return;
  colombiaLoaded = true;

  try {
    const dpgResp = await fetch("/api/v1/dpg/international");
    const dpg = await dpgResp.json();
    const br = dpg.brazil_comparison || {};
    const co = dpg.colombia_demo || {};
    const coCounts = co.dataset_counts || {};
    const coScreen = co.eudr_screening_summary || {};
    const coSec = ((co.latency_benchmarks_ms?.full_national_crossing_ms || 4152.61) / 1000).toFixed(2).replace(".", ",");

    const compareEl = document.getElementById("dpg-compare-grid");
    if (compareEl) {
      compareEl.innerHTML = `
        <article class="dpg-country-card">
          <div class="dpg-country-head">
            <div>
              <span class="kicker-sm">Brasil</span>
              <h3>SICAR × 7 bases federais</h3>
            </div>
            <span class="pill pill-AT mono">EPSG:6933</span>
          </div>
          <div class="dpg-stats-row">
            <div class="dpg-stat-item"><span>Imóveis CAR</span><strong>${fmtInt(br.total_imoveis || 8453552)}</strong></div>
            <div class="dpg-stat-item"><span>Cobertura</span><strong>${br.ufs_count || 27} UFs</strong></div>
            <div class="dpg-stat-item"><span>Bases federais</span><strong>${br.federal_layers_count || 7}</strong></div>
          </div>
        </article>
        <article class="dpg-country-card is-colombia">
          <div class="dpg-country-head">
            <div>
              <span class="kicker-sm">Colômbia · UN DPGA</span>
              <h3>ANT UAF × RUNAP × Resguardos</h3>
            </div>
            <span class="pill pill-PE mono">${coSec} s total</span>
          </div>
          <div class="dpg-stats-row">
            <div class="dpg-stat-item"><span>UAFs analisadas</span><strong>${fmtInt(coCounts.parcels_analyzed)}</strong></div>
            <div class="dpg-stat-item"><span>Área coberta</span><strong>${fmtNum((coCounts.parcels_total_area_ha || 0) / 1e6, 2)}M ha</strong></div>
            <div class="dpg-stat-item"><span>Elegíveis EUDR</span><strong>${fmtNum(coScreen.elegivel_pct, 1)}%</strong></div>
          </div>
        </article>
      `;
    }

    const dpgaEl = document.getElementById("dpga-indicators-list");
    if (dpgaEl) {
      dpgaEl.innerHTML = (dpg.dpga_indicators || [])
        .map(
          (ind) => `
          <div class="dpga-item">
            <div class="dpga-item-head">
              <span class="dpga-item-title">${escapeHtml(ind.id)}. ${escapeHtml(ind.title)}</span>
              <span class="pill pill-AT">${escapeHtml(ind.status)}</span>
            </div>
            <p>${escapeHtml(ind.evidence)}</p>
          </div>`
        )
        .join("");
    }

    await loadColombiaParcels("Amazonas");
  } catch (_) {}
}

async function loadAboutView(options = {}) {
  if (!aboutCoreLoaded) {
    aboutCoreLoaded = true;
    try {
      const [rulesData, knowledgeData, benchData] = await Promise.all([
        fetch("/api/v1/rules").then((r) => (r.ok ? r.json() : { rules: [] })),
        fetch("/api/v1/knowledge").then((r) => (r.ok ? r.json() : null)),
        fetch("/api/v1/benchmarks", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
      ]);

      loadedRulesList = rulesData.rules || [];
      const countBadge = document.getElementById("rules-count-badge");
      if (countBadge) countBadge.textContent = `${loadedRulesList.length} arquivos YAML`;
      const tabsEl = document.getElementById("rules-tabs");
      if (tabsEl) {
        tabsEl.innerHTML = loadedRulesList
          .map(
            (r, i) =>
              `<button type="button" class="rule-tab-btn" role="tab" data-rule-idx="${i}">${escapeHtml(r.filename)}</button>`
          )
          .join("");
        tabsEl.querySelectorAll(".rule-tab-btn").forEach((btn) => {
          btn.addEventListener("click", () => selectRuleTab(Number(btn.dataset.ruleIdx)));
        });
        selectRuleTab(0);
      }

      if (knowledgeData) {
        const dictEl = document.getElementById("dict-list");
        if (dictEl) {
          dictEl.innerHTML = (knowledgeData.data_dictionary || [])
            .slice(0, 8)
            .map((f) => `<div class="list-row"><code>${escapeHtml(f.field)}</code> — ${escapeHtml(f.description)}<div class="muted-sm" style="margin-top:3px">Privacidade: ${escapeHtml(f.lgpd)}</div></div>`)
            .join("");
        }
        const guidesEl = document.getElementById("guides-box");
        if (guidesEl) {
          guidesEl.innerHTML = (knowledgeData.quick_guides || [])
            .map((g) => `<div class="list-row"><strong>${escapeHtml(g.title)}</strong><pre>${escapeHtml(g.snippet)}</pre></div>`)
            .join("");
        }
        const faqEl = document.getElementById("faq-box");
        if (faqEl) {
          faqEl.innerHTML = (knowledgeData.faq || [])
            .map((f, idx) => `<details ${idx === 0 ? "open" : ""}><summary>${escapeHtml(f.q)}</summary><p>${escapeHtml(f.a)}</p></details>`)
            .join("");
        }
      }

      renderLocalBenchmark(benchData);
    } catch (_) {}
  }

  if (options.section === "colombia") {
    const colDetails = document.getElementById("about-colombia");
    if (colDetails) {
      colDetails.open = true;
      await ensureColombiaLoaded();
      if (typeof colDetails.scrollIntoView === "function") {
        colDetails.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }
  }
}

/* ============================================================================
   DOM READY & EVENT BINDING (COMPATIBLE WITH tests/web_export_dom.cjs)
   ============================================================================ */
window.addEventListener("DOMContentLoaded", () => {
  initMap();

  document.querySelectorAll(".nav-pill").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  const navAboutBtn = document.getElementById("nav-about-btn");
  if (navAboutBtn) navAboutBtn.addEventListener("click", () => switchView("about"));

  const brandHome = document.getElementById("brand-home");
  if (brandHome) {
    brandHome.addEventListener("click", (e) => {
      if (e && e.preventDefault) e.preventDefault();
      switchView("map");
    });
  }

  const footerAbout = document.getElementById("footer-about-link");
  if (footerAbout) {
    footerAbout.addEventListener("click", () => {
      switchView("about");
      if (typeof window.scrollTo === "function") window.scrollTo({ top: 0, behavior: "smooth" });
    });
  }

  const footerColombia = document.getElementById("footer-colombia-link");
  if (footerColombia) {
    footerColombia.addEventListener("click", () => switchView("about", { section: "colombia" }));
  }

  const aboutColombia = document.getElementById("about-colombia");
  if (aboutColombia) {
    aboutColombia.addEventListener("toggle", () => {
      if (aboutColombia.open) ensureColombiaLoaded();
    });
  }

  // Basemap toggle (Mapa | Satélite)
  const baseClean = document.getElementById("base-clean");
  const baseSat = document.getElementById("base-sat");
  if (baseClean) {
    baseClean.addEventListener("click", () => setBasemapMode("clean"));
  }
  if (baseSat) {
    baseSat.addEventListener("click", () => setBasemapMode("sat"));
  }

  // Live official government WMS overlays popover
  const layersBtn = document.getElementById("btn-official-layers");
  const layersPopover = document.getElementById("official-layers-popover");
  const layersWrap = document.getElementById("official-layers-wrap");
  const layersCloseBtn = document.getElementById("btn-close-official-layers");
  const layersClearBtn = document.getElementById("btn-clear-official-layers");
  const layersBackdrop = document.getElementById("official-layers-backdrop");
  const layersSwitchSatBtn = document.getElementById("btn-layers-switch-sat");

  if (layersBtn && layersPopover) {
    layersBtn.addEventListener("click", (ev) => {
      if (ev && ev.stopPropagation) ev.stopPropagation();
      const isHidden =
        layersPopover.classList && typeof layersPopover.classList.contains === "function"
          ? layersPopover.classList.contains("hidden")
          : true;
      setOfficialLayersPopoverOpen(isHidden);
    });
    if (layersCloseBtn) {
      layersCloseBtn.addEventListener("click", (ev) => {
        if (ev && ev.stopPropagation) ev.stopPropagation();
        setOfficialLayersPopoverOpen(false, { restoreFocus: true });
      });
    }
    if (layersBackdrop) {
      layersBackdrop.addEventListener("click", () => setOfficialLayersPopoverOpen(false));
    }
    if (layersClearBtn) {
      layersClearBtn.addEventListener("click", (ev) => {
        if (ev && ev.stopPropagation) ev.stopPropagation();
        Object.keys(OFFICIAL_OVERLAYS).forEach((key) => setOfficialOverlay(key, false));
      });
    }
    if (layersSwitchSatBtn) {
      layersSwitchSatBtn.addEventListener("click", (ev) => {
        if (ev && ev.stopPropagation) ev.stopPropagation();
        setBasemapMode("sat");
      });
    }
    if (typeof document.addEventListener === "function") {
      document.addEventListener("click", (ev) => {
        if (layersWrap && typeof layersWrap.contains === "function" && !layersWrap.contains(ev.target)) {
          setOfficialLayersPopoverOpen(false);
        }
      });
      document.addEventListener("keydown", (ev) => {
        if (
          ev &&
          ev.key === "Escape" &&
          layersPopover.classList &&
          typeof layersPopover.classList.contains === "function" &&
          !layersPopover.classList.contains("hidden")
        ) {
          if (ev.preventDefault) ev.preventDefault();
          setOfficialLayersPopoverOpen(false, { restoreFocus: true });
        }
      });
    }
    if (typeof window.addEventListener === "function") {
      window.addEventListener("resize", clampOfficialLayersPopover);
    }
  }
  syncOfficialLayersBasemapFooter();
  Object.entries(OFFICIAL_OVERLAYS).forEach(([key, cfg]) => {
    const cb = document.getElementById(cfg.checkboxId);
    if (cb) {
      cb.addEventListener("change", () => setOfficialOverlay(key, Boolean(cb.checked)));
    }
  });

  // Unified search (CAR code or natural language)
  const nlForm = document.getElementById("nl-form");
  if (nlForm) {
    nlForm.addEventListener("submit", (e) => {
      if (e && e.preventDefault) e.preventDefault();
      const q = document.getElementById("nl-input").value.trim();
      if (q) runUnifiedSearch(q);
    });
  }

  // 3 discreet real-property examples (open directly on map + Inspector)
  document.querySelectorAll(".example-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const code = EXAMPLE_PROPERTIES[btn.dataset.example];
      if (!code) return;
      document.querySelectorAll(".example-btn").forEach((b) => b.classList.toggle("active", b === btn));
      const nlBanner = document.getElementById("nl-banner");
      if (nlBanner) nlBanner.classList.add("hidden");
      openInspector(code, true);
    });
  });

  // Inspector header copy button
  const headCopyBtn = document.getElementById("btn-copy-car-head");
  if (headCopyBtn) {
    let resetTimer = null;
    headCopyBtn.addEventListener("click", async () => {
      if (!currentInspCode) return;
      const ok = await copyTextToClipboard(currentInspCode);
      if (!ok) return;
      headCopyBtn.classList.add("copied");
      headCopyBtn.textContent = "✓ Copiado";
      if (resetTimer) clearTimeout(resetTimer);
      resetTimer = setTimeout(() => {
        headCopyBtn.classList.remove("copied");
        headCopyBtn.textContent = "Copiar";
      }, 1800);
    });
  }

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
    document.querySelectorAll(".example-btn").forEach((c) => c.classList.remove("active"));
    document.querySelectorAll(".date-pill").forEach((b) => b.classList.remove("active"));
    document.getElementById("nl-banner").classList.add("hidden");
    document.getElementById("nl-input").value = "";
    FILTER_FIELD_IDS.forEach((id) => {
      const field = document.getElementById(id);
      if (!field) return;
      field.value = "";
      delete field.dataset.codMunicipioIbge;
    });
    updateActiveFilterBadge();
    applyGpuVectorFilter(new URLSearchParams());
    clearSelectedPropertyHighlight();
    setInspectorOpen(false);
    loadNationalClusters({ fitBrazil: true });
  });

  const btnBrazil = document.getElementById("btn-brazil-view");
  if (btnBrazil) {
    btnBrazil.addEventListener("click", () => {
      document.getElementById("f-uf").value = "";
      document.getElementById("f-municipio").value = "";
      delete document.getElementById("f-municipio").dataset.codMunicipioIbge;
      updateActiveFilterBadge();
      applyGpuVectorFilter(new URLSearchParams());
      clearSelectedPropertyHighlight();
      setInspectorOpen(false);
      loadNationalClusters({ fitBrazil: true });
    });
  }

  document.getElementById("f-municipio").addEventListener("input", (e) => {
    delete e.target.dataset.codMunicipioIbge;
  });
  document.getElementById("f-uf").addEventListener("change", (e) => {
    delete document.getElementById("f-municipio").dataset.codMunicipioIbge;
    const val = e.target.value.trim();
    document.querySelectorAll(".example-btn").forEach((c) => c.classList.remove("active"));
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
    if (mapIsMapLibre) {
      updateVectorPaintMode();
      if (ufMarkersVisible && lastClusters.length > 0) {
        renderNationalClusters(lastClusters);
      } else if (!pmtilesActive) {
        renderPolygons(lastItems, { fitBounds: false });
      }
      return;
    }
    if (clusterLayer && typeof clusterLayer.getLayers === "function" && clusterLayer.getLayers().length > 0 && lastClusters.length > 0) {
      renderNationalClusters(lastClusters);
    } else {
      renderPolygons(lastItems, { fitBounds: false });
    }
  });
  document.getElementById("btn-close-insp").addEventListener("click", () => {
    setInspectorOpen(false);
    clearSelectedPropertyHighlight();
  });
  const inspBodyEl = document.getElementById("insp-body");
  if (inspBodyEl) {
    inspBodyEl.addEventListener("scroll", () => {
      const inspHeader = document.querySelector("#inspector .insp-header");
      if (inspHeader && inspHeader.classList) {
        inspHeader.classList.toggle("is-scrolled", inspBodyEl.scrollTop > 4);
      }
    }, { passive: true });
  }

  bindExportButtons();

  // Batch portfolio controls
  const btnEsgCheck = document.getElementById("btn-esg-check");
  if (btnEsgCheck) btnEsgCheck.addEventListener("click", runEsgBatch);
  const btnDossierRun = document.getElementById("btn-dossier-run");
  if (btnDossierRun) btnDossierRun.addEventListener("click", runDossierBatch);
  const btnEsgDiverse = document.getElementById("btn-esg-diverse");
  if (btnEsgDiverse) {
    btnEsgDiverse.addEventListener("click", () => {
      document.getElementById("esg-codes").value = DIVERSE_BANK_SAMPLE.join("\n");
      runDossierBatch();
    });
  }

  const csvInput = document.getElementById("dossier-csv-input");
  if (csvInput) {
    csvInput.addEventListener("change", (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        const text = String(reader.result || "");
        const parsed = parseCodesInput(text);
        document.getElementById("esg-codes").value = parsed.join("\n");
        const stEl = document.getElementById("csv-upload-status");
        if (stEl) stEl.textContent = `${file.name}: ${parsed.length} códigos carregados`;
      };
      reader.readAsText(file, "utf-8");
    });
  }

  const btnDlJson = document.getElementById("btn-dl-dossier-json");
  if (btnDlJson) {
    btnDlJson.addEventListener("click", () => {
      if (!lastDossierJson) return;
      const blob = new Blob([JSON.stringify(lastDossierJson, null, 2)], { type: "application/json;charset=utf-8" });
      triggerBlobDownload(blob, "dossie_claraterra.json");
    });
  }

  const btnDlTraces = document.getElementById("btn-dl-dossier-traces");
  if (btnDlTraces) {
    btnDlTraces.addEventListener("click", () => {
      if (!lastDossierCodes.length) return;
      downloadTracesNtForCodes(lastDossierCodes, "areas_carteira_eudr.geojson");
    });
  }

  const cliCmd = "python -m sicar_datahub.cli.claraterra_local --input carteira.csv --mte-csv lista_suja.csv --output-dir ./dossie_local";
  ["btn-copy-cli", "btn-copy-cli-about"].forEach((id) => {
    const btn = document.getElementById(id);
    if (!btn) return;
    btn.addEventListener("click", async () => {
      const ok = await copyTextToClipboard(cliCmd);
      if (!ok) return;
      btn.textContent = "✓ Comando copiado";
      setTimeout(() => { btn.textContent = "Copiar comando offline"; }, 2000);
    });
  });

  const dpgDeptoSelect = document.getElementById("dpg-depto-select");
  if (dpgDeptoSelect) dpgDeptoSelect.addEventListener("change", () => loadColombiaParcels());
  const btnDpgReload = document.getElementById("btn-dpg-reload");
  if (btnDpgReload) btnDpgReload.addEventListener("click", () => loadColombiaParcels());

  const tlUf = document.getElementById("tl-uf");
  if (tlUf) tlUf.addEventListener("change", loadBottlenecksView);
  const btnLiveBench = document.getElementById("btn-live-bench");
  if (btnLiveBench) btnLiveBench.addEventListener("click", runLiveBenchmarkNow);

  updateActiveFilterBadge();
  initNationalMetadata().then(() => {
    if (!activeMapFetchController) loadNationalClusters({ fitBrazil: true });
  });
});
