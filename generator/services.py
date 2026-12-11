"""Services centre volumes, SLAs and charges per entity, and the logistics tariff charged to ES01.

Volumes come from the work the teams actually did (fact_work_month). Where PT01 has a
matching fact (orders, customer invoices, receipts, supplier invoices, payments, payslips),
PT01's quantity is taken from it and the rest of the team's volume is shared among the
other entities in scope by size. Charges are catalogue rate times quantity; other entities
pay a 5% markup, PT01 is charged internally without markup (D-005).
"""
from datetime import date

from .rng import stream
from .timeline import PERIODS, month_bounds

SOUTH = {"PT", "ES", "IT"}
STORAGE_POSITIONS = 4200
ES_SHARE = 0.45


def _entity_active(e, period):
    return date.fromisoformat(e["served_by_maia_since"]) <= month_bounds(period)[1]


def build_service_month(services, entities, work, attendance, metric_rows, overrides, metrics, pt_counts, staff, eff):
    items, hours = {}, {}
    for w in work:
        items[(w["team_code"], w["period"])] = items.get((w["team_code"], w["period"]), 0) + w["items"]
    for a in attendance:
        hours[(a["team_code"], a["period"])] = hours.get((a["team_code"], a["period"]), 0.0) + a["productive_h"]
    kpi = {(r["team_code"], r["metric_code"], r["period"]): r["value"] for r in metric_rows}
    metric_by = {m["metric_code"]: m for m in metrics}
    ov = {(o["team_code"], o["metric_code"]): o for o in overrides}
    pt_heads = {}
    for p in PERIODS:
        end = month_bounds(p)[1]
        pt_heads[p] = sum(1 for s in staff if s["hire_date"] <= end and (s["leave_date"] is None or s["leave_date"] > end))
    rows = []
    for svc in services:
        tc, kind, factor = svc["team_code"], svc["driver_kind"], float(svc["qty_factor"])
        scope = svc["entity_scope"]
        m = metric_by[svc["sla_metric_code"]]
        o = ov.get((tc, m["metric_code"]))
        target = float(o["target"]) if o else float(m["target"])
        red = float(o["red_threshold"]) if o else float(m["red_threshold"])
        sign = 1 if m["direction"] == "higher" else -1
        spread = abs(target - red)
        # Contractual SLA thresholds sit halfway between the internal target and the red threshold (D-045),
        # but never tighter than the weakest level the service delivered during FY2025 months of
        # normal running, i.e. months in which no storyline moved the team's efficiency (D-055).
        threshold = target - sign * 0.5 * spread
        svc_rows = []
        eff_base = sum(eff[(tc, q)] for q in PERIODS[:3]) / 3
        for p in PERIODS:
            yr = int(p[:4])
            ents = [e for e in entities if _entity_active(e, p) and (
                scope == "all" or (scope == "south") == (e["country_code"] in SOUTH))]
            size = {e["entity_code"]: float(e["product_sales_fy2025_eur_m"]) for e in ents}
            heads = {e["entity_code"]: int(e["headcount_fy2025"]) * (1.02 if yr == 2026 else 1.0) for e in ents}
            if "PT01" in heads:
                heads["PT01"] = pt_heads[p]
            qty = {}
            if kind == "flat":
                qty = {e: factor for e in size}
            elif kind == "per_entity":
                qty = {e: round(factor * (s / 300) ** 0.5) for e, s in size.items()}
            elif kind == "per_headcount":
                qty = {e: round(factor * h / 100) for e, h in heads.items()}
            else:
                total = (hours.get((tc, p), 0.0) if kind == "team_hours" else items.get((tc, p), 0)) * factor
                pt_fact = pt_counts.get((svc["service_code"], p))
                if "PT01" in size and pt_fact is not None:
                    qty["PT01"] = min(pt_fact, total * 0.9)
                    rest, others = total - qty["PT01"], [e for e in size if e != "PT01"]
                else:
                    rest, others = total, list(size)
                w = sum(size[e] for e in others)
                for e in others:
                    qty[e] = rest * size[e] / w
            for e, q in qty.items():
                rng = stream("svc", svc["service_code"], e, p)
                if kind == "volume" or kind == "team_hours":
                    q = round(q * (rng.uniform(0.97, 1.03) if e != "PT01" else 1.0))
                rate = float(svc["unit_rate_eur"])
                markup = 0.0 if e == "PT01" else float(svc["ic_markup_pct"])
                team_value = kpi.get((tc, m["metric_code"], p))
                sla = None
                if team_value is not None:
                    # the month's delivery moves with the team's efficiency (storylines S00, S02, S06, S09, S10)
                    shift = sign * spread * 6 * (eff[(tc, p)] - eff_base)
                    sla = round(team_value + shift + rng.gauss(0, spread * 0.05), int(m["decimals"]))
                svc_rows.append({
                    "service_code": svc["service_code"], "entity_code": e, "period": p, "quantity": q,
                    "unit_rate_eur": rate, "markup_pct": markup,
                    "charge_eur": round(q * rate * (1 + markup / 100), 2), "internal": int(e == "PT01"),
                    "sla_metric_code": m["metric_code"], "sla_value": "" if sla is None else sla,
                })
        eff_ref = (eff[(tc, PERIODS[0])] + eff[(tc, PERIODS[1])]) / 2  # January and February 2025: no storyline yet
        normal = {q for q in PERIODS if q < "2026" and abs(eff[(tc, q)] - eff_ref) < 0.01}
        if len(normal) < 3:  # a team in transition all year falls back to the whole of FY2025
            normal = {q for q in PERIODS if q < "2026"}
        base = sorted(sign * r["sla_value"] for r in svc_rows if r["sla_value"] != "" and r["period"] in normal)
        if base:
            floor = base[0]
            threshold = sign * min(sign * threshold, floor)
        threshold = round(threshold, int(m["decimals"]))
        for r in svc_rows:
            v = r["sla_value"]
            r["sla_threshold"] = threshold
            r["sla_met"] = "" if v == "" else int(v >= threshold if sign == 1 else v <= threshold)
        rows.extend(svc_rows)
    return rows


