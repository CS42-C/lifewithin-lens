"""Monthly KPI values for every team and every metric that applies to it.

Each value carries its source:
- computed: derived from the generated facts (people, work, inventory, shipments, sales)
- storyline: a planted storyline sets the value (seeds/storylines.csv)
- synthetic: a team-level baseline around target with month-to-month noise

ALL-CVB (cost variance to budget) and the revenue and EBITDA metrics that need the
ledger and the budget are computed from M3 onwards and are not written here.
"""
from datetime import date

from .config import SNAPSHOT
from .rng import stream
from .timeline import PERIODS, month_bounds, story_value

DEFERRED_TO_M3 = {"ALL-CVB", "EXE-EBITDA", "EXE-REV", "EXE-CCC", "COM-REV", "GBSL-CTS", "CTL-CAPEX"}
TEAM_FOR_SEGMENTS = {"MAI-COM-HOS": ("PUB",), "MAI-COM-LAB": ("PRV",), "MAI-COM-ACA": ("ACA",), "MAI-COM-EXP": ("EXP",)}
PER_HOUR = {"PIC-LPH": "MAT-PCK-PIC", "RCV-LPH": "MAT-INB-RCV", "PUT-PPH": "MAT-STO-PUT", "PAC-OPH": "MAT-PCK-PAC"}


def _status(value, target, red, direction):
    if value is None:
        return ""
    if direction == "higher":
        return "green" if value >= target else ("red" if value <= red else "amber")
    return "green" if value <= target else ("red" if value >= red else "amber")


