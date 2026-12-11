---
title: FY2026 in review
---

```js
import {kpi, eurM, pct, num, monthLabel, status, storyCard, link} from "./components/ui.js";
import {variance} from "./components/finance.js";
import * as Plot from "@observablehq/plot";
import * as d3 from "d3";
import {html} from "htl";
const g = await FileAttachment("data/global.json").json();
const r = await FileAttachment("data/review.json").json();
const href = link(0);
const teamName = new Map(g.teams.map((t) => [t.team_code, t.name_en]));
const POL = {good: "#0aac23", bad: "#dc3c3d", mixed: "#fbb315"};
const fy = (y) => g.pt_month.filter((d) => d.period.startsWith(y));
const sum = (rows, k) => d3.sum(rows, (d) => d[k]);
const a25 = fy("2025"), a26 = fy("2026");
```

<div class="lw-crumbs"><a href="./">Europe</a> › FY2026 in review</div>
<p class="lw-kicker">LifeWithin Portugal S.A. · January to December 2026 against 2025</p>

# FY2026 in review

<p class="lw-lede">Sixteen storylines ran through the two years: some good, some bad, most of them visible in more than one place. This page puts them on one timeline, traces each in the data, and shows which teams moved most.</p>

<div class="lw-kpis">
  ${kpi("Revenue FY2026", eurM(sum(a26, "revenue")), html`${pct(100 * (sum(a26, "revenue") / sum(a25, "revenue") - 1))} on FY2025`)}
  ${kpi("EBITDA FY2026", eurM(sum(a26, "ebitda")), html`${variance(sum(a26, "ebitda") - sum(a26, "ebitda_budget"))} m against budget`)}
  ${kpi("EBITDA margin", pct(100 * sum(a26, "ebitda") / sum(a26, "revenue")), `FY2025 ${pct(100 * sum(a25, "ebitda") / sum(a25, "revenue"))}`)}
  ${kpi("People in post, December", num(a26.at(-1).heads), `December 2025: ${num(a25.at(-1).heads)}`)}
  ${kpi("Services centre SLAs met", pct(d3.mean(a26, (d) => d.centre_sla)), `FY2025 ${pct(d3.mean(a25, (d) => d.centre_sla))}`)}
  ${kpi("Headline KPIs on target, December", `${r.health.at(-1).headline_green} of ${r.health.at(-1).teams}`, `December 2025: ${r.health[11].headline_green}`)}
</div>

## The two years on one timeline

```js
const st = g.storylines.map((s) => ({...s, start: new Date(`${s.start_month}-01`), end: d3.utcMonth.offset(new Date(`${s.end_month}-01`), 1),
  p0: new Date(`${s.peak_from}-01`), p1: d3.utcMonth.offset(new Date(`${s.peak_to}-01`), 1), label: `${s.story_id} ${s.title_en}`}));
display(Plot.plot({
  width, height: 40 + 28 * st.length, marginLeft: 290, marginTop: 30,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  x: {type: "utc", domain: [new Date("2025-01-01"), new Date("2027-01-01")], tickFormat: "%b %y", grid: true, axis: "top", label: null},
  y: {label: null, domain: st.map((d) => d.label)},
  marks: [
    Plot.ruleX([new Date("2026-01-01")], {stroke: "#5c5c5c"}),
    Plot.barX(st, {y: "label", x1: "start", x2: "end", fill: (d) => POL[d.polarity], fillOpacity: 0.3, rx: 3, insetTop: 4, insetBottom: 4}),
    Plot.barX(st, {y: "label", x1: "p0", x2: "p1", fill: (d) => POL[d.polarity], rx: 3, insetTop: 4, insetBottom: 4, tip: true,
      title: (d) => `${d.story_id} ${d.title_en}\n${monthLabel(d.start_month)} to ${monthLabel(d.end_month)} (peak ${monthLabel(d.peak_from)} to ${monthLabel(d.peak_to)})\n${d.narrative_en}`})
  ]
}));
display(html`<div class="lw-legend"><span><i style="background:${POL.good}"></i>good</span><span><i style="background:${POL.bad}"></i>bad</span><span><i style="background:${POL.mixed}"></i>mixed</span><span>solid: peak months · faded: build-up and recovery</span></div>`);
```

## Each storyline, traced in the data

```js
const groups = d3.groups(r.trace, (d) => d.story_id);
const meta = new Map(g.storylines.map((s) => [s.story_id, s]));
display(html`<div class="lw-cards">${groups.map(([id, rows]) => {
  const s = meta.get(id);
  const team = rows[0].team_code;
  const t = rows.filter((d) => d.team_code === team);
  const chart = Plot.plot({
    width: 300, height: 130, marginLeft: 36, marginRight: 8, marginBottom: 20,
    style: {fontFamily: "var(--sans-serif)", fontSize: "10px", background: "transparent"},
    x: {type: "utc", domain: [new Date("2025-01-01"), new Date("2027-01-01")], ticks: [new Date("2025-01-01"), new Date("2026-01-01"), new Date("2026-12-01")], tickFormat: "%b %y", label: null}, y: {label: null, ticks: 3, grid: true},
    marks: [
      Plot.rectX([s], {x1: () => new Date(`${s.start_month}-01`), x2: () => d3.utcMonth.offset(new Date(`${s.end_month}-01`), 1), fill: POL[s.polarity], fillOpacity: 0.1}),
      Plot.ruleY([t[0].target], {stroke: "#5c5c5c", strokeDasharray: "3,3"}),
      Plot.lineY(t, {x: (d) => new Date(`${d.period}-01`), y: "value", stroke: "#257de0", strokeWidth: 1.5}),
      Plot.dot(t, {x: (d) => new Date(`${d.period}-01`), y: "value", r: 2.2, fill: (d) => ({green: "#0aac23", amber: "#fbb315", red: "#dc3c3d"})[d.status]})
    ]
  });
  return html`<a class="lw-card" href=${href(`team/${team}`)}><h4>${id} · ${s.title_en}</h4><div class="meta">${rows[0].metric_code} in ${teamName.get(team)} · dashed line: target</div>${chart}</a>`;
})}</div>`);
display(html`<p class="lw-note">S00 and S04 act through the services centre as a whole and through exchange rates, so they show on the Europe page and in the EBITDA bridge rather than in a single team KPI.</p>`);
```

