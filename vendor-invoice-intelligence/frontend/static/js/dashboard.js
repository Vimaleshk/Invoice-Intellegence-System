/* ═══════════════════════════════════════════════
   VendorIQ — Dashboard JS
   ═══════════════════════════════════════════════ */

const API = "";  // Same-origin; change to backend URL if split-deployed
let analysisData = null;
let currentPage  = 1;
let totalPages   = 1;
let charts = {};

/* ─── Panel Navigation ─── */
function showPanel(id) {
  document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach(n => n.classList.remove("active"));
  document.getElementById("panel-" + id).classList.add("active");
  document.querySelector(`[data-panel="${id}"]`).classList.add("active");

  const titles = {
    overview:  ["Overview",   "Vendor Invoice Intelligence Dashboard"],
    invoices:  ["Invoices",   "Browse and filter all invoice records"],
    analytics: ["Analytics",  "Spend analysis and ML model outputs"],
    anomalies: ["Anomalies",  "Flagged invoices requiring review"],
    upload:    ["Upload",     "Ingest new invoice files"],
  };
  const [t, s] = titles[id] || ["—", "—"];
  document.getElementById("pageTitle").textContent = t;
  document.getElementById("pageSub").textContent   = s;

  if (id === "invoices") loadInvoicesTable();
}

/* ─── Loader ─── */
function showLoader(text = "Analyzing…") {
  document.getElementById("loaderText").textContent = text;
  document.getElementById("loaderOverlay").classList.add("active");
}
function hideLoader() {
  document.getElementById("loaderOverlay").classList.remove("active");
}

/* ─── Log (Upload panel) ─── */
function addLog(msg, type = "info") {
  const el   = document.getElementById("logEntries");
  const div  = document.createElement("div");
  div.className = `log-entry ${type}`;
  div.textContent = `[${new Date().toLocaleTimeString()}] ${msg}`;
  el.appendChild(div);
  el.scrollTop = el.scrollHeight;
}

/* ─── Main Data Load ─── */
async function loadData() {
  showLoader("Fetching analysis data…");
  try {
    const res  = await fetch(API + "/analyze");
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || res.statusText);
    }
    analysisData = await res.json();
    renderKPIs(analysisData.summary);
    renderMonthlyChart(analysisData.monthly_totals);
    renderStatusChart(analysisData.status_distribution);
    renderVendorChart(analysisData.vendor_spend);
    renderCategoryChart(analysisData.category_breakdown);
    renderMLCards(analysisData);
    renderAnomalies(analysisData.anomalies);
    document.getElementById("lastUpdated").textContent =
      "Updated " + new Date().toLocaleTimeString();
  } catch (e) {
    console.error(e);
    addLog("Failed to load analysis: " + e.message, "error");
  } finally {
    hideLoader();
  }
}

/* ─── KPIs ─── */
function renderKPIs(s) {
  if (!s) return;
  function setKpi(id, val) {
    const card = document.getElementById("kpi-" + id);
    if (card) card.querySelector(".kpi-value").textContent = val;
  }
  setKpi("invoices",  s.total_invoices?.toLocaleString() ?? "—");
  setKpi("spend",     "$" + formatNum(s.total_spend));
  setKpi("avg",       "$" + formatNum(s.avg_invoice_value));
  setKpi("anomalies", s.anomalies_detected ?? "—");
  setKpi("vendors",   s.unique_vendors ?? "—");
  setKpi("max",       "$" + formatNum(s.max_invoice_value));
}

function formatNum(n) {
  if (!n && n !== 0) return "—";
  if (n >= 1e6) return (n / 1e6).toFixed(2) + "M";
  if (n >= 1e3) return (n / 1e3).toFixed(1) + "K";
  return n.toFixed(2);
}

/* ─── Chart Helpers ─── */
const PALETTE = [
  "#00e5b4","#4d9fff","#ffc336","#ff4d6d",
  "#a78bfa","#34d399","#fb923c","#60a5fa","#f472b6","#94a3b8"
];

function destroyChart(key) {
  if (charts[key]) { charts[key].destroy(); delete charts[key]; }
}

