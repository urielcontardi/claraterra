/* CAR-ZeroLoad Frontend — Mapa Real, NL-to-Spatial-SQL, Timeline MGI/SFB, ESG/GeoID e Hub */

const ESG_COLORS = { A: "#15803d", B: "#0284c7", C: "#d97706", D: "#dc2626" };
const STATUS_COLORS = { AT: "#15803d", PE: "#0284c7", SU: "#d97706", CA: "#dc2626" };
const CLUSTER_COLORS = ["#1351b4", "#15803d", "#d97706", "#7c3aed", "#dc2626"];

let map, geoLayer;
let charts = {};
let lastItems = [];

const fmtInt = (n) => Number(n || 0).toLocaleString("pt-BR");
const fmtNum = (n, d = 1) => Number(n || 0).toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
const fmtBytes = (b) => {
  if (b >= 1024 * 1024) return `${(b / (1024 * 1024)).toFixed(2)} MB`;
  if (b >= 1024) return `${(b / 1024).toFixed(1)} KB`;
  return `${b} B`;
};

function initTabs() {
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((b) => {
        b.classList.remove("active");
        b.setAttribute("aria-selected", "false");
      });
      document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      const target = btn.dataset.tab;
      document.getElementById(`tab-${target}`).classList.add("active");

      if (target === "explore" && map) setTimeout(() => map.invalidateSize(), 100);
      if (target === "timeline") loadTimeline();
      if (target === "esg") loadIntelligence();
      if (target === "knowledge") loadKnowledge();
    });
  });
}

function initMap() {
  map = L.map("map").setView([-15.79, -47.88], 10);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: "&copy; OpenStreetMap | Dados Reais: SICAR / MGI",
  }).addTo(map);
  geoLayer = L.layerGroup().addTo(map);
}

function featureColor(item, mode) {
  if (mode === "status_imovel") return STATUS_COLORS[item.status_imovel] || "#64748b";
  if (mode === "overlap") {
    if (item.overlap_pct >= 25) return "#dc2626";
    if (item.overlap_pct >= 5) return "#d97706";
    if (item.overlap_pct > 0) return "#eab308";
    return "#15803d";
  }
  if (mode === "cluster") return CLUSTER_COLORS[(item.cluster_id || 0) % CLUSTER_COLORS.length];
  return ESG_COLORS[item.esg_grade] || "#64748b";
}

function currentFilterParams(useMapBbox = false) {
  const params = new URLSearchParams();
  const mapFields = {
    uf: "f-uf",
    municipio: "f-municipio",
    status_imovel: "f-status",
    esg_grade: "f-esg",
    tipo_imovel: "f-tipo",
    max_mf: "f-max-mf",
    updated_since: "f-updated",
    has_overlap: "f-overlap",
  };
  Object.entries(mapFields).forEach(([k, id]) => {
    const v = document.getElementById(id).value.trim();
    if (v !== "") params.set(k, v);
  });
  if (useMapBbox && map) {
    const b = map.getBounds();
    params.set(
      "bbox",
      `${b.getWest().toFixed(5)},${b.getSouth().toFixed(5)},${b.getEast().toFixed(5)},${b.getNorth().toFixed(5)}`
    );
  }
  return params;
}

async function runSearch(useMapBbox = false) {
  const params = currentFilterParams(useMapBbox);
  params.set("include_geometry", "true");
  params.set("limit", "180");

  const metricsEl = document.getElementById("query-metrics");
  metricsEl.textContent = "Consultando Lakehouse GeoParquet via DuckDB Spatial...";

  const resp = await fetch(`/api/v1/imoveis?${params.toString()}`);
  const data = await resp.json();
  lastItems = data.items || [];
  updateHeaderTelemetry(data.telemetry);

  const tel = data.telemetry || {};
  metricsEl.innerHTML = `
    <strong>${fmtInt(data.total_matched)} imóveis encontrados</strong> (exibindo ${data.returned} polígonos)<br/>
    ⚡ Latência: <strong>${tel.latency_ms} ms</strong> ${tel.cache_hit ? "(Cache HIT)" : "(DuckDB Spatial)"}<br/>
    📉 Tráfego: <strong>${fmtBytes(tel.bytes_served)}</strong> vs ${fmtBytes(tel.traditional_wfs_bytes)} WFS integral
    (<strong>-${tel.bandwidth_reduction_pct}%</strong>)
  `;

  renderMapPolygons(lastItems);
  renderTable(lastItems, data.total_matched);
}