def _computed(teams, staff, attendance, work, training, inventory, shipments, sales):
    out = {}
    # people and work, by team and month
    att, wk = {}, {}
    for a in attendance:
        k = (a["team_code"], a["period"])
        d = att.setdefault(k, {"contracted": 0.0, "absence": 0.0, "productive": 0.0})
        d["contracted"] += a["contracted_h"]
        d["absence"] += a["absence_h"]
        d["productive"] += a["productive_h"]
    for w in work:
        k = (w["team_code"], w["period"])
        d = wk.setdefault(k, {"items": 0, "rework": 0, "earned": 0.0, "worked": 0.0})
        d["items"] += w["items"]
        d["rework"] += w["rework_items"]
        d["earned"] += w["earned_min"]
        d["worked"] += w["worked_min"]
    trn = {}
    team_of = {p["employee_id"]: p["team_code"] for p in staff}
    for t in training:
        k = (team_of[t["employee_id"]], t["period"])
        trn[k] = trn.get(k, 0.0) + t["hours"]
    for t in teams:
        tc, plan = t["team_code"], int(t["headcount"])
        members = [p for p in staff if p["team_code"] == tc]
        fte_hist, leavers_hist, trn_hist = [], [], []
        for i, p in enumerate(PERIODS):
            m_start, m_end = month_bounds(p)
            fte = sum(float(m["fte"]) for m in members
                      if m["hire_date"] <= m_end and (m["leave_date"] is None or m["leave_date"] > m_end))
            heads = sum(1 for m in members if m["hire_date"] <= m_end and (m["leave_date"] is None or m["leave_date"] > m_end))
            leavers = sum(1 for m in members if m["leave_date"] and m_start <= m["leave_date"] <= m_end)
            fte_hist.append(fte)
            leavers_hist.append(leavers)
            trn_hist.append(trn.get((tc, p), 0.0))
            window = min(12, i + 1)
            avg_heads = max(1.0, sum(fte_hist[-window:]) / window)
            out[(tc, "ALL-HC", p)] = 100 * heads / plan
            out[(tc, "ALL-ATT", p)] = 100 * sum(leavers_hist[-window:]) * (12 / window) / avg_heads
            out[(tc, "ALL-TRN", p)] = sum(trn_hist[-window:]) * (12 / window) / avg_heads
            a = att.get((tc, p))
            if a and a["contracted"]:
                out[(tc, "ALL-ABS", p)] = 100 * a["absence"] / a["contracted"]
            w = wk.get((tc, p))
            if w and w["items"]:
                out[(tc, "ALL-FTR", p)] = 100 * (1 - w["rework"] / w["items"])
                out[(tc, "ALL-PRD", p)] = 100 * w["earned"] / w["worked"]
    for metric, tc in PER_HOUR.items():
        for p in PERIODS:
            w, a = wk.get((tc, p)), att.get((tc, p))
            if w and a and a["productive"]:
                out[(tc, metric, p)] = w["items"] / a["productive"]
    # inventory
    inv = {}
    for r in inventory:
        d = inv.setdefault(r["period"], {"closing": 0.0, "cogs": [], "cold_wo": 0.0})
        d["closing"] += r["closing_eur"]
        if r["category_code"] in ("REA-IVD", "REA-MOL"):
            d["cold_wo"] += r["write_off_eur"]
    cogs = {}
    for r in inventory:
        cogs[r["period"]] = cogs.get(r["period"], 0.0) + r["cogs_eur"]
    for i, p in enumerate(PERIODS):
        last3 = [cogs[q] for q in PERIODS[max(0, i - 2): i + 1]]
        avg3 = sum(last3) / len(last3)
        out[("MAT-STO-INV", "INV-DIO", p)] = inv[p]["closing"] / (avg3 * 3) * 91
        out[("MAT-CLD-CLD", "CLD-WO", p)] = inv[p]["cold_wo"] / 1000
    # shipments
    sh = {}
    for s in shipments:
        if s["owner_entity"] != "PT01":
            continue
        ref = s["arrival_date"] if s["direction"] == "inbound" else s["departure_date"]
        p = ref[:7]
        d = sh.setdefault(p, {"imp": 0, "hours": 0.0, "insp": 0, "held": 0, "dem": 0.0, "dom_frt": 0.0, "dom_pal": 0,
                              "orders": 0, "ontime": 0, "exp": 0, "exit_ok": 0})
        if s["trade_flow"] == "import":
            d["imp"] += 1
            d["hours"] += float(s["clearance_hours"])
            d["insp"] += s["inspected"]
            d["held"] += s["held_for_docs"]
            d["dem"] += s["demurrage_eur"]
        if s["trade_flow"] == "domestic":
            d["dom_frt"] += s["freight_eur"]
            d["dom_pal"] += s["pallets"]
        if s["trade_flow"] in ("domestic", "islands", "export"):
            d["orders"] += s["orders_count"]
            d["ontime"] += int(s["on_time_orders"] or 0)
        if s["trade_flow"] == "export":
            d["exp"] += 1
            dep = date.fromisoformat(s["departure_date"])
            if s["proof_of_exit_date"] and (date.fromisoformat(s["proof_of_exit_date"]) - dep).days <= 90:
                d["exit_ok"] += 1
    for p in PERIODS:
        d = sh.get(p)
        if not d:
            continue
        if d["imp"]:
            out[("MAT-CUS-CUS", "CUS-CLR", p)] = d["hours"] / d["imp"]
            out[("MAT-CUS-CUS", "CUS-INSP", p)] = 100 * d["insp"] / d["imp"]
            out[("MAT-CUS-CUS", "CUS-DEM", p)] = d["dem"] / 1000
            out[("MAI-SCM-TCD", "TCD-HOLD", p)] = 100 * d["held"] / d["imp"]
        if d["dom_pal"]:
            out[("MAI-SCM-TRP", "TRP-COST", p)] = d["dom_frt"] / d["dom_pal"]
        if d["orders"]:
            out[("MAT-DSP-DSP", "DSP-OTIF", p)] = 100 * d["ontime"] / d["orders"]
        # proof of exit can only be judged 90 days after departure
        if d["exp"] and (SNAPSHOT - month_bounds(p)[1]).days >= 90:
            out[("MAT-CUS-EXD", "EXD-EXIT", p)] = 100 * d["exit_ok"] / d["exp"]
    # gross margin of each commercial team's segment
    gm = {}
    for s in sales:
        for tc, segs in TEAM_FOR_SEGMENTS.items():
            if s["segment_code"] in segs:
                d = gm.setdefault((tc, s["period"]), [0.0, 0.0])
                d[0] += s["net_eur"]
                d[1] += s["cogs_eur"]
    for (tc, p), (net, cg) in gm.items():
        out[(tc, "COM-GM", p)] = 100 * (1 - cg / net)
    return out