function chartDefaults() {
  return {
    responsive: true,
    maintainAspectRatio: true,
    plugins: {
      legend: { labels: { color: "#7a8099", font: { family: "'DM Mono'" } } },
      tooltip: {
        backgroundColor: "#1a1d24",
        borderColor: "#2e3240",
        borderWidth: 1,
        titleColor: "#e8eaf0",
        bodyColor: "#7a8099",
      }
    },
    scales: {
      x: { ticks: { color: "#4a5068", font: { family: "'DM Mono'", size: 10 } }, grid: { color: "#1a1d24" } },
      y: { ticks: { color: "#4a5068", font: { family: "'DM Mono'", size: 10 } }, grid: { color: "#1a1d24" } },
    }
  };
}

/* ─── Monthly Chart ─── */
function renderMonthlyChart(data) {
  if (!data?.length) return;
  destroyChart("monthly");
  const ctx = document.getElementById("monthlyChart").getContext("2d");
  charts.monthly = new Chart(ctx, {
    type: "line",
    data: {
      labels: data.map(d => d.month),
      datasets: [{
        label: "Total ($)",
        data: data.map(d => d.total_amount),
        borderColor: "#00e5b4",
        backgroundColor: "rgba(0,229,180,0.06)",
        pointBackgroundColor: "#00e5b4",
        tension: 0.4,
        fill: true,
        pointRadius: 4,
      }, {
        label: "Count",
        data: data.map(d => d.invoice_count),
        borderColor: "#4d9fff",
        backgroundColor: "transparent",
        tension: 0.4,
        borderDash: [4, 4],
        pointRadius: 3,
        yAxisID: "y2",
      }]
    },
    options: {
      ...chartDefaults(),
      scales: {
        x: chartDefaults().scales.x,
        y: { ...chartDefaults().scales.y, title: { display: true, text: "USD", color: "#4a5068" } },
        y2: { position: "right", ticks: { color: "#4a5068", font: { size: 10 } }, grid: { display: false } }
      }
    }
  });
}

/* ─── Status Donut ─── */
function renderStatusChart(data) {
  if (!data?.length) return;
  destroyChart("status");
  const ctx = document.getElementById("statusChart").getContext("2d");
  charts.status = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: data.map(d => d.status),
      datasets: [{ data: data.map(d => d.count), backgroundColor: PALETTE, borderWidth: 0 }]
    },
    options: {
      ...chartDefaults(),
      scales: {},
      cutout: "65%",
      plugins: {
        legend: { position: "bottom", labels: { color: "#7a8099", font: { family: "'DM Mono'", size: 11 }, padding: 12 } }
      }
    }
  });
}

/* ─── Vendor Bar ─── */
function renderVendorChart(data) {
  if (!data?.length) return;
  destroyChart("vendor");
  const top = data.slice(0, 10);
  const ctx = document.getElementById("vendorChart").getContext("2d");
  charts.vendor = new Chart(ctx, {
    type: "bar",
    data: {
      labels: top.map(d => d.vendor.length > 18 ? d.vendor.slice(0,18)+"…" : d.vendor),
      datasets: [{
        label: "Total Spend ($)",
        data: top.map(d => d.total_spend),
        backgroundColor: top.map((_, i) => PALETTE[i % PALETTE.length] + "cc"),
        borderColor:     top.map((_, i) => PALETTE[i % PALETTE.length]),
        borderWidth: 1,
        borderRadius: 3,
      }]
    },
    options: {
      ...chartDefaults(),
      indexAxis: "y",
      plugins: { legend: { display: false } }
    }
  });
}

/* ─── Category Pie ─── */
function renderCategoryChart(data) {
  if (!data?.length) return;
  destroyChart("category");
  const ctx = document.getElementById("categoryChart").getContext("2d");
  charts.category = new Chart(ctx, {
    type: "pie",
    data: {
      labels: data.map(d => d.category),
      datasets: [{ data: data.map(d => d.total_amount), backgroundColor: PALETTE, borderWidth: 0 }]
    },
    options: {
      ...chartDefaults(),
      scales: {},
      plugins: {
        legend: { position: "bottom", labels: { color: "#7a8099", font: { family: "'DM Mono'", size: 10 }, padding: 10 } }
      }
    }
  });
}

