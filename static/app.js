"use strict";

let map, siteMarker, zoningLayer;

const $ = (id) => document.getElementById(id);

document.addEventListener("DOMContentLoaded", () => {
  $("search-form").addEventListener("submit", (e) => {
    e.preventDefault();
    runScreen($("q").value.trim());
  });
  loadExamples();
  loadMode();
});

function loadMode() {
  fetch("/api/health").then((r) => r.json()).then((d) => {
    const map = { auto: "live data with offline fallback", live: "live NYC data only", offline: "offline sample data" };
    $("mode-note").textContent = "Data mode: " + (map[d.data_mode] || d.data_mode) + ".";
  }).catch(() => {});
}

function loadExamples() {
  fetch("/api/examples").then((r) => r.json()).then((d) => {
    const box = $("example-buttons");
    box.innerHTML = "";
    (d.examples || []).slice(0, 6).forEach((ex) => {
      const chip = document.createElement("span");
      chip.className = "chip";
      chip.textContent = `${titleCase(ex.address)} (${ex.zonedist1})`;
      chip.onclick = () => { $("q").value = ex.bbl; runScreen(ex.bbl); };
      box.appendChild(chip);
    });
  }).catch(() => {});
}

function runScreen(q) {
  if (!q) return;
  setStatus("Screening site…", false);
  $("results").classList.add("hidden");
  $("go").disabled = true;

  fetch("/api/feasibility?q=" + encodeURIComponent(q))
    .then(async (r) => {
      const data = await r.json();
      if (!r.ok) throw new Error(data.error || "Lookup failed.");
      return data;
    })
    .then((data) => { render(data); clearStatus(); })
    .catch((err) => setStatus(err.message, true))
    .finally(() => { $("go").disabled = false; });
}

function render(d) {
  renderBanner(d);
  renderZoning(d);
  renderFeasibility(d);
  renderList("flags-body", d.red_flags);
  renderList("next-body", d.next_considerations);
  $("disclaimer").textContent = d.disclaimer || "";
  $("results").classList.remove("hidden");
  renderMap(d);
}

function sourceTag(src) {
  if (src === "live") return ` <span class="source-tag source-live">live data</span>`;
  if (src === "offline_sample") return ` <span class="source-tag source-offline">offline sample</span>`;
  return "";
}

function renderBanner(d) {
  const b = $("rag-banner");
  b.className = "rag-banner rag-" + d.indicator;
  const labels = { green: "Likely Feasible", yellow: "Feasible — With Constraints", red: "Not As-of-Right Feasible" };
  b.innerHTML =
    `<div class="dot"></div>` +
    `<div><div class="label">${labels[d.indicator] || d.indicator}` +
    sourceTag(d.input.data_source) + `</div>` +
    `<div class="verdict">${escapeHtml(d.verdict)}</div></div>`;
}

function row(k, v, big) {
  return `<div class="k">${k}</div><div class="v${big ? " big" : ""}">${v}</div>`;
}

function renderZoning(d) {
  const z = d.zoning, e = d.existing, i = d.input;
  let html = "";
  html += row("Site", escapeHtml(i.label || i.address || i.bbl || "—"));
  html += row("BBL", i.bbl || "—");
  html += row("Zoning district", z.zonedist1 || "—");
  if (z.overlay1) html += row("Commercial overlay", z.overlay1);
  if (z.special_district) html += row("Special district", escapeHtml(z.special_district));
  html += row("Primary use", escapeHtml(z.use || "—"));
  html += row("Residential FAR", fmt(z.residfar));
  if (z.commfar) html += row("Commercial FAR", fmt(z.commfar));
  if (z.facilfar) html += row("Facility FAR", fmt(z.facilfar));
  html += row("Max height", escapeHtml(z.max_height || "—"));
  html += row("Lot area", num(e.lot_area_sf) + " sf");
  html += row("Existing built FAR", fmt(e.built_far));
  if (z.historic_district) html += row("Historic district", escapeHtml(z.historic_district));
  if (z.landmark) html += row("Landmark", escapeHtml(z.landmark));
  if (z.e_designation) html += row("E-designation", escapeHtml(z.e_designation));
  $("zoning-body").innerHTML = html;
}

function renderFeasibility(d) {
  const f = d.feasibility;
  let html = "";
  html += row("As-of-right residential", f.residential_allowed ? "Allowed" : "Not allowed");
  html += row("Max buildable (ZFA)", num(f.max_buildable_zfa_sf) + " sf", true);
  html += row("Est. units", num(f.est_units), true);
  html += row("Est. net residential", num(f.est_net_residential_sf) + " sf");
  html += row("Unused FAR", fmt(f.unused_far));
  html += row("Unused buildable", num(f.unused_buildable_sf) + " sf");
  $("feasibility-body").innerHTML = html;

  const a = d.assumptions;
  $("assumptions-body").innerHTML =
    `<ul>` +
    `<li>Avg gross floor area per unit: <b>${num(a.avg_gross_sf_per_unit)} sf</b></li>` +
    `<li>Efficiency (gross→net): <b>${a.efficiency_factor}</b></li>` +
    `<li>Lower-density threshold: residential FAR &lt; <b>${a.low_far_threshold}</b></li>` +
    `</ul><p>${escapeHtml(a.notes)}</p>`;
}

function renderList(id, items) {
  $(id).innerHTML = (items || []).map((t) => `<li>${escapeHtml(t)}</li>`).join("");
}

function renderMap(d) {
  const lat = d.map && d.map.latitude, lon = d.map && d.map.longitude;
  if (!map) {
    map = L.map("map");
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19, attribution: "© OpenStreetMap contributors",
    }).addTo(map);
  }
  if (zoningLayer) { map.removeLayer(zoningLayer); zoningLayer = null; }
  if (lat == null || lon == null) {
    map.setView([40.7831, -73.9712], 12); // Manhattan fallback view
    return;
  }
  map.setView([lat, lon], 16);
  if (siteMarker) map.removeLayer(siteMarker);
  siteMarker = L.marker([lat, lon]).addTo(map)
    .bindPopup(`<b>${escapeHtml(d.input.label || d.input.bbl || "Site")}</b><br>${d.zoning.zonedist1 || ""}`)
    .openPopup();

  // Best-effort zoning-district boundary overlay.
  fetch(`/api/zoning_geom?lat=${lat}&lon=${lon}`)
    .then((r) => r.json())
    .then((g) => {
      if (!g.geojson) return;
      zoningLayer = L.geoJSON(g.geojson, {
        style: { color: "#1f4e8c", weight: 2, fillColor: "#2b6cb0", fillOpacity: 0.12 },
      }).addTo(map);
      try { map.fitBounds(zoningLayer.getBounds().pad(0.2)); } catch (_) {}
    })
    .catch(() => {});
}

/* helpers */
function setStatus(msg, isError) {
  const s = $("status");
  s.textContent = msg;
  s.className = "status" + (isError ? " error" : "");
  s.classList.remove("hidden");
}
function clearStatus() { $("status").classList.add("hidden"); }
function num(n) { return (n == null) ? "—" : Math.round(n).toLocaleString("en-US"); }
function fmt(n) { return (n == null) ? "—" : Number(n).toFixed(2); }
function titleCase(s) {
  return (s || "").toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
}
function escapeHtml(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
