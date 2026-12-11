---
title: Team
---

```js
import {monthScrubber, kpi, num, pct, eurK, eurM, monthLabel, link, status, formatValue, locked, storyCard, tabs} from "../components/ui.js";
import {totals, statement} from "../components/finance.js";
import {lines, stack, bars, sparkline, driverBars, monthRule} from "../components/charts.js";
import * as Plot from "@observablehq/plot";
import * as d3 from "d3";
import {html} from "htl";
const g = await FileAttachment("../data/global.json").json();
const t = await FileAttachment(`../data/team/${observable.params.team}.json`).json();
const href = link(1);
const team = t.team;
const siteName = team.site_name.replace("LifeWithin ", "");
const tm = t.team_month;
const active = t.people.filter((p) => p.status === "active");
```

```js
display(html`<div class="lw-crumbs"><a href="../">Europe</a> › <a href="../portugal">Portugal</a> › <a href=${href(`site/${team.site_code}`)}>${siteName}</a> › <a href=${href(`room/${team.room_code}`)}>${team.room_name}</a> › ${team.name_en}</div>`);
```
```js
display(html`<p class="lw-kicker">${team.room_name} · ${team.delivery_model.replace("_", " ")} · desks for ${team.desk_countries.replaceAll(";", ", ")} · led by <a href=${href(`person/${team.team_code}/${t.lead.employee_id}`)}>${t.lead.display_name}</a></p>`);
```

# ${team.name_en}

```js
const period = view(monthScrubber(g.periods));
```

```js
const m = tm.find((d) => d.period === period);
const ytd = tm.filter((d) => d.period.slice(0, 4) === period.slice(0, 4) && d.period <= period);
```

<div class="lw-kpis">
  ${kpi("People in post", num(m.heads), `${num(m.fte, 1)} FTE · plan ${num(m.planned_heads)}`)}
  ${kpi("Items completed", num(m.items), `${pct(m.complex_share_pct, 1)} complex`)}
  ${kpi("Productivity", pct(m.productivity_pct, 1), "earned minutes against worked minutes")}
  ${kpi("Right first time", pct(m.ftr_pct, 1))}
  ${kpi("Absence", pct(m.absence_pct, 1), `${num(m.overtime_h)} overtime hours`)}
  ${kpi("Cost year to date", eurK(d3.sum(ytd, (d) => d.operating_cost)), `budget ${eurK(d3.sum(ytd, (d) => d.budget_cost))} · ${num(m.cost_per_item, 2)} EUR per item`)}
</div>

## KPI scorecard, ${monthLabel(period)}

```js
const mm = d3.group(t.metric_month, (d) => d.metric_code);
display(html`<table class="lw-score"><thead><tr><th>Metric</th><th class="num">Target</th><th class="num">Red at</th><th class="num">Value</th><th>24 months</th><th>Source</th></tr></thead>
<tbody>${t.metrics.map((k) => {
  const series = mm.get(k.metric_code) ?? [];
  const v = series.find((d) => d.period === period);
  return html`<tr title=${k.definition_en}><td>${k.headline ? html`<b>${k.name_en}</b>` : k.name_en}${k.override_reason ? html`<div style="font-size:11px;color:#5c5c5c">${k.override_reason}</div>` : ""}</td>
    <td class="num">${formatValue(k.target, k.unit, k.decimals)}</td><td class="num">${formatValue(k.red_threshold, k.unit, k.decimals)}</td>
    <td class="num">${v ? status(v.status, formatValue(v.value, k.unit, k.decimals)) : "n/a"}</td>
    <td>${sparkline(series, {target: k.target})}</td><td style="font-size:12px;color:#5c5c5c">${v?.source ?? ""}</td></tr>`;
})}</tbody></table>`);
```

```js
if (t.storylines.length) display(html`<h2>Storylines that touch this team</h2><div class="lw-stories">${t.storylines.map((s) => storyCard(s, {href}))}</div>`);
```

<div class="lw-grid2">
<div>

## Headline KPI

