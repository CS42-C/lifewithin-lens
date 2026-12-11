---
title: Finance · Working capital
---

```js
import {monthScrubber, kpi, eurM, pct, num, monthLabel} from "../components/ui.js";
import {lines, stack, monthRule} from "../components/charts.js";
import {fmtM, variance} from "../components/finance.js";
import * as Plot from "@observablehq/plot";
import * as d3 from "d3";
import {html} from "htl";
const f = await FileAttachment("../data/finance.json").json();
const g = await FileAttachment("../data/global.json").json();
const segName = new Map(f.segments.map((s) => [s.segment_code, s.name_en]));
const BUCKETS = [...new Set(f.ageing.map((d) => d.bucket))].sort();
const bl = (b) => b.replace(/^\d /, "").replace("not due", "not due").replace(/^(\d+-\d+)$/, "$1 days").replace("over 180", "over 180 days");
```

<div class="lw-crumbs"><a href="../">Europe</a> › <a href="../portugal">Portugal</a> › <a href="./">Finance</a> › Working capital</div>
<p class="lw-kicker">LifeWithin Portugal S.A. · receivables, inventory, payables and the balance sheet</p>

# Working capital and balance sheet

<div class="lw-subnav"><a href="./">Results</a><a href="./outlook">Outlook and forecasts</a><a class="on" href="./working-capital">Working capital and balance sheet</a><a href="./cost-to-serve">Services centre cost to serve</a></div>

<p class="lw-lede">Public hospitals stretch payments through 2026 (S01) while the inventory programme (S07) takes about twelve days out of stock. Move the month to see both play out.</p>

```js
const period = view(monthScrubber(g.periods));
```

```js
const w = f.wc.find((d) => d.period === period);
const w0 = f.wc[0];
```

<div class="lw-kpis">
  ${kpi("Trade working capital", eurM(w.trade_working_capital), `${(w.trade_working_capital - w0.trade_working_capital) >= 0 ? "+" : ""}${fmtM(w.trade_working_capital - w0.trade_working_capital)} m since Jan 2025`)}
  ${kpi("Days sales outstanding", num(w.dso_days), `public hospitals ${num(w.dso_public_days)}`)}
  ${kpi("Days inventory outstanding", num(w.dio_days), eurM(w.inventory))}
  ${kpi("Days payables outstanding", num(w.dpo_days), eurM(w.trade_payables))}
  ${kpi("Cash conversion cycle", `${num(w.ccc_days)} days`, `${w.ccc_days - w0.ccc_days >= 0 ? "+" : ""}${num(w.ccc_days - w0.ccc_days)} since Jan 2025`)}
  ${kpi("Cash pool with the group", eurM(w.cash_pool), w.cash_pool < 0 ? "negative: PT01 is drawing on the group pool" : "deposited with the group pool")}
</div>

<div class="lw-grid2">
<div>

## Days

```js
display(lines(f.wc.flatMap((d) => [
  {period: d.period, series: "DSO", value: d.dso_days}, {period: d.period, series: "DSO public hospitals", value: d.dso_public_days},
  {period: d.period, series: "DIO", value: d.dio_days}, {period: d.period, series: "DPO", value: d.dpo_days},
  {period: d.period, series: "Cash conversion cycle", value: d.ccc_days}]), {width: Math.min(width, 640), yFormat: "~f"}));
```

</div>
<div>

## Receivables by age at month end

```js
const age = d3.flatRollup(f.ageing, (v) => d3.sum(v, (d) => d.open_eur), (d) => d.period, (d) => bl(d.bucket)).map(([period, series, value]) => ({period, series, value}));
display(stack(age, {width: Math.min(width, 640), ordinal: true, order: BUCKETS.map(bl)}));
```

</div>
</div>

## Receivables by customer segment, ${monthLabel(period)}

