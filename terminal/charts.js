import { date, esc, num, pct } from "./ui.js";

export function lineChart(rows, { field, label, format = num, time = false, secondary, flag, selected, interactive, wide = false }) {
  const data = rows.filter(row => Number.isFinite(row[field]));
  if (data.length < 2) return '<div class="chart-empty">Chưa đủ quan sát để vẽ biểu đồ.</div>';
  const width = wide ? 840 : 560, height = wide ? 230 : 242, left = 14, right = 75, top = 20, bottom = 30;
  const plot = width - left - right, depth = height - top - bottom;
  const values = data.map(row => row[field]);
  const secondaryValues = secondary ? data.map(row => row[secondary]).filter(Number.isFinite) : [];
  const low = Math.min(...values, ...secondaryValues), high = Math.max(...values, ...secondaryValues);
  const padding = Math.max((high - low) * .12, Math.abs(high) * .002, .000001);
  const min = low - padding, max = high + padding;
  const x = i => left + plot * i / (data.length - 1);
  const y = value => top + depth * (max - value) / (max - min);
  const coordinates = values.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const comparison = secondary ? `<polyline class="chart-compare" points="${data.map((r, i) => `${x(i)},${y(r[secondary])}`).join(" ")}"/>` : "";
  const grids = Array.from({ length: 5 }, (_, i) => {
    const value = max - (max - min) * i / 4, at = y(value);
    return `<line class="chart-grid" x1="${left}" x2="${width - right}" y1="${at}" y2="${at}"/>
      <text x="${width - right + 9}" y="${at + 4}">${esc(format(value))}</text>`;
  }).join("");
  const ticks = [...new Set([0, Math.round((data.length - 1) / 3), Math.round((data.length - 1) * 2 / 3), data.length - 1])];
  const dates = ticks.map(i => `<text text-anchor="${i === 0 ? "start" : i === data.length - 1 ? "end" : "middle"}"
    x="${x(i)}" y="${height - 7}">${esc(time ? date(data[i].trading_date).slice(0, 5) : `${num(data[i].multiple_of_adv, data[i].multiple_of_adv < 1 ? 2 : 0)}×`)}</text>`).join("");
  const key = row => time ? row.trading_date : row.multiple_of_adv;
  const points = data.map((r, i) => {
    const title = `${time ? date(r.trading_date) : `${r.multiple_of_adv}× ADV`} · ${format(r[field])}${r[flag] ? " · Vượt ngưỡng" : ""}`;
    return `<circle class="chart-point${r[flag] ? " breach" : ""}${key(r) === selected ? " picked" : ""}" cx="${x(i)}" cy="${y(r[field])}" r="${r[flag] ? 3 : 4}"
      data-point="${esc(key(r))}" data-caption="${esc(title)}"><title>${esc(title)}</title></circle>`;
  }).join("");
  const selectedIndex = data.findIndex(row => key(row) === selected);
  return `<svg class="chart${wide ? " chart-wide" : ""}" viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(label)}"
    ${interactive ? `tabindex="0" data-interactive="${interactive}" data-bottom="${height-bottom}" aria-description="Dùng phím mũi tên để xem, Enter để chọn."` : ""}>
    ${secondary ? "" : `<polygon class="chart-fill" points="${left},${height - bottom} ${coordinates} ${width - right},${height - bottom}"/>`}
    ${grids}${comparison}<polyline class="chart-line" points="${coordinates}"/>${dates}${points}
    <circle class="chart-last" r="3.5" cx="${x(data.length - 1)}" cy="${y(values.at(-1))}"/>
    ${selectedIndex < 0 ? "" : `<line class="chart-selection" x1="${x(selectedIndex)}" x2="${x(selectedIndex)}" y1="${top}" y2="${height-bottom}"/>`}
    ${!interactive ? "" : `<rect class="chart-hit" x="${left}" y="${top}" width="${plot}" height="${depth}" fill="transparent"/>
      <g class="chart-cursor" hidden><line class="cross-v" y1="${top}" y2="${height-bottom}"/><line class="cross-h" x1="${left}" x2="${width-right}"/>
      <circle r="4.5"/><g class="chart-tip"><rect height="24" rx="2"/><text x="7" y="16"></text></g></g>`}</svg>`;
}