UNCAPPED_PCT = {"ALL-PRD", "ALL-HC", "EXE-REV", "COM-REV"}


def build_metric_month(teams, metrics, overrides, storylines, eff, staff, attendance, work, training, inventory,
                       shipments, sales):
    metric_by = {m["metric_code"]: m for m in metrics}
    by_family = {}
    for m in metrics:
        by_family.setdefault(m["family"], []).append(m)
    ov = {(o["team_code"], o["metric_code"]): o for o in overrides}
    computed = _computed(teams, staff, attendance, work, training, inventory, shipments, sales)
    story_for = {}
    for s in storylines:
        if s["primary_metric"]:
            for tc in s["team_codes"].split(";"):
                story_for[(tc, s["primary_metric"])] = s
    rows = []
    for t in teams:
        tc = t["team_code"]
        team_quality = max(-2.0, min(2.0, (sum(eff[(tc, p)] for p in PERIODS[:6]) / 6 - 0.98) / 0.035))
        for m in by_family["ALL"] + by_family.get(t["family"], []):
            code = m["metric_code"]
            if code in DEFERRED_TO_M3:
                continue
            o = ov.get((tc, code))
            target = float(o["target"]) if o else float(m["target"])
            red = float(o["red_threshold"]) if o else float(m["red_threshold"])
            sign = 1 if m["direction"] == "higher" else -1
            spread = abs(target - red)
            rng = stream("kpi", tc, code)
            level = target + sign * spread * (0.15 * team_quality + rng.gauss(0.15, 0.30))
            noise = 0.0
            story = story_for.get((tc, code))
            for p in PERIODS:
                noise = 0.6 * noise + rng.gauss(0, spread * 0.18)
                if (tc, code, p) in computed:
                    value, source = computed[(tc, code, p)], "computed"
                elif story is not None:
                    value, source = story_value(story, p) + rng.gauss(0, spread * 0.06), "storyline"
                else:
                    value, source = level + noise, "synthetic"
                if m["unit"] == "pct" and not (source == "computed" and code in UNCAPPED_PCT):
                    # Ratios against a standard, a plan or a budget may exceed 100 (D-052).
                    value = min(100.0, max(0.0, value))
                elif m["unit"] in ("count", "hours", "days", "minutes", "eur_k", "eur", "score", "ratio", "wd"):
                    value = max(0.0, value)
                if m["unit"] == "wd":
                    value = max(1.0, round(value))
                if m["unit"] == "score":
                    value = min(100.0 if code == "GBSL-NPS" else 5.0, value)
                dec = int(m["decimals"])
                value = round(value, dec) if dec else float(round(value))
                rows.append({
                    "team_code": tc, "metric_code": code, "period": p, "value": value, "target": target,
                    "red_threshold": red, "status": _status(value, target, red, m["direction"]), "source": source,
                })
    return rows


# --------------------------------------------------------------------------- ledger-based metrics (M3)

def _status_row(tc, m, p, value, ov):
    o = ov.get((tc, m["metric_code"]))
    target = float(o["target"]) if o else float(m["target"])
    red = float(o["red_threshold"]) if o else float(m["red_threshold"])
    dec = int(m["decimals"])
    value = round(value, dec) if dec else float(round(value))
    return {"team_code": tc, "metric_code": m["metric_code"], "period": p, "value": value, "target": target,
            "red_threshold": red, "status": _status(value, target, red, m["direction"]), "source": "computed"}


