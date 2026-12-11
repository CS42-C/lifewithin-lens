"""Business facts for LifeWithin Portugal S.A.

Order of generation (each step feeds the next):
customers and suppliers -> sales by customer, category and month -> orders -> outbound
shipments (which set ship and delivery dates) -> invoices and collections; inventory ->
purchases -> inbound shipments and supplier invoices.

All names of customers, suppliers and carriers are fictional.
"""
import math
from datetime import date, timedelta

from .config import SNAPSHOT
from .names import NAMES
from .rng import stream
from .timeline import PERIODS, month_bounds, period_of, story_fraction, story_value

VAT = 0.23
DISCOUNT = {"PUB": 0.12, "PRV": 0.08, "ACA": 0.10, "EXP": 0.05}
SEASON_KEY = {"PUB": "rev_public", "PRV": "rev_private", "ACA": "rev_academic", "EXP": "rev_export"}
AM_TEAM = {"PUB": "MAI-COM-HOS", "PRV": "MAI-COM-LAB", "ACA": "MAI-COM-ACA", "EXP": "MAI-COM-EXP"}
REGION_LETTER = {"PT-NORTE": "N", "PT-CENTRO": "C", "PT-AML": "L", "PT-ALENT": "A", "PT-ALGARVE": "G",
                 "PT-ACORES": "Z", "PT-MADEIRA": "M", "AO-LAD": "AO", "MZ-MPM": "MZ", "CV-RAI": "CV"}
DIO_BASE = {"CON-PIP": 64, "CON-TUB": 64, "CON-GLV": 70, "CON-GLS": 72, "REA-IVD": 46, "REA-MOL": 40,
            "REA-CHE": 70, "INS-ANL": 95, "INS-SML": 80}
FREIGHT_IN_STD = 0.03
GROUP_OF = {"CON": "consumables", "REA": "reagents", "INS": "instruments"}
SAILING_WEEKDAY = {"PT-ACORES": 1, "PT-MADEIRA": 3}  # Tuesday, Thursday
EXPORT_SAILING_WEEKDAY = 4  # Friday
TRANSIT_DAYS = {"PT-ACORES": 6, "PT-MADEIRA": 5, "AO-LAD": 24, "MZ-MPM": 32, "CV-RAI": 12}
EU_SUPPLIER_COUNTRIES = [("DE", 0.40), ("NL", 0.15), ("FR", 0.12), ("IT", 0.10), ("BE", 0.08), ("ES", 0.08),
                         ("PL", 0.04), ("SE", 0.03)]
SUPPLIER_COUNT = {("consumables", "US"): 3, ("consumables", "CN"): 6, ("consumables", "EU"): 8,
                  ("reagents", "US"): 5, ("reagents", "CN"): 2, ("reagents", "EU"): 6,
                  ("instruments", "US"): 4, ("instruments", "CN"): 2, ("instruments", "EU"): 4}
AVG_INVOICE = {"US": 25000, "CN": 18000, "EU": 7000}
AVG_SHIPMENT = {"sea": 140000, "air": 40000, "road": 25000}
PALLET_VALUE = {"consumables": 3500, "reagents": 6000, "instruments": 9000}
LEGAL_FORM = {"US": "Inc.", "CN": "Co. Ltd.", "DE": "GmbH", "NL": "B.V.", "FR": "SAS", "IT": "S.r.l.",
              "BE": "SRL", "ES": "S.L.", "PL": "sp. z o.o.", "SE": "AB"}
NAME_PREFIX = ["Arvel", "Bremont", "Calder", "Dunmore", "Elstrand", "Fenwick", "Garrow", "Halden", "Ivelton",
               "Juniper Ridge", "Kestrel", "Larkspur", "Merriden", "Norwell", "Oakhurst", "Pellham", "Quarrow",
               "Rowanmere", "Silverbirch", "Thornbury", "Upworth", "Vantor", "Westerly", "Yarrowby", "Zenmoor"]
NAME_GROUP = {"consumables": ["Labware", "Lab Supplies", "Consumables"], "reagents": ["Bioreagents", "Diagnostics",
              "Life Reagents"], "instruments": ["Instruments", "Analytical Systems", "Lab Equipment"]}
CN_CITY = ["Hangzhou", "Suzhou", "Ningbo", "Wuxi", "Changzhou", "Taizhou"]
CN_WORD = ["Meilan", "Huaxin", "Jinrui", "Kangda", "Ruibo", "Tianyuan", "Yongsheng", "Zhongke"]


def _wchoice(rng, pairs):
    r, acc = rng.random() * sum(w for _, w in pairs), 0.0
    for v, w in pairs:
        acc += w
        if r <= acc:
            return v
    return pairs[-1][0]


def _season(seasonality):
    out = {}
    for seg, key in SEASON_KEY.items():
        vals = [float(s[key]) for s in sorted(seasonality, key=lambda r: int(r["month"]))]
        mean = sum(vals) / 12
        out[seg] = [v / mean for v in vals]
    return out


# =========================================================================== masters

