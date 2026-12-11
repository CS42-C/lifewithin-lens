"""Budgets (FY2025, FY2026, FY2027 draft) and the eleven monthly forecasts of FY2026.

Plans are kept at FP&A line x cost centre x month, in management sign (income positive,
cost negative), so they compare directly with the actuals rolled up from the ledger.

Budget: the base year's actuals per line and cost centre, moved by the drivers in
seeds/budget_drivers.csv (growth, FX, pay increase, inflation, services volume), with
depreciation rebuilt from the asset register and tax at 22.5% of profit before tax.
Forecast k (k+12-k): actual months 1..k, then for each remaining month the budget moved
towards the year-to-date run rate. Cost of sales follows forecast revenue at the latest
three-month cost ratio, which is how FX (S04) and the duty change (S03) enter the outlook.
"""
from datetime import date, timedelta

from .ledger import TAX_RATE, cc
from .timeline import PERIODS

REVENUE_LINES = ("REV_PROD", "REV_SVC", "REV_OTH")
COGS_LINES = ("COGS_PUR", "COGS_DUTY", "COGS_FRT_IN", "COGS_PROV")
SEG_OF_TEAM = {"CC-MAI-COM-HOS": "PUB", "CC-MAI-COM-LAB": "PRV", "CC-MAI-COM-ACA": "ACA", "CC-MAI-COM-EXP": "EXP"}
EBITDA_EXCLUDED = ("DA", "FIN", "TAX_IT")


def management_actuals(gl_rows, accounts):
    """(period, fpa_line, cc) -> amount in management sign, for P&L and allocation accounts."""
    line_of = {a["account_code"]: a["fpa_line"] for a in accounts if a["statement"] in ("PL", "MGMT")}
    out = {}
    for r in gl_rows:
        line = line_of.get(r["account_code"])
        if line:
            k = (r["period"], line, r["cc_code"])
            out[k] = out.get(k, 0.0) - r["amount_eur"]
    return out


def _drivers(rows):
    d = {}
    for r in rows:
        d[(int(r["fiscal_year"]), r["driver_code"], r["scope"])] = float(r["value"])
    return d


def _depreciation(assets, year, budget_only=True):
    out = {}
    for a in assets:
        if budget_only and a["in_budget"] != "1" and a["acquisition_date"] >= "2025-01-01":
            continue
        acq = date.fromisoformat(a["acquisition_date"])
        start = (acq.replace(day=1) + timedelta(days=32)).replace(day=1)
        life, monthly = int(a["useful_life_months"]), float(a["cost_eur"]) / int(a["useful_life_months"])
        for m in range(1, 13):
            idx = (year - start.year) * 12 + m - start.month
            if 0 <= idx < life:
                k = (f"{year}-{m:02d}", cc(a["cost_centre_team"]))
                out[k] = out.get(k, 0.0) - monthly
    return out


def capex_plan(assets, year, budget=True):
    out = {}
    for a in assets:
        if budget and a["in_budget"] != "1":
            continue
        if a["acquisition_date"].startswith(str(year)):
            p = a["acquisition_date"][:7]
            out[p] = out.get(p, 0.0) + float(a["cost_eur"])
    return out


def build_budget(year, act, drivers, assets, base_year, fx):
    d = _drivers(drivers)
    base = {}
    for (p, line, centre), v in act.items():
        if p.startswith(str(base_year)) and line not in ("DA", "TAX_IT", "FIN"):
            base.setdefault((line, centre), [0.0] * 12)[int(p[5:]) - 1] += v
    fx_budget = d[(year, "fx_rate_usd", "all")]
    pay = d[(year, "pay_increase_pct", "all")] / 100
    infl = d[(year, "opex_inflation_pct", "all")] / 100
    svc = d[(year, "services_volume_change_pct", "all")] / 100
    duty_assumed_suspended = d[(year, "duty_suspension_assumed", "all")] == 1

    rev_factor = {}
    for centre, seg in SEG_OF_TEAM.items():
        key = "revenue_vs_base_pct" if (year, "revenue_vs_base_pct", seg) in d else "revenue_growth_pct"
        rev_factor[centre] = 1 + d[(year, key, seg)] / 100
    total_rev_base = sum(sum(v) for (line, c), v in base.items() if line == "REV_PROD")
    total_rev_budget = sum(sum(v) * rev_factor.get(c, 1.0) for (line, c), v in base.items() if line == "REV_PROD")
    rev_growth_total = total_rev_budget / total_rev_base
    # USD-linked purchase cost moves with the budget rate against the base year's average actual rate
    base_rates = [v[0] for p, v in fx.items() if p.startswith(str(base_year))]
    base_rate = sum(base_rates) / len(base_rates)
    fx_cost = 0.55 * (base_rate / fx_budget) + 0.45

    out = {}
    for (line, centre), months in base.items():
        annual = sum(months)
        shape = [0.5 * (m / annual if annual else 1 / 12) + 0.5 / 12 for m in months] if line not in REVENUE_LINES + COGS_LINES else (
            [m / annual if annual else 1 / 12 for m in months])
        if line == "REV_PROD":
            f = rev_factor.get(centre, 1.0)
        elif line == "COGS_PUR":
            f = rev_factor.get(centre, 1.0) * fx_cost
        elif line == "COGS_DUTY":
            f = rev_factor.get(centre, 1.0)
            if not duty_assumed_suspended:
                f *= 1.5  # plastics and fine chemicals now carry duty all year
        elif line in COGS_LINES:
            f = rev_factor.get(centre, 1.0)
        elif line == "REV_SVC":
            f = 1 + svc
        elif line == "OPEX_PERS":
            f = 1 + pay
        elif line in ("OPEX_LOG", "OPEX_GRP"):
            f = rev_growth_total * (1 + (infl if line == "OPEX_LOG" else 0))
        elif line == "ALLOC":
            f = 1.0
        else:
            f = 1 + infl
        for i, s in enumerate(shape):
            out[(f"{year}-{i + 1:02d}", line, centre)] = annual * f * s
    for (p, centre), v in _depreciation(assets, year).items():
        out[(p, "DA", centre)] = out.get((p, "DA", centre), 0.0) + v
    for m in range(1, 13):
        p = f"{year}-{m:02d}"
        ebt = sum(v for (q, line, c), v in out.items() if q == p and line != "TAX_IT")
        out[(p, "TAX_IT", cc("MAI-FIN-CTL"))] = -TAX_RATE * ebt
    return out