def ledger_metrics(teams, rooms, metrics, overrides, act, budgets, gl_rows, assets, capex_budget):
    metric_by = {m["metric_code"]: m for m in metrics}
    ov = {(o["team_code"], o["metric_code"]): o for o in overrides}
    room_area = {r["room_code"]: r["area"] for r in rooms}
    centre = {f"CC-{t['team_code']}" for t in teams if room_area[t["room_code"]] == "services_centre"}
    cost_lines = lambda line: line.startswith("OPEX") or line in ("ALLOC", "DA")

    def bud(p):
        return budgets["BUD25"] if p < "2026-01" else budgets["BUD26"]

    def ytd(source, p, pred):
        year = p[:4]
        return sum(v for (q, line, c), v in source.items() if q[:4] == year and q <= p and pred(line, c))

    rows = []
    # balances for the cash conversion cycle
    bal, flows = {}, {}
    for r in gl_rows:
        acc = r["account_code"]
        group = ("AR" if acc in ("2111", "2112", "2113") else "AP" if acc in ("2211", "2212", "2213")
                 else "INV" if acc in ("3211", "3212", "3213", "3291") else None)
        if group:
            bal[(group, r["period"])] = bal.get((group, r["period"]), 0.0) + r["amount_eur"]
            if group == "AR" and r["journal_type"] == "invoicing" and r["amount_eur"] > 0:
                flows[("AR", r["period"])] = flows.get(("AR", r["period"]), 0.0) + r["amount_eur"]
            if group == "AP" and r["journal_type"] == "payables" and r["amount_eur"] < 0:
                flows[("AP", r["period"])] = flows.get(("AP", r["period"]), 0.0) - r["amount_eur"]
            if group == "INV" and r["journal_type"] == "cogs" and r["amount_eur"] < 0:
                flows[("INV", r["period"])] = flows.get(("INV", r["period"]), 0.0) - r["amount_eur"]
    cum = {"AR": 0.0, "AP": 0.0, "INV": 0.0}
    days = {}
    for i, p in enumerate(PERIODS):
        for g in cum:
            cum[g] += bal.get((g, p), 0.0)
        last3 = PERIODS[max(0, i - 2): i + 1]
        flow = {g: sum(flows.get((g, q), 0.0) for q in last3) * 3 / len(last3) for g in cum}
        days[p] = (cum["AR"] / flow["AR"] * 91 + cum["INV"] / flow["INV"] * 91 + cum["AP"] / flow["AP"] * 91)

    for t in teams:
        tc, c = t["team_code"], f"CC-{t['team_code']}"
        for p in PERIODS:
            a = ytd(act, p, lambda line, x: x == c and cost_lines(line))
            b = ytd(bud(p), p, lambda line, x: x == c and cost_lines(line))
            if b:
                rows.append(_status_row(tc, metric_by["ALL-CVB"], p, 100 * (a - b) / abs(b) * -1, ov))
            if t["family"] == "COMMERCIAL":
                ra = ytd(act, p, lambda line, x: x == c and line == "REV_PROD")
                rb = ytd(bud(p), p, lambda line, x: x == c and line == "REV_PROD")
                rows.append(_status_row(tc, metric_by["COM-REV"], p, 100 * ra / rb, ov))
            if t["family"] == "EXEC":
                rev = sum(v for (q, line, x), v in act.items() if q == p and line.startswith("REV"))
                ebitda = sum(v for (q, line, x), v in act.items() if q == p and line not in ("DA", "FIN", "TAX_IT"))
                rows.append(_status_row(tc, metric_by["EXE-EBITDA"], p, 100 * ebitda / rev, ov))
                ra = ytd(act, p, lambda line, x: line.startswith("REV"))
                rb = ytd(bud(p), p, lambda line, x: line.startswith("REV"))
                rows.append(_status_row(tc, metric_by["EXE-REV"], p, 100 * ra / rb, ov))
                rows.append(_status_row(tc, metric_by["EXE-CCC"], p, days[p], ov))
            if t["family"] == "GBS_LEAD":
                a = ytd(act, p, lambda line, x: x in centre and cost_lines(line) and line != "ALLOC")
                b = ytd(bud(p), p, lambda line, x: x in centre and cost_lines(line) and line != "ALLOC")
                rows.append(_status_row(tc, metric_by["GBSL-CTS"], p, 100 * (a - b) / abs(b) * -1, ov))
            if t["family"] == "CONTROLLING":
                year = p[:4]
                spent = sum(float(x["cost_eur"]) for x in assets if x["acquisition_date"][:7] <= p and x["acquisition_date"][:4] == year)
                planned = sum(v for q, v in capex_budget[year].items() if q <= p)
                annual = sum(capex_budget[year].values())
                value = 100 * (spent - planned) / (planned if planned else annual)
                rows.append(_status_row(tc, metric_by["CTL-CAPEX"], p, value, ov))
    return rows