def build_customers(segments, regions, categories, staff):
    dom = [(r["region_code"], float(r["weight"])) for r in regions if r["segment_scope"] == "domestic"]
    exp = [(r["region_code"], float(r["weight"])) for r in regions if r["segment_scope"] == "export"]
    surnames = NAMES["PT"][1]
    managers = {}
    for p in staff:
        if p["status"] == "active" and p["team_code"] in AM_TEAM.values() and not p["is_room_head"]:
            managers.setdefault(p["team_code"], []).append(p["employee_id"])
    rows, n, used_names = [], 0, set()
    counters = {}
    for seg in segments:
        code = seg["segment_code"]
        rng = stream("customers", code)
        for i in range(int(seg["customers"])):
            n += 1
            region = _wchoice(rng, exp if code == "EXP" else dom)
            letter = REGION_LETTER[region]
            counters[(code, letter)] = counters.get((code, letter), 0) + 1
            k = counters[(code, letter)]
            if code == "PUB":
                name_en, name_pt = f"Public Hospital Group {letter}{k:02d}", f"Grupo Hospitalar Público {letter}{k:02d}"
            elif code == "ACA":
                kind = rng.random()
                if kind < 0.45:
                    name_en, name_pt = f"Research Institute {letter}{k:02d}", f"Instituto de Investigação {letter}{k:02d}"
                elif kind < 0.80:
                    name_en, name_pt = f"University Laboratory {letter}{k:02d}", f"Laboratório Universitário {letter}{k:02d}"
                else:
                    name_en, name_pt = f"Biotech Company {letter}{k:02d}", f"Empresa de Biotecnologia {letter}{k:02d}"
            elif code == "EXP":
                name_en, name_pt = f"Hospital Supply Distributor {letter}-{k:02d}", f"Distribuidora Hospitalar {letter}-{k:02d}"
            else:
                while True:
                    pattern = rng.choice(["Laboratório {s}", "Centro de Análises Clínicas {s}", "Clínica Laboratorial {s}",
                                          "{s} Diagnóstico Clínico", "Laboratório {s} e {t}"])
                    s, t = rng.sample(surnames, 2)
                    name = pattern.format(s=s, t=t)
                    if name not in used_names:
                        used_names.add(name)
                        break
                name_en = name_pt = name
            size = rng.lognormvariate(0, {"PUB": 0.8, "PRV": 1.1, "ACA": 0.9, "EXP": 0.7}[code])
            r = rng.random()
            channel = "edi" if r < float(seg["share_edi"]) else ("portal" if r < float(seg["share_edi"]) + float(seg["share_portal"]) else "email")
            active_from, active_to = date(2015, 1, 1), None
            if rng.random() < 0.04:
                active_from = date(2025, 3, 1) + timedelta(days=rng.randint(0, 560))
            elif rng.random() < 0.03:
                active_to = date(2025, 6, 1) + timedelta(days=rng.randint(0, 570))
            aff = {}
            for c in categories:
                base = float(c[f"mix_{code.lower()}"])
                aff[c["category_code"]] = base * rng.gammavariate(2.0, 0.5)
            tot = sum(aff.values())
            aff = {k2: v / tot for k2, v in aff.items() if v / tot >= 0.02}
            tot = sum(aff.values())
            aff = {k2: v / tot for k2, v in aff.items()}
            rows.append({
                "customer_id": f"C{n:05d}", "name_en": name_en, "name_pt": name_pt, "segment_code": code,
                "region_code": region, "country_code": region[:2] if code == "EXP" else "PT",
                "channel": channel, "payment_terms_days": int(seg["payment_terms_days"]),
                "account_manager_id": rng.choice(managers[AM_TEAM[code]]), "account_team": AM_TEAM[code],
                "active_from": active_from.isoformat(), "active_to": active_to.isoformat() if active_to else "",
                "_size": size, "_aff": aff, "_pay": rng.lognormvariate(0, 0.3),
            })
    return rows


def build_suppliers(categories, opex, carriers):
    groups = sorted({c["product_group"] for c in categories})
    rows, n = [], 0
    for g in groups:
        for origin in ("US", "CN", "EU"):
            rng = stream("suppliers", g, origin)
            for i in range(SUPPLIER_COUNT[(g, origin)]):
                n += 1
                country = origin if origin != "EU" else _wchoice(rng, EU_SUPPLIER_COUNTRIES)
                if country == "CN":
                    name = f"{rng.choice(CN_CITY)} {rng.choice(CN_WORD)} {rng.choice(NAME_GROUP[g])} {LEGAL_FORM['CN']}"
                else:
                    name = f"{rng.choice(NAME_PREFIX)} {rng.choice(NAME_GROUP[g])} {LEGAL_FORM[country]}"
                onboarded = date(2012, 1, 1) + timedelta(days=rng.randint(0, 4500))
                if rng.random() < 0.18:
                    onboarded = date(2026, 3, 1) + timedelta(days=rng.randint(0, 110))  # S02 wave
                rows.append({
                    "supplier_code": f"SG-{n:03d}", "supplier_name": name, "supplier_type": "goods",
                    "country_code": country, "origin_zone": origin, "currency": "USD" if origin in ("US", "CN") else "EUR",
                    "product_group": g, "payment_terms_days": {"US": 45, "CN": 30, "EU": 60}[origin],
                    "early_discount_pct": 2.0 if (origin == "EU" and rng.random() < 0.25) else 0.0,
                    "onboarded_date": onboarded.isoformat(), "account_code": "", "cost_centre_team": "",
                    "_weight": rng.lognormvariate(0, 0.6),
                })
    for c in carriers:
        rows.append({
            "supplier_code": c["carrier_code"], "supplier_name": c["carrier_name"], "supplier_type": "carrier",
            "country_code": "ES" if c["carrier_name"].endswith("S.L.") else "PT", "origin_zone": "PT", "currency": "EUR",
            "product_group": "", "payment_terms_days": int(c["payment_terms_days"]), "early_discount_pct": 0.0,
            "onboarded_date": "2015-01-01", "account_code": "6253", "cost_centre_team": "MAI-SCM-TRP", "_weight": 1.0,
        })
    for o in opex:
        rows.append({
            "supplier_code": o["supplier_code"], "supplier_name": o["supplier_name"], "supplier_type": o["supplier_type"],
            "country_code": "NL" if o["supplier_type"] == "group" else ("IE" if "Ireland" in o["supplier_name"] else "PT"),
            "origin_zone": "GRP" if o["supplier_type"] == "group" else "PT", "currency": "EUR",
            "product_group": "", "payment_terms_days": int(o["payment_terms_days"]), "early_discount_pct": 0.0,
            "onboarded_date": "2015-01-01", "account_code": o["account_code"], "cost_centre_team": o["cost_centre_team"],
            "_weight": 1.0,
        })
    return rows


