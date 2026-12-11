---
title: Finance · Outlook
---

```js
import {kpi, eurM, pct, monthLabel, tabs} from "../components/ui.js";
import {lines} from "../components/charts.js";
import {totals, monthly, statement, variance, fmtM, scenarioLabel} from "../components/finance.js";
import * as Plot from "@observablehq/plot";
import * as d3 from "d3";
import {html} from "htl";
const f = await FileAttachment("../data/finance.json").json();
const L = f.lines;
const sc = new Map(f.scenarios.map((s) => [s.scenario_code, s]));
const fy26 = (r) => r.period.startsWith("2026");
const actual = totals(L, f.pl.filter((r) => r.scenario_code === "ACT" && fy26(r)));
```

<div class="lw-crumbs"><a href="../">Europe</a> › <a href="../portugal">Portugal</a> › <a href="./">Finance</a> › Outlook</div>
<p class="lw-kicker">LifeWithin Portugal S.A. · FY2026 budget, eleven monthly forecasts and the FY2027 draft budget</p>

# How the FY2026 outlook moved

<div class="lw-subnav"><a href="./">Results</a><a class="on" href="./outlook">Outlook and forecasts</a><a href="./working-capital">Working capital and balance sheet</a><a href="./cost-to-serve">Services centre cost to serve</a></div>

<p class="lw-lede">Each forecast keeps the closed months as actual and re-plans the rest at FP&A line and cost centre. The budget was too cautious on purchase prices and FX; the forecasts close most of the gap from the 5+7 version in May onwards.</p>

```js
const ev = f.outlook.filter((d) => d.scenario_type !== "actual" && d.actual_months < 12);
const last = ev.find((d) => d.scenario_code === "FC26_11");
const first = ev.find((d) => d.scenario_code === "FC26_01");
```

<div class="lw-kpis">
  ${kpi("Budget EBITDA", eurM(ev[0].ebitda), `off by ${pct(Math.abs(ev[0].ebitda_error_pct))} against actual`)}
  ${kpi("Forecast 1+11", eurM(first.ebitda), `off by ${pct(Math.abs(first.ebitda_error_pct))}`)}
  ${kpi("Forecast 11+1", eurM(last.ebitda), `off by ${pct(Math.abs(last.ebitda_error_pct))}`)}
  ${kpi("Actual EBITDA", eurM(actual.get("EBITDA")), `margin ${pct(100 * actual.get("EBITDA") / actual.get("REV"))}`)}
</div>

<div class="lw-grid2">
<div>

## Full-year EBITDA by version

```js
const pts = [...ev.map((d) => ({label: d.actual_months === 0 ? "Budget" : `${d.actual_months}+${12 - d.actual_months}`, value: d.ebitda, err: d.ebitda_error_pct})),
  {label: "Actual", value: actual.get("EBITDA"), err: 0}];
display(Plot.plot({
  width: Math.min(width, 640), height: 280, marginLeft: 56,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  x: {label: null, domain: pts.map((d) => d.label)}, y: {grid: true, label: null, tickFormat: (v) => `${(v / 1e6).toFixed(1)}m`, zero: false},
  marks: [Plot.ruleY([actual.get("EBITDA")], {stroke: "#0aac23", strokeDasharray: "4,3"}),
    Plot.lineY(pts, {x: "label", y: "value", stroke: "#257de0", strokeWidth: 2}),
    Plot.dot(pts, {x: "label", y: "value", r: 4, fill: (d) => (d.label === "Actual" ? "#0aac23" : "#257de0"), tip: true, title: (d) => `${d.label}: EUR ${fmtM(d.value)}m (${d.err.toFixed(1)}% against actual)`})]
}));
```

</div>
<div>

## Forecast error against actual (%)

```js
const vl = (d) => (d.actual_months === 0 ? "Budget" : `${d.actual_months}+${12 - d.actual_months}`);
const errs = ev.flatMap((d) => [{v: vl(d), k: "EBITDA", e: d.ebitda_error_pct}, {v: vl(d), k: "Revenue", e: d.revenue_error_pct}]);
display(Plot.plot({
  width: Math.min(width, 640), height: 280, marginLeft: 40, marginBottom: 30,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  fx: {label: null, domain: ev.map(vl), padding: 0.15}, x: {axis: null, domain: ["EBITDA", "Revenue"]}, y: {grid: true, label: null},
  color: {domain: ["EBITDA", "Revenue"], range: ["#257de0", "#f47230"], legend: true},
  marks: [Plot.barY(errs, {fx: "v", x: "k", y: "e", fill: "k", rx: 2, tip: true, title: (d) => `${d.v} ${d.k}: ${d.e.toFixed(1)}%`}), Plot.ruleY([0])]
}));
display(html`<p class="lw-note">Negative means the version was below the actual outcome.</p>`);
```

</div>
</div>

## Compare a version with the actual year

```js
const versions = ["BUD26", ...ev.filter((d) => d.scenario_type === "forecast").map((d) => d.scenario_code)];
const pick = view(tabs(versions, {value: "FC26_06", format: (c) => scenarioLabel(sc.get(c))}));
```

```js
const ver = totals(L, f.pl.filter((r) => r.scenario_code === pick));
display(statement(L, [{label: "Actual", map: actual}, {label: scenarioLabel(sc.get(pick)), map: ver}]));
const am = monthly(L, f.pl.filter((r) => r.scenario_code === "ACT" && fy26(r)), "EBITDA");
const vm = monthly(L, f.pl.filter((r) => r.scenario_code === pick), "EBITDA");
display(html`<h3>EBITDA by month: actual and ${scenarioLabel(sc.get(pick))}</h3>`);
display(lines([...am.map((d) => ({...d, series: "Actual"})), ...vm.map((d) => ({...d, series: scenarioLabel(sc.get(pick))}))], {width, order: ["Actual", scenarioLabel(sc.get(pick))]}));
display(html`<p class="lw-note">${sc.get(pick).actual_months ? `The first ${sc.get(pick).actual_months} months of this version are actuals, so the lines coincide until ${monthLabel(`2026-${String(sc.get(pick).actual_months).padStart(2, "0")}`)}.` : "The budget was prepared in November 2025, before any FY2026 month was closed."}</p>`);
```

## FY2027 draft budget against FY2026 actual

```js
const b27 = totals(L, f.pl.filter((r) => r.scenario_code === "BUD27"));
display(statement(L, [{label: "Budget FY2027", map: b27}, {label: "Actual FY2026", map: actual}]));
```