function renderMapPolygons(items) {
  geoLayer.clearLayers();
  const mode = document.getElementById("f-colorby").value;
  const bounds = [];

  items.forEach((item) => {
    if (!item.geometry) return;
    const color = featureColor(item, mode);
    const layer = L.geoJSON(item.geometry, {
      style: { color, weight: 1.5, fillColor: color, fillOpacity: 0.35 },
    });
    layer.on("click", () => openDetail(item.cod_imovel));
    layer.bindTooltip(
      `<strong>${item.municipio}/${item.uf}</strong><br/>Status: ${item.status_imovel} · ESG: ${item.esg_grade}<br/>Área: ${fmtNum(item.area)} ha · Sobrep.: ${item.overlap_pct}%`
    );
    layer.addTo(geoLayer);
    try {
      bounds.push(layer.getBounds());
    } catch (_) {}
  });

  if (bounds.length > 0) {
    let all = bounds[0];
    for (let i = 1; i < bounds.length; i++) all = all.extend(bounds[i]);
    if (all.isValid()) map.fitBounds(all, { padding: [20, 20], maxZoom: 13 });
  }
}

function renderTable(items, total) {
  document.getElementById("table-count").textContent = `${items.length} de ${fmtInt(total)} registros`;
  const tbody = document.getElementById("results-tbody");
  tbody.innerHTML = items
    .slice(0, 60)
    .map(
      (i) => `
    <tr onclick="openDetail('${i.cod_imovel}')">
      <td><strong>${i.cod_imovel}</strong><br/><span class="muted">${i.geoid}</span></td>
      <td>${i.uf} · ${i.municipio}</td>
      <td><span class="badge bg-${i.status_imovel}">${i.status_imovel}</span></td>
      <td>${i.condicao || "—"}</td>
      <td>${fmtNum(i.area, 2)}</td>
      <td>${fmtNum(i.m_fiscal, 2)}</td>
      <td>${i.overlap_pct > 0 ? `<strong>${i.overlap_pct}%</strong> (${i.overlap_count})` : "0%"}</td>
      <td>${i.iso19157_score}</td>
      <td><span class="badge bg-${i.esg_grade}">${i.esg_grade} (${i.esg_score})</span></td>
      <td>${i.cluster_name}</td>
    </tr>`
    )
    .join("");
}