# =========================================================================== sales

def build_sales(customers, segments, categories, seasonality, fx, storylines):
    stories = {s["story_id"]: s for s in storylines}
    season = _season(seasonality)
    seg_by = {s["segment_code"]: s for s in segments}
    cat_by = {c["category_code"]: c for c in categories}
    total_fy25 = 255e6
    size_sum = {}
    for c in customers:
        size_sum[c["segment_code"]] = size_sum.get(c["segment_code"], 0.0) + c["_size"]
    rows = []
    for c in customers:
        seg = c["segment_code"]
        rng = stream("sales", c["customer_id"])
        annual = total_fy25 * float(seg_by[seg]["revenue_share_fy2025"]) * c["_size"] / size_sum[seg]
        framework = seg == "PUB" and rng.random() < 0.4
        a_from = date.fromisoformat(c["active_from"])
        a_to = date.fromisoformat(c["active_to"]) if c["active_to"] else None
        for p in PERIODS:
            m_start, m_end = month_bounds(p)
            if a_from > m_end or (a_to and a_to < m_start):
                continue
            yr, month = int(p[:4]), int(p[5:])
            mult = season[seg][month - 1] * rng.lognormvariate(0, 0.10)
            if yr == 2026:
                mult *= 1 + float(seg_by[seg]["growth_fy2026_pct"]) / 100
                if seg != "EXP" and "S10" in stories:
                    mult *= {"2026-04": 0.92, "2026-05": 1.06}.get(p, 1.0)
                if framework and "S09" in stories:
                    mult *= 0.85 if p in ("2026-04", "2026-05", "2026-06") else (1.15 if p in ("2026-07", "2026-08", "2026-09") else 1.0)
                if seg in ("PUB", "PRV") and "S05" in stories:
                    mult *= 1 - 0.05 * max(0.0, story_fraction(stories["S05"], p))
            rate_a, rate_b = fx[p]
            for cat, share in c["_aff"].items():
                ct = cat_by[cat]
                noise = rng.lognormvariate(0, 0.30 if cat.startswith("INS") else 0.08)
                price_idx = 1.03 if (ct["duty_suspended_until"] and p >= "2026-10" and "S03" in stories) else 1.0
                volume_value = annual / 12 * share * mult * noise  # at FY2025 prices
                net = volume_value * price_idx
                gross = net / (1 - DISCOUNT[seg])
                lines = max(1, round(volume_value / float(ct["avg_line_value_eur"])))
                gm = float(ct["gross_margin_pct"]) / 100
                non_eu = float(ct["origin_us"]) + float(ct["origin_cn"])
                duty_rate_std = 0.0 if ct["duty_suspended_until"] else float(ct["duty_rate_pct"]) / 100
                landed_std = volume_value * (1 - gm)
                purchase_std = landed_std / (1 + non_eu * duty_rate_std + FREIGHT_IN_STD)
                fx_factor = non_eu * (rate_b / rate_a) + (1 - non_eu)
                purchase = purchase_std * fx_factor * rng.lognormvariate(0, 0.02)
                suspended = ct["duty_suspended_until"] and p <= ct["duty_suspended_until"][:7]
                duty_rate = 0.0 if suspended else float(ct["duty_rate_pct"]) / 100
                duty = purchase * non_eu * duty_rate
                freight_mult = 1 + 0.30 * max(0.0, story_fraction(stories["S11"], p)) if "S11" in stories else 1.0
                freight = purchase * FREIGHT_IN_STD * freight_mult
                rows.append({
                    "period": p, "customer_id": c["customer_id"], "segment_code": seg, "category_code": cat,
                    "lines": lines, "gross_eur": round(gross, 2), "discount_eur": round(gross - net, 2),
                    "net_eur": round(net, 2), "price_index": round(price_idx, 4),
                    "purchase_cost_eur": round(purchase, 2), "duty_eur": round(duty, 2),
                    "inbound_freight_eur": round(freight, 2), "cogs_eur": round(purchase + duty + freight, 2),
                    "std_cogs_eur": round(landed_std, 2),
                })
    return rows


# =========================================================================== orders and outbound shipments