```js
const head = t.metrics.find((k) => k.headline);
display(html`<p class="lw-lede" style="font-size:14px">${head.name_en}: ${head.definition_en}.</p>`);
display(Plot.plot({
  width: Math.min(width, 640), height: 260, marginLeft: 50, marginRight: 20,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  x: {type: "utc", tickFormat: "%b %y", label: null}, y: {grid: true, label: null},
  marks: [
    Plot.ruleY([head.target], {stroke: "#0aac23", strokeDasharray: "4,3"}),
    Plot.ruleY([head.red_threshold], {stroke: "#dc3c3d", strokeDasharray: "4,3"}),
    monthRule(period),
    Plot.lineY(mm.get(head.metric_code), {x: (d) => new Date(`${d.period}-01`), y: "value", stroke: "#257de0", strokeWidth: 2}),
    Plot.dot(mm.get(head.metric_code), {x: (d) => new Date(`${d.period}-01`), y: "value", r: 4, fill: (d) => ({green: "#0aac23", amber: "#fbb315", red: "#dc3c3d"})[d.status], stroke: "#fff", tip: true,
      title: (d) => `${monthLabel(d.period)}: ${formatValue(d.value, head.unit, head.decimals)} (${d.status})`})
  ]
}));
display(html`<div class="lw-legend"><span><i style="background:#0aac23"></i>target</span><span><i style="background:#dc3c3d"></i>red threshold</span></div>`);
```

</div>
<div>

## Work by complexity

```js
display(stack(t.work_month.map((d) => ({period: d.period, series: d.complexity, value: d.items})), {width: Math.min(width, 640), ordinal: true, order: ["simple", "medium", "complex"]}));
```

</div>
<div>

## Productivity and right first time

```js
display(lines(tm.flatMap((d) => [{period: d.period, series: "Productivity", value: d.productivity_pct}, {period: d.period, series: "Right first time", value: d.ftr_pct}]), {width: Math.min(width, 640), yFormat: "~f", target: 100}));
```

</div>
<div>

## Cost against budget

```js
display(lines(tm.flatMap((d) => [{period: d.period, series: "Operating cost", value: d.operating_cost}, {period: d.period, series: "Budget", value: d.budget_cost}, {period: d.period, series: "Personnel", value: d.personnel_cost}]), {width: Math.min(width, 640), order: ["Operating cost", "Budget", "Personnel"]}));
```

</div>
</div>

## What this team handles

```js
function block(b) {
  const w = Math.min(width, 980);
  const yFormat = b.unit === "%" || b.unit === "days" || b.unit === "hours" ? "~f" : "~s";
  let chart;
  if (b.kind === "table") {
    const cols = Object.keys(b.rows[0] ?? {});
    chart = html`<table class="lw-score"><thead><tr>${cols.map((c) => html`<th>${c.replaceAll("_", " ")}</th>`)}</tr></thead>
      <tbody>${b.rows.map((r) => html`<tr>${cols.map((c) => html`<td class=${typeof r[c] === "number" ? "num" : ""}>${typeof r[c] === "number" ? num(r[c], Math.abs(r[c]) < 100 && r[c] % 1 ? 1 : 0) : r[c] ?? ""}</td>`)}</tr>`)}</tbody></table>`;
  } else if (b.kind === "bridge") {
    chart = driverBars(b.rows, {width: w});
  } else if (b.kind === "outlook") {
    chart = Plot.plot({width: w, height: 260, marginLeft: 60, marginBottom: 40,
      style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
      x: {label: null, domain: b.rows.map((d) => String(d.label ?? d.version_code ?? d.scenario_code).replace("Forecast ", ""))}, y: {grid: true, label: null, tickFormat: (v) => `${(v / 1e6).toFixed(1)}m`, zero: false},
      marks: [Plot.lineY(b.rows, {x: (d) => String(d.label ?? d.version_code ?? d.scenario_code).replace("Forecast ", ""), y: "value", stroke: "#257de0", strokeWidth: 2}),
        Plot.dot(b.rows, {x: (d) => String(d.label ?? d.version_code ?? d.scenario_code).replace("Forecast ", ""), y: "value", r: 4, fill: "#257de0", tip: true})]});
  } else {
    const names = [...new Set(b.rows.map((d) => d.series))].sort((a, c) => (a === "actual" ? -1 : c === "actual" ? 1 : 0));
    if (b.kind === "stack" || (b.kind === "bar" && names.length > 1 && names[0] !== undefined)) chart = stack(b.rows, {width: w, yFormat, ordinal: !!b.ordinal, order: names});
    else if (b.kind === "bar") chart = bars(b.rows, {width: w, yFormat});
    else chart = lines(b.rows, {width: w, yFormat, domainY: b.domain ?? undefined, order: names});
  }
  return html`<div style="margin-bottom:1.6rem"><h3>${b.title}</h3>${b.note ? html`<p class="lw-lede" style="font-size:13px">${b.note}</p>` : ""}${chart}</div>`;
}
display(html`${t.domain.map(block)}`);
```

