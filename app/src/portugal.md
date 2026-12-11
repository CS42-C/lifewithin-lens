---
title: Portugal
---

```js
import {portugalMap} from "./components/maps.js";
import {monthScrubber, kpi, eurM, eurK, pct, num, monthLabel, link} from "./components/ui.js";
import {lines, stack} from "./components/charts.js";
import * as d3 from "d3";
import {html} from "htl";
const g = await FileAttachment("data/global.json").json();
const geo = await FileAttachment("data/geo.json").json();
const href = link(0);
const regionName = new Map(g.points.map((p) => [p.point_code, p.name_en]));
```

<div class="lw-crumbs"><a href="./">Europe</a> › Portugal</div>
<p class="lw-kicker">LifeWithin Portugal S.A. · one legal entity, two sites</p>

# Portugal: Maia Campus and Matosinhos Logistics Platform

<p class="lw-lede">Customers on the mainland and the islands are served from Matosinhos; goods arrive through the port of Leixões, Porto Airport and by road from Spain. Exports leave for Angola, Mozambique and Cabo Verde. Click either site to open its floor plan.</p>

```js
const period = view(monthScrubber(g.periods));
```

```js
const m = g.pt_month.find((d) => d.period === period);
const out = g.outbound_month.filter((d) => d.period === period);
const inb = g.inbound_month.filter((d) => d.period === period);
const exp = out.filter((d) => d.trade_flow === "export");
const log = g.logistics_flows.find((d) => d.period === period);
```

<div class="lw-kpis">
  ${kpi("Revenue", eurM(m.revenue), `${pct(100 * m.revenue / m.revenue_budget, 0)} of budget`)}
  ${kpi("Outbound shipments", num(d3.sum(out, (d) => d.shipments)), `${num(d3.sum(out, (d) => d.pallets))} pallets`)}
  ${kpi("Delivered on time", pct(d3.sum(out, (d) => d.on_time_pct * d.shipments) / d3.sum(out, (d) => d.shipments), 1), "all outbound flows")}
  ${kpi("Inbound shipments", num(d3.sum(inb, (d) => d.shipments)), `duty and import VAT ${eurM(d3.sum(inb, (d) => d.duty_eur), 2)}`)}
  ${kpi("Days sales outstanding", num(m.dso_days), `public hospitals ${num(m.dso_public_days)} days`)}
  ${kpi("Logistics billed to Spain", eurK(log?.charge_eur), "contract logistics for ES01")}
</div>

```js
display(portugalMap(geo, g, period, {width: Math.min(width, 900), href}));
```

<div class="lw-grid2">
<div>

## Inbound gateways, ${monthLabel(period)}

```js
display(html`<table class="lw-score"><thead><tr><th>Gateway</th><th class="num">Shipments</th><th class="num">Pallets</th><th class="num">Duty and import VAT</th><th class="num">Clearance hours</th></tr></thead>
<tbody>${inb.map((d) => html`<tr><td>${regionName.get(d.gateway) ?? "Road from Spain"}</td><td class="num">${num(d.shipments)}</td><td class="num">${num(d.pallets)}</td>
<td class="num">${eurK(d.duty_eur)}</td><td class="num">${num(d.clearance_hours, 1)}</td></tr>`)}</tbody></table>`);
```

</div>
<div>

## Exports, ${monthLabel(period)}

```js
display(html`<table class="lw-score"><thead><tr><th>Destination</th><th class="num">Shipments</th><th class="num">Pallets</th><th class="num">Freight</th><th class="num">On time</th></tr></thead>
<tbody>${exp.map((d) => html`<tr><td>${regionName.get(d.region_code)}</td><td class="num">${num(d.shipments)}</td><td class="num">${num(d.pallets)}</td>
<td class="num">${eurK(d.freight_eur)}</td><td class="num">${pct(d.on_time_pct, 0)}</td></tr>`)}</tbody></table>`);
```

</div>
</div>

## Revenue by customer region

```js
const regions = d3.flatRollup(g.region_month, (v) => d3.sum(v, (d) => d.revenue), (d) => d.period,
  (d) => (d.region_code.startsWith("PT") ? regionName.get(d.region_code) : "Exports")).map(([period, series, value]) => ({period, series, value}));
const order = d3.groupSort(regions, (v) => -d3.sum(v, (d) => d.value), (d) => d.series);
display(stack(regions, {width, order}));
```

## Working capital

```js
display(lines(g.pt_month.flatMap((d) => [
  {period: d.period, series: "DSO", value: d.dso_days},
  {period: d.period, series: "DSO public hospitals", value: d.dso_public_days},
  {period: d.period, series: "DIO", value: d.dio_days},
  {period: d.period, series: "Cash conversion cycle", value: d.ccc_days}]), {width, yFormat: "~f"}));
```

<div class="lw-cards" style="margin-top:1.5rem">
  <a class="lw-card" href="./site/MAI"><h4>Maia Campus</h4><div class="meta">About 400 people: group services centre and the Portuguese head office</div></a>
  <a class="lw-card" href="./site/MAT"><h4>Matosinhos Logistics Platform</h4><div class="meta">About 200 people: receiving, storage, picking, dispatch, customs and transport</div></a>
</div>
