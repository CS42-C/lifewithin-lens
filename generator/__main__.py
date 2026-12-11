"""python -m generator : generate data, build DuckDB, run integrity checks (non-zero exit on failure)."""
import csv
import gzip
import io
import sys
import time

from . import business, calendar_pt, db, kpis, ledger, org, people, plan, services
from .config import DATA, MODE, SEED, SNAPSHOT
from .seeds import load
from .timeline import Calendar


def write_csv(name, rows, gz=False):
    path = DATA / (f"{name}.csv.gz" if gz else f"{name}.csv")
    # mtime=0 keeps compressed files byte-identical between runs
    opener = (lambda: io.TextIOWrapper(gzip.GzipFile(path, "wb", mtime=0), encoding="utf-8", newline="")) if gz else (
        lambda: open(path, "w", newline="", encoding="utf-8"))
    with opener() as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main():
    t0 = time.time()
    DATA.mkdir(exist_ok=True)
    for old in DATA.glob("*.csv*"):
        old.unlink()
    print(f"LifeWithin Lens generator  seed={SEED}  snapshot={SNAPSHOT}  mode={MODE}")
    s = {name: load(name) for name in (
        "entities", "sites", "rooms", "teams", "roles", "grades", "storylines", "work_types", "seasonality",
        "training_courses", "skills", "product_categories", "customer_segments", "customer_regions", "fx_rates",
        "opex_suppliers", "carriers", "metric_dictionary", "metric_overrides", "gbs_service_catalogue",
        "logistics_tariff", "fixed_assets", "budget_drivers", "chart_of_accounts", "fpa_lines")}
    teams_by = {t["team_code"]: t for t in s["teams"]}
    rooms_by = {r["room_code"]: r for r in s["rooms"]}
    roles_by = {r["role_code"]: r for r in s["roles"]}
    wt_by_family = {w["family"]: w for w in s["work_types"]}

    # M1: organisation
    dates = calendar_pt.build_dates()
    cal = Calendar(dates)
    write_csv("dim_date", dates)
    staff, members_by_team = org.build_people(s["rooms"], s["teams"], s["roles"], s["grades"], s["storylines"])
    write_csv("dim_seat", org.build_seats(s["rooms"], s["teams"], members_by_team))
    write_csv("dim_employee", org.employee_rows(staff))
    write_csv("dim_cost_centre", org.build_cost_centres(s["entities"], s["sites"], s["rooms"], s["teams"]))
    active = sum(1 for p in staff if p["status"] == "active")
    print(f"  organisation: {active} active, {len(staff) - active} leavers")

    # M2: people facts
    eff, qual = people.team_modifiers(s["teams"], s["storylines"])
    training = people.build_training(staff, teams_by, rooms_by, s["training_courses"], cal)
    attendance, work, profiles = people.build_work(
        staff, teams_by, rooms_by, roles_by, wt_by_family, s["seasonality"], training, cal, eff, qual)
    evaluations = people.build_evaluations(staff, rooms_by, work, profiles)
    skills = people.build_skills(staff, teams_by, rooms_by, roles_by, s["skills"], training, evaluations)
    print(f"  people facts: {write_csv('fact_training', training)} training sessions, "
          f"{write_csv('fact_attendance_month', attendance, gz=True)} attendance rows, "
          f"{write_csv('fact_work_month', work, gz=True)} work rows, "
          f"{write_csv('fact_evaluation', evaluations)} evaluations, "
          f"{write_csv('fact_skill_semester', skills, gz=True)} skill levels")

    # M2: business facts for PT01
    fx = {r["period"]: (float(r["actual_rate"]), float(r["budget_rate"])) for r in s["fx_rates"]}
    customers = business.build_customers(s["customer_segments"], s["customer_regions"], s["product_categories"], staff)
    suppliers = business.build_suppliers(s["product_categories"], s["opex_suppliers"], s["carriers"])
    sales = business.build_sales(customers, s["customer_segments"], s["product_categories"], s["seasonality"], fx,
                                 s["storylines"])
    orders, outbound = business.build_orders(customers, sales, s["customer_segments"], s["carriers"], cal, s["storylines"])
    outbound += business.build_es_dispatch(cal, len(outbound))
    opening_ar = business.build_opening_ar(customers, sales, s["customer_segments"])
    receivables = opening_ar + business.build_ar(orders, customers, s["customer_segments"], cal, s["storylines"])
    inventory = business.build_inventory(sales, s["product_categories"], s["storylines"])
    inbound, deliveries = business.build_inbound(inventory, s["product_categories"], suppliers, fx, cal,
                                                 s["storylines"], 0)
    product_sales = {}
    for r in sales:
        product_sales[r["period"]] = product_sales.get(r["period"], 0.0) + r["net_eur"]
    payables = business.build_ap(deliveries, suppliers, s["opex_suppliers"], outbound, inbound, attendance, staff, fx,
                                 cal, s["storylines"], product_sales)
    opening_ap = business.build_opening_ap(payables, suppliers)
    payables = opening_ap + payables
    write_csv("dim_customer", [{k: v for k, v in c.items() if not k.startswith("_")} for c in customers])
    write_csv("dim_supplier", [{k: v for k, v in x.items() if not k.startswith("_")} for x in suppliers])
    for o in orders:
        for k in ("order_date", "ship_date", "promised_date", "delivered_date"):
            o[k] = o[k].isoformat() if o[k] else ""
    print(f"  business facts: {write_csv('fact_sales_month', sales, gz=True)} sales rows, "
          f"{write_csv('fact_order', orders, gz=True)} orders, "
          f"{write_csv('fact_ar_invoice', receivables, gz=True)} customer invoices, "
          f"{write_csv('fact_inventory_month', inventory)} inventory rows, "
          f"{write_csv('fact_shipment', outbound + inbound, gz=True)} shipments, "
          f"{write_csv('fact_ap_invoice', payables, gz=True)} supplier invoices")

    # M2: KPIs, services centre and logistics charges
    metric_rows = kpis.build_metric_month(s["teams"], s["metric_dictionary"], s["metric_overrides"], s["storylines"],
                                          eff, staff, attendance, work, training, inventory, outbound + inbound, sales)
    counts = services.pt_counts(orders, receivables, payables)
    service_rows = services.build_service_month(s["gbs_service_catalogue"], s["entities"], work, attendance,
                                                metric_rows, s["metric_overrides"], s["metric_dictionary"], counts, staff, eff)
    services.centre_sla_metric(metric_rows, service_rows, s["metric_dictionary"])
    logistics_rows = services.build_logistics_charges(s["logistics_tariff"], work, outbound)
    print(f"  services: {write_csv('fact_service_month', service_rows, gz=True)} service charges, "
          f"{write_csv('fact_logistics_charge', logistics_rows)} logistics charges")

    # M3: ledger
    led, pay, centre_teams, consumers, weight = ledger.build_ledger(
        sales, receivables, inventory, payables, outbound + inbound, staff, attendance, training, service_rows,
        logistics_rows, s["fixed_assets"], s["teams"], s["rooms"], suppliers, fx, cal)
    ledger.finish_ledger(led, pay, centre_teams, consumers, weight, service_rows, logistics_rows,
                         s["gbs_service_catalogue"], s["fixed_assets"], staff, opening_ar, opening_ap, inventory, suppliers)
    trueups = ledger.close_books(led, service_rows, centre_teams)
    gl_rows = led.rows()
    print(f"  ledger: {write_csv('fact_gl_journal', gl_rows, gz=True)} journal lines, "
          f"{write_csv('fact_service_trueup', trueups)} year-end corrections")

    # M3: budgets, forecasts and ledger KPIs
    act = plan.management_actuals(gl_rows, s["chart_of_accounts"])
    budgets = {
        "BUD25": plan.build_budget(2025, act, s["budget_drivers"], s["fixed_assets"], 2025, fx),
        "BUD26": plan.build_budget(2026, act, s["budget_drivers"], s["fixed_assets"], 2025, fx),
        "BUD27": plan.build_budget(2027, act, s["budget_drivers"], s["fixed_assets"], 2026, fx),
    }
    forecasts = plan.build_forecasts(act, budgets["BUD26"])
    capex_budget = {str(y): plan.capex_plan(s["fixed_assets"], y) for y in (2025, 2026)}
    metric_rows += kpis.ledger_metrics(s["teams"], s["rooms"], s["metric_dictionary"], s["metric_overrides"], act,
                                       budgets, gl_rows, s["fixed_assets"], capex_budget)
    write_csv("dim_scenario", plan.scenarios())
    print(f"  plans: {write_csv('fact_plan', plan.plan_rows(budgets, forecasts), gz=True)} budget and forecast lines; "
          f"KPIs: {write_csv('fact_metric_month', metric_rows, gz=True)} values")

    con = db.build()
    failed = db.run_checks(con)
    con.close()
    print(f"  finished in {time.time() - t0:.0f}s")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
