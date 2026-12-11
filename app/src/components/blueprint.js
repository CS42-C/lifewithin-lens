// Blueprint floor plans: rooms, seats and people, drawn to scale from the seed geometry (metres).
import * as d3 from "d3";
import {html, svg} from "htl";
import {SERIES, STATUS, monthLabel, num, pct, tooltip} from "./ui.js";

const LINE = "#93d3ff", SOFT = "rgba(147,211,255,0.22)", TEXT = "#e6f2ff", MUTED = "#9fb8d4", EMPTY = "#35577d";
const VS_RAMP = d3.scaleThreshold([90, 97, 103, 110], ["#dc3c3d", "#fbb315", "#cfd8e3", "#6aabf1", "#2f8cf0"]);

export const COLOUR_MODES = ["Team", "Team KPI status", "Productivity against team"];

// Within each room, teams take the categorical hues in a fixed order (at most seven teams per room).
export function teamColours(teams) {
  const byRoom = d3.group(teams, (t) => t.room_code);
  const colour = new Map();
  for (const list of byRoom.values()) list.forEach((t, i) => colour.set(t.team_code, SERIES[i % SERIES.length]));
  return colour;
}

export function legendFor(mode, teams) {
  if (mode === "Team KPI status") {
    return html`<div class="lw-legend">${[["green", "Headline KPI on target"], ["amber", "Watch"], ["red", "Off target"]].map(([k, t]) =>
      html`<span><i style="background:${STATUS[k]}"></i>${t}</span>`)}</div>`;
  }
  if (mode === "Productivity against team") {
    return html`<div class="lw-legend">${[["#dc3c3d", "below 90% of team median"], ["#fbb315", "90 to 97%"], ["#cfd8e3", "97 to 103%"], ["#6aabf1", "103 to 110%"], ["#2f8cf0", "above 110%"]].map(([c, t]) =>
      html`<span><i style="background:${c}"></i>${t}</span>`)}<span><i style="background:${EMPTY}"></i>no output this month</span></div>`;
  }
  if (!teams) return html`<div class="lw-legend">Each colour is one team within its room. Hover a seat for the person and team.</div>`;
  const colour = teamColours(teams);
  return html`<div class="lw-legend">${teams.map((t) => html`<span><i style="background:${colour.get(t.team_code)}"></i>${t.name_en}</span>`)}</div>`;
}

