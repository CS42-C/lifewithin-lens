// P&L aggregation and statement tables. Amounts are in management sign: income positive, cost negative,
// so a positive variance is always favourable.
import * as d3 from "d3";
import {html} from "htl";
import {num, pct} from "./ui.js";

const CALC = {
  GM: ["REV", "COGS"],
  EBITDA: ["GM", "OPEX", "ALLOC"],
  EBIT: ["EBITDA", "DA"],
  EBT: ["EBIT", "FIN"],
  NI: ["EBT", "TAX_IT"]
};

// Totals per line (leaf, parent and calculated) for the rows passed in.
export function totals(lines, rows) {
  const t = new Map(d3.rollups(rows, (v) => d3.sum(v, (d) => d.amount), (d) => d.fpa_line));
  for (const l of lines) if (!l.is_calculated && !t.has(l.line_code)) t.set(l.line_code, 0);
  for (const l of lines.filter((l) => !l.parent_code && !l.is_calculated)) {
    const kids = lines.filter((k) => k.parent_code === l.line_code);
    if (kids.length) t.set(l.line_code, d3.sum(kids, (k) => t.get(k.line_code) ?? 0));
  }
  for (const l of lines.filter((l) => l.is_calculated)) t.set(l.line_code, d3.sum(CALC[l.line_code] ?? [], (c) => t.get(c) ?? 0));
  return t;
}

// Monthly series of one line for a scenario.
export function monthly(lines, rows, line) {
  return d3.groups(rows, (d) => d.period).map(([period, v]) => ({period, value: totals(lines, v).get(line)})).sort((a, b) => d3.ascending(a.period, b.period));
}

const fmtM = (v) => (v == null ? "" : d3.format(",.2f")(v / 1e6));

export function variance(v) {
  if (v == null || Math.abs(v) < 5000) return html`<span style="color:#5c5c5c">${fmtM(v)}</span>`;
  return html`<span style="color:${v > 0 ? "#0a7d1c" : "#c22d2e"};font-weight:500">${v > 0 ? "+" : ""}${fmtM(v)}</span>`;
}

// Statement table: columns = [{label, map}], with variance of the first column against each other column.
export function statement(lines, columns, {hideZero = true, compareTo = [1]} = {}) {
  const [a] = columns;
  const shown = lines.filter((l) => !hideZero || columns.some((c) => Math.abs(c.map.get(l.line_code) ?? 0) > 500));
  return html`<table class="lw-score lw-pl"><thead><tr><th>EUR m</th>${columns.map((c) => html`<th class="num">${c.label}</th>`)}
    ${compareTo.map((i) => html`<th class="num">vs ${columns[i].label}</th><th class="num">%</th>`)}</tr></thead>
    <tbody>${shown.map((l) => {
      const strong = l.is_calculated || !l.parent_code;
      const va = a.map.get(l.line_code) ?? 0;
      return html`<tr class=${l.is_calculated ? "calc" : l.parent_code ? "leaf" : "parent"}>
        <td style="padding-left:${l.parent_code ? 22 : 8}px">${strong ? html`<b>${l.name_en}</b>` : l.name_en}</td>
        ${columns.map((c) => html`<td class="num">${strong ? html`<b>${fmtM(c.map.get(l.line_code))}</b>` : fmtM(c.map.get(l.line_code))}</td>`)}
        ${compareTo.map((i) => {
          const vb = columns[i].map.get(l.line_code) ?? 0;
          return html`<td class="num">${variance(va - vb)}</td><td class="num" style="color:#5c5c5c">${Math.abs(vb) > 5000 ? pct(100 * (va - vb) / Math.abs(vb), 1) : ""}</td>`;
        })}</tr>`;
    })}</tbody></table>`;
}

export const scenarioLabel = (s) => s.name_en.replace(" FY2026", "").replace(" FY2025", "").replace(" FY2027", "");
export {fmtM, num};
