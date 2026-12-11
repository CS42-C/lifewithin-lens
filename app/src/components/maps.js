// Europe and Portugal maps drawn with d3-geo on SVG.
import * as d3 from "d3";
import {html, svg} from "htl";
import {SERIES, eurK, eurM, pct, num, tooltip} from "./ui.js";

const LAND = "#e9edf2", ACTIVE = "#d6e6f8", STROKE = "#ffffff", INK = "#191919", MUTED = "#5c5c5c";
const SERVICES = SERIES[0], GOODS = SERIES[1];

function arc(a, b, bend = 0.18) {
  const [x1, y1] = a, [x2, y2] = b;
  const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, dx = x2 - x1, dy = y2 - y1;
  return `M${x1},${y1} Q${mx - dy * bend},${my + dx * bend} ${x2},${y2}`;
}

export function europeMap(geo, g, period, {width, href}) {
  const height = Math.round(width * 0.62);
  const entities = g.entities;
  const pt = entities.find((e) => e.entity_code === "PT01");
  const maia = g.sites.find((s) => s.site_code === "MAI"), mat = g.sites.find((s) => s.site_code === "MAT");
  const bounds = {type: "MultiPoint", coordinates: [[-10.5, 35.8], [19.5, 59.5], [-9.5, 59], [20, 37]]};
  const projection = d3.geoConicConformal().parallels([38, 56]).rotate([-5, 0]).fitExtent([[20, 20], [width - 20, height - 20]], bounds);
  const path = d3.geoPath(projection);
  const flows = new Map(g.service_flows.filter((d) => d.period === period).map((d) => [d.entity_code, d]));
  const maxCharge = d3.max(g.service_flows, (d) => d.charge_eur);
  const w = d3.scaleSqrt([0, maxCharge], [0, 9]);
  const r = d3.scaleSqrt([0, 450], [0, 18]);
  const trucks = g.es_trucks.find((d) => d.period === period);
  const tip = tooltip();
  const P = (e) => projection([e.lon, e.lat]);
  const hub = projection([maia.lon, maia.lat]);
  const madrid = P(entities.find((e) => e.entity_code === "ES01"));
  const served = (e) => e.served_by_maia_since.slice(0, 7) <= period;

  const node = svg`<svg viewBox="0 0 ${width} ${height}" width=${width} height=${height} style="max-width:100%;height:auto;background:#f9fbfd;border-radius:12px">
    <g>${geo.features.map((f) => svg`<path d=${path(f)} fill=${f.properties.country_code ? ACTIVE : LAND} stroke=${STROKE} stroke-width="0.8"/>`)}</g>
    <g fill="none" stroke-linecap="round">
      ${entities.filter((e) => e.entity_code !== "PT01" && served(e)).map((e) => {
        const f = flows.get(e.entity_code);
        return svg`<path d=${arc(hub, P(e))} stroke=${SERVICES} stroke-opacity="0.55" stroke-width=${Math.max(1, w(f?.charge_eur ?? 0))} />`;
      })}
      ${trucks ? svg`<path d=${arc(projection([mat.lon, mat.lat]), madrid, -0.25)} stroke=${GOODS} stroke-opacity="0.75" stroke-width=${Math.max(1.5, trucks.trucks / 30)} />` : ""}
    </g>
    <g>${entities.map((e) => {
      const [x, y] = P(e);
      const f = flows.get(e.entity_code);
      const on = served(e);
      return svg`<g transform="translate(${x},${y})" style="cursor:pointer"
        onmouseenter=${(ev) => tip.show(ev, html`<div><b>${e.legal_name}</b><br>${e.city}, ${e.country_name}<br>
          Product sales FY2025: ${eurM(e.product_sales_fy2025_eur_m * 1e6, 0)} · ${num(e.headcount_fy2025)} people<br>
          ${on ? html`Services from Maia this month: ${eurK(f?.charge_eur)}<br>SLAs met: ${pct(f?.sla_met_pct, 0)}` : html`Not yet served by Maia (from ${e.served_by_maia_since.slice(0, 7)})`}</div>`)}
        onmouseleave=${() => tip.hide()}
        onclick=${() => { if (e.entity_code === "PT01") location.href = href("portugal"); }}>
        <circle r=${r(e.product_sales_fy2025_eur_m)} fill=${e.entity_code === "PT01" ? "#0b2545" : on ? "#ffffff" : "#f1f3f6"}
          stroke=${e.entity_code === "PT01" ? "#0b2545" : SERVICES} stroke-width="2" stroke-dasharray=${on ? null : "3,2"} />
        <text dy=${-r(e.product_sales_fy2025_eur_m) - 6} text-anchor="middle" font-size="12" fill=${INK} font-weight="500">${e.city}</text>
      </g>`;
    })}</g>
    <g transform="translate(${hub[0]},${hub[1]})"><circle r="4" fill="#93d3ff"/></g>
    <g transform="translate(20,${height - 54})" font-size="12" fill=${MUTED}>
      <line x1="0" x2="26" y1="0" y2="0" stroke=${SERVICES} stroke-width="4" stroke-opacity="0.6"/><text x="34" dy="4">Services from the Maia centre (width: charges this month)</text>
      <line x1="0" x2="26" y1="22" y2="22" stroke=${GOODS} stroke-width="4" stroke-opacity="0.8"/><text x="34" y="22" dy="4">Goods from Matosinhos to Spain (width: trucks this month)</text>
    </g>
  </svg>`;
  return node;
}

