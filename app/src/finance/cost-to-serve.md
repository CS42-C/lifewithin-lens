---
title: Finance · Cost to serve
---

```js
import {kpi, eurM, eurK, pct, num, tabs, status} from "../components/ui.js";
import {fmtM, variance} from "../components/finance.js";
import * as Plot from "@observablehq/plot";
import * as d3 from "d3";
import {html} from "htl";
const f = await FileAttachment("../data/finance.json").json();
const ent = new Map(f.entities.map((e) => [e.entity_code, e]));
const PROC = {O2C: "Order to cash", P2P: "Procure to pay", R2R: "Record to report", H2R: "Hire to retire", GOV: "Governance and control", ITS: "IT services", LEG: "Legal", SCM: "Supply chain", MDM: "Master data", TRE: "Treasury"};
```

<div class="lw-crumbs"><a href="../">Europe</a> › <a href="../portugal">Portugal</a> › <a href="./">Finance</a> › Cost to serve</div>
<p class="lw-kicker">Group services centre, Maia · 48 catalogue services · charged at cost plus 5%</p>

# What each entity pays the Maia centre, and what it gets

<div class="lw-subnav"><a href="./">Results</a><a href="./outlook">Outlook and forecasts</a><a href="./working-capital">Working capital and balance sheet</a><a class="on" href="./cost-to-serve">Services centre cost to serve</a></div>

<p class="lw-lede">Entities pay catalogue rates through the year. At year end the centre's actual cost plus 5% is compared with what was charged, and the difference is settled by entity (S08). In FY2026 part of that correction is disputed.</p>

```js
const year = view(tabs([2026, 2025], {format: (y) => `FY${y}`}));
```

```js
const c = f.cts.filter((d) => d.fiscal_year === year).sort((a, b) => d3.descending(a.cost_to_serve_eur, b.cost_to_serve_eur));
const tot = d3.sum(c, (d) => d.cost_to_serve_eur), corr = d3.sum(c, (d) => d.year_end_correction_eur);
const disputed = d3.sum(c.filter((d) => d.disputed), (d) => d.year_end_correction_eur);
```

<div class="lw-kpis">
  ${kpi("Cost to serve, all entities", eurM(tot, 2), `FY${year}, after year-end correction`)}
  ${kpi("Year-end correction", eurM(corr, 2), `${pct(100 * corr / d3.sum(c, (d) => d.catalogue_charges_eur))} of catalogue charges`)}
  ${kpi("Disputed", eurM(disputed, 2), `${c.filter((d) => d.disputed).length} entities`)}
  ${kpi("SLAs met, weighted by charges", pct(d3.sum(c, (d) => d.sla_met_pct * d.catalogue_charges_eur) / d3.sum(c, (d) => d.catalogue_charges_eur)))}
</div>

```js
display(html`<table class="lw-score"><thead><tr><th>Entity</th><th class="num">Catalogue charges</th><th class="num">Year-end correction</th><th>Status</th><th class="num">Cost to serve</th><th class="num">Share of product sales</th><th class="num">Per employee served</th><th class="num">SLAs met</th></tr></thead>
<tbody>${c.map((d) => html`<tr><td>${ent.get(d.entity_code).legal_name}</td><td class="num">${eurK(d.catalogue_charges_eur)}</td>
<td class="num">${eurK(d.year_end_correction_eur)}</td><td>${d.disputed ? status("red", "disputed") : status("green", "settled")}</td>
<td class="num"><b>${eurK(d.cost_to_serve_eur)}</b></td><td class="num">${pct(d.cost_pct_of_sales, 2)}</td><td class="num">EUR ${num(d.cost_per_employee_served_eur)}</td><td class="num">${pct(d.sla_met_pct, 0)}</td></tr>`)}</tbody></table>
<p class="lw-note">A positive correction is an extra charge to the entity; a negative one is a refund. Sales and headcount are FY2025 figures for every entity.</p>`);
```

## Charges by process

```js
const cp = f.cts_process.filter((d) => d.fiscal_year === year);
const procs = d3.groupSort(cp, (v) => -d3.sum(v, (d) => d.charge_eur), (d) => d.process);
display(Plot.plot({
  width, height: 60 + 34 * c.length, marginLeft: 70, marginRight: 20,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  x: {label: null, domain: procs, tickFormat: (p) => PROC[p] ?? p, axis: "top"}, y: {label: null, domain: c.map((d) => d.entity_code)},
  color: {type: "sqrt", scheme: "blues", legend: true, label: "Charges (EUR k)", transform: (v) => v / 1e3},
  marks: [Plot.cell(cp, {x: "process", y: "entity_code", fill: "charge_eur", inset: 1.5, rx: 3, tip: true,
      title: (d) => `${d.entity_code} · ${PROC[d.process] ?? d.process}\nCharges EUR ${(d.charge_eur / 1e3).toFixed(0)}k\nSLAs met ${d.sla_met_pct.toFixed(0)}%`}),
    Plot.text(cp, {x: "process", y: "entity_code", text: (d) => `${d.sla_met_pct.toFixed(0)}%`, fill: (d) => (d.charge_eur > 150000 ? "white" : "#191919"), fontSize: 11})]
}));
display(html`<p class="lw-note">Colour shows charges; the figure in each cell is the share of SLAs met for that process and entity.</p>`);
```