def build_orders(customers, sales, segments, carriers, cal, storylines):
    stories = {s["story_id"]: s for s in storylines}
    seg_by = {s["segment_code"]: s for s in segments}
    cust_by = {c["customer_id"]: c for c in customers}
    agg = {}
    for s in sales:
        a = agg.setdefault((s["customer_id"], s["period"]), {"net": 0.0, "lines": 0, "cold": False})
        a["net"] += s["net_eur"]
        a["lines"] += s["lines"]
        if s["category_code"] in ("REA-IVD", "REA-MOL"):
            a["cold"] = True
    orders, n = [], 0
    for (cid, p), a in sorted(agg.items()):
        c = cust_by[cid]
        seg = c["segment_code"]
        rng = stream("orders", cid, p)
        aov = float(seg_by[seg]["avg_order_value_eur"]) * rng.lognormvariate(0, 0.2)
        k = max(1, min(a["lines"], round(a["net"] / aov)))
        weights = [rng.random() + 0.2 for _ in range(k)]
        tw = sum(weights)
        days = sorted(rng.choice(cal.working_days(p)) for _ in range(k))
        lines_left = a["lines"]
        for i in range(k):
            n += 1
            value = a["net"] * weights[i] / tw
            lines = max(1, round(a["lines"] * weights[i] / tw)) if i < k - 1 else max(1, lines_left)
            lines_left = max(1, lines_left - lines)
            channel = c["channel"] if rng.random() < 0.8 else rng.choice(["edi", "portal", "email"])
            backlog = rng.randint(1, 3) if (p == "2026-04" and seg != "EXP" and "S10" in stories) else 0
            ship = cal.add_working_days(days[i], backlog + (0 if rng.random() < 0.85 else 1))
            orders.append({
                "order_id": f"SO{n:07d}", "customer_id": cid, "segment_code": seg, "region_code": c["region_code"],
                "order_date": days[i], "channel": channel, "lines": lines, "net_eur": round(value, 2),
                "cold_chain": int(a["cold"] and rng.random() < 0.6), "ship_date": ship, "promised_date": None,
                "delivered_date": None, "on_time": None, "shipment_id": "", "status": "",
            })
    shipments = _outbound_shipments(orders, carriers, cal, stories)
    for o in orders:
        o["status"] = "shipped" if o["ship_date"] <= SNAPSHOT else "open"
    return orders, shipments


def _outbound_shipments(orders, carriers, cal, stories):
    s11 = stories.get("S11")
    road = {c["carrier_code"]: c for c in carriers if c["carrier_type"] == "road_domestic"}
    shipments, n = [], 0
    runs, sailings, exports = {}, {}, []
    for o in orders:
        reg = o["region_code"]
        if reg in SAILING_WEEKDAY:
            d = o["ship_date"]
            while d.weekday() != SAILING_WEEKDAY[reg]:
                d += timedelta(days=1)
            o["ship_date"] = d
            sailings.setdefault((d, reg), []).append(o)
        elif o["segment_code"] == "EXP":
            d = o["ship_date"]
            while d.weekday() != EXPORT_SAILING_WEEKDAY:
                d += timedelta(days=1)
            o["ship_date"] = d
            exports.append(o)
        else:
            rng = stream("carrier-pick", o["order_id"])
            options = [code for code, c in road.items() if reg in c["lanes"].split(";")]
            carrier = options[0] if len(options) == 1 else rng.choices(options, weights=[0.6, 0.4][:len(options)])[0]
            runs.setdefault((o["ship_date"], reg, carrier), []).append(o)

    def freight_factor(d):
        return 1 + 0.30 * max(0.0, story_fraction(s11, period_of(d))) if s11 and d <= SNAPSHOT else 1.0

    for (d, reg, carrier), lst in sorted(runs.items()):
        n += 1
        sid = f"OUT{n:06d}"
        rng = stream("run", sid)
        transit = 2 if reg in ("PT-ALENT", "PT-ALGARVE") else 1
        late_p = (100 - float(road[carrier]["on_time_base_pct"])) / 100 + (0.04 if period_of(d) in ("2026-07", "2026-08") else 0)
        on_time = 0
        for o in lst:
            o["shipment_id"] = sid
            o["promised_date"] = cal.add_working_days(d, transit)
            late = rng.random() < late_p
            o["delivered_date"] = cal.add_working_days(o["promised_date"], rng.randint(1, 2)) if late else o["promised_date"]
            o["on_time"] = int(not late)
            on_time += o["on_time"]
        lines = sum(o["lines"] for o in lst)
        pallets = max(1, round(lines / 25))
        shipments.append(_ship_row(sid, "outbound", "domestic", "road", carrier, "MAT", reg, "", "PT01", d,
                                   d, cal.add_working_days(d, transit), len(lst), lines, pallets,
                                   freight=pallets * float(road[carrier]["base_rate_eur"]) * freight_factor(d) * rng.lognormvariate(0, 0.05),
                                   on_time_orders=on_time))
    for (d, reg), lst in sorted(sailings.items()):
        n += 1
        sid = f"OUT{n:06d}"
        rng = stream("sailing", sid)
        arrive = d + timedelta(days=TRANSIT_DAYS[reg])
        on_time = 0
        for o in lst:
            o["shipment_id"] = sid
            o["promised_date"] = cal.next_working(arrive + timedelta(days=1))
            late = rng.random() < 0.08
            o["delivered_date"] = cal.add_working_days(o["promised_date"], rng.randint(1, 3)) if late else o["promised_date"]
            o["on_time"] = int(not late)
            on_time += o["on_time"]
        lines = sum(o["lines"] for o in lst)
        pallets = max(1, round(lines / 40))
        shipments.append(_ship_row(sid, "outbound", "islands", "sea", "CR-ATL", "LEIXOES", reg, "", "PT01", d, arrive,
                                   arrive, len(lst), lines, pallets, freight=pallets * 95 * freight_factor(d), on_time_orders=on_time))
    for o in exports:
        n += 1
        sid = f"OUT{n:06d}"
        rng = stream("export", sid)
        reg = o["region_code"]
        arrive = o["ship_date"] + timedelta(days=TRANSIT_DAYS[reg])
        o["shipment_id"] = sid
        o["promised_date"] = arrive + timedelta(days=2)
        late = rng.random() < 0.12
        o["delivered_date"] = o["promised_date"] + timedelta(days=rng.randint(2, 9)) if late else o["promised_date"]
        o["on_time"] = int(not late)
        pallets = max(1, round(o["lines"] / 30))
        exit_days = rng.randint(2, 25) if rng.random() > 0.02 else rng.randint(95, 140)
        row = _ship_row(sid, "outbound", "export", "sea", "CR-ATL", "LEIXOES", reg, "", "PT01", o["ship_date"], arrive,
                        arrive, 1, o["lines"], pallets, freight=pallets * 180 * freight_factor(o["ship_date"]),
                        on_time_orders=o["on_time"])
        row["declaration_id"] = f"EX{o['ship_date'].year % 100:02d}PT{n:07d}"
        row["broker_fee_eur"] = 75.0
        poe = o["ship_date"] + timedelta(days=exit_days)
        row["proof_of_exit_date"] = poe.isoformat() if poe <= SNAPSHOT else ""
        shipments.append(row)
    for o in orders:
        if o["promised_date"] is None:
            o["promised_date"] = o["delivered_date"] = o["ship_date"]
            o["on_time"] = 1
    return shipments