export function portugalMap(geo, g, period, {width, href}) {
  const height = Math.round(Math.min(width * 1.05, 760));
  const pt = geo.features.find((f) => f.properties.country_code === "PT");
  const es = geo.features.find((f) => f.properties.country_code === "ES");
  const polys = pt.geometry.coordinates.map((c) => ({type: "Polygon", coordinates: c}));
  const mainland = polys.filter((p) => d3.geoCentroid(p)[0] > -10);
  const azores = polys.filter((p) => d3.geoCentroid(p)[0] < -24);
  const madeira = polys.filter((p) => { const x = d3.geoCentroid(p)[0]; return x > -18 && x < -15; });
  const mainBox = {type: "MultiPoint", coordinates: [[-9.6, 36.9], [-6.0, 42.2]]};
  const projection = d3.geoMercator().fitExtent([[width * 0.32, 20], [width - 20, height - 20]], mainBox);
  const path = d3.geoPath(projection);
  const inset = (shapes, x, y, w, h) => {
    const proj = d3.geoMercator().fitExtent([[x + 8, y + 8], [x + w - 8, y + h - 8]], {type: "GeometryCollection", geometries: shapes});
    return {proj, path: d3.geoPath(proj)};
  };
  const az = inset(azores, 16, 20, width * 0.27, height * 0.24);
  const md = inset(madeira, 16, height * 0.30, width * 0.27, height * 0.18);
  const pts = Object.fromEntries(g.points.map((p) => [p.point_code, p]));
  const site = Object.fromEntries(g.sites.map((s) => [s.site_code, s]));
  const proj = (code) => {
    if (code === "PT-ACORES") return az.proj([pts[code].lon, pts[code].lat]);
    if (code === "PT-MADEIRA") return md.proj([pts[code].lon, pts[code].lat]);
    return projection([pts[code].lon, pts[code].lat]);
  };
  const rev = new Map(g.region_month.filter((d) => d.period === period).map((d) => [d.region_code, d]));
  const out = d3.rollup(g.outbound_month.filter((d) => d.period === period && d.region_code.startsWith("PT")), (v) => d3.sum(v, (d) => d.pallets), (d) => d.region_code);
  const r = d3.scaleSqrt([0, d3.max(g.region_month, (d) => d.revenue)], [0, 34]);
  const wPal = d3.scaleSqrt([0, d3.max(g.outbound_month, (d) => d.pallets)], [0, 10]);
  const hub = projection([site.MAT.lon, site.MAT.lat]);
  const tip = tooltip();
  const regions = g.points.filter((p) => p.point_type === "customer_region");

  return svg`<svg viewBox="0 0 ${width} ${height}" width=${width} height=${height} style="max-width:100%;height:auto;background:#f9fbfd;border-radius:12px">
    <path d=${path(es)} fill="#eef1f4" stroke="#fff"/>
    ${mainland.map((p) => svg`<path d=${path(p)} fill="#d6e6f8" stroke="#fff"/>`)}
    <rect x="16" y="20" width=${width * 0.27} height=${height * 0.24} fill="none" stroke="#c9d1db" rx="8"/>
    <rect x="16" y=${height * 0.30} width=${width * 0.27} height=${height * 0.18} fill="none" stroke="#c9d1db" rx="8"/>
    <text x="26" y="38" font-size="12" fill=${MUTED}>Azores</text>
    <text x="26" y=${height * 0.30 + 18} font-size="12" fill=${MUTED}>Madeira</text>
    ${azores.map((p) => svg`<path d=${az.path(p)} fill="#d6e6f8" stroke="#fff"/>`)}
    ${madeira.map((p) => svg`<path d=${md.path(p)} fill="#d6e6f8" stroke="#fff"/>`)}
    <g fill="none" stroke=${GOODS} stroke-linecap="round" stroke-opacity="0.7">
      ${regions.filter((p) => !["PT-ACORES", "PT-MADEIRA"].includes(p.point_code)).map((p) =>
        svg`<path d=${arc(hub, proj(p.point_code), 0.12)} stroke-width=${Math.max(1, wPal(out.get(p.point_code) ?? 0))} />`)}
    </g>
    ${regions.map((p) => {
      const [x, y] = proj(p.point_code);
      const d = rev.get(p.point_code);
      return svg`<g transform="translate(${x},${y})" onmouseenter=${(ev) => tip.show(ev, html`<div><b>${p.name_en}</b><br>
          Revenue this month: ${eurK(d?.revenue)}<br>Customers buying: ${num(d?.customers)}<br>Pallets delivered: ${num(out.get(p.point_code))}</div>`)}
          onmouseleave=${() => tip.hide()}>
        <circle r=${r(d?.revenue ?? 0)} fill=${SERIES[0]} fill-opacity="0.22" stroke=${SERIES[0]} stroke-width="1.5"/>
        <text dy="4" text-anchor="middle" font-size="11" fill=${INK}>${p.name_en.replace("Lisbon Metropolitan Area", "Lisbon")}</text>
      </g>`;
    })}
    ${[["MAI", "Maia Campus", -1], ["MAT", "Matosinhos Logistics Platform", 1]].map(([code, name, side]) => {
      const [x, y] = projection([site[code].lon, site[code].lat]);
      return svg`<a href=${href(`site/${code}`)}><g transform="translate(${x},${y})" style="cursor:pointer">
        <rect x="-6" y="-6" width="12" height="12" fill="#0b2545" transform="rotate(45)"/>
        <text x=${side > 0 ? -12 : 12} dy=${side > 0 ? 16 : -10} text-anchor=${side > 0 ? "end" : "start"} font-size="12" font-weight="600" fill="#0b2545">${name}</text>
      </g></a>`;
    })}
    <g transform="translate(${width * 0.32},${height - 46})" font-size="12" fill=${MUTED}>
      <circle cx="8" cy="0" r="8" fill=${SERIES[0]} fill-opacity="0.22" stroke=${SERIES[0]} /><text x="24" dy="4">Revenue by customer region this month</text>
      <line x1="0" x2="18" y1="22" y2="22" stroke=${GOODS} stroke-width="4" stroke-opacity="0.7"/><text x="24" y="22" dy="4">Pallets delivered from Matosinhos</text>
    </g>
  </svg>`;
}