## KPI health across all 69 teams

```js
const hs = r.health.flatMap((d) => ["green", "amber", "red"].map((k) => ({period: d.period, status: k, share: 100 * d[k] / (d.green + d.amber + d.red)})));
display(Plot.plot({
  width, height: 240, marginLeft: 40,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  x: {type: "utc", tickFormat: "%b %y", label: null}, y: {grid: true, label: "% of KPI readings", domain: [0, 100]},
  color: {domain: ["green", "amber", "red"], range: ["#0aac23", "#fbb315", "#dc3c3d"]},
  marks: [Plot.areaY(hs, {x: (d) => new Date(`${d.period}-01`), y: "share", fill: "status", order: ["green", "amber", "red"], tip: true, title: (d) => `${monthLabel(d.period)} · ${d.status}: ${d.share.toFixed(0)}%`})]
}));
display(html`<div class="lw-legend"><span><i style="background:#0aac23"></i>on target</span><span><i style="background:#fbb315"></i>watch</span><span><i style="background:#dc3c3d"></i>off target</span></div>`);
```

## Teams that moved most, FY2026 against FY2025

```js
const mv = r.movers.map((d) => ({...d, dprod: d.prod26 - d.prod25}));
const up = [...mv].sort((a, b) => d3.descending(a.dprod, b.dprod)).slice(0, 8);
const down = [...mv].sort((a, b) => d3.ascending(a.dprod, b.dprod)).slice(0, 8);
const tbl = (rows, title) => html`<div><h3>${title}</h3><table class="lw-score"><thead><tr><th>Team</th><th class="num">Productivity FY25</th><th class="num">FY26</th><th class="num">Change</th><th>Headline KPI Dec 25 → Dec 26</th></tr></thead>
<tbody>${rows.map((d) => html`<tr><td><a href=${href(`team/${d.team_code}`)}>${d.team}</a><div class="lw-note">${d.room}</div></td><td class="num">${pct(d.prod25, 0)}</td><td class="num">${pct(d.prod26, 0)}</td>
<td class="num" style="white-space:nowrap"><span style="color:${d.dprod >= 0 ? "#0a7d1c" : "#c22d2e"};font-weight:500">${d.dprod >= 0 ? "+" : ""}${d.dprod.toFixed(1)} pp</span></td><td>${status(d.head25, d.head25)} → ${status(d.head26, d.head26)}</td></tr>`)}</tbody></table></div>`;
display(html`<div class="lw-grid2">${tbl(up, "Biggest gains")}${tbl(down, "Biggest falls")}</div>`);
```

## People

```js
const fl = r.flows.filter((d) => d.fy);
const reasons = [...new Set(fl.filter((d) => d.flow === "left").map((d) => d.reason))];
const label = (s) => s.replaceAll("_", " ");
display(html`<div class="lw-grid2"><div><h3>Joiners and leavers by site</h3>${Plot.plot({
  width: Math.min(width, 640), height: 240, marginLeft: 40,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  fx: {label: null, tickFormat: (d) => `FY${d}`}, x: {label: null, domain: ["joined", "left"]}, y: {grid: true, label: "people"},
  color: {domain: ["MAI", "MAT"], range: ["#257de0", "#f47230"], legend: true, tickFormat: (d) => (d === "MAI" ? "Maia" : "Matosinhos")},
  marks: [Plot.barY(fl, Plot.groupX({y: "sum"}, {fx: "fy", x: "flow", y: "people", fill: "site_code", tip: true})), Plot.ruleY([0])]
})}</div>
<div><h3>Why people left</h3><table class="lw-score"><thead><tr><th>Reason</th><th class="num">FY2025</th><th class="num">FY2026</th></tr></thead><tbody>
${reasons.map((x) => html`<tr><td>${label(x)}</td>${[2025, 2026].map((y) => html`<td class="num">${num(d3.sum(fl.filter((d) => d.flow === "left" && d.reason === x && d.fy === y), (d) => d.people))}</td>`)}</tr>`)}</tbody></table></div></div>`);
display(html`<h3>Training hours completed</h3><table class="lw-score"><thead><tr><th>Category</th><th class="num">FY2025 hours</th><th class="num">FY2026 hours</th><th class="num">People trained FY2026</th></tr></thead><tbody>
${[...new Set(r.training.map((d) => d.category))].map((c) => { const a = r.training.find((d) => d.fy === 2025 && d.category === c), b = r.training.find((d) => d.fy === 2026 && d.category === c);
  return html`<tr><td>${c}</td><td class="num">${num(a?.hours)}</td><td class="num">${num(b?.hours)}</td><td class="num">${num(b?.people)}</td></tr>`; })}</tbody></table>
<p class="lw-note">The learning academy (S15) started in February 2026, which is why it has no FY2025 hours.</p>`);
```

## Storylines in full

```js
display(html`<div class="lw-stories">${g.storylines.map((s) => storyCard(s, {href}))}</div>`);
```
