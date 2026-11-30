import { $, icon, state } from "./ui.js";
import { wireCharts } from "./charts.js";
import { filterChips, filteredRows, inspect, loadingView, marketPlot, marketTable, marketView, methodView, portfolioResults, portfolioView,
  stressResult, stressView, verifyDetail, verifyPlot, verifyRows, verifyTable, verifyView } from "./views.js";

const names = { market: "Thị trường", portfolio: "Danh mục", stress: "Độ nhạy", verify: "Kiểm chứng", method: "Phương pháp" };
const defaultPositions = [{ symbol: "HPG", shares: 2000000 }, { symbol: "VCB", shares: 300000 },
  { symbol: "FPT", shares: 500000 }, { symbol: "ACB", shares: 1500000 }];
function readPins() {
  try {
    const pins = JSON.parse(localStorage.getItem("liquibook-pins") ?? "[]");
    return new Set(Array.isArray(pins) ? pins.filter(pin => typeof pin === "string") : []);
  } catch { return new Set(); }
}
const s = { view: "market", source: "", market: null, issue: "", symbol: "", detail: null, detailIssue: "", range: 60,
  query: "", marketFilters: new Set(), expanded: new Set(), pins: readPins(), historyMetric: "close_price",
  sort: { key: "symbol", dir: 1 }, session: null, drawerOpen: matchMedia("(min-width: 960px)").matches,
  positions: [], portfolio: null, portfolioIssue: "", portfolioDirty: false, stressMetric: "lvar_pct", stressMultiple: 1,
  verify: null, verifyIssue: "", verifyFilter: "all", verifySymbol: "", verifySeries: null, verifyDetailIssue: "", verifyDate: null,
  verifySettings: { confidence: .95, test_window: 60 },
  settings: { window: 20, participation: .2, confidence: .95, spread: "cs", impact: .5, k: 0 } };
const requests = new Map();
const positionsBySource = new Map();
const settingsKeys = ["participation", "confidence", "spread", "impact", "k"];
const announce = text => { $("announce").textContent = text; };
const normalizeText = text => text.toLocaleLowerCase("vi").normalize("NFD").replace(/\p{M}/gu, "").replaceAll("đ", "d").trim();

function syncDrawer() {
  const drawer = $("detail-drawer");
  if (drawer) drawer.hidden = !s.drawerOpen;
  document.documentElement.classList.toggle("drawer-closed", !s.drawerOpen || !drawer);
  $("inspector-toggle").disabled = !drawer;
  $("inspector-toggle").setAttribute("aria-expanded", String(s.drawerOpen && !!drawer));
  if (drawer) $("inspector-toggle").setAttribute("aria-controls", drawer.id);
  else $("inspector-toggle").removeAttribute("aria-controls");
}

