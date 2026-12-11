---
title: Room
---

```js
import {blueprint, legendFor, COLOUR_MODES, teamColours} from "../components/blueprint.js";
import {monthScrubber, kpi, num, pct, monthLabel, link, tabs, status, formatValue} from "../components/ui.js";
import {sparkline, lines} from "../components/charts.js";
import * as d3 from "d3";
import {html} from "htl";
const code = observable.params.room;
const g = await FileAttachment("../data/global.json").json();
const s = code.startsWith("MAT")
  ? await FileAttachment("../data/site/MAT.json").json()
  : await FileAttachment("../data/site/MAI.json").json();
const href = link(1);
const room = s.rooms.find((r) => r.room_code === code);
const teams = s.teams.filter((t) => t.room_code === code);
const gteams = new Map(g.teams.map((t) => [t.team_code, t]));
const siteName = s.site.name_en.replace("LifeWithin ", "");
```

```js
display(html`<div class="lw-crumbs"><a href="../">Europe</a> › <a href="../portugal">Portugal</a> › <a href=${href(`site/${s.site.site_code}`)}>${siteName}</a> › ${room.name_en}</div>`);
```
<p class="lw-kicker">${siteName} · ${room.space_type} · led by the ${room.head_title_en}</p>

# ${room.name_en}

```js
const period = view(monthScrubber(g.periods));
```

```js
const mode = view(tabs(COLOUR_MODES));
```

```js
const tm = g.team_month.filter((d) => teams.some((t) => t.team_code === d.team_code));
const now = tm.filter((d) => d.period === period);
const heads = d3.sum(now, (d) => d.heads);
```

<div class="lw-kpis">
  ${kpi("People in post", num(heads), monthLabel(period))}
  ${kpi("Teams", num(teams.length))}
  ${kpi("Items completed", num(d3.sum(now, (d) => d.items)), "all activities this month")}
  ${kpi("Productivity", pct(d3.sum(now, (d) => d.productivity_pct * d.heads) / heads, 1))}
  ${kpi("Right first time", pct(d3.sum(now, (d) => d.ftr_pct * d.heads) / heads, 1))}
</div>

```js
display(legendFor(mode, mode === "Team" ? teams : undefined));
display(html`<div class="lw-blueprint">${blueprint(s, {floor: room.floor, room: code, mode, period, teamMonth: g.team_month, width: Math.min(width - 24, 1100), href})}</div>`);
```

## Teams

```js
const colour = teamColours(s.teams);
display(html`<table class="lw-score"><thead><tr><th>Team</th><th class="num">People</th><th>Headline KPI</th><th class="num">${monthLabel(period)}</th><th>24 months</th><th class="num">Productivity</th><th class="num">KPIs green / amber / red</th></tr></thead>
<tbody>${teams.map((t) => {
  const gt = gteams.get(t.team_code);
  const rowsT = tm.filter((d) => d.team_code === t.team_code);
  const r = rowsT.find((d) => d.period === period);
  return html`<tr><td><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${colour.get(t.team_code)};margin-right:6px"></span><a href=${href(`team/${t.team_code}`)}>${t.name_en}</a></td>
  <td class="num">${num(r?.heads)}</td><td>${gt.headline_name}</td><td class="num">${r ? status(r.headline_status, formatValue(r.headline_value, gt.headline_unit)) : ""}</td>
  <td>${sparkline(rowsT.map((d) => ({period: d.period, value: d.headline_value})), {color: colour.get(t.team_code)})}</td>
  <td class="num">${pct(r?.productivity_pct, 0)}</td><td class="num">${r ? `${r.green} / ${r.amber} / ${r.red}` : ""}</td></tr>`;
})}</tbody></table>`);
```

## Productivity by team

```js
display(lines(tm.map((d) => ({period: d.period, series: s.teams.find((t) => t.team_code === d.team_code).name_en, value: d.productivity_pct})), {width, yFormat: "~f", target: 100, order: teams.map((t) => t.name_en)}));
```
