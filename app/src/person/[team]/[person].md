---
title: Person
---

```js
import {monthScrubber, kpi, num, pct, eurK, monthLabel, link, status, locked, initials} from "../../components/ui.js";
import {lines, stack, monthRule} from "../../components/charts.js";
import * as Plot from "@observablehq/plot";
import * as d3 from "d3";
import {html} from "htl";
const g = await FileAttachment("../../data/global.json").json();
const t = await FileAttachment(`../../data/team/${observable.params.team}.json`).json();
const href = link(2);
const id = observable.params.person;
const p = t.people.find((d) => d.employee_id === id);
const team = t.team;
const siteName = team.site_name.replace("LifeWithin ", "");
const mine = t.person_month.filter((d) => d.employee_id === id);
const months = d3.group(t.person_month, (d) => d.period);
```

```js
display(html`<div class="lw-crumbs"><a href="../../">Europe</a> › <a href="../../portugal">Portugal</a> › <a href=${href(`site/${team.site_code}`)}>${siteName}</a> › <a href=${href(`room/${team.room_code}`)}>${team.room_name}</a> › <a href=${href(`team/${team.team_code}`)}>${team.name_en}</a> › ${p.display_name}</div>`);
```

<div class="lw-person">
  <div class="lw-avatar">${initials(p.display_name)}</div>
  <div>
    <p class="lw-kicker">${p.title_en} · ${team.name_en} · ${p.worker_type}</p>
    <h1 style="margin:0">${p.display_name}</h1>
    <p class="lw-lede" style="margin:4px 0 0">Joined ${p.hire_date}${p.leave_date ? `, left ${p.leave_date}` : ""} · ${num(p.tenure_years, 1)} years · ${p.shift} shift · languages ${p.languages.replaceAll(";", ", ")} · reports to ${p.manager_name ?? "the board"} · seat ${p.seat_id ?? "none"}</p>
  </div>
</div>

```js
const periods = mine.map((d) => d.period);
const period = view(monthScrubber(periods.length ? periods : g.periods));
```

```js
const m = mine.find((d) => d.period === period);
const teamMedian = (k) => d3.median(months.get(period) ?? [], (d) => d[k]);
const yearRows = mine.filter((d) => d.period.slice(0, 4) === period.slice(0, 4));
```

<div class="lw-kpis">
  ${kpi("Items completed", num(m?.items), `team median ${num(teamMedian("items"))}`)}
  ${kpi("Productivity", pct(m?.productivity_pct, 0), `team median ${pct(teamMedian("productivity_pct"), 0)}`)}
  ${kpi("Against team median", m ? status(m.productivity_vs_team_pct >= 97 ? "green" : m.productivity_vs_team_pct >= 90 ? "amber" : "red", pct(m.productivity_vs_team_pct, 0)) : "n/a", "all complexities")}
  ${kpi("On complex work", pct(m?.complex_productivity_vs_team_pct, 0), "of team median on complex items")}
  ${kpi("Right first time", pct(m?.ftr_pct, 1), `team median ${pct(teamMedian("ftr_pct"), 1)}`)}
  ${kpi(`Items in ${period.slice(0, 4)}`, num(d3.sum(yearRows, (d) => d.items)), `${num(d3.sum(yearRows, (d) => d.complex_items))} complex`)}
</div>

<div class="lw-grid2">
<div>

## Work by complexity

```js
display(stack(mine.flatMap((d) => [
  {period: d.period, series: "simple", value: d.simple_items},
  {period: d.period, series: "medium", value: d.medium_items},
  {period: d.period, series: "complex", value: d.complex_items}]), {width: Math.min(width, 640), ordinal: true, order: ["simple", "medium", "complex"]}));
```

</div>
<div>

## Productivity against the team median

```js
display(lines(mine.flatMap((d) => [
  {period: d.period, series: "All work", value: d.productivity_vs_team_pct},
  {period: d.period, series: "Complex work", value: d.complex_productivity_vs_team_pct}]), {width: Math.min(width, 640), yFormat: "~f", target: 100, order: ["All work", "Complex work"]}));
```