async function request(key, path, extra = {}, payload) {
  requests.get(key)?.abort();
  const ctl = new AbortController();
  requests.set(key, ctl);
  const url = new URL(`/api/${path}`, window.location.origin);
  const params = { ...s.settings, ...extra };
  if (s.source) params.source = s.source;
  for (const [k, v] of Object.entries(params)) url.searchParams.set(k, v);
  try {
    const response = await fetch(url, { signal: ctl.signal, ...(payload === undefined ? {} :
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error ?? "Yêu cầu không thành công.");
    return ctl.signal.aborted ? undefined : data;
  } catch (error) {
    if (!ctl.signal.aborted) throw error;
    return undefined;
  } finally {
    if (requests.get(key) === ctl) requests.delete(key);
  }
}

function view() {
  document.title = `${names[s.view]} · LiquiBook`;
  $("location").textContent = names[s.view];
  for (const a of $("nav").querySelectorAll("a")) {
    if (s.view === a.dataset.view) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  if (s.view === "method") $("view").innerHTML = methodView(s);
  else if (s.issue) {
    $("view").innerHTML = `<h1>${names[s.view]}</h1>` + state("Không tải được dữ liệu", s.issue,
      `<div class="form-actions"><button class="button" data-action="reload">Thử lại</button>
      ${s.source !== "sample" ? '<button class="button primary" data-action="sample">Xem dữ liệu mẫu</button>' : ""}</div>`, "error");
  } else if (!s.market) $("view").innerHTML = loadingView(String(Object.keys(names).indexOf(s.view)+1).padStart(2,"0"),
    s.view === "market" ? "Bàn phân tích thị trường" : names[s.view], s.view === "market");
  else $("view").innerHTML = (s.market.source === "sample" && s.view !== "market" ?
    '<p class="notice">Dữ liệu giả lập: kết quả chỉ dùng để thử phương pháp.</p>' : "") +
     ({ market: marketView, portfolio: portfolioView, stress: stressView, verify: verifyView }[s.view])(s);
  syncDrawer();
}

function resetAnalysis() {
  for (const [key, ctl] of requests) if (key !== "market") ctl.abort();
  Object.assign(s, { detail: null, detailIssue: "", portfolio: null, portfolioIssue: "",
    verify: null, verifyIssue: "", verifySeries: null, verifyDetailIssue: "", session: null, verifyDate: null });
}

function preset(kind) {
  if (kind === "empty") return [];
  if (kind === "concentrated") return [{ symbol: s.symbol, shares: 2000000 }];
  const candidates = new Map(defaultPositions.map(r => [r.symbol, r.shares]));
  return s.market.rows.toSorted((a, b) => Number(candidates.has(b.symbol)) - Number(candidates.has(a.symbol)))
    .slice(0, 4).map(r => ({ symbol: r.symbol, shares: candidates.get(r.symbol) ?? 100000 }));
}

async function loadMarket() {
  resetAnalysis();
  s.market = null;
  s.issue = "";
  view();
  try {
    const data = await request("market", "market");
    if (!data) return;
    s.market = data;
    s.source = data.source;
    $("source").value = s.source;
    s.symbol = data.rows.some(r => r.symbol === s.symbol) ? s.symbol
      : data.rows.some(r => r.symbol === "HPG") ? "HPG" : data.rows[0]?.symbol ?? "";
    for (const group of $("source").querySelectorAll("optgroup")) group.disabled = !data.hasSsi;
    if (positionsBySource.has(data.source)) s.positions = positionsBySource.get(data.source);
    else {
      s.positions = preset("balanced");
      positionsBySource.set(data.source, s.positions);
    }
    s.portfolioDirty = false;
    view();
    announce(`Đã tải ${data.rows.length} mã.`);
    refreshViewData();
  } catch (error) {
    s.issue = error.message;
    view();
    announce("Không tải được dữ liệu.");
  }
}

function updateDetail() {
  if ($("market-chart")) $("market-chart").innerHTML = marketPlot(s);
  if ($("inspection")) $("inspection").innerHTML = inspect(s);
  if ($("stress-results")) $("stress-results").innerHTML = stressResult(s);
}

async function loadDetail() {
  if (!s.symbol) return;
  s.detail = null;
  s.detailIssue = "";
  updateDetail();
  try {
    const data = await request("detail", "symbol", { symbol: s.symbol });
    if (!data) return;
    s.detail = data;
  } catch (error) { s.detailIssue = error.message; }
  updateDetail();
}

function updatePortfolio() {
  if ($("portfolio-results")) $("portfolio-results").innerHTML = portfolioResults(s);
}

async function loadPortfolio() {
  s.portfolioDirty = false;
  s.portfolio = null;
  s.portfolioIssue = "";
  updatePortfolio();
  try {
    const data = await request("portfolio", "portfolio", {}, { positions: s.positions });
    if (!data) return;
    s.portfolio = data;
    announce("Đã tính kết quả danh mục.");
  } catch (error) { s.portfolioIssue = error.message; }
  updatePortfolio();
}

async function loadVerify() {
  requests.get("verify-detail")?.abort();
  s.verify = null;
  s.verifyIssue = "";
  s.verifySeries = null;
  s.verifyDetailIssue = "";
  if (s.view === "verify") view();
  try {
    const data = await request("verify", "verify", s.verifySettings);
    if (!data) return;
    s.verify = data;
    const rows = verifyRows(s);
    s.verifySymbol = rows.some(r => r.symbol === s.verifySymbol) ? s.verifySymbol :
      (rows.find(r => r.symbol === s.symbol) ?? rows[0])?.symbol ?? "";
  } catch (error) { s.verifyIssue = error.message; }
  if (s.view === "verify") {
    view();
    if (s.verifySymbol && s.verify) loadVerifyDetail();
  }
}

function updateVerifyDetail() {
  if ($("verify-plot")) $("verify-plot").innerHTML = verifyPlot(s);
  if ($("verify-detail")) $("verify-detail").innerHTML = verifyDetail(s);
}

async function loadVerifyDetail() {
  requests.get("verify-detail")?.abort();
  s.verifySeries = null;
  s.verifyDate = null;
  s.verifyDetailIssue = "";
  updateVerifyDetail();
  if (!s.verifySymbol) return;
  try {
    const data = await request("verify-detail", "verify", { ...s.verifySettings, symbol: s.verifySymbol });
    if (!data) return;
    s.verifySeries = data;
  } catch (error) { s.verifyDetailIssue = error.message; }
  updateVerifyDetail();
}

function selectVerifySymbol(symbol, focus = false) {
  s.verifySymbol = symbol;
  $("verify-table").innerHTML = verifyTable(s);
  if (focus) $("verify-table").querySelector('[aria-pressed="true"]')?.focus({ preventScroll: true });
  loadVerifyDetail();
  if (focus && symbol) { s.drawerOpen = true; syncDrawer(); }
}

function refreshViewData() {
  if (!s.market) return;
  if ((s.view === "market" || s.view === "stress") && !s.detail) loadDetail();
  if (s.view === "portfolio" && !s.portfolio && !s.portfolioDirty) loadPortfolio();
  if (s.view === "verify") {
    if (!s.verify) loadVerify();
    else if (!s.verifySeries && s.verifySymbol) loadVerifyDetail();
  }
}

function changeView(focus) {
  const route = location.hash.slice(1);
  if (route === "main") return;
  s.view = Object.hasOwn(names, route) ? route : "market";
  view();
  if (focus) {
    window.scrollTo(0, 0);
    $("main").focus({ preventScroll: true });
  }
  refreshViewData();
}

function updateMarketTable() {
  const target = $("market-table");
  if (!target) return;
  const scroll = target.querySelector(".table-scroll");
  const offsets = [scroll?.scrollLeft ?? 0, scroll?.scrollTop ?? 0];
  target.innerHTML = marketTable(s);
  target.querySelector(".table-scroll")?.scrollTo(...offsets);
  $("row-count").textContent = `${filteredRows(s).length} / ${s.market.rows.length} mã`;
}

function selectSymbol(symbol) {
  s.drawerOpen = true;
  syncDrawer();
  if (s.symbol === symbol) return;
  s.symbol = symbol;
  s.session = null;
  updateMarketTable();
  document.querySelector("button.symbol-link[aria-pressed=true]")?.focus({ preventScroll: true });
  loadDetail();
  announce(`Đã chọn ${symbol}.`);
}

function exportData(rows, keys, name) {
  if (!rows.length) { announce("Không có dòng để xuất."); return; }
  const quote = v => {
    if (v == null) return "";
    let text = String(v);
    if (typeof v === "string" && /^[=+@\-\t\r]/.test(text)) text = `'${text}`;
    return `"${text.replaceAll('"', '""')}"`;
  };
  const csv = [keys.join(","), ...rows.map(r => keys.map(k => quote(r[k])).join(","))].join("\r\n");
  const url = URL.createObjectURL(new Blob(["\ufeff", csv], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `liquibook-${name}-${s.source}-${s.market.date}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function readPositions(form) {
  const data = new FormData(form);
  s.positions = s.positions.map((_, i) => ({ symbol: data.get(`symbol-${i}`), shares: data.get(`shares-${i}`) }));
  positionsBySource.set(s.source, s.positions);
}

function markPortfolioDraft() {
  requests.get("portfolio")?.abort();
  s.portfolio = null;
  s.portfolioIssue = "";
  s.portfolioDirty = true;
  updatePortfolio();
}

function readSettings(form) {
  const data = new FormData(form);
  const previous = JSON.stringify(s.settings);
  for (const key of settingsKeys) s.settings[key] = data.get(key);
  if (JSON.stringify(s.settings) !== previous) resetAnalysis();
}

$("refresh").innerHTML = icon("refresh");
$("inspector-toggle").innerHTML = icon("drawer");
$("inspector-toggle").addEventListener("click", () => {
  s.drawerOpen = !s.drawerOpen;
  syncDrawer();
  if (s.drawerOpen && matchMedia("(max-width: 959px)").matches) $("detail-drawer")?.querySelector('[data-action="close-drawer"]')?.focus();
});
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && s.drawerOpen && $("detail-drawer")) {
    s.drawerOpen = false; syncDrawer(); $("inspector-toggle").focus();
  }
});
wireCharts($("view"));
$("view").addEventListener("chart-pick", event => {
  const { type, key } = event.detail;
  if (type === "session") {
    s.session = key;
    $("inspection").innerHTML = inspect(s);
    s.drawerOpen = true; syncDrawer();
    announce(`Đã chọn phiên ${key.slice(0,10)}.`);
  } else if (type === "scenario") {
    const restore = document.activeElement === event.target;
    s.stressMultiple = Number(key);
    updateDetail();
    if (restore) $("stress-results").querySelector("svg[data-interactive]")?.focus();
    announce(`Đã chọn quy mô ${key} lần ADV.`);
  } else if (type === "breach") {
    s.verifyDate = key;
    $("verify-detail").innerHTML = verifyDetail(s);
    s.drawerOpen = true; syncDrawer();
    announce(`Đã chọn phiên kiểm định ${key.slice(0,10)}.`);
  }
});
for (const a of $("nav").querySelectorAll("a")) a.querySelector(".nav-icon").innerHTML = icon(a.dataset.view);
$("refresh").addEventListener("click", loadMarket);
$("source").addEventListener("change", e => { s.source = e.target.value; s.query = ""; loadMarket(); });
window.addEventListener("hashchange", () => changeView(true));

$("view").addEventListener("input", e => {
  if (e.target.id === "search") { s.query = e.target.value; updateMarketTable(); }
  if (e.target.closest("#portfolio-form")) {
    readPositions(e.target.form);
    markPortfolioDraft();
  }
  if (e.target.id === "method-search") {
    const text = normalizeText(e.target.value);
    const entries = [...$("view").querySelectorAll(".method-entry")];
    for (const entry of entries) entry.hidden = !normalizeText(entry.textContent).includes(text);
    $("method-empty").hidden = entries.some(entry => !entry.hidden);
  }
});
$("view").addEventListener("change", e => {
  if (e.target.id === "window") { s.settings.window = e.target.value; loadMarket(); }
  else if (e.target.id === "history-metric") {
    s.historyMetric = e.target.value;
    updateDetail();
    $("history-metric")?.focus({ preventScroll: true });
  } else if (e.target.id === "stress-metric" || e.target.id === "stress-multiple") {
    const id = e.target.id;
    if (id === "stress-metric") s.stressMetric = e.target.value;
    else s.stressMultiple = Number(e.target.value);
    updateDetail();
    $(id)?.focus({ preventScroll: true });
  } else if (e.target.id === "verify-filter") {
    s.verifyFilter = e.target.value;
    const rows = verifyRows(s);
    selectVerifySymbol(rows.some(r => r.symbol === s.verifySymbol) ? s.verifySymbol : rows[0]?.symbol ?? "");
  } else if (e.target.id === "portfolio-preset" && e.target.value) {
    readSettings(e.target.form);
    s.positions = preset(e.target.value);
    positionsBySource.set(s.source, s.positions);
    markPortfolioDraft();
    view();
    $("portfolio-preset").focus({ preventScroll: true });
  }
});
$("view").addEventListener("submit", e => {
  e.preventDefault();
  if (e.target.id === "portfolio-form") {
    readSettings(e.target);
    readPositions(e.target);
    loadPortfolio();
  } else if (e.target.id === "stress-form") {
    readSettings(e.target);
    s.symbol = new FormData(e.target).get("symbol");
    loadDetail();
  } else if (e.target.id === "verify-form") {
    s.verifySettings = Object.fromEntries(new FormData(e.target));
    loadVerify();
  }
});
$("view").addEventListener("click", e => {
  const button = e.target.closest("button");
  if (!button) {
    const row = e.target.closest("[data-row]");
    if (row && !window.getSelection()?.toString()) selectSymbol(row.dataset.row);
    return;
  }
  const { sort, symbol, range, action, remove, multiple, verifySymbol, filter, expand } = button.dataset;
  if (filter) {
    if (!s.marketFilters.delete(filter)) {
      if (filter === "up") s.marketFilters.delete("down");
      if (filter === "down") s.marketFilters.delete("up");
      s.marketFilters.add(filter);
    }
    $("chips").innerHTML = filterChips(s);
    updateMarketTable();
    $("chips").querySelector(`[data-filter="${filter}"]`)?.focus({ preventScroll: true });
  } else if (expand) {
    if (!s.expanded.delete(expand)) s.expanded.add(expand);
    updateMarketTable();
    [...$("market-table").querySelectorAll("[data-expand]")].find(el => el.dataset.expand === expand)?.focus({ preventScroll: true });
  } else if (sort) {
    s.sort = { key: sort, dir: s.sort.key === sort ? -s.sort.dir : (sort === "symbol" ? 1 : -1) };
    updateMarketTable();
    document.querySelector(`[data-sort="${sort}"]`)?.focus({ preventScroll: true });
  } else if (symbol) selectSymbol(symbol);
  else if (verifySymbol) selectVerifySymbol(verifySymbol, true);
  else if (multiple) {
    s.stressMultiple = Number(multiple);
    updateDetail();
    document.querySelector(`[data-multiple="${multiple}"]`)?.focus({ preventScroll: true });
  }
  else if (range) {
    s.range = Number(range);
    updateDetail();
    document.querySelector(`[data-range="${range}"]`)?.focus({ preventScroll: true });
  } else if (action === "clear") {
    s.query = "";
    s.marketFilters.clear();
    $("search").value = "";
    $("chips").innerHTML = filterChips(s);
    updateMarketTable();
    $("search").focus();
  } else if (action === "export") exportData(filteredRows(s),
    ["symbol","close_price","change","adv_shares","amihud_avg","cs_spread_avg","vol"], "market");
  else if (action === "export-history") exportData(s.detail?.history.slice(-s.range) ?? [],
    ["trading_date","open_price","high_price","low_price","close_price","volume","cs_spread_avg","amihud_avg"], s.symbol);
  else if (action === "export-portfolio") exportData(s.portfolio.rows,
    ["symbol","shares","value","days_to_liquidate","var","liquidity_cost","impact_cost","lvar"], "portfolio");
  else if (action === "export-verify") exportData(verifyRows(s), ["symbol","n","exceptions","rate","lr","p_value"], "backtest");
  else if (action === "pin") {
    if (!s.pins.delete(s.symbol)) s.pins.add(s.symbol);
    try { localStorage.setItem("liquibook-pins", JSON.stringify([...s.pins])); } catch { /* storage unavailable */ }
    updateMarketTable();
    updateDetail();
    document.querySelector('[data-action="pin"]')?.focus({ preventScroll: true });
  }
  else if (action === "expand-method") {
    const open = button.getAttribute("aria-pressed") !== "true";
    button.setAttribute("aria-pressed", String(open));
    button.textContent = open ? "Thu gọn tất cả" : "Mở tất cả";
    for (const entry of $("view").querySelectorAll(".method-entry:not([hidden])")) entry.open = open;
  }
  else if (action === "stress") location.hash = "stress";
  else if (action === "reload") loadMarket();
  else if (action === "sample") { s.source = "sample"; loadMarket(); }
  else if (action === "retry-detail") loadDetail();
  else if (action === "retry-verify") loadVerify();
  else if (action === "retry-verify-detail") loadVerifyDetail();
  else if (action === "retry-portfolio") loadPortfolio();
  else if (action === "close-drawer") { s.drawerOpen = false; syncDrawer(); $("inspector-toggle").focus(); }
  else if (action === "add" || remove !== undefined) {
    const form = $("portfolio-form");
    readSettings(form);
    readPositions(form);
    if (action === "add") {
      if (s.positions.length >= 100) return announce("Tối đa 100 vị thế.");
      s.positions.push({ symbol: s.symbol, shares: 100000 });
    } else s.positions.splice(Number(remove), 1);
    markPortfolioDraft();
    view();
    document.querySelector(action === "add" ? `.position:last-child input` : '[data-action="add"]')?.focus();
  }
});

changeView(false);
loadMarket();