export function blueprint(data, {floor = 0, mode = "Team", period, teamMonth = [], width, href, room = null, highlight = null}) {
  const {site, rooms: allRooms, teams, seats, people, vs_team} = data;
  const rooms = allRooms.filter((r) => r.floor === floor && (!room || r.room_code === room));
  const roomCodes = new Set(rooms.map((r) => r.room_code));
  const seatList = seats.filter((s) => s.floor === floor && roomCodes.has(s.room_code));
  const bySeat = new Map(people.map((p) => [p.seat_id, p]));
  const teamName = new Map(teams.map((t) => [t.team_code, t.name_en]));
  const colour = teamColours(teams);
  const tm = new Map(teamMonth.filter((d) => d.period === period).map((d) => [d.team_code, d]));
  const tip = tooltip();

  // Extent: the whole floor, or one room with a margin.
  const [x0, y0, x1, y1] = room
    ? [rooms[0].x - 2, rooms[0].y - 2, rooms[0].x + rooms[0].w + 2, rooms[0].y + rooms[0].h + 2]
    : [0, 0, site.floor_width_m, site.floor_depth_m];
  const k = width / (x1 - x0);
  const height = Math.round((y1 - y0) * k);
  const X = (v) => (v - x0) * k, Y = (v) => (v - y0) * k;
  const seatSize = Math.max(5, Math.min(room ? 26 : 12, k * 1.5));

  const fill = (seat) => {
    const p = bySeat.get(seat.seat_id);
    if (!p) return null;
    if (mode === "Team KPI status") return STATUS[tm.get(p.team_code)?.headline_status] ?? EMPTY;
    if (mode === "Productivity against team") {
      const v = vs_team[p.employee_id]?.[period];
      return v == null ? EMPTY : VS_RAMP(v);
    }
    return colour.get(p.team_code);
  };

  const tipFor = (seat) => {
    const p = bySeat.get(seat.seat_id);
    if (!p) return html`<div><b>Empty ${seat.kind}</b><br>${seat.seat_id}</div>`;
    const t = tm.get(p.team_code);
    const v = vs_team[p.employee_id]?.[period];
    return html`<div><b>${p.display_name}</b><br>${p.title_en}<br>${teamName.get(p.team_code)}${p.shift && p.shift !== "day" ? ` · ${p.shift} shift` : ""}
      <br>${monthLabel(period)}: productivity ${v == null ? "n/a" : pct(v, 0)} of team median${t ? html`<br>Team headline KPI: ${t.headline_status}` : ""}</div>`;
  };

  const racks = site.site_code === "MAT" && !room
    ? rooms.filter((r) => r.room_code === "MAT-STO").flatMap((r) => d3.range(r.x + 4, r.x + r.w - 2, 5).map((x) => ({x, y: r.y + 3, h: r.h - 6})))
    : [];
  const docks = site.site_code === "MAT" && !room
    ? [...d3.range(6, 86, 7).map((y) => ({x: site.floor_width_m - 0.6, y, side: "out"})), ...d3.range(5, 30, 6).map((y) => ({x: 0.6, y, side: "in"}))]
    : [];

  return svg`<svg viewBox="0 0 ${width} ${height}" width=${width} height=${height} style="max-width:100%;height:auto;display:block">
    <defs><pattern id="lw-grid" width=${k * 4} height=${k * 4} patternUnits="userSpaceOnUse">
      <path d="M ${k * 4} 0 L 0 0 0 ${k * 4}" fill="none" stroke=${SOFT} stroke-width="0.5"/></pattern></defs>
    <rect width=${width} height=${height} fill="url(#lw-grid)"/>
    ${room ? "" : svg`<rect x=${X(0)} y=${Y(0)} width=${site.floor_width_m * k} height=${site.floor_depth_m * k} fill="none" stroke=${LINE} stroke-width="2"/>`}
    ${racks.map((r) => svg`<rect x=${X(r.x)} y=${Y(r.y)} width=${1.2 * k} height=${r.h * k} fill=${SOFT} />`)}
    ${docks.map((d) => svg`<rect x=${X(d.x) - 3} y=${Y(d.y)} width="6" height=${3.5 * k} fill=${d.side === "out" ? "#f47230" : "#00b894"} opacity="0.85"/>`)}
    ${rooms.map((r) => {
      return svg`<g>
        <rect x=${X(r.x)} y=${Y(r.y)} width=${r.w * k} height=${r.h * k} fill=${r.space_type === "warehouse" ? "rgba(147,211,255,0.06)" : "rgba(147,211,255,0.10)"}
          stroke=${highlight === r.room_code ? "#ffffff" : LINE} stroke-width=${highlight === r.room_code ? 2.5 : 1.2} />
      </g>`;
    })}
    ${seatList.map((s) => {
      const p = bySeat.get(s.seat_id);
      const f = fill(s);
      const cx = X(s.x + 0.6), cy = Y(s.y + 0.6);
      const shape = s.kind === "station"
        ? svg`<circle cx=${cx} cy=${cy} r=${seatSize / 2} fill=${f ?? "none"} stroke=${f ? "#0e2f55" : MUTED} stroke-width=${f ? 1.5 : 0.8} />`
        : svg`<rect x=${cx - seatSize / 2} y=${cy - seatSize / 2} width=${seatSize} height=${seatSize} rx="2" fill=${f ?? "none"} stroke=${f ? "#0e2f55" : MUTED} stroke-width=${f ? 1.5 : 0.8} />`;
      const g = svg`<g style="cursor:${p ? "pointer" : "default"}" onmouseenter=${(e) => tip.show(e, tipFor(s))} onmousemove=${(e) => tip.show(e, tipFor(s))} onmouseleave=${() => tip.hide()}>${shape}
        ${room && p ? svg`<text x=${cx} y=${cy + seatSize / 2 + 12} text-anchor="middle" fill=${MUTED} font-size="10">${p.display_name.split(" ")[0]}</text>` : ""}</g>`;
      return p && href ? svg`<a href=${href(`person/${p.team_code}/${p.employee_id}`)}>${g}</a>` : g;
    })}
    ${rooms.map((r) => {
      const label = svg`<text x=${X(r.x) + 2} y=${Y(r.y) - 4} fill=${TEXT} font-size=${room ? 15 : 11} font-weight="600" style="cursor:pointer">${r.name_en}</text>`;
      return room || !href ? label : svg`<a href=${href(`room/${r.room_code}`)}>${label}</a>`;
    })}
  </svg>`;
}

export function siteHeadcount(data) {
  return d3.rollup(data.people, (v) => v.length, (p) => p.room_code);
}
