"""One team's dossier and its people.

Public mode (the default and the only mode GitHub Actions builds) leaves out pay grades,
salaries, contract types, absence and every individual evaluation; ratings appear only as
the team's distribution (D-010, D-050).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "loaders"))
from lensdata import PUBLIC, connect, emit, param, rows  # noqa: E402

code = param("team")
con = connect()
team = rows(con, """
    SELECT t.*, r.name_en AS room_name, r.site_code, r.area, s.name_en AS site_name
    FROM dim_team t JOIN dim_room r USING (room_code) JOIN dim_site s USING (site_code) WHERE t.team_code = ?""", [code])[0]
out = {"public": PUBLIC, "team": team}
out["lead"] = rows(con, "SELECT employee_id, display_name, title_en FROM dim_employee WHERE team_code = ? AND is_team_lead = 1 AND status = 'active'", [code])[0]

# ---------------------------------------------------------------- KPIs
out["metrics"] = rows(con, """
    SELECT m.metric_code, m.name_en, m.definition_en, m.unit, m.direction, m.headline, m.decimals, m.family,
           COALESCE(o.target, m.target) AS target, COALESCE(o.red_threshold, m.red_threshold) AS red_threshold, o.reason_en AS override_reason
    FROM dim_metric m JOIN dim_team t ON m.family IN ('ALL', t.family)
    LEFT JOIN map_metric_override o ON o.team_code = t.team_code AND o.metric_code = m.metric_code
    WHERE t.team_code = ? ORDER BY m.headline DESC, (m.family = 'ALL'), m.metric_code""", [code])
out["metric_month"] = rows(con, "SELECT metric_code, period, value, status, source FROM fact_metric_month WHERE team_code = ? ORDER BY 1, 2", [code])

# ---------------------------------------------------------------- work, cost
out["team_month"] = rows(con, "SELECT * FROM vw_team_month WHERE team_code = ? ORDER BY period", [code])
out["work_month"] = rows(con, """
    SELECT period, complexity, SUM(items) AS items, SUM(earned_min) AS earned_min, SUM(worked_min) AS worked_min, SUM(rework_items) AS rework
    FROM fact_work_month WHERE team_code = ? GROUP BY ALL ORDER BY 1, 2""", [code])
out["work_type"] = rows(con, "SELECT w.* FROM dim_work_type w JOIN dim_team t USING (family) WHERE t.team_code = ?", [code])[0]

# ---------------------------------------------------------------- people
fields = ["employee_id", "display_name", "first_name", "last_name", "title_en", "title_pt", "role_code", "status",
          "hire_date", "leave_date", "shift", "nationality", "languages", "seat_id", "is_team_lead", "is_room_head",
          "manager_id", "fte", "history_tag", "worker_type"]
if not PUBLIC:
    fields += ["grade", "base_salary_eur", "contract_type", "leave_reason"]
out["people"] = rows(con, f"""
    SELECT {", ".join("e." + f for f in fields)}, m.display_name AS manager_name,
           date_diff('day', e.hire_date, COALESCE(e.leave_date, DATE '2026-12-31')) / 365.25 AS tenure_years
    FROM dim_employee e LEFT JOIN dim_employee m ON m.employee_id = e.manager_id
    WHERE e.team_code = ? ORDER BY e.status, e.is_team_lead DESC, e.display_name""", [code])
out["person_month"] = rows(con, """
    SELECT employee_id, period, items, simple_items, medium_items, complex_items, productivity_pct, ftr_pct,
           complex_share_pct, productivity_vs_team_pct, complex_productivity_vs_team_pct
    FROM vw_person_month WHERE team_code = ? ORDER BY 1, 2""", [code])
att = "employee_id, period, training_h, overtime_h, worked_h, productive_h" + ("" if PUBLIC else ", absence_h, vacation_h, contracted_h")
out["person_attendance"] = rows(con, f"SELECT {att} FROM fact_attendance_month WHERE team_code = ? ORDER BY 1, 2", [code])
out["skills"] = rows(con, """
    SELECT s.employee_id, s.semester, s.skill_code, k.name_en, k.skill_group, s.level
    FROM fact_skill_semester s JOIN dim_skill k USING (skill_code) JOIN dim_employee e USING (employee_id)
    WHERE e.team_code = ? ORDER BY 1, 3, 2""", [code])
out["training"] = rows(con, """
    SELECT t.employee_id, t.course_code, c.name_en, c.category, t.session_date, t.hours, t.status
    FROM fact_training t JOIN dim_course c USING (course_code) JOIN dim_employee e USING (employee_id)
    WHERE e.team_code = ? ORDER BY 1, 5""", [code])
out["rating_distribution"] = rows(con, """
    SELECT semester, overall_rating, COUNT(*) AS people FROM fact_evaluation
    WHERE team_code = ? AND rated = 1 GROUP BY ALL ORDER BY 1, 2""", [code])
if not PUBLIC:
    out["evaluations"] = rows(con, "SELECT * FROM fact_evaluation WHERE team_code = ? ORDER BY employee_id, semester", [code])

# ---------------------------------------------------------------- services sold and logistics tariff
out["services"] = rows(con, "SELECT * FROM dim_gbs_service WHERE team_code = ?", [code])
out["service_month"] = rows(con, """
    SELECT f.service_code, f.entity_code, f.period, f.quantity, f.charge_eur, f.internal, f.sla_value, f.sla_threshold, f.sla_met
    FROM fact_service_month f JOIN dim_gbs_service s USING (service_code) WHERE s.team_code = ? ORDER BY 1, 2, 3""", [code])
out["logistics"] = rows(con, """
    SELECT l.service_code, s.name_en, s.driver_en, l.period, l.quantity, l.charge_eur
    FROM fact_logistics_charge l JOIN dim_logistics_service s USING (service_code) WHERE s.team_code = ? ORDER BY 1, 4""", [code])
out["storylines"] = rows(con, "SELECT * FROM ref_storyline WHERE list_contains(string_split(team_codes, ';'), ?) ORDER BY story_id", [code])


# ---------------------------------------------------------------- domain data by family
def series(title, unit, sql, params=None, kind="line", note=None, domain=None, ordinal=False):
    return {"title": title, "unit": unit, "kind": kind, "note": note, "domain": domain, "ordinal": ordinal, "rows": rows(con, sql, params)}


fam, domain = team["family"], []
pl = """SELECT period, 'actual' AS series, {col} AS value FROM vw_pl_summary WHERE scenario_code = 'ACT'
        UNION ALL SELECT period, 'budget', {col} FROM vw_pl_summary
        WHERE scenario_code = CASE WHEN period < '2026-01' THEN 'BUD25' ELSE 'BUD26' END ORDER BY 1"""
if fam in ("EXEC", "FPA", "CONTROLLING", "R2R_GL", "R2R_REP"):
    domain.append(series("LifeWithin Portugal EBITDA by month", "EUR", pl.format(col="ebitda")))
    domain.append(series("LifeWithin Portugal revenue by month", "EUR", pl.format(col="revenue")))
    domain.append(series("FY2026 full-year EBITDA by forecast version", "EUR", """
        SELECT CASE WHEN scenario_code = 'ACT' THEN 'Actual' WHEN scenario_code = 'BUD26' THEN 'Budget' ELSE replace(name_en, ' FY2026', '') END AS label,
               actual_months, ebitda AS value, ebitda_error_pct FROM vw_outlook_evolution ORDER BY actual_months""", kind="outlook"))
    domain.append(series("FY2026 EBITDA against budget by driver", "EUR",
                         "SELECT step_en AS label, step_kind, amount_eur AS value FROM vw_ebitda_bridge WHERE comparison_code = 'FY26_BUD' ORDER BY step_order", kind="bridge"))
if fam in ("O2C_COLL", "O2C_CREDIT", "O2C_CASHAPP", "TRE"):
    domain.append(series("LifeWithin Portugal days sales outstanding", "days", """
        SELECT period, 'all customers' AS series, dso_days AS value FROM vw_working_capital
        UNION ALL SELECT period, 'public hospitals', dso_public_days FROM vw_working_capital ORDER BY 1"""))
    domain.append(series("Public hospital receivables by age at month end", "EUR", """
        SELECT period, regexp_replace(regexp_replace(bucket, '^[0-9] ', ''), '^([0-9]+-[0-9]+|over 180)$', '\\1 days') AS series,
        SUM(open_eur) AS value FROM vw_ar_ageing WHERE segment_code = 'PUB'
        GROUP BY period, bucket ORDER BY period, bucket""", kind="stack", ordinal=True))
if fam in ("O2C_ORDER", "O2C_BILLING"):
    domain.append(series("LifeWithin Portugal orders by channel", "orders", """
        SELECT strftime(order_date, '%Y-%m') AS period, channel AS series, COUNT(*) AS value FROM fact_order
        GROUP BY ALL ORDER BY 1, 2""", kind="stack"))
if fam.startswith("P2P") or fam == "MDM":
    domain.append(series("LifeWithin Portugal goods invoices: touchless, PO matched and paid late (%)", "%", """
        SELECT period, 'touchless' AS series, touchless_pct AS value FROM vw_ap_month WHERE invoice_type = 'goods'
        UNION ALL SELECT period, 'PO matched', po_matched_pct FROM vw_ap_month WHERE invoice_type = 'goods'
        UNION ALL SELECT period, 'paid late', paid_late_pct FROM vw_ap_month WHERE invoice_type = 'goods' ORDER BY 1"""))
    domain.append(series("Suppliers onboarded per month", "suppliers", """
        SELECT strftime(onboarded_date, '%Y-%m') AS period, 'goods suppliers' AS series, COUNT(*) AS value FROM dim_supplier
        WHERE onboarded_date >= DATE '2025-01-01' GROUP BY ALL ORDER BY 1""", kind="bar"))
if fam == "COMMERCIAL":
    cc = f"CC-{code}"
    domain.append(series("Team product revenue against budget", "EUR", """
        SELECT period, scenario_code AS series, SUM(amount_eur) AS value FROM vw_pl_scenarios
        WHERE cc_code = ? AND fpa_line = 'REV_PROD' AND (scenario_code = 'ACT' OR scenario_code = CASE WHEN period < '2026-01' THEN 'BUD25' ELSE 'BUD26' END)
        GROUP BY ALL ORDER BY 1""", [cc]))
    domain.append(series("Customers and revenue by region, FY2026", "EUR", """
        SELECT c.region_code AS label, COUNT(DISTINCT c.customer_id) AS customers, SUM(s.net_eur) AS value
        FROM fact_sales_month s JOIN dim_customer c USING (customer_id)
        WHERE c.account_team = ? AND s.period LIKE '2026%' GROUP BY 1 ORDER BY 3 DESC""", [code], kind="table"))
if fam in ("SCM_TRANSPORT", "SCM_FREIGHT_AUDIT", "WH_DISPATCH", "WH_DOCK", "SITE_LEAD"):
    domain.append(series("Domestic outbound freight per pallet", "EUR", """
        SELECT period, 'domestic' AS series, freight_per_pallet_eur AS value FROM vw_shipment_month
        WHERE trade_flow = 'domestic' ORDER BY 1"""))
    domain.append(series("Outbound shipments by flow", "shipments", """
        SELECT period, trade_flow AS series, SUM(shipments) AS value FROM vw_shipment_month
        WHERE direction = 'outbound' GROUP BY ALL ORDER BY 1, 2""", kind="stack"))
if fam in ("SCM_TRADE", "CUSTOMS_OPS"):
    domain.append(series("Imports: average clearance hours", "hours", """
        SELECT period, mode AS series, avg_clearance_hours AS value FROM vw_shipment_month WHERE trade_flow = 'import' ORDER BY 1"""))
    domain.append(series("Customs duty on imports", "EUR", """
        SELECT period, category_code AS series, SUM(duty_eur) AS value FROM fact_shipment s,
        LATERAL (SELECT strftime(arrival_date, '%Y-%m') AS period) WHERE trade_flow = 'import' GROUP BY ALL ORDER BY 1""", kind="stack"))
    domain.append(series("Imports held for documents and inspected (%)", "%", """
        SELECT period, 'held for documents' AS series, AVG(held_pct) AS value FROM vw_shipment_month WHERE trade_flow = 'import' GROUP BY ALL
        UNION ALL SELECT period, 'inspected', AVG(inspected_pct) FROM vw_shipment_month WHERE trade_flow = 'import' GROUP BY ALL ORDER BY 1"""))
if fam == "EXPORT_DOCS":
    domain.append(series("Export shipments by destination", "shipments", """
        SELECT strftime(departure_date, '%Y-%m') AS period, destination AS series, COUNT(*) AS value FROM fact_shipment
        WHERE trade_flow = 'export' AND departure_date <= DATE '2026-12-31' GROUP BY ALL ORDER BY 1""", kind="stack"))
if fam in ("WH_RECEIVING", "WH_QC", "WH_PUTAWAY"):
    domain.append(series("Inbound shipments by gateway", "shipments", """
        SELECT period, CASE mode WHEN 'sea' THEN 'Leixões (sea)' WHEN 'air' THEN 'Porto airport (air)' ELSE 'road' END AS series,
               SUM(shipments) AS value FROM vw_shipment_month WHERE direction = 'inbound' GROUP BY ALL ORDER BY 1""", kind="stack"))
if fam in ("WH_INVENTORY", "PLANNING"):
    domain.append(series("Inventory at month end by product group", "EUR", """
        SELECT i.period, k.product_group AS series, SUM(i.closing_eur) AS value FROM fact_inventory_month i
        JOIN dim_product_category k USING (category_code) GROUP BY ALL ORDER BY 1""", kind="stack"))
    domain.append(series("Days inventory outstanding", "days", "SELECT period, 'DIO' AS series, dio_days AS value FROM vw_working_capital ORDER BY 1"))
if fam in ("WH_COLD", "QUALITY", "MAINT"):
    domain.append(series("Cold chain stock written off", "EUR", """
        SELECT period, 'write-off' AS series, SUM(write_off_eur) AS value FROM fact_inventory_month
        WHERE category_code IN ('REA-IVD', 'REA-MOL') GROUP BY ALL ORDER BY 1""", kind="bar"))
if fam in ("H2R_PAYROLL", "H2R_ADMIN", "H2R_RECRUIT", "H2R_ONBOARD", "HRBP"):
    domain.append(series("LifeWithin Portugal people in post by site", "people", """
        SELECT period, site_code AS series, SUM(heads) AS value FROM vw_team_month GROUP BY ALL ORDER BY 1"""))
    domain.append(series("Joiners and leavers per month", "people", """
        SELECT strftime(hire_date, '%Y-%m') AS period, 'joiners' AS series, COUNT(*) AS value FROM dim_employee
        WHERE hire_date >= DATE '2025-01-01' GROUP BY ALL
        UNION ALL SELECT strftime(leave_date, '%Y-%m'), 'leavers', COUNT(*) FROM dim_employee WHERE leave_date IS NOT NULL GROUP BY ALL ORDER BY 1""", kind="bar"))
if fam in ("GBS_LEAD", "R2R_ICO"):
    domain.append(series("Catalogue charges by entity", "EUR", """
        SELECT period, entity_code AS series, SUM(charge_eur) AS value FROM fact_service_month GROUP BY ALL ORDER BY 1""", kind="stack"))
    domain.append(series("Year-end correction by entity", "EUR", """
        SELECT fiscal_year || ' ' || entity_code AS label, charges_at_catalogue_eur, correction_eur AS value, disputed, status
        FROM fact_service_trueup ORDER BY fiscal_year, entity_code""", kind="table"))
if fam in ("WH_PICK", "WH_PACK"):
    domain.append(series("Customer order lines by channel", "lines", """
        SELECT strftime(ship_date, '%Y-%m') AS period, channel AS series, SUM(lines) AS value FROM fact_order
        WHERE ship_date IS NOT NULL AND ship_date <= DATE '2026-12-31' GROUP BY ALL ORDER BY 1, 2""", kind="stack"))
    domain.append(series("Cold chain share of orders (%)", "%", """
        SELECT strftime(ship_date, '%Y-%m') AS period, 'cold chain' AS series, 100.0 * AVG(cold_chain::INT) AS value FROM fact_order
        WHERE ship_date IS NOT NULL AND ship_date <= DATE '2026-12-31' GROUP BY ALL ORDER BY 1""", domain=[0, 100]))
if fam == "R2R_FA":
    domain.append(series("Capital additions, FY2025 and FY2026", "EUR", """
        SELECT name_en AS label, cost_centre_team AS team, acquisition_date, useful_life_months, in_budget, cost_eur AS value
        FROM dim_fixed_asset WHERE acquisition_date >= DATE '2025-01-01' ORDER BY acquisition_date""", kind="table"))
    domain.append(series("Depreciation and amortisation by month", "EUR", """
        SELECT period, a.name_en AS series, SUM(amount_eur) AS value FROM fact_gl_journal j JOIN dim_account a USING (account_code)
        WHERE account_code IN ('6421', '6431') AND journal_type <> 'opening' GROUP BY ALL ORDER BY 1, 2""", kind="stack"))
if fam == "R2R_TAX":
    domain.append(series("VAT, customs duty and import VAT posted by month", "EUR", """
        SELECT period, a.name_en AS series, -SUM(amount_eur) AS value FROM fact_gl_journal j JOIN dim_account a USING (account_code)
        WHERE account_code IN ('2433', '2481') AND amount_eur < 0 AND journal_type <> 'opening' GROUP BY ALL
        UNION ALL SELECT period, a.name_en, SUM(amount_eur) FROM fact_gl_journal j JOIN dim_account a USING (account_code)
        WHERE account_code = '2432' AND amount_eur > 0 AND journal_type <> 'opening' GROUP BY ALL ORDER BY 1, 2"""))
if fam == "GBS_PEX":
    domain.append(series("Services centre SLAs met by entity (%)", "%", """
        SELECT period, entity_code AS series, 100.0 * AVG(sla_met::INT) AS value FROM fact_service_month
        WHERE sla_metric_code IS NOT NULL GROUP BY ALL ORDER BY 1, 2"""))
# Third-party spend booked to this team's cost centre (services and freight; goods stay with planning).
spend = rows(con, """SELECT COUNT(*) AS n FROM fact_ap_invoice WHERE cost_centre_team = ? AND invoice_type <> 'goods'""", [code])[0]["n"]
if spend:
    domain.append(series("Third-party spend charged to this team", "EUR", """
        SELECT strftime(invoice_date, '%Y-%m') AS period, a.name_en AS series, SUM(i.amount_eur) AS value
        FROM fact_ap_invoice i JOIN dim_account a USING (account_code)
        WHERE cost_centre_team = ? AND invoice_type <> 'goods' AND invoice_date <= DATE '2026-12-31' GROUP BY ALL ORDER BY 1, 2""", [code], kind="stack"))
# Every team: the work it completed, by activity.
domain.insert(0, series("Work completed by activity", "items", """
    SELECT period, w.name_en AS series, SUM(items) AS value FROM fact_work_month f JOIN dim_work_type w USING (work_type_code)
    WHERE f.team_code = ? GROUP BY ALL ORDER BY 1, 2""", [code], kind="stack"))
domain.insert(1, series("Rework rate by activity (%)", "%", """
    SELECT period, w.name_en AS series, 100.0 * SUM(rework_items) / NULLIF(SUM(items), 0) AS value
    FROM fact_work_month f JOIN dim_work_type w USING (work_type_code)
    WHERE f.team_code = ? GROUP BY ALL HAVING SUM(items) > 0 ORDER BY 1, 2""", [code]))
out["domain"] = domain
# Cost centre statement: every P&L line booked to the team's cost centre, actual and budget by year.
out["fpa_lines"] = rows(con, """SELECT line_code, name_en, parent_code, sort_order, is_calculated
    FROM dim_fpa_line WHERE statement = 'PL' ORDER BY sort_order""")
out["pl"] = rows(con, """SELECT scenario_code, fiscal_year, fpa_line, ROUND(SUM(amount_eur), 2) AS amount
    FROM vw_pl_scenarios WHERE team_code = ? AND scenario_code IN ('ACT', 'BUD25', 'BUD26') GROUP BY ALL HAVING ABS(SUM(amount_eur)) > 0.5""", [code])
emit(out)
