---
title: LifeWithin Group
---

```js
import {europeMap} from "./components/maps.js";
import {monthScrubber, kpi, eurM, pct, num, monthLabel, storyActive, storyCard, link, status} from "./components/ui.js";
import {lines, monthRule} from "./components/charts.js";
import * as d3 from "d3";
import * as Plot from "@observablehq/plot";
import {html} from "htl";
const g = await FileAttachment("data/global.json").json();
const geo = await FileAttachment("data/geo.json").json();
const href = link(0);
```

<p class="lw-kicker">LifeWithin Group · nine European entities · FY2025 and FY2026</p>

# One Portuguese entity, from the map of Europe down to a single desk

<p class="lw-lede">LifeWithin Portugal S.A. runs the group services centre at the Maia Campus and the Matosinhos Logistics Platform beside the port of Leixões. Move the month to watch the services centre, the logistics flows and the results change; open Portugal to go down to sites, rooms, teams and people.</p>

```js
const period = view(monthScrubber(g.periods));
```

```js
const m = g.pt_month.find((d) => d.period === period);
const ytd = g.pt_month.filter((d) => d.period.slice(0, 4) === period.slice(0, 4) && d.period <= period);
const sum = (rows, k) => d3.sum(rows, (d) => d[k]);
const served = g.service_flows.filter((d) => d.period === period);
const trucks = g.es_trucks.find((d) => d.period === period);
```

<div class="lw-kpis">
  ${kpi("Revenue, Portugal", eurM(m.revenue), html`${pct(100 * m.revenue / m.revenue_budget, 0)} of budget this month`)}
  ${kpi("EBITDA year to date", eurM(sum(ytd, "ebitda")), html`budget ${eurM(sum(ytd, "ebitda_budget"))} · margin ${pct(100 * sum(ytd, "ebitda") / sum(ytd, "revenue"))}`)}
  ${kpi("People in post", num(m.heads), "Maia and Matosinhos")}
  ${kpi("Services centre SLAs met", pct(m.centre_sla, 1), `${served.length} entities served`)}
  ${kpi("Services charged to the group", eurM(d3.sum(served, (d) => d.charge_eur), 2), "this month, cost plus 5%")}
  ${kpi("Trucks to Spain", num(trucks?.trucks), `${num(trucks?.pallets)} pallets for ES01`)}
</div>

```js
display(europeMap(geo, g, period, {width, href}));
```

<p class="lw-kicker" style="margin-top:6px">Click the dark Maia marker to open Portugal. Hover any entity for its services this month.</p>

## What is happening in ${monthLabel(period)}

```js
const active = g.storylines.filter((s) => storyActive(s, period));
display(active.length
  ? html`<div class="lw-stories">${active.map((s) => storyCard(s, {href}))}</div>`
  : html`<p class="lw-lede">No storyline is running this month. Press Play to see them come and go.</p>`);
```

## Services centre: charges and SLAs by entity

```js
const order = g.entities.map((e) => e.entity_code);
display(html`<div class="lw-grid2">
  <div><h3>Share of SLAs met, by entity and month (%)</h3>${Plot.plot({
    width: Math.min(width, 640), height: 300, marginLeft: 50, marginBottom: 30,
    style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
    x: {type: "band", label: null, tickFormat: (p) => (p.endsWith("-01") || p.endsWith("-07") ? monthLabel(p) : "")}, y: {label: null, domain: order},
    color: {type: "threshold", domain: [85, 90, 95], range: ["#dc3c3d", "#fbb315", "#9dc8f7", "#1757ac"], legend: true, label: "SLAs met (%)"},
    marks: [Plot.cell(g.service_flows, {x: "period", y: "entity_code", fill: "sla_met_pct", inset: 1, rx: 2, tip: true,
      title: (d) => `${d.entity_code} ${monthLabel(d.period)}\nSLAs met: ${d.sla_met_pct.toFixed(0)}%\nCharges: EUR ${(d.charge_eur / 1e3).toFixed(0)}k`}),
      Plot.cell(order.map((e) => ({period, entity_code: e})), {x: "period", y: "entity_code", fill: "none", stroke: "#191919", strokeWidth: 1.5})]
  })}</div>
  <div><h3>LifeWithin Portugal EBITDA against budget, by month</h3>${lines(
    g.pt_month.flatMap((d) => [
      {period: d.period, series: "EBITDA", value: d.ebitda}, {period: d.period, series: "Budget", value: d.ebitda_budget}]),
    {width: Math.min(width, 640), order: ["EBITDA", "Budget"]})}</div>
</div>`);
```

## The group at a glance

```js
display(html`<table class="lw-score"><thead><tr><th>Entity</th><th>City</th><th class="num">Product sales FY2025</th><th class="num">People</th><th>Served by Maia since</th><th class="num">Charges ${monthLabel(period)}</th><th class="num">SLAs met</th></tr></thead>
<tbody>${g.entities.map((e) => {
  const f = served.find((d) => d.entity_code === e.entity_code);
  return html`<tr><td>${e.entity_code === "PT01" ? html`<a href=${href("portugal")}>${e.legal_name}</a>` : e.legal_name}</td><td>${e.city}</td>
  <td class="num">${eurM(e.product_sales_fy2025_eur_m * 1e6, 0)}</td><td class="num">${num(e.headcount_fy2025)}</td><td>${e.served_by_maia_since.slice(0, 7)}</td>
  <td class="num">${f ? eurM(f.charge_eur, 2) : "not yet"}</td><td class="num">${f ? pct(f.sla_met_pct, 0) : ""}</td></tr>`;
})}</tbody></table>`);
```

<div class="lw-cards" style="margin-top:1.5rem">
  <a class="lw-card" href="./portugal"><h4>Portugal</h4><div class="meta">Two sites, customer regions, inbound gateways and exports</div></a>
  <a class="lw-card" href="./site/MAI"><h4>Maia Campus</h4><div class="meta">Group services centre and head office, three floors</div></a>
  <a class="lw-card" href="./site/MAT"><h4>Matosinhos Logistics Platform</h4><div class="meta">Warehouse, customs and transport beside Leixões</div></a>
  <a class="lw-card" href="./finance/"><h4>Finance</h4><div class="meta">Results, outlook, working capital and cost to serve</div></a>
  <a class="lw-card" href="./review"><h4>FY2026 in review</h4><div class="meta">Every storyline on one timeline and traced in the data</div></a>
</div>
