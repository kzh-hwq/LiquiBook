import { date, esc, facts, icon, money, num, options, page, pct, signed, state, tag, tone } from "./ui.js";
import { backtestChart, historyChart, historyMetrics, riskChart, stressMetrics } from "./charts.js";

export const marketColumns = [
  ["symbol", "Mã", "text"], ["close_price", "Đóng cửa", "number"], ["change", "Phiên", "number"],
  ["adv_shares", "ADV", "number"], ["amihud_avg", "Amihud", "number"], ["cs_spread_avg", "Spread CS", "number"],
];

export function filteredRows({ market, query, sort, marketFilter, pins }) {
  const terms = query.toUpperCase().split(/[\s,;]+/).filter(Boolean);
  return (market?.rows ?? []).filter(r => (!terms.length || terms.some(t => r.symbol.includes(t))) &&
    (marketFilter === "pinned" ? pins.has(r.symbol) : marketFilter === "up" ? r.change > 0 :
      marketFilter === "down" ? r.change < 0 : true)).sort((a, b) => {
    const x = a[sort.key], y = b[sort.key];
    if (x == null || y == null) return x == null ? (y == null ? 0 : 1) : -1;
    return sort.dir * (typeof x === "string" ? x.localeCompare(y) : x - y);
  });
}

export function marketTable(config) {
  const rows = filteredRows(config);
  const head = marketColumns.map(([key, label, type]) => {
    const active = config.sort.key === key;
    const arrow = active ? (config.sort.dir > 0 ? "↑" : "↓") : "";
    return `<th scope="col" class="${type}" aria-sort="${active ? (config.sort.dir > 0 ? "ascending" : "descending") : "none"}">
      <button data-sort="${key}">${label}<span aria-hidden="true">${arrow}</span></button></th>`;
  }).join("");
  if (!rows.length) return state("Không tìm thấy mã", "Thử một mã khác hoặc bỏ bộ lọc.", '<button class="button" data-action="clear">Xóa bộ lọc</button>');
  return `<div class="table-scroll market-scroll" tabindex="0" aria-label="Bảng chỉ báo thị trường"><table class="market-table">
    <thead><tr>${head}</tr></thead><tbody>${rows.map(r => `<tr class="${r.symbol === config.symbol ? "selected" : ""}" data-row="${esc(r.symbol)}">
    <th scope="row"><button class="symbol-link" data-symbol="${esc(r.symbol)}" aria-pressed="${r.symbol === config.symbol}">${esc(r.symbol)}</button></th>
    <td>${num(r.close_price)}</td><td class="${tone(r.change)}">${signed(r.change)}</td><td>${num(r.adv_shares)}</td>
    <td>${num(r.amihud_avg, 2)}</td><td>${pct(r.cs_spread_avg)}</td></tr>`).join("")}</tbody></table></div>`;
}

