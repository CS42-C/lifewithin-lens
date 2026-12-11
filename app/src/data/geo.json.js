// Country shapes for the Europe and Portugal maps, from world-atlas in node_modules (no network).
import {readFileSync} from "node:fs";
import {createRequire} from "node:module";
import * as topojson from "topojson-client";

const require = createRequire(import.meta.url);
const world = JSON.parse(readFileSync(require.resolve("world-atlas/countries-50m.json"), "utf-8"));
const all = topojson.feature(world, world.objects.countries).features;

// ISO 3166 numeric codes: European neighbourhood shown on the map, plus the countries LifeWithin operates in
const EUROPE = new Set(["620", "724", "250", "276", "380", "528", "056", "616", "752", "826", "372", "208", "578", "246",
  "040", "756", "203", "703", "348", "705", "191", "642", "100", "300", "442", "070", "688", "499", "807", "008", "440",
  "428", "233", "112", "804", "498", "504", "012", "788", "792", "352", "470", "196"]);
const ACTIVE = {"620": "PT", "724": "ES", "250": "FR", "276": "DE", "380": "IT", "528": "NL", "056": "BE", "616": "PL", "752": "SE"};

const features = all
  .filter((f) => EUROPE.has(f.id))
  .map((f) => ({type: "Feature", id: f.id, properties: {name: f.properties.name, country_code: ACTIVE[f.id] ?? null}, geometry: f.geometry}));

process.stdout.write(JSON.stringify({type: "FeatureCollection", features}));
