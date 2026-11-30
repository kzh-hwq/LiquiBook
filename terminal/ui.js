export const $ = (id) => document.getElementById(id);
export const esc = (value) => String(value ?? "").replace(/[&<>"']/g, c =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const locales = new Map();
export function num(value, digits = 0) {
  if (!Number.isFinite(value)) return "—";
  if (!locales.has(digits)) locales.set(digits, new Intl.NumberFormat("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits }));
  return locales.get(digits).format(value);
}
export const pct = (v, digits = 2) => Number.isFinite(v) ? `${num(v * 100, digits)}%` : "—";
export const signed = (v) => `${v > 0 ? "+" : ""}${pct(v)}`;
export const tone = (v) => v > 0 ? "positive" : v < 0 ? "negative" : "neutral";
export const date = (v) => v ? v.slice(0, 10).split("-").reverse().join("/") : "—";
export const money = (v, digits = 1) => Number.isFinite(v) ? `${num(v / 1e9, digits)} tỷ` : "—";
export const svg = (body, extra = "") => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${body}</svg>`;
const paths = {
  market: '<path d="M4 19V5m0 14h16M7 14l4-4 3 2 5-6"/>',
  portfolio: '<rect x="3.5" y="7" width="17" height="13" rx="2"/><path d="M8 7V4h8v3M3.5 13h17m-10 0v2h3v-2"/>',
  stress: '<path d="M5 4v16M5 20h15M7 17l5-2 3-4 5-7"/><circle cx="12" cy="15" r=".8"/><circle cx="15" cy="11" r=".8"/>',
  verify: '<path d="M12 3l7 3v5c0 4.7-3 7.8-7 10-4-2.2-7-5.3-7-10V6z"/><path d="m9 12 2 2 4-4"/>',
  method: '<path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7m-7 4h7"/>',
  search: '<circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 4.5 4.5"/>',
  refresh: '<path d="M20 7v5h-5m5 0a8 8 0 1 0-2 5.3"/>',
  download: '<path d="M12 4v11m-4-4 4 4 4-4M5 17v3h14v-3"/>',
  arrow: '<path d="M5 12h13m-5-5 5 5-5 5"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  drawer: '<rect x="3" y="5" width="18" height="14" rx="1"/><path d="M14 5v14m2.5-9 2 2-2 2"/>',
  chevron: '<path d="m9 6 6 6-6 6"/>',
};
export const icon = name => svg(paths[name] ?? "");
export const tag = (text, type = "") => `<span class="tag ${type}">${esc(text)}</span>`;
export function page(index, title, copy, right = "") {
  return `<div class="page-head"><div><div class="eyebrow"><span class="serial">${index}</span> / LIQUIDITY WORKSPACE</div><h1>${title}</h1><p>${copy}</p></div>${right}</div>`;
}
export function state(title, description = "", action = "", type = "") {
  return `<div class="state ${type}"><strong>${esc(title)}</strong>${description ? `<p>${esc(description)}</p>` : ""}${action}</div>`;
}
export function options(items, selected) {
  return items.map(([value, label]) => `<option value="${esc(value)}"${String(value) === String(selected) ? " selected" : ""}>${esc(label)}</option>`).join("");
}
export function facts(items) {
  return `<div class="facts">${items.map(([label, value, foot = ""]) => `<div><span>${label}</span><strong>${value}</strong>${foot ? `<small>${foot}</small>` : ""}</div>`).join("")}</div>`;
}