export function marketView(s) {
  const m = s.market, ranked = m.rows.filter(r => Number.isFinite(r.amihud_avg)).toSorted((a, b) => b.amihud_avg - a.amihud_avg);
  return page("01", "Thị trường", "Theo dõi khả năng hấp thụ khối lượng và chi phí thanh khoản theo mã.",
    `<div class="asof"><span class="status-dot ${m.source === "sample" ? "sample" : ""}"></span><div><span>${m.source === "sample" ? "MẪU / NGÀY GIẢ LẬP" : "SSI / PHIÊN CUỐI"}</span><strong>${date(m.date)}</strong></div></div>`) +
    (m.source === "sample" ? '<p class="notice">Dữ liệu giả lập: chỉ dùng để thử giao diện và phương pháp.</p>' : "") +
    (m.dataset.missing.length ? `<p class="notice">Bản lưu thiếu: ${esc(m.dataset.missing.join(", "))}. Chỉ phân tích các mã có dữ liệu.</p>` : "") +
    facts([["Mã theo dõi", num(m.rows.length), `${num(m.sessions)} phiên trong bộ dữ liệu`],
           ["Giá trị giao dịch BQ", money(m.totalAdv), `Cộng ADV giá trị · ${m.window} phiên`],
           ["Spread CS trung vị", pct(m.medianSpread), "Ước lượng từ biên độ giá"],
           ["Amihud cao nhất", esc(ranked[0]?.symbol ?? "—"), ranked.length ? `${num(ranked[0].amihud_avg, 2)} bps / tỷ đồng` : "Chưa đủ dữ liệu"]]) +
    `<div class="market-layout">
      <section class="panel"><header class="panel-head"><div><div class="eyebrow">01.1 / BẢNG CHỈ BÁO</div><h2>Danh sách theo dõi</h2></div>
      <button class="button compact" data-action="export">${icon("download")}<span>Xuất CSV</span></button></header>
      <div class="toolbar">
        <label class="search" for="search">${icon("search")}<span class="sr-only">Tìm mã</span><input id="search" type="search" value="${esc(s.query)}" placeholder="Tìm mã, ví dụ HPG" autocomplete="off"></label>
        <label class="compact-select"><span class="sr-only">Lọc danh sách theo dõi</span><select id="market-filter">${options(
          [["all","Tất cả"],["pinned","Đã ghim"],["up","Tăng giá"],["down","Giảm giá"]], s.marketFilter)}</select></label>
        <label class="compact-select"><span class="sr-only">Cửa sổ chỉ báo</span><select id="window">${options([10,20,30,40,60].map(n => [n, `${n} phiên`]), s.settings.window)}</select></label>
      </div><div id="market-table">${marketTable(s)}</div><div class="panel-foot"><span id="row-count">${filteredRows(s).length} / ${m.rows.length} mã</span><span>Giá: đồng · ADV: cổ phiếu</span></div>
      </section><section class="panel inspection" id="inspection">${inspect(s)}</section></div>` +
    `<div class="data-foot"><span>${esc(m.dataset.label)} · ${date(m.from)} – ${date(m.date)}</span>
      <span>${num(m.excluded)} quan sát bị đánh dấu gián đoạn giá</span></div>`;
}

export function inspect(s) {
  const row = s.market.rows.find(r => r.symbol === s.symbol);
  if (!row) return state("Chưa chọn mã", "Chọn một mã trong bảng thị trường.");
  const history = s.detail?.history ?? [];
  const body = s.detailIssue ? state("Không tải được lịch sử", s.detailIssue, '<button class="button" data-action="retry-detail">Thử lại</button>', 'error')
    : s.detail ? historyChart(history.slice(-s.range), s.historyMetric) : state("Đang tải lịch sử…", "", "", "loading");
  const pinned = s.pins.has(row.symbol);
  return `<header class="panel-head"><div><div class="eyebrow">01.2 / HỒ SƠ MÃ</div><h2 class="ticker">${esc(row.symbol)}</h2></div>
    <button class="button compact" data-action="pin" aria-pressed="${pinned}">${pinned ? "Bỏ ghim" : "Ghim mã"}</button></header>
    <div class="quote"><div><strong>${num(row.close_price)}</strong><small>đ / cổ phiếu</small></div><span class="${tone(row.change)}">${signed(row.change)}</span></div>
    <div class="chart-head"><label><span class="sr-only">Chỉ số biểu đồ</span><select id="history-metric">${options(Object.entries(historyMetrics).map(([k,v]) => [k,v[0]]), s.historyMetric)}</select></label>
    <div class="segment" aria-label="Khoảng thời gian">${[[20,"20P"],[60,"60P"],[126,"126P"]]
      .map(([n,label]) => `<button data-range="${n}" aria-pressed="${n === s.range}">${label}</button>`).join("")}</div></div>
    <div class="chart-wrap">${body}</div>
    <dl class="key-values"><div><dt>ADV · Cổ phiếu</dt><dd>${num(row.adv_shares)}</dd></div><div><dt>Giá trị BQ · Tỷ đồng</dt><dd>${num(row.adv_value == null ? null : row.adv_value / 1e9, 1)}</dd></div>
    <div><dt>Amihud · bps/tỷ</dt><dd>${num(row.amihud_avg, 2)}</dd></div><div><dt>Biến động ngày</dt><dd>${pct(row.vol)}</dd></div></dl>
    <div class="panel-foot"><span>Phiên ${date(row.trading_date)}</span><button class="text-button" data-action="export-history">Xuất lịch sử</button><button class="text-button" data-action="stress">Xem độ nhạy ${icon("arrow")}</button></div>`;
}