def pt_counts(orders, receivables, payables):
    """PT01 quantities for services that have a matching PT01 fact."""
    out = {}

    def bump(code, period, n=1):
        out[(code, period)] = out.get((code, period), 0) + n

    for o in orders:
        bump("SVC-O2C-01", o["order_date"][:7])
    for r in receivables:
        bump("SVC-O2C-03", r["invoice_date"][:7])
        if r["paid_date"]:
            bump("SVC-O2C-04", r["paid_date"][:7])
    for a in payables:
        bump("SVC-P2P-03", a["posted_date"][:7])
        if a["paid_date"]:
            bump("SVC-P2P-06", a["paid_date"][:7])
    return out


def build_logistics_charges(tariff, work, outbound):
    items = {}
    for w in work:
        items[(w["team_code"], w["period"])] = items.get((w["team_code"], w["period"]), 0) + w["items"]
    trucks = {}
    for s in outbound:
        if s["owner_entity"] == "ES01":
            trucks[s["departure_date"][:7]] = trucks.get(s["departure_date"][:7], 0) + 1
    rows = []
    for t in tariff:
        for p in PERIODS:
            rng = stream("logistics-charge", t["service_code"], p)
            code = t["service_code"]
            if code == "SVC-LOG-01":
                q = items.get((t["team_code"], p), 0) * ES_SHARE / 12  # about 12 lines per pallet received
            elif code == "SVC-LOG-02":
                q = STORAGE_POSITIONS * ES_SHARE * rng.uniform(0.92, 1.05)
            elif code == "SVC-LOG-05":
                q = trucks.get(p, 0)
            else:
                q = items.get((t["team_code"], p), 0) * ES_SHARE
            q = round(q)
            rows.append({
                "service_code": code, "entity_code": t["customer_entity"], "period": p, "quantity": q,
                "unit_rate_eur": float(t["unit_rate_eur"]), "charge_eur": round(q * float(t["unit_rate_eur"]), 2),
            })
    return rows


def centre_sla_metric(metric_rows, service_rows, metrics):
    """GBSL-SLA is computed from the catalogue SLAs actually met (replaces the generated value)."""
    m = next(x for x in metrics if x["metric_code"] == "GBSL-SLA")
    met = {}
    for r in service_rows:
        if r["sla_met"] != "":
            d = met.setdefault(r["period"], [0, 0])
            d[0] += r["sla_met"]
            d[1] += 1
    for row in metric_rows:
        if row["metric_code"] == "GBSL-SLA" and row["period"] in met:
            v = round(100 * met[row["period"]][0] / met[row["period"]][1], int(m["decimals"]))
            t, red = row["target"], row["red_threshold"]
            row["value"], row["source"] = v, "computed"
            row["status"] = "green" if v >= t else ("red" if v <= red else "amber")