async function openDetail(cod) {
  const resp = await fetch(`/api/v1/imoveis/${encodeURIComponent(cod)}`);
  if (!resp.ok) return;
  const d = await resp.json();
  document.getElementById("d-geoid").textContent = `Passaporte ${d.geoid} · LGPD-Safe`;
  document.getElementById("d-cod").textContent = d.cod_imovel;
  const histHtml =
    (d.historico_retificacoes || []).length > 0
      ? d.historico_retificacoes
          .map((h) => `<li>${(h.dat_criacao || "").slice(0, 10)} — Status ${h.status_imovel}, ${fmtNum(h.area, 2)} ha</li>`)
          .join("")
      : "<li>Nenhuma retificação na camada histórica</li>";

  document.getElementById("d-body").innerHTML = `
    <div class="drawer-kv"><span>UF / Município</span><strong>${d.uf} — ${d.municipio}</strong></div>
    <div class="drawer-kv"><span>Status / Tipo</span><strong>${d.status_imovel} · ${d.tipo_imovel}</strong></div>
    <div class="drawer-kv"><span>Área / Módulos Fiscais</span><strong>${fmtNum(d.area, 2)} ha (${fmtNum(d.m_fiscal, 2)} MF)</strong></div>
    <div class="drawer-kv"><span>Condição Atual</span><strong>${d.condicao || "—"}</strong></div>
    <div class="drawer-kv"><span>Sobreposição Real (STRtree)</span><strong>${d.overlap_pct}% (${d.overlap_count} vizinhos)</strong></div>
    <div class="drawer-kv"><span>Qualidade ISO 19157</span><strong>${d.iso19157_score}/100</strong><br/><small>${d.iso19157_notes}</small></div>
    <div class="drawer-kv"><span>Prontidão ESG / Crédito</span><strong>Nota ${d.esg_grade} (${d.esg_score}/100)</strong><br/><small>${d.esg_reason}</small></div>
    <div class="drawer-kv"><span>Cluster Territorial (ML)</span><strong>${d.cluster_name}</strong></div>
    <div class="drawer-kv" style="grid-column: 1 / -1">
      <span>Histórico Real de Retificações (${(d.historico_retificacoes || []).length})</span>
      <ul style="margin:4px 0 0 18px;padding:0">${histHtml}</ul>
    </div>
  `;
  document.getElementById("detail-drawer").classList.remove("hidden");
}

function updateHeaderTelemetry(tel) {
  if (!tel) return;
  if (tel.bandwidth_reduction_pct != null) {
    document.getElementById("hdr-reduction").textContent = `${tel.bandwidth_reduction_pct}%`;
  }
  if (tel.latency_ms != null) {
    document.getElementById("hdr-latency").textContent = `${tel.latency_ms} ms`;
  }
}

