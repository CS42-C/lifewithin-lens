// Chart builders on Observable Plot, following one style: fixed categorical order, thin marks, recessive grid.
import * as Plot from "@observablehq/plot";
import * as d3 from "d3";
import {SERIES, BLUE_RAMP, STATUS, monthLabel} from "./ui.js";

const toDate = (p) => new Date(`${p}-01T00:00:00Z`);
const base = (width, height) => ({
  width, height, marginLeft: 56, marginRight: 90, marginTop: 18, marginBottom: 30,
  style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent", overflow: "visible"},
  x: {type: "utc", tickFormat: "%b %y", ticks: 8, label: null},
  y: {grid: true, label: null, tickFormat: "~s"}
});

// Several named lines; names at the right end of each line (no legend needed when labelled).
export function lines(rows, {width, height = 260, y = "value", series = "series", order, yFormat, target, domainY} = {}) {
  const names = order ?? [...new Set(rows.map((d) => d[series]))];
  const data = rows.map((d) => ({...d, date: toDate(d.period)}));
  const color = {domain: names, range: SERIES.slice(0, names.length)};
  return Plot.plot({
    ...base(width, height),
    y: {grid: true, label: null, tickFormat: yFormat ?? "~s", domain: domainY},
    color,
    marks: [
      target != null ? Plot.ruleY([target], {stroke: "#5c5c5c", strokeDasharray: "4,3", strokeWidth: 1}) : null,
      Plot.lineY(data, {x: "date", y, stroke: series, strokeWidth: 2, curve: "monotone-x"}),
      Plot.text(data, Plot.selectLast({x: "date", y, z: series, text: series, textAnchor: "start", dx: 6, fill: "#5c5c5c"})),
      Plot.tip(data, Plot.pointerX({x: "date", y, title: (d) => `${d[series]}\n${monthLabel(d.period)}: ${d3.format(",.2~f")(d[y])}`}))
    ]
  });
}

// Stacked monthly bars; ordinal stacks (ageing, complexity) use the blue ramp, nominal ones the categorical order.
export function stack(rows, {width, height = 260, y = "value", series = "series", ordinal = false, order, yFormat} = {}) {
  const names = order ?? [...new Set(rows.map((d) => d[series]))];
  const range = ordinal ? BLUE_RAMP.slice(7 - Math.min(7, names.length)) : SERIES.slice(0, names.length);
  const data = rows.map((d) => ({...d, date: toDate(d.period)}));
  return Plot.plot({
    ...base(width, height),
    marginRight: 20,
    y: {grid: true, label: null, tickFormat: yFormat ?? "~s"},
    color: {domain: names, range, legend: true},
    marks: [
      Plot.rectY(data, Plot.stackY({x1: (d) => d.date, x2: (d) => d3.utcMonth.offset(d.date, 1), y, fill: series, order: names,
        insetLeft: 1.5, insetRight: 1.5, tip: true, title: (d) => `${d[series]}\n${monthLabel(d.period)}: ${d3.format(",.0f")(d[y])}`})),
      Plot.ruleY([0], {stroke: "#bdbdbd"})
    ]
  });
}

export function bars(rows, {width, height = 240, y = "value", yFormat, color = SERIES[0]} = {}) {
  const data = rows.map((d) => ({...d, date: toDate(d.period)}));
  return Plot.plot({
    ...base(width, height),
    marginRight: 20,
    y: {grid: true, label: null, tickFormat: yFormat ?? "~s"},
    marks: [
      Plot.rectY(data, {x1: "date", x2: (d) => d3.utcMonth.offset(d.date, 1), y, fill: color, insetLeft: 2, insetRight: 2, rx: 2,
        tip: true, title: (d) => `${monthLabel(d.period)}: ${d3.format(",.0f")(d[y])}`}),
      Plot.ruleY([0], {stroke: "#bdbdbd"})
    ]
  });
}

// A month marker for the scrubber.
export function monthRule(period) {
  return Plot.ruleX([toDate(period)], {stroke: "#0e3d7e", strokeOpacity: 0.35, strokeWidth: 6});
}

export function sparkline(values, {width = 120, height = 26, color = SERIES[0], target} = {}) {
  const data = values.map((d) => ({...d, date: toDate(d.period)}));
  return Plot.plot({
    width, height, margin: 2, axis: null,
    style: {background: "transparent"},
    marks: [
      target != null ? Plot.ruleY([target], {stroke: "#9aa3ad", strokeDasharray: "2,2"}) : null,
      Plot.lineY(data, {x: "date", y: "value", stroke: color, strokeWidth: 1.5}),
      Plot.dot(data.slice(-1), {x: "date", y: "value", r: 2.5, fill: color})
    ]
  });
}

// Horizontal driver bars for a bridge: deltas only, blue positive, red negative.
export function driverBars(rows, {width, height = 300} = {}) {
  const deltas = rows.filter((d) => d.step_kind === "delta");
  const lo = Math.min(0, d3.min(deltas, (d) => d.value)), hi = Math.max(0, d3.max(deltas, (d) => d.value));
  const pad = (hi - lo) * 0.12;
  return Plot.plot({
    width, height, marginLeft: 260, marginRight: 60,
    style: {fontFamily: "var(--sans-serif)", fontSize: "12px", background: "transparent"},
    x: {grid: true, label: "EUR m", domain: [(lo - pad) / 1e6, (hi + pad) / 1e6]},
    y: {label: null, domain: deltas.map((d) => d.label)},
    marks: [
      Plot.barX(deltas, {y: "label", x: (d) => d.value / 1e6, fill: (d) => (d.value >= 0 ? SERIES[0] : "#ec4647"), rx: 2}),
      Plot.text(deltas.filter((d) => d.value >= 0), {y: "label", x: (d) => d.value / 1e6, text: (d) => d3.format("+.2f")(d.value / 1e6), dx: 6, textAnchor: "start", fill: "#191919"}),
      Plot.text(deltas.filter((d) => d.value < 0), {y: "label", x: (d) => d.value / 1e6, text: (d) => d3.format("+.2f")(d.value / 1e6), dx: -6, textAnchor: "end", fill: "#191919"}),
      Plot.ruleX([0], {stroke: "#5c5c5c"})
    ]
  });
}

export {STATUS};