def _ship_row(sid, direction, flow, mode, carrier, origin, destination, category, owner, departure, arrival,
              delivered, orders_count, lines, pallets, freight, on_time_orders=None):
    return {
        "shipment_id": sid, "direction": direction, "trade_flow": flow, "mode": mode, "carrier_code": carrier,
        "origin": origin, "destination": destination, "category_code": category, "owner_entity": owner,
        "departure_date": departure.isoformat(), "arrival_date": arrival.isoformat(),
        "completed_date": delivered.isoformat() if delivered <= SNAPSHOT else "",
        "orders_count": orders_count, "on_time_orders": on_time_orders if on_time_orders is not None else "",
        "lines": lines, "pallets": pallets, "weight_kg": round(pallets * 320.0, 1),
        "clearance_hours": "", "inspected": 0, "held_for_docs": 0,
        "customs_value_eur": 0.0, "duty_eur": 0.0, "import_vat_eur": 0.0, "broker_fee_eur": 0.0,
        "demurrage_eur": 0.0, "freight_eur": round(freight, 2), "declaration_id": "", "proof_of_exit_date": "",
        "supplier_code": "",
    }


def build_es_dispatch(cal, start_n):
    """Daily trucks to Spain for ES01-owned stock handled under the logistics tariff."""
    rows, n = [], start_n
    for p in PERIODS:
        for d in cal.working_days(p):
            rng = stream("es-dispatch", d.isoformat())
            for _ in range(max(2, round(rng.gauss(6, 1.2)))):
                n += 1
                pallets = rng.randint(22, 26)
                arrive = cal.add_working_days(d, 2)
                row = _ship_row(f"OUT{n:06d}", "outbound", "intra_eu_dispatch", "road", "CR-IBX", "MAT", "ES", "",
                                "ES01", d, arrive, arrive, 0, pallets * 38, pallets, freight=980 * rng.lognormvariate(0, 0.04))
                row["on_time_orders"] = ""
                rows.append(row)
    return rows


# =========================================================================== receivables

def build_ar(orders, customers, segments, cal, storylines):
    stories = {s["story_id"]: s for s in storylines}
    seg_by = {s["segment_code"]: s for s in segments}
    cust_by = {c["customer_id"]: c for c in customers}
    rows, n = [], 0
    for o in orders:
        if o["status"] != "shipped":
            continue
        n += 1
        c = cust_by[o["customer_id"]]
        seg = o["segment_code"]
        rng = stream("ar", o["order_id"])
        inv_date = o["ship_date"] if rng.random() > 0.03 else cal.add_working_days(o["ship_date"], 1)
        vat = 0.0 if seg == "EXP" else round(o["net_eur"] * VAT, 2)
        gross = round(o["net_eur"] + vat, 2)
        due = inv_date + timedelta(days=c["payment_terms_days"])
        base = float(seg_by[seg]["base_payment_delay_days"])
        delay = rng.gammavariate(2.0, base / 2.0) * c["_pay"] if base > 0 else 0.0
        if seg == "PRV" and rng.random() < 0.10:
            delay = -rng.randint(1, 15)
        if seg == "PUB" and "S01" in stories and due <= SNAPSHOT:
            delay += 35 * max(0.0, story_fraction(stories["S01"], period_of(due)))
        disputed = rng.random() < 0.02
        reason = ""
        if disputed:
            delay += rng.randint(30, 90)
            reason = rng.choice(["price", "quantity", "damaged_goods", "duplicate_invoice", "missing_po"])
        paid = due + timedelta(days=round(delay))
        settlement = ""
        if (seg == "PUB" and "S01" in stories and paid > date(2026, 10, 15) and due <= date(2026, 9, 30)
                and inv_date >= date(2025, 7, 1) and rng.random() < 0.85):
            paid, settlement = date(2026, 10, 20), "S01"
        paid = max(paid, inv_date + timedelta(days=1))
        rows.append({
            "invoice_id": f"FT{inv_date.year}{n:07d}", "order_id": o["order_id"], "customer_id": o["customer_id"],
            "segment_code": seg, "invoice_date": inv_date.isoformat(), "due_date": due.isoformat(),
            "net_eur": o["net_eur"], "vat_eur": vat, "gross_eur": gross,
            "paid_date": paid.isoformat() if paid <= SNAPSHOT else "", "disputed": int(disputed),
            "dispute_reason": reason, "settlement_tag": settlement,
        })
    return rows


# =========================================================================== inventory and purchases

