---
title: Finance · Results
---

```js
import {monthScrubber, kpi, eurM, pct, num, monthLabel, tabs} from "../components/ui.js";
import {lines, driverBars} from "../components/charts.js";
import {totals, monthly, statement, variance, fmtM} from "../components/finance.js";
import * as Plot from "@observablehq/plot";
import * as d3 from "d3";
import {html} from "htl";
const f = await FileAttachment("../data/finance.json").json();
const g = await FileAttachment("../data/global.json").json();
const L = f.lines;
const roomName = new Map(g.rooms.map((r) => [r.room_code, r.name_en]));
```

<div class="lw-crumbs"><a href="../">Europe</a> › <a href="../portugal">Portugal</a> › Finance</div>
<p class="lw-kicker">LifeWithin Portugal S.A. · management accounts · EUR</p>

# Results against budget and prior year

<div class="lw-subnav"><a class="on" href="./">Results</a><a href="./outlook">Outlook and forecasts</a><a href="./working-capital">Working capital and balance sheet</a><a href="./cost-to-serve">Services centre cost to serve</a></div>

<p class="lw-lede">The ledger is built from the subledgers and closed month by month (D-036 to D-040). Choose the year and move the month to read the statement year to date.</p>

```js
const year = view(tabs([2026, 2025], {format: (y) => `FY${y}`}));
```

```js
const months = g.periods.filter((p) => p.startsWith(String(year)));
const through = view(monthScrubber(months));
```

```js
const inYtd = (r) => r.period.startsWith(String(year)) && r.period.slice(5) <= through.slice(5);
const pyYtd = (r) => r.period.startsWith(String(year - 1)) && r.period.slice(5) <= through.slice(5);
const bud = `BUD${String(year).slice(2)}`;
const act = totals(L, f.pl.filter((r) => r.scenario_code === "ACT" && inYtd(r)));
const budget = totals(L, f.pl.filter((r) => r.scenario_code === bud && inYtd(r)));
const hasPy = f.pl.some((r) => r.scenario_code === "ACT" && pyYtd(r));
const py = hasPy ? totals(L, f.pl.filter((r) => r.scenario_code === "ACT" && pyYtd(r))) : null;
const marg = (t, k) => 100 * t.get(k) / t.get("REV");
const n = months.indexOf(through) + 1;
```

<div class="lw-kpis">
  ${kpi(`Revenue, ${n} months`, eurM(act.get("REV")), html`${variance(act.get("REV") - budget.get("REV"))} m against budget`)}
  ${kpi("Gross margin", pct(marg(act, "GM")), `budget ${pct(marg(budget, "GM"))}`)}
  ${kpi("EBITDA", eurM(act.get("EBITDA")), html`${variance(act.get("EBITDA") - budget.get("EBITDA"))} m against budget`)}
  ${kpi("EBITDA margin", pct(marg(act, "EBITDA")), hasPy ? `prior year ${pct(marg(py, "EBITDA"))}` : `budget ${pct(marg(budget, "EBITDA"))}`)}
  ${kpi("Net income", eurM(act.get("NI")), html`${variance(act.get("NI") - budget.get("NI"))} m against budget`)}
</div>

## Income statement, January to ${monthLabel(through)}

```js
const cols = [{label: "Actual", map: act}, {label: "Budget", map: budget}];
if (hasPy) cols.push({label: `FY${year - 1}`, map: py});
display(statement(L, cols, {compareTo: hasPy ? [1, 2] : [1]}));
display(html`<p class="lw-note">Positive variances are favourable. Internal service allocations net to zero for the entity and appear only by room below.</p>`);
```

<div class="lw-grid2">
<div>

## EBITDA by month

```js
const am = monthly(L, f.pl.filter((r) => r.scenario_code === "ACT" && r.period.startsWith(String(year))), "EBITDA");
const bm = monthly(L, f.pl.filter((r) => r.scenario_code === bud), "EBITDA");
display(Plot.plot({
  width: Math.min(width, 640), height: 280, marginLeft: 50,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  x: {label: null, tickFormat: (p) => monthLabel(p).slice(0, 3), type: "band", padding: 0.25}, y: {grid: true, label: null, tickFormat: (v) => `${(v / 1e6).toFixed(1)}m`},
  marks: [
    Plot.barY(am, {x: "period", y: "value", fill: (d) => (d.period <= through ? "#257de0" : "#cce3fd"), rx: 2, tip: true, title: (d) => `${monthLabel(d.period)}: EUR ${fmtM(d.value)}m`}),
    Plot.tickY(bm, {x: "period", y: "value", stroke: "#f47230", strokeWidth: 2.5}),
    Plot.ruleY([0])
  ]
}));
display(html`<div class="lw-legend"><span><i style="background:#257de0"></i>actual</span><span><i style="background:#f47230"></i>budget</span></div>`);
```