export const historyMetrics = {
  close_price: ["Giá đóng cửa", "Biểu đồ giá đóng cửa theo phiên", num],
  volume: ["Khối lượng", "Biểu đồ khối lượng theo phiên", v => num(v / 1e6, 1) + " tr"],
  cs_spread_avg: ["Spread CS", "Biểu đồ spread Corwin–Schultz theo phiên", pct],
  amihud_avg: ["Amihud", "Biểu đồ Amihud theo phiên", v => num(v, 2)],
};
export function historyChart(rows, field, selected) {
  const [, label, format] = historyMetrics[field];
  return lineChart(rows, { field, label, format, time: true, wide: true, interactive: "session", selected });
}
export const stressMetrics = {
  lvar_pct: ["LVaR / Giá trị", v => pct(v, 1)],
  lvar: ["LVaR · Triệu đồng", v => num(v / 1e6)],
  days_to_liquidate: ["Ngày thanh lý", v => num(v, 1)],
};
export function riskChart(rows, field, selected) {
  const [label, format] = stressMetrics[field];
  return lineChart(rows, { field, label, format, selected, wide: true, interactive: "scenario" });
}
export const backtestChart = (rows, selected) => lineChart(rows, {
  field: "return", secondary: "limit", flag: "breach", label: "Lợi suất và ngưỡng VaR theo phiên", format: pct, time: true,
  interactive: "breach", selected,
});

export function wireCharts(root) {
  const active = new WeakMap();
  function pointAt(svg, event) {
    const xy = svg.createSVGPoint();
    xy.x = event.clientX; xy.y = event.clientY;
    const local = xy.matrixTransform(svg.getScreenCTM().inverse());
    const points = [...svg.querySelectorAll("[data-point]")];
    const start = +points[0].getAttribute("cx"), end = +points.at(-1).getAttribute("cx");
    return Math.max(0, Math.min(points.length - 1, Math.round((local.x - start) / (end - start) * (points.length - 1))));
  }
  function crosshair(svg, index) {
    const points = svg.querySelectorAll("[data-point]");
    index = Math.max(0, Math.min(points.length - 1, index));
    const point = points[index], x = +point.getAttribute("cx"), y = +point.getAttribute("cy");
    const cursor = svg.querySelector(".chart-cursor"), v = cursor.querySelector(".cross-v"), h = cursor.querySelector(".cross-h");
    const marker = cursor.querySelector("circle"), tip = cursor.querySelector(".chart-tip"), text = tip.querySelector("text");
    cursor.removeAttribute("hidden");
    v.setAttribute("x1", x); v.setAttribute("x2", x); h.setAttribute("y1", y); h.setAttribute("y2", y);
    marker.setAttribute("cx", x); marker.setAttribute("cy", y);
    text.textContent = point.dataset.caption;
    const size = Math.ceil(text.getComputedTextLength() + 14);
    tip.querySelector("rect").setAttribute("width", size);
    const right = svg.viewBox.baseVal.width - size - 7;
    tip.setAttribute("transform", `translate(${Math.max(4, Math.min(x + 9, right))},${y < 51 ? y + 10 : y - 33})`);
    active.set(svg, index);
    return point;
  }
  function pick(svg, index) {
    const point = crosshair(svg, index);
    svg.querySelector(".chart-point.picked")?.classList.remove("picked");
    point.classList.add("picked");
    svg.dispatchEvent(new CustomEvent("chart-pick", { bubbles: true, detail: { type: svg.dataset.interactive, key: point.dataset.point } }));
  }
  root.addEventListener("pointermove", event => {
    const svg = event.target.closest(".chart-hit")?.ownerSVGElement;
    if (svg) crosshair(svg, pointAt(svg, event));
  });
  root.addEventListener("pointerout", event => {
    const svg = event.target.closest(".chart-hit")?.ownerSVGElement;
    if (svg && event.relatedTarget !== event.target && document.activeElement !== svg) svg.querySelector(".chart-cursor").setAttribute("hidden", "");
  });
  root.addEventListener("click", event => {
    const svg = event.target.closest(".chart-hit")?.ownerSVGElement;
    if (svg) pick(svg, pointAt(svg, event));
  });
  root.addEventListener("keydown", event => {
    const svg = event.target.closest("svg[data-interactive]");
    if (!svg) return;
    const index = active.get(svg) ?? svg.querySelectorAll("[data-point]").length - 1;
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") { event.preventDefault(); crosshair(svg, index + (event.key === "ArrowLeft" ? -1 : 1)); }
    if (event.key === "Enter" || event.key === " ") { event.preventDefault(); pick(svg, index); }
  });
  root.addEventListener("focusout", event => event.target.closest("svg[data-interactive]")?.querySelector(".chart-cursor").setAttribute("hidden", ""));
}