</div>
<div>

## Right first time against the team

```js
display(lines(mine.flatMap((d) => [
  {period: d.period, series: p.first_name, value: d.ftr_pct},
  {period: d.period, series: "Team median", value: d3.median(months.get(d.period), (x) => x.ftr_pct)}]), {width: Math.min(width, 640), yFormat: "~f", order: [p.first_name, "Team median"]}));
```

</div>
<div>

## Skills by semester

```js
const sk = t.skills.filter((d) => d.employee_id === id);
display(sk.length ? Plot.plot({
  width: Math.min(width, 640), height: 40 + 28 * new Set(sk.map((d) => d.name_en)).size, marginLeft: 240,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
  x: {label: null, domain: [...new Set(sk.map((d) => d.semester))].sort()}, y: {label: null},
  color: {type: "linear", domain: [1, 5], range: ["#cce3fd", "#0e3d7e"]},
  marks: [Plot.cell(sk, {x: "semester", y: "name_en", fill: "level", inset: 1.5, rx: 3}),
    Plot.text(sk, {x: "semester", y: "name_en", text: "level", fill: (d) => (d.level > 3 ? "white" : "#191919")})]
}) : html`<p>No skills assessed yet.</p>`);
```

</div>
</div>

## Semester evaluations

```js
if (t.public) {
  display(locked("Semester ratings, objective and competency scores, potential and calibration group for each person."));
} else {
  const ev = t.evaluations.filter((d) => d.employee_id === id);
  display(ev.length ? html`<table class="lw-score"><thead><tr><th>Semester</th><th class="num">Overall rating</th><th class="num">Objectives</th><th class="num">Competencies</th><th>Potential</th><th class="num">Productivity index</th><th class="num">Right first time</th><th class="num">Complex share</th><th>Calibration group</th></tr></thead>
  <tbody>${ev.map((e) => html`<tr><td>${e.semester}</td><td class="num"><b>${e.rated ? e.overall_rating : "not rated"}</b></td><td class="num">${num(e.objectives_score, 1)}</td><td class="num">${num(e.competencies_score, 1)}</td>
  <td>${e.potential ?? ""}</td><td class="num">${num(e.productivity_index, 1)}</td><td class="num">${pct(e.ftr_pct, 1)}</td><td class="num">${pct(e.complex_share_pct, 1)}</td><td>${e.calibration_group}</td></tr>`)}</tbody></table>` : html`<p>No evaluation yet (joined after the last cycle).</p>`);
}
```

<div class="lw-grid2">
<div>

## Training

```js
const tr = t.training.filter((d) => d.employee_id === id);
display(tr.length ? html`<table class="lw-score"><thead><tr><th>Date</th><th>Course</th><th>Category</th><th class="num">Hours</th><th>Status</th></tr></thead>
<tbody>${tr.map((d) => html`<tr><td>${d.session_date}</td><td>${d.name_en}</td><td>${d.category}</td><td class="num">${num(d.hours, 1)}</td><td>${d.status}</td></tr>`)}</tbody></table>` : html`<p>No training sessions recorded.</p>`);
```

</div>
<div>

## Pay and attendance

```js
if (t.public) {
  display(locked("Grade, base salary, contract type, absence and holiday hours by month."));
} else {
  const a = t.person_attendance.filter((d) => d.employee_id === id);
  display(html`<div class="lw-kpis">${kpi("Grade", p.grade)}${kpi("Base salary", `EUR ${num(p.base_salary_eur)}`, `per year, paid in 14 instalments of EUR ${num(p.base_salary_eur / 14)}`)}${kpi("Contract", p.contract_type)}</div>
  ${stack(a.flatMap((d) => [{period: d.period, series: "absence", value: d.absence_h}, {period: d.period, series: "holiday", value: d.vacation_h}, {period: d.period, series: "training", value: d.training_h}, {period: d.period, series: "overtime", value: d.overtime_h}]), {width: Math.min(width, 640), height: 220, order: ["absence", "holiday", "training", "overtime"]})}`);
}
```

</div>
</div>
