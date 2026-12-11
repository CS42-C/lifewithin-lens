// LifeWithin Lens: Observable Framework 1.13 configuration.
// Every dependency is resolved from node_modules (no CDN) and the font ships with the site.
import fs from "node:fs";
import path from "node:path";

const DATA = path.resolve("..", "data");
const MODE = (process.env.LIFEWITHIN_MODE || "public").toLowerCase();

function csvRows(file) {
  const [header, ...lines] = fs.readFileSync(file, "utf-8").trim().split(/\r?\n/);
  const cols = header.split(",");
  return lines.map((l) => Object.fromEntries(l.split(",").map((v, i) => [cols[i], v])));
}

function dynamicPaths() {
  const seeds = path.resolve("..", "seeds");
  const teams = csvRows(path.join(seeds, "teams.csv"));
  const rooms = csvRows(path.join(seeds, "rooms.csv"));
  const people = fs.existsSync(path.join(DATA, "dim_employee.csv")) ? csvRows(path.join(DATA, "dim_employee.csv")) : [];
  return [
    "/site/MAI", "/site/MAT",
    ...rooms.map((r) => `/room/${r.room_code}`),
    ...teams.map((t) => `/team/${t.team_code}`),
    ...people.map((p) => `/person/${p.team_code}/${p.employee_id}`)
  ];
}

export default {
  title: "LifeWithin Lens",
  root: "src",
  output: "dist",
  style: "style.css",
  globalStylesheets: [],
  sidebar: false,
  toc: false,
  search: false,
  pager: false,
  dynamicPaths: dynamicPaths(),
  interpreters: {".py": [process.platform === "win32" ? "python" : "python3"]},
  head: `<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230b2545'/%3E%3Ccircle cx='16' cy='16' r='8' fill='none' stroke='%2393d3ff' stroke-width='3'/%3E%3C/svg%3E">`,
  // Relative links so the site works under a GitHub Pages project path.
  header: ({path: p}) => {
    const up = "../".repeat(Math.max(0, p.split("/").length - 2)) || "./";
    return `<nav class="lw-nav">
    <a class="lw-brand" href="${up}">LifeWithin <span>Lens</span></a>
    <a href="${up}">Europe</a><a href="${up}portugal">Portugal</a><a href="${up}site/MAI">Maia</a><a href="${up}site/MAT">Matosinhos</a><a href="${up}finance/">Finance</a><a href="${up}review">FY2026 in review</a>
    <span class="lw-mode lw-mode-${MODE}">${MODE === "demo" ? "Demo mode: full person-level data" : "Public mode"}</span>
  </nav>`;
  },
  footer: `LifeWithin is a fictional company; all data is synthetic. © 2026 Francisco Costa. All rights reserved; no use without written authorisation.`
};