```js
if (t.services.length) {
  const sm = t.service_month.filter((d) => d.period === period);
  display(html`<h2>Services charged to group entities</h2>
  <p class="lw-lede" style="font-size:14px">${t.services.map((s) => `${s.name_en}: ${s.unit_rate_eur} EUR per ${s.driver_en}`).join(" · ")}. Charges at catalogue rate plus ${t.services[0].ic_markup_pct}%.</p>
  ${stack(d3.flatRollup(t.service_month, (v) => d3.sum(v, (d) => d.charge_eur), (d) => d.period, (d) => d.entity_code).map(([period, series, value]) => ({period, series, value})), {width})}
  <table class="lw-score"><thead><tr><th>Entity</th><th class="num">Quantity</th><th class="num">Charge</th><th class="num">SLA value</th><th class="num">Threshold</th><th>SLA</th></tr></thead>
  <tbody>${sm.map((d) => html`<tr><td>${d.entity_code}</td><td class="num">${num(d.quantity)}</td><td class="num">${eurK(d.charge_eur)}</td>
  <td class="num">${d.sla_value == null ? "" : num(d.sla_value, 1)}</td><td class="num">${d.sla_threshold == null ? "" : num(d.sla_threshold, 1)}</td>
  <td>${d.sla_value == null ? "" : status(d.sla_met ? "green" : "red", d.sla_met ? "met" : "missed")}</td></tr>`)}</tbody></table>`);
}
if (t.services.length) {
  display(html`<h3>SLA met by entity and month</h3>`);
  display(Plot.plot({
    width, height: 50 + 26 * new Set(t.service_month.map((d) => d.entity_code)).size, marginLeft: 50,
    style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
    x: {type: "band", label: null, tickFormat: (p) => (p.endsWith("-01") || p.endsWith("-07") ? monthLabel(p) : "")}, y: {label: null},
    marks: [Plot.cell(t.service_month.filter((d) => d.sla_value != null), Plot.group({fill: "mean"}, {x: "period", y: "entity_code", fill: "sla_met", inset: 1, rx: 2})),
      Plot.cell(t.service_month.filter((d) => d.sla_value != null && d.period === period), Plot.group({}, {x: "period", y: "entity_code", stroke: "#191919", strokeWidth: 1.5, fill: null}))],
    color: {type: "threshold", domain: [0.5, 0.999], range: ["#dc3c3d", "#fbb315", "#0aac23"]}
  }));
  display(html`<div class="lw-legend"><span><i style="background:#0aac23"></i>all SLAs met</span><span><i style="background:#fbb315"></i>some missed</span><span><i style="background:#dc3c3d"></i>most missed</span></div>`);
}
if (t.logistics.length) {
  display(html`<h2>Contract logistics billed to LifeWithin Spain</h2>
  ${stack(t.logistics.map((d) => ({period: d.period, series: d.name_en, value: d.charge_eur})), {width})}`);
}
```

## Cost centre statement

```js
const plYear = view(tabs([2026, 2025], {format: (y) => `FY${y}`}));
```