```js
const seg = f.ageing.filter((d) => d.period === period);
const segs = [...new Set(seg.map((d) => d.segment_code))];
display(html`<table class="lw-score"><thead><tr><th>Segment</th>${BUCKETS.map((b) => html`<th class="num">${bl(b)}</th>`)}<th class="num">Total</th><th class="num">Overdue</th><th class="num">Disputed</th></tr></thead>
<tbody>${segs.map((s) => {
  const r = seg.filter((d) => d.segment_code === s);
  const tot = d3.sum(r, (d) => d.open_eur), due = d3.sum(r.filter((d) => !d.bucket.startsWith("0")), (d) => d.open_eur);
  return html`<tr><td>${segName.get(s) ?? s}</td>${BUCKETS.map((b) => html`<td class="num">${fmtM(r.find((d) => d.bucket === b)?.open_eur ?? 0)}</td>`)}
  <td class="num"><b>${fmtM(tot)}</b></td><td class="num">${pct(100 * due / tot, 0)}</td><td class="num">${fmtM(d3.sum(r, (d) => d.disputed_eur))}</td></tr>`;
})}</tbody></table><p class="lw-note">EUR m.</p>`);
```

## Payables: invoice processing

```js
const types = ["goods", "freight_in", "freight_out", "services"];
display(html`<div class="lw-grid2">
<div><h3>Touchless invoices (%)</h3>${lines(f.ap.map((d) => ({period: d.period, series: d.invoice_type.replace("_", " "), value: d.touchless_pct})), {width: Math.min(width, 640), yFormat: "~f", order: types.map((t) => t.replace("_", " "))})}</div>
<div><h3>Paid after the due date (%)</h3>${lines(f.ap.map((d) => ({period: d.period, series: d.invoice_type.replace("_", " "), value: d.paid_late_pct})), {width: Math.min(width, 640), yFormat: "~f", order: types.map((t) => t.replace("_", " "))})}</div>
</div>`);
const dm = f.ap.filter((d) => d.period === period);
display(html`<p class="lw-lede" style="font-size:14px">${monthLabel(period)}: ${num(d3.sum(dm, (d) => d.invoices))} supplier invoices for ${eurM(d3.sum(dm, (d) => d.amount_eur))}. Early payment discounts taken: ${eurM(d3.sum(dm, (d) => d.discount_taken_eur), 2)} of ${eurM(d3.sum(dm, (d) => d.discount_available_eur), 2)} available.</p>`);
```

## Balance sheet, ${monthLabel(period)}

```js
const bs = f.bs.filter((d) => d.period === period);
const open = f.bs.filter((d) => d.period === "2025-01");
const side = (s) => bs.filter((d) => d.side === s);
const tbl = (s, title) => html`<div><h3>${title}</h3><table class="lw-score"><thead><tr><th>EUR m</th><th class="num">${monthLabel(period)}</th><th class="num">Jan 2025</th><th class="num">Change</th></tr></thead>
<tbody>${side(s).map((d) => { const o = open.find((x) => x.fpa_line === d.fpa_line)?.balance_eur ?? 0;
  return html`<tr><td>${d.name_en}</td><td class="num">${fmtM(d.balance_eur)}</td><td class="num">${fmtM(o)}</td><td class="num">${fmtM(d.balance_eur - o)}</td></tr>`; })}
<tr class="calc"><td><b>Total</b></td><td class="num"><b>${fmtM(d3.sum(side(s), (d) => d.balance_eur))}</b></td><td class="num">${fmtM(d3.sum(open.filter((d) => d.side === s), (d) => d.balance_eur))}</td><td></td></tr></tbody></table></div>`;
const sides = [...new Set(bs.map((d) => d.side))];
display(html`<p class="lw-note">Other assets include the cash pool position, which turns negative when dividends and receivables growth outrun cash generation.</p>`);
display(html`<div class="lw-grid2">${sides.map((s) => tbl(s, s === "asset" ? "Assets" : "Equity and liabilities"))}</div>`);
```