def build_inventory(sales, categories, storylines):
    stories = {s["story_id"]: s for s in storylines}
    s07, s12 = stories.get("S07"), stories.get("S12")
    comp = {}
    for s in sales:
        a = comp.setdefault((s["category_code"], s["period"]), {"cogs": 0.0, "purchase": 0.0, "duty": 0.0, "freight": 0.0})
        a["cogs"] += s["cogs_eur"]
        a["purchase"] += s["purchase_cost_eur"]
        a["duty"] += s["duty_eur"]
        a["freight"] += s["inbound_freight_eur"]
    rows = []
    for c in categories:
        cat = c["category_code"]
        rng = stream("inventory", cat)
        hist = []
        opening = None
        for p in PERIODS:
            a = comp.get((cat, p), {"cogs": 0.0, "purchase": 0.0, "duty": 0.0, "freight": 0.0})
            hist.append(a["cogs"])
            cogs3 = sum(hist[-3:]) * (3 / len(hist[-3:]))
            dio = DIO_BASE[cat] * rng.uniform(0.98, 1.02)
            if s07:
                dio *= 1 - (1 - float(s07["peak_value"]) / float(s07["baseline_value"])) * max(0.0, story_fraction(s07, p))
            closing = dio * cogs3 / 91
            if opening is None:
                opening = DIO_BASE[cat] * a["cogs"] * 3 / 91
            write_off = closing * (0.0005 if c["storage"] in ("cold", "frozen") else 0.0012) * rng.lognormvariate(0, 0.4)
            if s12 and cat == "REA-IVD" and p == s12["peak_from"]:
                write_off += (float(s12["peak_value"]) - float(s12["baseline_value"])) * 1000
            purchases = closing - opening + a["cogs"] + write_off
            if purchases < 0:
                closing -= purchases
                purchases = 0.0
            landed_split = {k: a[k] / a["cogs"] if a["cogs"] else 0.0 for k in ("purchase", "duty", "freight")}
            rows.append({
                "period": p, "category_code": cat, "opening_eur": round(opening, 2),
                "purchases_eur": round(purchases, 2), "cogs_eur": round(a["cogs"], 2), "write_off_eur": round(write_off, 2),
                "closing_eur": round(opening + purchases - a["cogs"] - write_off, 2),
                "dio_days": round((opening + purchases - a["cogs"] - write_off) / cogs3 * 91, 1) if cogs3 else 0.0,
                "goods_value_eur": round(purchases * landed_split["purchase"], 2),
                "duty_component_eur": round(purchases * landed_split["duty"], 2),
                "freight_component_eur": round(purchases * landed_split["freight"], 2),
            })
            opening = opening + purchases - a["cogs"] - write_off
    return rows


# =========================================================================== inbound shipments and supplier invoices

def build_inbound(inventory, categories, suppliers, fx, cal, storylines, start_n):
    stories = {s["story_id"]: s for s in storylines}
    cat_by = {c["category_code"]: c for c in categories}
    sup_by_group = {}
    for s in suppliers:
        if s["supplier_type"] == "goods":
            sup_by_group.setdefault((s["product_group"], s["origin_zone"]), []).append(s)
    shipments, deliveries, n = [], [], start_n
    for inv in inventory:
        cat, p = inv["category_code"], inv["period"]
        ct = cat_by[cat]
        rng = stream("inbound", cat, p)
        goods = inv["goods_value_eur"]
        freight_total = inv["freight_component_eur"]
        if goods <= 0:
            continue
        for origin, share in (("US", float(ct["origin_us"])), ("CN", float(ct["origin_cn"])), ("EU", float(ct["origin_eu"]))):
            value = goods * share
            if value <= 0:
                continue
            if origin == "EU":
                mode = "road"
            elif origin == "US" and ct["storage"] in ("cold", "frozen"):
                mode = "air"
            else:
                mode = "sea"
            k = max(1, round(value / AVG_SHIPMENT[mode] * rng.uniform(0.8, 1.2)))
            sups = sup_by_group[(ct["product_group"], origin)]
            for _ in range(k):
                n += 1
                v = value / k
                sup = rng.choices(sups, weights=[s["_weight"] for s in sups])[0]
                arrival = rng.choice(cal.working_days(p))
                transit = {"sea": 14 if origin == "US" else 35, "air": 2, "road": 3}[mode]
                departure = arrival - timedelta(days=transit)
                pallets = max(1, round(v / PALLET_VALUE[ct["product_group"]]))
                carrier = "CR-EUR" if mode == "road" else ("CR-AER" if mode == "air" else rng.choice(["CR-MAR", "CR-MAR", "CR-ATL"]))
                port = {"sea": "LEIXOES", "air": "OPO", "road": "MAT"}[mode]
                row = _ship_row(f"IN{n:06d}", "inbound", "import" if origin != "EU" else "intra_eu_arrival", mode, carrier,
                                sup["country_code"], port, cat, "PT01", departure, arrival, arrival, 0,
                                max(1, round(v / float(ct["avg_line_value_eur"]) / 4)), pallets,
                                freight=freight_total * share / k)
                row["supplier_code"] = sup["supplier_code"]
                if origin != "EU":
                    suspended = ct["duty_suspended_until"] and p <= ct["duty_suspended_until"][:7]
                    rate = 0.0 if suspended else float(ct["duty_rate_pct"]) / 100
                    cv = v + row["freight_eur"]
                    hours = rng.gammavariate(4.0, 5.0)
                    inspected = rng.random() < 0.03
                    hold_p = 0.018
                    if ct["duty_suspended_until"] and "S03" in stories and p in ("2026-07", "2026-08"):
                        hold_p = 0.15
                    held = rng.random() < hold_p
                    hours += (rng.uniform(30, 60) if inspected else 0) + (rng.uniform(24, 72) if held else 0)
                    row.update({
                        "clearance_hours": round(hours, 1), "inspected": int(inspected), "held_for_docs": int(held),
                        "customs_value_eur": round(cv, 2), "duty_eur": round(cv * rate, 2),
                        "import_vat_eur": round((cv + cv * rate) * VAT, 2),
                        "broker_fee_eur": 105.0 if mode == "sea" else 85.0,
                        "demurrage_eur": round(max(0.0, hours - 48) / 24 * 180, 2) if mode == "sea" else 0.0,
                        "declaration_id": f"IM{arrival.year % 100:02d}PT{n:07d}",
                    })
                    done = arrival + timedelta(hours=hours + rng.uniform(4, 20))
                else:
                    done = arrival + timedelta(hours=rng.uniform(4, 30))
                row["completed_date"] = done.isoformat() if done <= SNAPSHOT else ""
                shipments.append(row)
                deliveries.append({"supplier": sup, "value_eur": v, "arrival": arrival, "category": cat, "period": p})
    return shipments, deliveries