```js
{
  const act = totals(t.fpa_lines, t.pl.filter((d) => d.scenario_code === "ACT" && d.fiscal_year === plYear));
  const bud = totals(t.fpa_lines, t.pl.filter((d) => d.scenario_code === `BUD${String(plYear).slice(2)}`));
  const lines = t.fpa_lines.filter((l) => !["EBIT", "FIN", "EBT", "TAX_IT", "NI"].includes(l.line_code));
  display(statement(lines, [{label: "Actual", map: act}, {label: "Budget", map: bud}]));
  display(html`<p class="lw-note">Everything booked to ${team.name_en}'s cost centre, in EUR m. Services income is what the team's catalogue services charged group entities; internal allocations move shared costs (facilities, IT, site management) to the teams that use them. The EBITDA line is the cost centre's net contribution.</p>`);
}
```

## People

```js
const pm = new Map(t.person_month.filter((d) => d.period === period).map((d) => [d.employee_id, d]));
const att = new Map(t.person_attendance.filter((d) => d.period === period).map((d) => [d.employee_id, d]));
const roster = t.people.filter((p) => p.status === "active" || pm.has(p.employee_id));
display(html`<table class="lw-score"><thead><tr><th>Name</th><th>Role</th><th class="num">Tenure</th><th>Shift</th><th class="num">Items</th><th class="num">Complex</th><th class="num">Productivity</th><th class="num">Against team</th><th class="num">Right first time</th>
${t.public ? "" : html`<th>Grade</th><th class="num">Annual base salary</th><th class="num">Absence h</th>`}</tr></thead>
<tbody>${roster.map((p) => {
  const d = pm.get(p.employee_id), a = att.get(p.employee_id);
  const vs = d?.productivity_vs_team_pct;
  return html`<tr><td><a href=${href(`person/${team.team_code}/${p.employee_id}`)}>${p.display_name}</a>${p.status !== "active" ? html` <span style="color:#5c5c5c;font-size:11px">(left ${p.leave_date})</span>` : ""}${p.is_team_lead ? html` <span style="color:#5c5c5c;font-size:11px">lead</span>` : ""}</td>
  <td>${p.title_en}</td><td class="num">${num(p.tenure_years, 1)} y</td><td>${p.shift}</td>
  <td class="num">${num(d?.items)}</td><td class="num">${num(d?.complex_items)}</td><td class="num">${pct(d?.productivity_pct, 0)}</td>
  <td class="num">${vs == null ? "" : status(vs >= 97 ? "green" : vs >= 90 ? "amber" : "red", pct(vs, 0))}</td><td class="num">${pct(d?.ftr_pct, 1)}</td>
  ${t.public ? "" : html`<td>${p.grade}</td><td class="num">${num(p.base_salary_eur)}</td><td class="num">${num(a?.absence_h, 1)}</td>`}</tr>`;
})}</tbody></table>`);
```

<div class="lw-grid2">
<div>

## Performance ratings by semester

```js
display(Plot.plot({
  width: Math.min(width, 640), height: 240, marginLeft: 40,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  fx: {label: null}, x: {label: "rating (1 to 5)", domain: [1, 2, 3, 4, 5]}, y: {grid: true, label: "people"},
  marks: [Plot.barY(t.rating_distribution, {fx: "semester", x: "overall_rating", y: "people", fill: (d) => ["#ec4647", "#f2a600", "#9dc8f7", "#338ced", "#0e3d7e"][d.overall_rating - 1], rx: 2, tip: true}), Plot.ruleY([0])]
}));
display(t.public ? html`<p style="font-size:12px;color:#5c5c5c">Public mode shows the distribution only. Individual ratings, objectives and potential are part of the demo build.</p>` : "");
```

</div>
<div>

## Training hours by category

```js
const tr = d3.flatRollup(t.training.filter((d) => d.status === "completed"), (v) => d3.sum(v, (d) => d.hours), (d) => d.session_date.slice(0, 7), (d) => d.category).map(([period, series, value]) => ({period, series, value}));
display(tr.length ? stack(tr, {width: Math.min(width, 640), height: 240}) : html`<p>No training recorded.</p>`);
```

</div>
</div>

## Skills: team average by semester

```js
const sk = d3.flatRollup(t.skills, (v) => d3.mean(v, (d) => d.level), (d) => d.name_en, (d) => d.semester).map(([skill, semester, level]) => ({skill, semester, level}));
display(Plot.plot({
  width, height: 40 + 26 * new Set(sk.map((d) => d.skill)).size, marginLeft: 220,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  x: {label: null, domain: [...new Set(sk.map((d) => d.semester))].sort()}, y: {label: null},
  color: {type: "linear", domain: [1, 5], range: ["#cce3fd", "#0e3d7e"], legend: true, label: "average level"},
  marks: [Plot.cell(sk, {x: "semester", y: "skill", fill: "level", inset: 1.5, rx: 3, tip: true}),
    Plot.text(sk, {x: "semester", y: "skill", text: (d) => d.level.toFixed(1), fill: (d) => (d.level > 3.2 ? "white" : "#191919")})]
}));
```