def build_forecasts(act, budget, year=2026):
    periods = [p for p in PERIODS if p.startswith(str(year))]
    keys = {(line, c) for (p, line, c) in list(budget) + [k for k in act if k[0].startswith(str(year))]}
    out = {}
    for k in range(1, 12):
        name = f"FC{year % 100}_{k:02d}"
        w = min(0.8, 0.25 + 0.05 * k)
        done, todo = periods[:k], periods[k:]
        fc = {}
        for line, c in keys:
            for p in done:
                fc[(p, line, c)] = act.get((p, line, c), 0.0)
            if line in COGS_LINES or line == "TAX_IT":
                continue
            ytd_a = sum(act.get((p, line, c), 0.0) for p in done)
            ytd_b = sum(budget.get((p, line, c), 0.0) for p in done)
            annual_b = sum(budget.get((p, line, c), 0.0) for p in periods)
            if annual_b and abs(ytd_b) > 0.01 * abs(annual_b):
                ratio = max(0.6, min(1.4, ytd_a / ytd_b))
                factor = 1 + w * (ratio - 1)
                for p in todo:
                    fc[(p, line, c)] = budget.get((p, line, c), 0.0) * factor
            else:
                recent = sum(act.get((p, line, c), 0.0) for p in done[-3:]) / len(done[-3:])
                for p in todo:
                    fc[(p, line, c)] = budget.get((p, line, c), 0.0) * (1 - w) + recent * w
        # cost of sales follows forecast revenue at the latest three-month ratio per cost centre
        for line, c in keys:
            if line not in COGS_LINES:
                continue
            rev3 = sum(act.get((p, "REV_PROD", c), 0.0) for p in done[-3:])
            cost3 = sum(act.get((p, line, c), 0.0) for p in done[-3:])
            ratio = cost3 / rev3 if rev3 else 0.0
            for p in todo:
                fc[(p, line, c)] = fc.get((p, "REV_PROD", c), 0.0) * ratio
        for p in todo:
            ebt = sum(v for (q, line, c), v in fc.items() if q == p and line != "TAX_IT")
            fc[(p, "TAX_IT", cc("MAI-FIN-CTL"))] = -TAX_RATE * ebt
        out[name] = fc
    return out


def scenarios():
    rows = [{"scenario_code": "ACT", "name_en": "Actual", "name_pt": "Real", "scenario_type": "actual",
             "fiscal_year": "", "actual_months": "", "prepared_on": ""}]
    for y, prepared in ((2025, "2024-11-15"), (2026, "2025-11-14"), (2027, "2026-11-13")):
        rows.append({"scenario_code": f"BUD{y % 100}", "name_en": f"Budget FY{y}" + (" (draft)" if y == 2027 else ""),
                     "name_pt": f"Orçamento {y}" + (" (proposta)" if y == 2027 else ""), "scenario_type": "budget",
                     "fiscal_year": y, "actual_months": 0, "prepared_on": prepared})
    for k in range(1, 12):
        prepared = date(2026, k + 1, 8).isoformat()
        rows.append({"scenario_code": f"FC26_{k:02d}", "name_en": f"Forecast {k}+{12 - k} FY2026",
                     "name_pt": f"Previsão {k}+{12 - k} 2026", "scenario_type": "forecast", "fiscal_year": 2026,
                     "actual_months": k, "prepared_on": prepared})
    return rows


def plan_rows(budgets, forecasts):
    out = []
    for name, plan in list(budgets.items()) + list(forecasts.items()):
        for (p, line, c), v in sorted(plan.items()):
            v = round(v, 2)
            if v:
                out.append({"scenario_code": name, "period": p, "fpa_line": line, "cc_code": c, "amount_eur": v})
    return out