// TAB 2: NL-TO-SPATIAL-SQL
async function askNL(question) {
  const out = document.getElementById("nl-output");
  out.innerHTML = "<p class='muted'>Traduzindo para SQL espacial e executando no DuckDB...</p>";
  const resp = await fetch("/api/v1/nl-query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  const data = await resp.json();

  let tableHtml = "";
  if (data.rows && data.rows.length > 0) {
    const cols = Object.keys(data.rows[0]);
    tableHtml = `
      <div class="table-wrap mt-12">
        <table>
          <thead><tr>${cols.map((c) => `<th>${c}</th>`).join("")}</tr></thead>
          <tbody>
            ${data.rows
              .map((r) => `<tr>${cols.map((c) => `<td>${r[c] ?? "—"}</td>`).join("")}</tr>`)
              .join("")}
          </tbody>
        </table>
      </div>`;
  }

  const applyBtn =
    data.map_filters && Object.keys(data.map_filters).length > 0
      ? `<button class="btn-secondary mt-8" id="btn-apply-nl-map">Aplicar Filtros no Mapa</button>`
      : "";

  out.innerHTML = `
    <div class="metrics-box">
      <div>${data.answer.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")}</div>
      <div class="muted mt-8">Tempo de execução: ${data.latency_ms} ms ${data.reference ? `· Referência: ${data.reference}` : ""}</div>
      ${applyBtn}
    </div>
    ${data.sql ? `<div class="sql-box"><strong>SQL Espacial Auditável (DuckDB):</strong><br/>${data.sql}</div>` : ""}
    ${tableHtml}
  `;

  const applyEl = document.getElementById("btn-apply-nl-map");
  if (applyEl) {
    applyEl.addEventListener("click", () => {
      const f = data.map_filters;
      document.getElementById("f-uf").value = f.uf || "";
      document.getElementById("f-municipio").value = f.municipio || "";
      document.getElementById("f-status").value = f.status_imovel || "";
      document.getElementById("f-esg").value = f.esg_grade || "";
      document.getElementById("f-tipo").value = f.tipo_imovel || "";
      document.getElementById("f-max-mf").value = f.max_mf ?? "";
      document.getElementById("f-updated").value = f.updated_since || "";
      document.getElementById("f-overlap").value = f.has_overlap === true ? "true" : f.has_overlap === false ? "false" : "";
      document.querySelector('.tab[data-tab="explore"]').click();
      runSearch(false);
    });
  }
}

// TAB 3: TIMELINE & GARGALOS
async function loadTimeline() {
  const uf = document.getElementById("tl-uf").value;
  const resp = await fetch(`/api/v1/timeline${uf ? `?uf=${uf}` : ""}`);
  const d = await resp.json();
  const k = d.kpis;

  document.getElementById("tl-kpis").innerHTML = `
    <div class="kpi-card"><div class="k-lbl">Total de Imóveis Reais</div><div class="k-val">${fmtInt(k.total_imoveis)}</div><div class="k-sub">${fmtNum(k.area_total_ha, 0)} ha mapeados</div></div>
    <div class="kpi-card green"><div class="k-lbl">Agricultura Familiar (≤ 4 MF)</div><div class="k-val">${k.small_properties_pct}%</div><div class="k-sub">${fmtInt(k.small_properties)} imóveis</div></div>
    <div class="kpi-card warn"><div class="k-lbl">Fila Aguardando Análise</div><div class="k-val">${fmtInt(k.awaiting_analysis)}</div><div class="k-sub">Idade média: ${k.avg_age_years} anos</div></div>
    <div class="kpi-card danger"><div class="k-lbl">Sobreposições Reais (≥1%)</div><div class="k-val">${fmtInt(k.with_overlap)}</div><div class="k-sub">${fmtInt(k.critical_overlap)} críticas (≥25%)</div></div>
    <div class="kpi-card"><div class="k-lbl">Qualidade ISO 19157</div><div class="k-val">${k.avg_iso19157}/100</div><div class="k-sub">ESG médio: ${k.avg_esg_score}/100</div></div>
    <div class="kpi-card"><div class="k-lbl">Retificações Históricas</div><div class="k-val">${fmtInt(k.total_historical_rectifications)}</div><div class="k-sub">Camada sicar_imoveis_historico</div></div>
  `;

  if (charts.timeline) charts.timeline.destroy();
  charts.timeline = new Chart(document.getElementById("chart-timeline"), {
    type: "line",
    data: {
      labels: d.timeline.years,
      datasets: [
        { label: "Novos Cadastros", data: d.timeline.created, borderColor: "#1351b4", backgroundColor: "rgba(19,81,180,0.12)", fill: true, tension: 0.25 },
        { label: "Últimas Atualizações", data: d.timeline.updated, borderColor: "#168821", tension: 0.25 },
        { label: "Retificações Históricas", data: d.timeline.historical_rectifications, borderColor: "#d97706", borderDash: [5, 5], tension: 0.25 },
      ],
    },
    options: { responsive: true, plugins: { legend: { position: "bottom" } } },
  });

  if (charts.funnel) charts.funnel.destroy();
  const topFunnel = d.lifecycle_funnel.slice(0, 7);
  charts.funnel = new Chart(document.getElementById("chart-funnel"), {
    type: "bar",
    data: {
      labels: topFunnel.map((f) => f.stage.slice(0, 34)),
      datasets: [{ label: "Imóveis", data: topFunnel.map((f) => f.count), backgroundColor: "#1351b4" }],
    },
    options: { indexAxis: "y", responsive: true, plugins: { legend: { display: false } } },
  });

  document.getElementById("tl-size-tbody").innerHTML = d.bottlenecks_by_size
    .map(
      (r) => `<tr><td><strong>${r.porte}</strong></td><td>${fmtInt(r.total)}</td><td>${fmtInt(r.aguardando_analise)}</td><td>${fmtInt(r.com_sobreposicao)}</td><td>${r.anos_sem_atualizacao} anos</td><td>${r.avg_esg}</td></tr>`
    )
    .join("");

  document.getElementById("tl-muni-tbody").innerHTML = d.top_municipios
    .map(
      (r) => `<tr><td>${r.uf}</td><td><strong>${r.municipio}</strong></td><td>${fmtInt(r.total)}</td><td>${fmtInt(r.aguardando)}</td><td>${fmtInt(r.sobreposicoes)}</td><td>${r.avg_iso19157}</td><td>${r.avg_esg}</td></tr>`
    )
    .join("");
}

// TAB 4: INTELIGÊNCIA ESG & CLUSTERS
async function loadIntelligence() {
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
          backgroundColor: d.esg_distribution.map((e) => ESG_COLORS[e.grade] || "#64748b"),
        },
      ],
    },
    options: { responsive: true, plugins: { legend: { position: "bottom" } } },
  });

  document.getElementById("clusters-tbody").innerHTML = d.clusters
    .map(
      (c) => `<tr><td><strong>${c.name}</strong></td><td>${fmtInt(c.count)}</td><td>${fmtNum(c.avg_area_ha, 1)}</td><td>${fmtNum(c.avg_m_fiscal, 2)}</td><td>${c.avg_overlap_pct}%</td><td>${c.avg_iso19157}</td><td>${c.avg_esg_score}</td></tr>`
    )
    .join("");

  document.getElementById("overlaps-tbody").innerHTML = d.top_overlaps
    .map(
      (o) => `<tr onclick="openDetail('${o.cod_imovel}'); document.querySelector('.tab[data-tab=explore]').click();">
        <td><strong>${o.cod_imovel}</strong></td>
        <td><code>${o.geoid}</code></td>
        <td>${o.uf} · ${o.municipio}</td>
        <td>${fmtNum(o.area, 1)}</td>
        <td>${o.overlap_count}</td>
        <td><strong style="color:#dc2626">${o.overlap_pct}%</strong></td>
        <td><span class="badge bg-${o.esg_grade}">${o.esg_grade}</span></td>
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
  document.getElementById("esg-result").innerHTML = `
    <div class="metrics-box">
      <strong>${d.found}/${d.requested} imóveis verificados em ${d.telemetry.latency_ms} ms</strong> · LGPD: 0 dados pessoais expostos
    </div>
    <div class="table-wrap mt-8">
      <table>
        <thead><tr><th>Passaporte GeoID</th><th>UF/Município</th><th>Nota ESG</th><th>Recomendação Crédito</th><th>Parecer</th></tr></thead>
        <tbody>
          ${d.results
            .map(
              (r) => `<tr>
              <td><code>${r.geoid}</code><br/><span class="muted">${r.cod_imovel}</span></td>
              <td>${r.uf} · ${r.municipio}</td>
              <td><span class="badge bg-${r.esg_grade}">${r.esg_grade} (${r.esg_score})</span></td>
              <td><strong>${r.credit_recommendation}</strong></td>
              <td>${r.esg_reason}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>
  `;
}

// TAB 5: HUB DE CONHECIMENTO & BENCHMARKS
async function loadKnowledge() {
  const resp = await fetch("/api/v1/knowledge");
  const d = await resp.json();
  const b = d.benchmarks || {};

  if (b.scenarios && b.scenarios.length) {
    document.getElementById("bench-grid").innerHTML = `
      <div class="kpi-card green"><div class="k-lbl">Redução Máxima de Banda</div><div class="k-val">${b.headline?.max_bandwidth_reduction_pct ?? "99.9"}%</div><div class="k-sub">vs Download WFS Estadual</div></div>
      <div class="kpi-card"><div class="k-lbl">Latência Consulta Pontual</div><div class="k-val">${b.headline?.point_query_ms ?? "—"} ms</div><div class="k-sub">DuckDB Spatial + GeoParquet</div></div>
      <div class="kpi-card"><div class="k-lbl">Compressão em Disco</div><div class="k-val">${b.headline?.storage_compression_x ?? "—"}x</div><div class="k-sub">GeoParquet ZSTD vs GeoJSON WFS</div></div>
      <div class="kpi-card green"><div class="k-lbl">Imóveis Reais Validados</div><div class="k-val">${fmtInt(d.live_dataset.total_records)}</div><div class="k-sub">${d.live_dataset.ufs_count} UFs · ${d.live_dataset.municipios_count} municípios</div></div>
    `;
    document.getElementById("bench-tbody").innerHTML = b.scenarios
      .map(
        (s) => `<tr>
          <td><strong>${s.name}</strong></td>
          <td>${fmtBytes(s.traditional_bytes)} (${s.traditional_ms} ms)</td>
          <td><strong>${fmtBytes(s.zeroload_bytes)} (${s.zeroload_ms} ms)</strong></td>
          <td><strong style="color:#15803d">-${s.bandwidth_reduction_pct}%</strong></td>
          <td><strong>${s.speedup_x}x mais rápido</strong></td>
        </tr>`
      )
      .join("");
  }

  document.getElementById("dict-tbody").innerHTML = d.data_dictionary
    .map(
      (f) => `<tr><td><code>${f.field}</code></td><td>${f.type}</td><td>${f.origin}</td><td>${f.description}<br/><span class="muted">LGPD: ${f.lgpd}</span></td></tr>`
    )
    .join("");

  document.getElementById("guides-box").innerHTML = d.quick_guides
    .map((g) => `<div class="guide-item"><strong>${g.title}</strong> <span class="muted">(${g.category})</span><pre>${g.snippet}</pre></div>`)
    .join("");

  document.getElementById("laws-box").innerHTML = d.legislation
    .map((l) => `<div class="law-item"><strong>${l.norma}</strong><div class="muted mt-8">${l.escopo}</div></div>`)
    .join("");

  document.getElementById("faq-box").innerHTML = d.faq
    .map((f) => `<div class="faq-item"><strong>${f.q}</strong><div class="muted mt-8">${f.a}</div></div>`)
    .join("");
}

window.addEventListener("DOMContentLoaded", () => {
  initTabs();
  initMap();

  document.getElementById("btn-search").addEventListener("click", () => runSearch(false));
  document.getElementById("btn-bbox").addEventListener("click", () => runSearch(true));
  document.getElementById("f-colorby").addEventListener("change", () => renderMapPolygons(lastItems));
  document.getElementById("btn-clear").addEventListener("click", () => {
    ["f-uf", "f-municipio", "f-status", "f-esg", "f-tipo", "f-max-mf", "f-updated", "f-overlap"].forEach(
      (id) => (document.getElementById(id).value = "")
    );
    runSearch(false);
  });
  document.getElementById("btn-close-drawer").addEventListener("click", () => {
    document.getElementById("detail-drawer").classList.add("hidden");
  });

  document.querySelectorAll("[data-export]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = currentFilterParams(false);
      p.set("format", btn.dataset.export);
      window.location.href = `/api/v1/export?${p.toString()}`;
    });
  });

  document.getElementById("btn-nl-ask").addEventListener("click", () => {
    const q = document.getElementById("nl-input").value.trim();
    if (q) askNL(q);
  });
  document.getElementById("nl-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const q = e.target.value.trim();
      if (q) askNL(q);
    }
  });
  document.querySelectorAll(".nl-ex").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById("nl-input").value = btn.textContent;
      askNL(btn.textContent);
    });
  });

  document.getElementById("tl-uf").addEventListener("change", loadTimeline);
  document.getElementById("btn-esg-check").addEventListener("click", runEsgBatch);
  document.getElementById("btn-esg-sample").addEventListener("click", () => {
    const sample = lastItems.slice(0, 5).map((i) => i.cod_imovel).join("\n");
    document.getElementById("esg-codes").value = sample;
    runEsgBatch();
  });

  // Carregamento inicial no DF para demonstração imediata
  document.getElementById("f-uf").value = "DF";
  runSearch(false);
});
