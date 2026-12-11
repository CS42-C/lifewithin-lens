// Shared formatting, status badges, links, tooltip and the month scrubber.
import * as d3 from "d3";
import {html} from "htl";

export const SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
export const BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"];
export const STATUS = {green: "#0aac23", amber: "#fbb315", red: "#dc3c3d"};
export const POSITIVE = "#257de0", NEGATIVE = "#ec4647", NEUTRAL = "#bdbdbd";

const f0 = d3.format(",.0f"), f1 = d3.format(",.1f"), f2 = d3.format(",.2f");
export const num = (v, d = 0) => (v == null ? "n/a" : (d === 0 ? f0 : d === 1 ? f1 : f2)(v));
export const eurM = (v, d = 1) => (v == null ? "n/a" : `EUR ${d3.format(`,.${d}f`)(v / 1e6)}m`);
export const eurK = (v) => (v == null ? "n/a" : `EUR ${f0(v / 1e3)}k`);
export const pct = (v, d = 1) => (v == null ? "n/a" : `${d3.format(`,.${d}f`)(v)}%`);
export const monthLabel = (p) => d3.utcFormat("%b %Y")(new Date(`${p}-01T00:00:00Z`));

export function formatValue(v, unit, decimals = 1) {
  if (v == null) return "n/a";
  switch (unit) {
    case "pct": return pct(v, decimals);
    case "eur": return `EUR ${d3.format(`,.${decimals}f`)(v)}`;
    case "eur_k": return `EUR ${d3.format(`,.${decimals}f`)(v)}k`;
    case "days": return `${num(v, decimals)} days`;
    case "hours": return `${num(v, decimals)} h`;
    case "minutes": return `${num(v, decimals)} min`;
    case "wd": return `WD ${num(v, 0)}`;
    default: return num(v, decimals);
  }
}

export function status(s, text) {
  return html`<span class="lw-status ${s}">${text ?? s}</span>`;
}

// Links built in JavaScript are not rewritten by Framework, so pages pass their depth.
export const link = (depth) => (target) => `${"../".repeat(depth)}${target}`;

let tip;
export function tooltip() {
  if (!tip) {
    tip = document.createElement("div");
    tip.className = "lw-tooltip";
    tip.style.display = "none";
    document.body.appendChild(tip);
  }
  return {
    show(event, content) {
      tip.innerHTML = "";
      tip.append(content);
      tip.style.display = "block";
      const {innerWidth: w} = window;
      const x = event.clientX + 14, y = event.clientY + 14;
      tip.style.left = `${Math.min(x, w - 300)}px`;
      tip.style.top = `${y}px`;
    },
    hide() { tip.style.display = "none"; }
  };
}

// Month scrubber with play: an input whose value is a period string ("2026-12").
export function monthScrubber(periods, initial = periods[periods.length - 1]) {
  let i = Math.max(0, periods.indexOf(initial));
  let timer = null;
  const range = html`<input type="range" min="0" max=${periods.length - 1} step="1" value=${i} style="width: 320px">`;
  const label = html`<strong style="min-width: 80px; display: inline-block">${monthLabel(periods[i])}</strong>`;
  const button = html`<button type="button">Play</button>`;
  const form = html`<div class="lw-play">${button}${range}${label}</div>`;
  form.value = periods[i];
  const set = (j) => {
    i = j;
    range.value = j;
    label.textContent = monthLabel(periods[j]);
    form.value = periods[j];
    form.dispatchEvent(new Event("input", {bubbles: true}));
  };
  range.oninput = (e) => { e.stopPropagation(); set(+range.value); };
  button.onclick = () => {
    if (timer) { clearInterval(timer); timer = null; button.textContent = "Play"; return; }
    if (i === periods.length - 1) set(0);
    button.textContent = "Pause";
    timer = setInterval(() => {
      if (i >= periods.length - 1) { clearInterval(timer); timer = null; button.textContent = "Play"; return; }
      set(i + 1);
    }, 900);
  };
  return form;
}

export function kpi(label, value, sub) {
  return html`<div class="lw-kpi"><div class="label">${label}</div><div class="value">${value}</div>${sub ? html`<div class="sub">${sub}</div>` : ""}</div>`;
}

export function locked(what) {
  return html`<div class="lw-locked"><strong>Available in a full deployment.</strong> ${what}
  This public build shows how deep the data goes without exposing individual results (D-010).</div>`;
}

export function storyActive(s, period) {
  return s.start_month <= period && period <= s.end_month;
}

// Pill tabs as an input: value is the selected option.
export function tabs(options, {value = options[0], format = (d) => d} = {}) {
  const form = html`<div class="lw-tabs">${options.map((o) => html`<button type="button" class=${o === value ? "on" : ""}>${format(o)}</button>`)}</div>`;
  form.value = value;
  [...form.children].forEach((b, i) => (b.onclick = () => {
    form.value = options[i];
    [...form.children].forEach((c, j) => c.classList.toggle("on", j === i));
    form.dispatchEvent(new Event("input", {bubbles: true}));
  }));
  return form;
}

export function storyCard(s, {href} = {}) {
  const teams = s.team_codes ? s.team_codes.split(";") : [];
  return html`<div class="lw-story ${s.polarity}"><h4>${s.story_id} · ${s.title_en}</h4>
    <div class="meta">${monthLabel(s.start_month)} to ${monthLabel(s.end_month)} · ${s.polarity}${s.primary_metric ? ` · ${s.primary_metric}` : ""}: ${s.baseline_value} → ${s.peak_value} → ${s.end_value}</div>
    <p style="margin:6px 0">${s.narrative_en}</p>
    ${href && teams.length ? html`<div class="meta">${teams.map((t, i) => html`${i ? " · " : ""}<a href=${href(`team/${t}`)}>${t}</a>`)}</div>` : ""}</div>`;
}

export function initials(name) {
  const parts = name.split(" ");
  return (parts[0][0] + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}
