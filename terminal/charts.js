import { date, esc, num, pct } from "./ui.js";

export function lineChart(rows, { field, label, format = num, time = false, secondary, flag, selected }) {
  const data = rows.filter(row => Number.isFinite(row[field]));
  if (data.length < 2) return '<div class="chart-empty">Chưa đủ quan sát để vẽ biểu đồ.</div>';
  const width = 560, height = 242, left = 14, right = 66, top = 16, bottom = 30;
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
  const points = data.map((r, i) => `<circle class="chart-point${r[flag] ? " breach" : ""}${r.multiple_of_adv === selected && selected != null ? " picked" : ""}" cx="${x(i)}" cy="${y(r[field])}" r="${r[flag] ? 3 : data.length < 15 ? 4 : 6}">
    <title>${esc(time ? date(r.trading_date) : `${r.multiple_of_adv}× ADV`)} · ${esc(format(r[field]))}${r[flag] ? " · Vượt ngưỡng" : ""}</title></circle>`).join("");
  return `<svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(label)}">
    ${grids}${secondary ? "" : `<polygon class="chart-fill" points="${left},${height - bottom} ${coordinates} ${width - right},${height - bottom}"/>`}
    ${comparison}<polyline class="chart-line" points="${coordinates}"/>${dates}${points}
    <circle class="chart-last" r="4" cx="${x(data.length - 1)}" cy="${y(values.at(-1))}"/></svg>`;
}

export const historyMetrics = {
  close_price: ["Giá đóng cửa", "Biểu đồ giá đóng cửa theo phiên", num],
  volume: ["Khối lượng", "Biểu đồ khối lượng theo phiên", v => num(v / 1e6, 1) + " tr"],
  cs_spread_avg: ["Spread CS", "Biểu đồ spread Corwin–Schultz theo phiên", pct],
  amihud_avg: ["Amihud", "Biểu đồ Amihud theo phiên", v => num(v, 2)],
};
export function historyChart(rows, field) {
  const [, label, format] = historyMetrics[field];
  return lineChart(rows, { field, label, format, time: true });
}
export const stressMetrics = {
  lvar_pct: ["LVaR / Giá trị", v => pct(v, 1)],
  lvar: ["LVaR · Triệu đồng", v => num(v / 1e6)],
  days_to_liquidate: ["Ngày thanh lý", v => num(v, 1)],
};
export function riskChart(rows, field, selected) {
  const [label, format] = stressMetrics[field];
  return lineChart(rows, { field, label, format, selected });
}
export const backtestChart = rows => lineChart(rows, {
  field: "return", secondary: "limit", flag: "breach", label: "Lợi suất và ngưỡng VaR theo phiên", format: pct, time: true,
});