def build_ap(deliveries, suppliers, opex, outbound, inbound, attendance, staff, fx, cal, storylines, product_sales):
    stories = {s["story_id"]: s for s in storylines}
    s02 = stories.get("S02")
    rows, n = [], 0
    agency_ids = {p["employee_id"] for p in staff if p["worker_type"] == "agency"}
    sup_by = {s["supplier_code"]: s for s in suppliers}
    cat_acct = {}

    def touchless_rate(p, zone):
        base = (story_value(s02, p) if s02 else 68) / 100
        return min(0.97, base * {"EU": 1.05, "US": 0.95, "CN": 0.85, "PT": 1.1, "GRP": 1.2}[zone])

    def add(sup, inv_date, amount_eur, ccy_amount, rate, kind, account, cc, category="", vat=0.0):
        nonlocal n
        n += 1
        rng = stream("ap", n)
        p = period_of(inv_date)
        received = inv_date + timedelta(days=rng.randint(1, 4))
        touchless = rng.random() < touchless_rate(p, sup["origin_zone"])
        new_supplier = date.fromisoformat(sup["onboarded_date"]) >= date(2026, 3, 1)
        backlog = max(0.0, story_fraction(s02, p)) if s02 else 0.0
        match_p = (0.72 if new_supplier else 0.96) - 0.18 * backlog  # S02: stale supplier data breaks the PO match
        po_matched = kind not in ("goods", "freight_in") or rng.random() < match_p
        if not po_matched:
            touchless = False
        cycle = rng.randint(0, 1) if touchless else rng.randint(1, 3)
        if s02 and not touchless:
            cycle += round(4 * max(0.0, story_fraction(s02, p)))
        posted = cal.add_working_days(received, cycle)
        due = inv_date + timedelta(days=int(sup["payment_terms_days"]))
        disc_pct = float(sup["early_discount_pct"]) / 100
        disc_available = round(amount_eur * disc_pct, 2)
        target = inv_date + timedelta(days=9) if disc_pct else due - timedelta(days=6)
        pay = max(target, posted + timedelta(days=1))
        if not po_matched:
            pay += timedelta(days=rng.randint(8, 40))  # blocked until the price or quantity mismatch is solved
        while pay.weekday() not in (1, 3):
            pay += timedelta(days=1)
        disc_taken = disc_available if (disc_pct and pay <= inv_date + timedelta(days=10)) else 0.0
        rows.append({
            "ap_invoice_id": f"AP{inv_date.year}{n:07d}", "supplier_code": sup["supplier_code"], "invoice_type": kind,
            "category_code": category, "account_code": account, "cost_centre_team": cc, "currency": sup["currency"],
            "amount_ccy": round(ccy_amount, 2), "fx_rate": rate, "amount_eur": round(amount_eur, 2), "vat_eur": round(vat, 2),
            "invoice_date": inv_date.isoformat(), "received_date": received.isoformat(), "posted_date": posted.isoformat(),
            "due_date": due.isoformat(), "paid_date": pay.isoformat() if pay <= SNAPSHOT else "",
            "touchless": int(touchless), "po_matched": int(po_matched), "discount_available_eur": disc_available,
            "discount_taken_eur": disc_taken, "paid_late": int(pay > due) if pay <= SNAPSHOT else "",
        })

    # goods invoices: group deliveries by supplier and month
    grouped = {}
    for d in deliveries:
        key = (d["supplier"]["supplier_code"], d["period"], d["category"])
        grouped[key] = grouped.get(key, 0.0) + d["value_eur"]
    inv_acct = {"consumables": "3211", "reagents": "3212", "instruments": "3213"}
    for (code, p, cat), value in sorted(grouped.items()):
        sup = sup_by[code]
        rng = stream("ap-goods", code, p, cat)
        k = max(1, round(value / AVG_INVOICE[sup["origin_zone"]] * rng.uniform(0.8, 1.2)))
        rate = fx[p][0] if sup["currency"] == "USD" else 1.0
        days = cal.working_days(p)
        for _ in range(k):
            v = value / k
            add(sup, rng.choice(days), v, v * rate, rate, "goods", inv_acct[sup["product_group"]], "MAT-PLN-PLN", cat,
                vat=v * VAT if sup["country_code"] == "PT" else 0.0)

    # freight invoices: weekly statements per carrier (inbound freight is capitalised in inventory)
    freight = {}
    for s in outbound:
        if s["owner_entity"] != "PT01" or not s["completed_date"]:
            continue
        d = date.fromisoformat(s["departure_date"])
        week = d - timedelta(days=d.weekday())
        key = (s["carrier_code"], week, "freight_out", "6253")
        freight[key] = freight.get(key, 0.0) + s["freight_eur"]
    for s in inbound:
        d = date.fromisoformat(s["arrival_date"])
        week = d - timedelta(days=d.weekday())
        key = (s["carrier_code"], week, "freight_in", inv_acct[GROUP_OF[s["category_code"][:3]]])
        freight[key] = freight.get(key, 0.0) + s["freight_eur"]
    for (carrier, week, kind, account), value in sorted(freight.items()):
        inv_date = cal.next_working(week + timedelta(days=7))
        if inv_date > SNAPSHOT:
            continue
        # outbound freight is a cost of the distribution business, so it sits with dispatch, not with the services centre
        add(sup_by[carrier], inv_date, value, value, 1.0, kind, account, "MAT-DSP-DSP", vat=value * VAT)

    # recurring services and the two volume-driven suppliers
    agency_h = {}
    for a in attendance:
        if a["employee_id"] in agency_ids:
            agency_h[a["period"]] = agency_h.get(a["period"], 0.0) + a["worked_h"]
    declarations = {}
    for s in inbound + outbound:
        if s["declaration_id"]:
            p = period_of(date.fromisoformat(s["arrival_date"] if s["direction"] == "inbound" else s["departure_date"]))
            declarations[p] = declarations.get(p, 0.0) + s["broker_fee_eur"]
    for o in opex:
        sup = sup_by[o["supplier_code"]]
        for p in PERIODS:
            rng = stream("opex", o["supplier_code"], p)
            yr, month = int(p[:4]), int(p[5:])
            inv_date = cal.working_days(p)[min(2, len(cal.working_days(p)) - 1)]
            if o["supplier_code"] == "SP-AGENCY":
                amount = agency_h.get(p, 0.0) * (15.40 if yr == 2025 else 16.20)
            elif o["supplier_code"] == "SP-BROKER":
                amount = declarations.get(p, 0.0)
            elif o["supplier_code"] == "SP-GRP-ROY":
                amount = 0.02 * product_sales.get(p, 0.0)
            else:
                if o["frequency"] == "quarterly" and month not in (1, 4, 7, 10):
                    continue
                amount = float(o["monthly_amount_eur"]) * (3 if o["frequency"] == "quarterly" else 1)
                amount *= (1 + float(o["growth_fy2026_pct"]) / 100) if yr == 2026 else 1.0
                amount *= rng.lognormvariate(0, 0.03)
                if o["supplier_code"] == "SP-ELEC" and month in (6, 7, 8, 9):
                    amount *= 1.15
                if o["supplier_code"] == "SP-MAINT" and "S12" in stories and p == stories["S12"]["peak_from"]:
                    amount += 45000
            if amount <= 0:
                continue
            add(sup, inv_date, amount, amount, 1.0, "services", o["account_code"], o["cost_centre_team"],
                vat=amount * VAT if o["supplier_type"] not in ("landlord", "insurance", "group") else 0.0)
    return rows


