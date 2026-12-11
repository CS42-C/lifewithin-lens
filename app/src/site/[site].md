---
title: Site
---

```js
import {blueprint, legendFor, COLOUR_MODES, siteHeadcount} from "../components/blueprint.js";
import {monthScrubber, kpi, num, pct, monthLabel, link, tabs, status} from "../components/ui.js";
import * as d3 from "d3";
import {html} from "htl";
const g = await FileAttachment("../data/global.json").json();
const s = await FileAttachment(`../data/site/${observable.params.site}.json`).json();
const href = link(1);
const site = s.site;
const floors = d3.range(site.floors);
const floorName = (f) => (site.floors === 1 ? "Ground floor" : ["Ground floor", "First floor", "Second floor"][f]);
```

<div class="lw-crumbs"><a href="../">Europe</a> › <a href="../portugal">Portugal</a> › ${site.name_en.replace("LifeWithin ", "")}</div>
<p class="lw-kicker">${site.municipality}, ${site.district} · opened ${site.opened.slice(0, 4)} · ${num(s.people.length)} people in post</p>

# ${site.name_en}

```js
const intro = site.site_code === "MAI"
  ? "Three floors: the Portuguese head office on the ground floor, the group services centre on the first and second. Each square is a desk; colour shows the team, its headline KPI, or the person's productivity against the team median."
  : "One warehouse floor beside the port of Leixões. Circles are workstations on the floor, squares are office desks. Green marks on the left are inbound docks, orange marks on the right are dispatch docks.";
display(html`<p class="lw-lede">${intro}</p>`);
```

```js
const period = view(monthScrubber(g.periods));
```

```js
const floor = view(tabs(floors, {format: floorName}));
```

```js
const mode = view(tabs(COLOUR_MODES));
```

```js
const tm = g.team_month.filter((d) => d.period === period && s.teams.some((t) => t.team_code === d.team_code));
const heads = d3.sum(tm, (d) => d.heads);
```

<div class="lw-kpis">
  ${kpi("People in post", num(heads), monthLabel(period))}
  ${kpi("Teams", num(s.teams.length), `${num(s.rooms.length)} rooms`)}
  ${kpi("Headline KPI on target", `${num(tm.filter((d) => d.headline_status === "green").length)} of ${num(tm.length)}`, html`${status("amber", `${tm.filter((d) => d.headline_status === "amber").length} watch`)} ${status("red", `${tm.filter((d) => d.headline_status === "red").length} off target`)}`)}
  ${kpi("Productivity", pct(d3.sum(tm, (d) => d.productivity_pct * d.heads) / heads, 1), "earned against worked time, weighted by heads")}
  ${kpi("Absence", pct(d3.sum(tm, (d) => d.absence_pct * d.heads) / heads, 1), "share of contracted hours")}
</div>

```js
display(legendFor(mode, mode === "Team" ? null : undefined));
display(html`<div class="lw-blueprint">${blueprint(s, {floor, mode, period, teamMonth: g.team_month, width: width - 24, href})}</div>`);
```

## Rooms on this floor

```js
const roomHeads = siteHeadcount(s);
display(html`<div class="lw-cards">${s.rooms.filter((r) => r.floor === floor).map((r) => {
  const teams = s.teams.filter((t) => t.room_code === r.room_code);
  const st = tm.filter((d) => teams.some((t) => t.team_code === d.team_code));
  return html`<a class="lw-card" href=${href(`room/${r.room_code}`)}><h4>${r.name_en}</h4>
    <div class="meta">${r.head_title_en} · ${num(roomHeads.get(r.room_code) ?? 0)} people · ${teams.length} ${teams.length === 1 ? "team" : "teams"}</div>
    <div style="margin-top:6px">${status("green", st.filter((d) => d.headline_status === "green").length)} ${status("amber", st.filter((d) => d.headline_status === "amber").length)} ${status("red", st.filter((d) => d.headline_status === "red").length)}</div></a>`;
})}</div>`);
```