/* ─── ML Cards ─── */
function renderMLCards(data) {
  const fraud = data.fraud_model;
  const delay = data.delay_model;

  const fraudEl = document.getElementById("mlFraud");
  if (fraud?.model !== "unavailable") {
    fraudEl.querySelector(".ml-body").innerHTML = `
      <div class="ml-stat"><span class="ml-stat-label">Model</span><span class="ml-stat-value">${fraud.model}</span></div>
      <div class="ml-stat"><span class="ml-stat-label">Accuracy</span><span class="ml-stat-value">${((fraud.accuracy||0)*100).toFixed(1)}%</span></div>
      <div class="ml-stat"><span class="ml-stat-label">Fraud Detected</span><span class="ml-stat-value">${fraud.fraud_count ?? "—"}</span></div>
    `;
  } else {
    fraudEl.querySelector(".ml-body").innerHTML = `<span style="color:var(--text-3)">${fraud.reason}</span>`;
  }

  const delayEl = document.getElementById("mlDelay");
  if (delay?.model !== "unavailable") {
    delayEl.querySelector(".ml-body").innerHTML = `
      <div class="ml-stat"><span class="ml-stat-label">Model</span><span class="ml-stat-value">${delay.model}</span></div>
      <div class="ml-stat"><span class="ml-stat-label">RMSE</span><span class="ml-stat-value">${delay.rmse_days} days</span></div>
      <div class="ml-stat"><span class="ml-stat-label">Avg Delay</span><span class="ml-stat-value">${delay.avg_delay_days} days</span></div>
    `;
  } else {
    delayEl.querySelector(".ml-body").innerHTML = `<span style="color:var(--text-3)">${delay.reason}</span>`;
  }
}

/* ─── Anomalies Table ─── */
function renderAnomalies(anomalies) {
  const tbody = document.getElementById("anomalyTableBody");
  const banner = document.getElementById("anomalyBannerText");

  if (!anomalies?.length) {
    tbody.innerHTML = `<tr><td colspan="5" class="empty-row">No anomalies detected.</td></tr>`;
    banner.textContent = "No anomalies detected in current dataset.";
    return;
  }

  banner.textContent = `${anomalies.length} anomal${anomalies.length>1?"ies":"y"} detected — review recommended.`;

  tbody.innerHTML = anomalies.map(a => {
    const score = parseFloat(a.anomaly_score);
    const risk = score > 1.5 ? "HIGH" : score > 1.0 ? "MEDIUM" : "LOW";
    const riskColor = risk === "HIGH" ? "var(--danger)" : risk === "MEDIUM" ? "var(--warn)" : "var(--text-3)";
    return `<tr>
      <td style="color:var(--text)">${a.invoice_id}</td>
      <td>${a.vendor}</td>
      <td style="color:var(--warn)">$${a.total_amount?.toLocaleString(undefined,{minimumFractionDigits:2})}</td>
      <td style="font-family:var(--font-mono)">${score.toFixed(4)}</td>
      <td><span style="color:${riskColor};font-weight:700;font-size:11px;letter-spacing:.05em">${risk}</span></td>
    </tr>`;
  }).join("");
}

/* ─── Invoices Table ─── */
async function loadInvoicesTable(page = 1) {
  currentPage = page;
  const vendor = document.getElementById("vendorFilter")?.value || "";
  const status = document.getElementById("statusFilter")?.value || "";
  try {
    const res  = await fetch(`${API}/analyze/invoices?page=${page}&per_page=25&vendor=${encodeURIComponent(vendor)}&status=${encodeURIComponent(status)}`);
    const data = await res.json();
    renderInvoicesTable(data);
  } catch (e) {
    console.error(e);
    document.getElementById("invoiceTableBody").innerHTML =
      `<tr><td colspan="8" class="empty-row">Error loading invoices</td></tr>`;
  }
}

function filterInvoices() {
  loadInvoicesTable(1);
}