# =========================================================================== opening balances (31 December 2024)

WINDOW_OPEN = date(2025, 1, 1)


def _prev_weekday(d):
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def build_opening_ar(customers, sales, segments):
    """Customer invoices from October to December 2024 that were still open on 31 December 2024."""
    seg_by = {s["segment_code"]: s for s in segments}
    jan = {}
    for s in sales:
        if s["period"] == "2025-01":
            jan[s["customer_id"]] = jan.get(s["customer_id"], 0.0) + s["net_eur"]
    rows, n = [], 0
    for c in customers:
        if date.fromisoformat(c["active_from"]) >= WINDOW_OPEN or c["customer_id"] not in jan:
            continue
        seg = c["segment_code"]
        rng = stream("opening-ar", c["customer_id"])
        base = float(seg_by[seg]["base_payment_delay_days"])
        for month in (10, 11, 12):
            inv_date = _prev_weekday(date(2024, month, rng.randint(5, 26)))
            net = round(jan[c["customer_id"]] * rng.uniform(0.9, 1.1), 2)
            vat = 0.0 if seg == "EXP" else round(net * VAT, 2)
            due = inv_date + timedelta(days=c["payment_terms_days"])
            delay = rng.gammavariate(2.0, base / 2.0) * c["_pay"] if base > 0 else 0.0
            paid = due + timedelta(days=round(delay))
            if paid <= date(2024, 12, 31):
                continue
            n += 1
            rows.append({
                "invoice_id": f"FT2024O{n:06d}", "order_id": "", "customer_id": c["customer_id"], "segment_code": seg,
                "invoice_date": inv_date.isoformat(), "due_date": due.isoformat(), "net_eur": net, "vat_eur": vat,
                "gross_eur": round(net + vat, 2), "paid_date": paid.isoformat(), "disputed": 0, "dispute_reason": "",
                "settlement_tag": "opening",
            })
    return rows


def build_opening_ap(payables, suppliers):
    """Supplier invoices from November and December 2024 still unpaid on 31 December 2024 (clones of January 2025)."""
    sup_by = {s["supplier_code"]: s for s in suppliers}
    rows, n = [], 0
    for a in payables:
        if not a["invoice_date"].startswith("2025-01"):
            continue
        sup = sup_by[a["supplier_code"]]
        for back in (31, 62):
            rng = stream("opening-ap", a["ap_invoice_id"], back)
            inv_date = _prev_weekday(date.fromisoformat(a["invoice_date"]) - timedelta(days=back))
            received = inv_date + timedelta(days=2)
            posted = received + timedelta(days=1)
            due = inv_date + timedelta(days=int(sup["payment_terms_days"]))
            pay = max(due - timedelta(days=6), posted + timedelta(days=1))
            while pay.weekday() not in (1, 3):
                pay += timedelta(days=1)
            if pay <= date(2024, 12, 31):
                continue
            n += 1
            touchless = rng.random() < 0.6
            rows.append({**a, "ap_invoice_id": f"AP2024O{n:06d}", "invoice_date": inv_date.isoformat(),
                         "received_date": received.isoformat(), "posted_date": posted.isoformat(),
                         "due_date": due.isoformat(), "paid_date": pay.isoformat(), "touchless": int(touchless),
                         "po_matched": 1, "discount_available_eur": 0.0, "discount_taken_eur": 0.0,
                         "paid_late": int(pay > due)})
    return rows