</div>
<div>

## EBITDA cumulative

```js
const cum = (rows) => { let s = 0; return rows.map((d) => ({...d, value: (s += d.value)})); };
display(lines([...cum(am).map((d) => ({...d, series: "Actual"})), ...cum(bm).map((d) => ({...d, series: "Budget"})),
  ...(hasPy ? cum(monthly(L, f.pl.filter((r) => r.scenario_code === "ACT" && r.period.startsWith(String(year - 1))), "EBITDA")).map((d) => ({period: `${year}${d.period.slice(4)}`, value: d.value, series: `FY${year - 1}`})) : [])],
  {width: Math.min(width, 640), height: 280, order: ["Actual", "Budget", `FY${year - 1}`]}));
```

</div>
</div>

## Full-year EBITDA bridge

```js
const comps = [...new Set(f.bridges.map((d) => d.comparison_code))].filter((c) => c.startsWith(`FY${String(year).slice(2)}`));
const comp = view(tabs(comps, {format: (c) => f.bridges.find((d) => d.comparison_code === c).comparison_en}));
```

```js
const br = f.bridges.filter((d) => d.comparison_code === comp);
const start = br.find((d) => d.step_kind === "start"), end = br.find((d) => d.step_kind === "end");
display(html`<p class="lw-lede" style="font-size:14px">${start.label}: EUR ${fmtM(start.value)}m → ${end.label}: EUR ${fmtM(end.value)}m. Cost of sales is split into the margin effect of volume and mix at base cost ratios and the change in each cost ratio, so the steps add up exactly (D-047).</p>`);
display(driverBars(br, {width: Math.min(width, 980)}));
```

## Where the result is made, FY${year}

```js
const roomRows = d3.rollups(f.pl_room.filter((d) => d.fiscal_year === year && (d.scenario_code === "ACT" || d.scenario_code === bud)),
  (v) => ({
    rev: d3.sum(v.filter((d) => d.scenario_code === "ACT" && d.fpa_line.startsWith("REV")), (d) => d.amount),
    act: d3.sum(v.filter((d) => d.scenario_code === "ACT"), (d) => d.amount),
    bud: d3.sum(v.filter((d) => d.scenario_code === bud), (d) => d.amount),
    site: v[0].site_code
  }), (d) => d.room_code).sort((a, b) => d3.descending(a[1].act, b[1].act));
display(html`<table class="lw-score"><thead><tr><th>Room</th><th>Site</th><th class="num">Revenue booked</th><th class="num">Net contribution, actual</th><th class="num">Budget</th><th class="num">Variance</th></tr></thead>
<tbody>${roomRows.map(([room, r]) => html`<tr><td><a href="../room/${room}">${roomName.get(room) ?? room}</a></td><td>${r.site}</td><td class="num">${fmtM(r.rev)}</td>
<td class="num">${fmtM(r.act)}</td><td class="num">${fmtM(r.bud)}</td><td class="num">${variance(r.act - r.bud)}</td></tr>`)}</tbody></table>
<p class="lw-note">Net contribution is every P&L line booked to the room's cost centres before depreciation, including internal service allocations, so service rooms show the result of charging the group at cost plus 5%.</p>`);
```

```js
if (year === 2026) display(html`<h2>Revenue change FY2026 against FY2025 by product group</h2>
<table class="lw-score"><thead><tr><th>Product group</th><th class="num">FY2025</th><th class="num">FY2026</th><th class="num">Price</th><th class="num">Volume</th><th class="num">Mix</th><th class="num">Change</th></tr></thead>
<tbody>${f.pvm.map((d) => html`<tr><td>${d.name_en}</td><td class="num">${fmtM(d.rev25)}</td><td class="num">${fmtM(d.rev26)}</td><td class="num">${variance(d.price_eur)}</td>
<td class="num">${variance(d.volume_eur)}</td><td class="num">${variance(d.mix_eur)}</td><td class="num">${variance(d.change_eur)}</td></tr>`)}</tbody></table>
<p class="lw-note">EUR m. Volume is measured in order lines (D-047).</p>`);
```