function assumptions(s) {
  const w = s.settings;
  const select = (key, label, values) => `<label>${label}<select name="${key}">${options(values, w[key])}</select></label>`;
  return `<div class="settings">
    ${select("participation", "Tỷ lệ tham gia", [.05,.1,.15,.2,.25,.3,.4,.5].map(v => [v, `${pct(v, 0)} ADV`]))}
    ${select("confidence", "Độ tin cậy VaR", [.9,.95,.975,.99].map(v => [v, pct(v, v === .975 ? 1 : 0)]))}
    ${select("spread", "Phương pháp spread", [["cs","Corwin–Schultz"],["tick","Theo bước giá"]])}
    ${select("impact", "Tác động giá Y", [0,.25,.5,.75,1,1.25,1.5].map(v => [v, num(v, 2)]))}
    ${select("k", "Hệ số thận trọng k", [0,.5,1,1.5,2].map(v => [v, num(v, 1)]))}
    </div>`;
}

function simpleTable(headers, rows, label) {
  return `<div class="table-scroll" tabindex="0" aria-label="${label}"><table><thead><tr>${headers.map(h => `<th scope="col">${h}</th>`).join("")}</tr></thead>
  <tbody>${rows.map(row => `<tr><th scope="row">${row[0]}</th>${row.slice(1).map(cell => `<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}

export function portfolioResults(s) {
  if (s.portfolioDirty) return state("Vị thế hoặc giả định đã thay đổi", "Chọn Tính danh mục để cập nhật kết quả.");
  if (s.portfolioIssue) return state("Không thể tính danh mục", s.portfolioIssue, '<button class="button" data-action="retry-portfolio">Thử lại</button>', "error");
  const report = s.portfolio;
  if (!report) return state("Đang tính danh mục…", "", "", "loading");
  const { rows, total, missing, insufficient, sensitivity } = report;
  if (!rows.length) return state("Danh mục đang trống", "Thêm ít nhất một mã và nhập số cổ phiếu.");
  return (total ? facts([["Giá trị danh mục", money(total.value, 2)], ["Thanh lý tối đa", `${num(total.days_to_liquidate, 2)} phiên`],
    ["VaR", money(total.var_div ?? total.var, 2), total.var_div == null ? "Cộng gộp" : "Đa dạng hóa"],
    ["LVaR", money(total.lvar_div ?? total.lvar, 2), "VaR + chi phí thanh khoản"]])
    : `<p class="notice">Không hiển thị tổng: thiếu mã hoặc chỉ báo cho ${esc([...missing, ...insufficient].join(", "))}.</p>`) +
    `<section class="panel"><header class="panel-head"><div><div class="eyebrow">02.2 / KẾT QUẢ · ${pct(report.participation, 0)} ADV</div><h2>Rủi ro theo vị thế</h2></div><button class="button compact" data-action="export-portfolio">${icon("download")} Xuất CSV</button></header>${simpleTable(
      ["Mã","Số cổ phiếu","Giá trị","Ngày thanh lý","Chi phí spread","Tác động giá","LVaR"],
      rows.map(r => [esc(r.symbol),num(r.shares),money(r.value,2),num(r.days_to_liquidate,2),money(r.liquidity_cost,3),money(r.impact_cost,3),money(r.lvar,3)]),
      "Rủi ro theo vị thế")}</section>` +
    (sensitivity.length ? `<details class="panel disclosure"><summary>So sánh tỷ lệ tham gia · số phiên thanh lý</summary>${simpleTable(
      ["Mã","10% ADV","20% ADV","30% ADV","40% ADV"], sensitivity.map(r => [esc(r.symbol), ...["10%","20%","30%","40%"].map(k => num(r[k], 2))]),
      "Số phiên theo tỷ lệ tham gia")}</details>` : "");
}

export function portfolioView(s) {
  return page("02", "Danh mục", "Xác định vị thế thanh lý chậm nhất và rủi ro khi thoát danh mục.") +
  `<div class="analysis-layout"><section class="panel"><header class="panel-head"><div><div class="eyebrow">02.1 / ĐẦU VÀO</div><h2>Vị thế và giả định</h2></div></header>
  <form id="portfolio-form" class="editor"><div class="form-actions"><label class="grow">Danh mục mẫu<select id="portfolio-preset">
    ${options([["","Chọn mẫu vị thế"],["balanced","Đa dạng · 4 mã"],["concentrated","Tập trung · 1 mã"],["empty","Danh mục trống"]], "")}</select></label></div>
  ${assumptions(s)}<div class="positions">${s.positions.map((r,i) =>
    `<div class="position"><label>Mã ${i+1}<select name="symbol-${i}">${options([
      ...s.market.rows.map(m => [m.symbol,m.symbol]),
      ...(!s.market.rows.some(m => m.symbol === r.symbol) ? [[r.symbol, `${r.symbol} (thiếu dữ liệu)`]] : []),
    ],r.symbol)}</select></label>
      <label>Số cổ phiếu<input type="number" name="shares-${i}" min="1" max="1000000000000" step="1" required value="${esc(r.shares)}"></label>
      <button type="button" class="icon-btn" data-remove="${i}" aria-label="Xóa vị thế ${i+1}">${icon("close")}</button></div>`).join("")}</div>
  <div class="form-actions"><button type="button" class="button" data-action="add">Thêm vị thế</button><button class="button primary">Tính danh mục</button></div>
  <p class="hint">Mã trùng được gộp trước khi tính. Kết quả là kịch bản, không phải lệnh giao dịch.</p></form></section>
  <div id="portfolio-results" class="results">${portfolioResults(s)}</div></div>`;
}

export function stressResult(s) {
  if (s.detailIssue) return state("Không tải được kịch bản", s.detailIssue, '<button class="button" data-action="retry-detail">Thử lại</button>', "error");
  if (!s.detail) return state("Đang tính kịch bản…", "", "", "loading");
  const rows = s.detail.stress;
  const selected = rows.find(r => r.multiple_of_adv === s.stressMultiple) ?? rows[3];
  return `<section class="panel"><header class="panel-head"><div><div class="eyebrow">03.2 / ${esc(s.symbol)}</div><h2>LVaR theo quy mô vị thế</h2></div></header>
  <div class="toolbar"><label class="grow">Chỉ số biểu đồ<select id="stress-metric">${options(Object.entries(stressMetrics).map(([k,v]) => [k,v[0]]), s.stressMetric)}</select></label>
  <label class="grow">Kiểm tra kịch bản<select id="stress-multiple">${options(rows.map(r => [r.multiple_of_adv, `${r.multiple_of_adv}× ADV`]), selected?.multiple_of_adv)}</select></label></div>
  <div class="chart-wrap">${riskChart(rows, s.stressMetric, selected?.multiple_of_adv)}</div>
  ${selected ? facts([["VaR", money(selected.var, 3)],["Spread",money(selected.liquidity_cost,3)],
    ["Tác động giá",money(selected.impact_cost,3)],["LVaR",money(selected.lvar,3)]]) : ""}
  ${simpleTable(["Quy mô","Số cổ phiếu","Ngày thanh lý","LVaR","LVaR / Giá trị"],
    rows.map(r => [`<button class="symbol-link" data-multiple="${r.multiple_of_adv}" aria-pressed="${r === selected}">${num(r.multiple_of_adv, r.multiple_of_adv < 1 ? 2 : 0)}× ADV</button>`,
      num(r.shares),num(r.days_to_liquidate,2),money(r.lvar,3),pct(r.lvar_pct)]), "Kịch bản độ nhạy")}</section>`;
}

export function stressView(s) {
  return page("03", "Độ nhạy quy mô", "Thay đổi quy mô vị thế so với ADV; giữ các giả định thị trường cố định.") +
  `<div class="analysis-layout"><section class="panel"><header class="panel-head"><div><div class="eyebrow">03.1 / KỊCH BẢN</div><h2>Thiết lập phân tích</h2></div></header>
  <form id="stress-form" class="editor"><label>Mã cổ phiếu<select name="symbol">${options(s.market.rows.map(r => [r.symbol,r.symbol]),s.symbol)}</select></label>
  ${assumptions(s)}<button class="button primary">Áp dụng</button><p class="hint">Các điểm trên biểu đồ cách đều theo thứ tự kịch bản, không theo chênh lệch bội số ADV.</p></form></section>
  <div id="stress-results" class="results">${stressResult(s)}</div></div>`;
}

export function verifyView(s) {
  const v = s.verify;
  return page("04", "Kiểm chứng VaR", "Kiểm định Kupiec cho VaR một phiên. Không kiểm định trực tiếp chi phí hoặc LVaR.") +
  `<form id="verify-form" class="panel toolbar verify-toolbar">
    <label>Độ tin cậy<select name="confidence">${options([.9,.95,.975,.99].map(n => [n,pct(n,n === .975 ? 1 : 0)]), s.verifySettings.confidence)}</select></label>
    <label>Cửa sổ ước lượng<select name="test_window">${options([30,60,90].map(n => [n,`${n} phiên`]), s.verifySettings.test_window)}</select></label>
    <button class="button primary">Chạy kiểm định</button></form>` +
  (s.verifyIssue ? state("Không tải được kiểm định", s.verifyIssue, '<button class="button" data-action="retry-verify">Thử lại</button>', 'error')
    : !v ? state("Đang chạy kiểm định…", "", "", "loading")
    : facts([["Tỷ lệ vượt quan sát",pct(v.rate)],["Tỷ lệ vượt kỳ vọng",pct(v.expected)],
      ["Không bác bỏ",`${v.passed} / ${v.rows.filter(r => r.p_value != null).length}`, "Chỉ tính mã có p-value"],
      ["Quan sát mã–phiên",num(v.observations)]]) +
      `<div class="market-layout"><section class="panel verify-panel"><header class="panel-head"><div><div class="eyebrow">04.1 / BACKTEST · ${v.window} PHIÊN</div><h2>Kết quả theo mã</h2></div>
      <button class="button compact" data-action="export-verify">${icon("download")} Xuất CSV</button></header>
      <div class="toolbar"><label class="grow">Kết quả Kupiec<select id="verify-filter">${options(
        [["all","Tất cả"],["fail","Bị bác bỏ"],["pass","Không bị bác bỏ"],["insufficient","Chưa đủ dữ liệu"]],s.verifyFilter)}</select></label></div>
      <div id="verify-table">${verifyTable(s)}</div></section><section class="panel inspection" id="verify-detail">${verifyDetail(s)}</section></div>`);
}

export function verifyRows(s) {
  return s.verify.rows.filter(r => s.verifyFilter === "all" ||
    (s.verifyFilter === "insufficient" ? r.p_value == null : r.p_value != null && (s.verifyFilter === "pass" ? r.p_value > .05 : r.p_value <= .05)));
}

export function verifyTable(s) {
  const rows = verifyRows(s);
  if (!rows.length) return state("Không có mã phù hợp", "Chọn kết quả Kupiec khác để mở hồ sơ kiểm định.");
  return simpleTable(["Mã","Quan sát","Lần vượt","Tỷ lệ","p-value"], rows.map(r => [
    `<button class="symbol-link" data-verify-symbol="${esc(r.symbol)}" aria-pressed="${r.symbol === s.verifySymbol}">${esc(r.symbol)}</button>`,
    num(r.n),num(r.exceptions),pct(r.rate),r.p_value == null ? "—" : tag(num(r.p_value,3),r.p_value > .05 ? "ok" : "warn")]), "Kết quả kiểm định");
}

export function verifyDetail(s) {
  const r = s.verify?.rows.find(row => row.symbol === s.verifySymbol);
  if (!r) return state("Chưa chọn hồ sơ", "Chọn mã trong bảng để xem các phiên vượt ngưỡng VaR.");
  const series = s.verifySeries?.series;
  const breaches = series?.filter(row => row.breach).slice(-8).reverse();
  return `<header class="panel-head"><div><div class="eyebrow">04.2 / CHI TIẾT</div><h2 class="ticker">${esc(r.symbol)}</h2></div>${tag(`${num(r.exceptions)} PHIÊN VƯỢT`)}</header>` +
    (s.verifyDetailIssue ? state("Không tải được hồ sơ", s.verifyDetailIssue, '<button class="button" data-action="retry-verify-detail">Thử lại</button>', "error")
      : !series ? state("Đang tải hồ sơ…", "", "", "loading")
      : !series.length ? state("Không đủ quan sát", "Thử giảm cửa sổ ước lượng hoặc chọn mã khác.")
      : `<div class="chart-wrap">${backtestChart(series.slice(-126))}</div>
        <div class="panel-foot"><span>126 phiên gần nhất · nét đứt: ngưỡng VaR</span>${r.p_value == null ? "" : `<span>p = ${num(r.p_value,3)}</span>`}</div>` +
        (breaches.length ? simpleTable(["Phiên vượt gần nhất","Lợi suất","Ngưỡng VaR"],
          breaches.map(row => [date(row.trading_date),pct(row.return),pct(row.limit)]), "Các phiên vượt VaR gần nhất") :
          `<div class="panel-foot"><span>Không có phiên vượt ngưỡng trong mẫu kiểm định.</span></div>`));
}

export function methodView(s) {
  const entries = [
    ["ADV", "Khối lượng bình quân", "Trung bình khối lượng theo cửa sổ chỉ báo. ADV giá trị là giá trị giao dịch bình quân.", "ADV = trung bình(Khối lượng)"],
    ["ILLIQ", "Chỉ số Amihud", "Giá biến động bao nhiêu điểm cơ bản trên mỗi tỷ đồng giao dịch. Càng lớn càng kém thanh khoản.", "Amihud = trung bình(|lợi suất| / giá trị)"],
    ["CS", "Chi phí spread", "Ước lượng Corwin–Schultz dùng giá cao và thấp của hai phiên, không phải báo giá bid/ask quan sát được.", "Chi phí spread ≈ giá trị × spread / 2"],
    ["DTL", "Thời gian thanh lý", "Giả định mỗi phiên bán tối đa một tỷ lệ của ADV. Thời gian cả danh mục là thời gian của vị thế chậm nhất.", "DTL = số cổ phiếu / (ADV × tỷ lệ tham gia)"],
    ["LVAR", "Rủi ro điều chỉnh thanh khoản", "Cộng rủi ro giá với spread và tác động giá. Hệ số Y chưa hiệu chỉnh cho Việt Nam.", "LVaR = VaR + chi phí spread + tác động giá"],
    ["VAR", "Kiểm định VaR và Kupiec", "Mỗi phiên chỉ dùng lợi suất hợp lệ trước đó để ước lượng độ biến động. p-value trên 0,05 không chứng minh mô hình đúng; kiểm định chỉ xét tỷ lệ vượt.", "Vượt ngưỡng khi lợi suất < −VaR một phiên"],
  ];
  const m = s.market;
  return page("05","Phương pháp","Cách đọc các chỉ số và giới hạn khi diễn giải kết quả.") +
    `<section class="panel method-list"><div class="toolbar"><label class="search">${icon("search")}<span class="sr-only">Tìm phương pháp</span><input id="method-search" type="search" placeholder="Tìm ADV, VaR, thanh lý…"></label>
    <button class="button compact" data-action="expand-method" aria-pressed="false">Mở tất cả</button></div>
    ${entries.map(([code,title,desc,formula], i) => `<details class="method-entry"${i === 0 ? " open" : ""}>
      <summary>${tag(code)} <strong>${title}</strong></summary><div><p>${desc}</p><code>${formula}</code></div></details>`).join("")}
    <p id="method-empty" class="hint empty-note" hidden>Không tìm thấy chỉ số phù hợp.</p></section>
    <details class="panel disclosure"><summary>Nguồn dữ liệu và giới hạn</summary><div class="disclosure-body">
    ${m ? `<p><strong>${esc(m.dataset.label)}</strong> · ${date(m.from)} – ${date(m.date)} · ${num(m.sessions)} phiên</p><p>${esc(m.dataset.description)}</p>
    ${m.dataset.requested.length ? `<p>Mẫu nghiên cứu: ${esc(m.dataset.requested.join(", "))}.</p>` : ""}
    ${m.dataset.missing.length ? `<p>Không có trong bản lưu: ${esc(m.dataset.missing.join(", "))}.</p>` : ""}` : "<p>Chưa nạp bộ dữ liệu.</p>"}
    <p>Dữ liệu theo ngày. Không có độ sâu sổ lệnh hoặc khớp lệnh nội ngày. Không dùng kết quả giả lập làm bằng chứng thị trường.</p></div></details>`;
}