function renderInvoicesTable(data) {
  const tbody = document.getElementById("invoiceTableBody");
  const count = document.getElementById("recordCount");
  if (!data.invoices?.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="empty-row">No invoices found.</td></tr>`;
    count.textContent = "0 records";
    return;
  }
  count.textContent = `${data.total.toLocaleString()} records`;
  totalPages = data.pages;

  tbody.innerHTML = data.invoices.map(inv => {
    const statusClass = "badge-" + (inv.status || "").toLowerCase();
    const flag = inv.is_anomaly
      ? `<span class="badge badge-anomaly">⚠ Anomaly</span>`
      : inv.is_duplicate
      ? `<span class="badge badge-anomaly">Duplicate</span>`
      : `<span class="badge badge-ok">OK</span>`;
    return `<tr>
      <td style="color:var(--text);font-weight:500">${inv.invoice_id ?? "—"}</td>
      <td>${inv.vendor ?? "—"}</td>
      <td>${inv.category ?? "—"}</td>
      <td>${fmtDate(inv.issue_date)}</td>
      <td>${fmtDate(inv.due_date)}</td>
      <td style="color:var(--accent)">$${(inv.total_amount||0).toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</td>
      <td><span class="badge ${statusClass}">${inv.status ?? "—"}</span></td>
      <td>${flag}</td>
    </tr>`;
  }).join("");

  renderPagination(data.page, totalPages);
}

function fmtDate(d) {
  if (!d) return "—";
  try { return new Date(d).toLocaleDateString("en-GB", { day:"2-digit", month:"short", year:"2-digit" }); }
  catch { return d; }
}

function renderPagination(page, pages) {
  const el = document.getElementById("pagination");
  if (pages <= 1) { el.innerHTML = ""; return; }
  let html = "";
  if (page > 1) html += `<button class="page-btn" onclick="loadInvoicesTable(${page-1})">←</button>`;
  for (let p = Math.max(1, page-2); p <= Math.min(pages, page+2); p++) {
    html += `<button class="page-btn ${p===page?"active":""}" onclick="loadInvoicesTable(${p})">${p}</button>`;
  }
  if (page < pages) html += `<button class="page-btn" onclick="loadInvoicesTable(${page+1})">→</button>`;
  el.innerHTML = html;
}

/* ─── File Upload ─── */
async function handleFileSelect(event) {
  const file = event.target.files[0];
  if (!file) return;
  addLog(`Uploading: ${file.name} (${(file.size/1024).toFixed(1)} KB)`, "info");

  const formData = new FormData();
  formData.append("file", file);

  showLoader("Uploading file…");
  try {
    const res  = await fetch(API + "/upload", { method: "POST", body: formData });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);
    addLog(`Upload OK: ${data.filename}`, "success");

    // Auto-extract
    showLoader("Extracting invoice fields…");
    const extRes  = await fetch(API + "/extract", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: data.filename })
    });
    const extData = await extRes.json();
    if (!extRes.ok) throw new Error(extData.error);
    addLog(`Extracted ${extData.records_extracted} records via ${extData.extraction_method}`, "success");
    addLog(`${extData.records_added} new records added to store (${extData.total_in_store} total)`, "info");

    await loadData();
  } catch (e) {
    addLog("Error: " + e.message, "error");
  } finally {
    hideLoader();
  }
}

/* ─── Drag & Drop ─── */
const zone = document.getElementById("uploadZone");
if (zone) {
  zone.addEventListener("dragover", e => { e.preventDefault(); zone.classList.add("drag-over"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("drag-over"));
  zone.addEventListener("drop", e => {
    e.preventDefault();
    zone.classList.remove("drag-over");
    const file = e.dataTransfer.files[0];
    if (file) {
      const inp = document.getElementById("fileInput");
      const dt = new DataTransfer();
      dt.items.add(file);
      inp.files = dt.files;
      handleFileSelect({ target: inp });
    }
  });
}

/* ─── Demo Data ─── */
async function loadDemoData() {
  showLoader("Loading 200 synthetic invoices…");
  addLog("Loading demo dataset…", "info");
  try {
    const res  = await fetch(API + "/extract/demo", { method: "POST" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed");
    addLog(`Demo loaded: ${data.loaded} invoices in store`, "success");
    await loadData();
  } catch (e) {
    addLog("Demo load failed: " + e.message, "error");
  } finally {
    hideLoader();
  }
}

/* ─── Init ─── */
document.addEventListener("DOMContentLoaded", () => {
  loadData();
});
