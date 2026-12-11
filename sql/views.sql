-- LifeWithin Lens analytical views (M4)
-- Management sign everywhere in the P&L views: income positive, cost negative.

-- ============================================================================ P&L

CREATE VIEW vw_pl_actual AS
SELECT j.period, CAST(substr(j.period, 1, 4) AS INTEGER) AS fiscal_year, a.fpa_line, j.cc_code,
       c.team_code, c.room_code, c.site_code, -SUM(j.amount_eur) AS amount_eur
FROM fact_gl_journal j
JOIN dim_account a USING (account_code)
JOIN dim_cost_centre c USING (cc_code)
WHERE a.statement IN ('PL', 'MGMT')
GROUP BY ALL;

CREATE VIEW vw_pl_scenarios AS
SELECT 'ACT' AS scenario_code, period, fiscal_year, fpa_line, cc_code, team_code, room_code, site_code, amount_eur
FROM vw_pl_actual
UNION ALL
SELECT p.scenario_code, p.period, CAST(substr(p.period, 1, 4) AS INTEGER), p.fpa_line, p.cc_code,
       c.team_code, c.room_code, c.site_code, p.amount_eur
FROM fact_plan p JOIN dim_cost_centre c USING (cc_code);

CREATE VIEW vw_pl_summary AS
SELECT scenario_code, fiscal_year, period,
       SUM(amount_eur) FILTER (WHERE fpa_line LIKE 'REV%')                                   AS revenue,
       SUM(amount_eur) FILTER (WHERE fpa_line = 'REV_PROD')                                  AS product_sales,
       SUM(amount_eur) FILTER (WHERE fpa_line = 'REV_PROD' OR fpa_line LIKE 'COGS%')         AS gross_margin,
       SUM(amount_eur) FILTER (WHERE fpa_line NOT IN ('DA', 'FIN', 'TAX_IT'))                AS ebitda,
       SUM(amount_eur) FILTER (WHERE fpa_line NOT IN ('FIN', 'TAX_IT'))                      AS ebit,
       SUM(amount_eur) FILTER (WHERE fpa_line <> 'TAX_IT')                                   AS profit_before_tax,
       SUM(amount_eur)                                                                       AS net_income
FROM vw_pl_scenarios
GROUP BY ALL;

-- Full-year FY2026 outlook as it moved from the budget through each forecast to the actual
CREATE VIEW vw_outlook_evolution AS
WITH fy AS (
    SELECT scenario_code, SUM(revenue) AS revenue, SUM(gross_margin) AS gross_margin, SUM(ebitda) AS ebitda,
           SUM(net_income) AS net_income
    FROM vw_pl_summary WHERE fiscal_year = 2026 GROUP BY ALL),
act AS (SELECT * FROM fy WHERE scenario_code = 'ACT')
SELECT s.scenario_code, s.name_en, s.name_pt, s.scenario_type,
       CASE s.scenario_type WHEN 'budget' THEN 0 WHEN 'forecast' THEN s.actual_months ELSE 12 END AS actual_months,
       s.prepared_on, fy.revenue, fy.gross_margin, fy.ebitda, fy.net_income,
       fy.ebitda - act.ebitda AS ebitda_error_eur,
       100 * (fy.ebitda - act.ebitda) / act.ebitda AS ebitda_error_pct,
       100 * (fy.revenue - act.revenue) / act.revenue AS revenue_error_pct
FROM fy JOIN dim_scenario s USING (scenario_code) CROSS JOIN act
WHERE s.scenario_code IN ('ACT', 'BUD26') OR s.scenario_type = 'forecast'
ORDER BY actual_months, s.scenario_type DESC;

-- EBITDA bridges: FY2025 against budget, FY2026 against budget, FY2026 against FY2025.
-- Cost of sales is split into the margin effect of the revenue change (at the base ratios)
-- and the change in each cost ratio applied to actual revenue, so the steps add up exactly.
CREATE VIEW vw_ebitda_bridge AS
WITH pairs (comparison_code, comparison_en, comparison_pt, base_scenario, base_year, year) AS (
    VALUES ('FY25_BUD', 'FY2025 against budget', '2025 face ao orçamento', 'BUD25', 2025, 2025),
           ('FY26_BUD', 'FY2026 against budget', '2026 face ao orçamento', 'BUD26', 2026, 2026),
           ('FY26_PY',  'FY2026 against FY2025', '2026 face a 2025',       'ACT',   2025, 2026)),
lines AS (
    SELECT pr.comparison_code,
           SUM(CASE WHEN s.scenario_code = pr.base_scenario AND s.fiscal_year = pr.base_year THEN amount_eur END) AS base,
           SUM(CASE WHEN s.scenario_code = 'ACT' AND s.fiscal_year = pr.year THEN amount_eur END) AS actual,
           s.fpa_line
    FROM pairs pr JOIN vw_pl_scenarios s ON s.fiscal_year IN (pr.base_year, pr.year)
    WHERE s.fpa_line NOT IN ('DA', 'FIN', 'TAX_IT')
    GROUP BY pr.comparison_code, s.fpa_line),
w AS (
    SELECT comparison_code,
           SUM(base) FILTER (WHERE fpa_line = 'REV_PROD') AS rev_b, SUM(actual) FILTER (WHERE fpa_line = 'REV_PROD') AS rev_a,
           SUM(base) FILTER (WHERE fpa_line LIKE 'COGS%') AS cogs_b, SUM(actual) FILTER (WHERE fpa_line LIKE 'COGS%') AS cogs_a,
           SUM(base) FILTER (WHERE fpa_line = 'COGS_PUR') AS pur_b, SUM(actual) FILTER (WHERE fpa_line = 'COGS_PUR') AS pur_a,
           SUM(base) FILTER (WHERE fpa_line = 'COGS_DUTY') AS duty_b, SUM(actual) FILTER (WHERE fpa_line = 'COGS_DUTY') AS duty_a,
           SUM(base) FILTER (WHERE fpa_line IN ('COGS_FRT_IN', 'COGS_PROV')) AS frt_b,
           SUM(actual) FILTER (WHERE fpa_line IN ('COGS_FRT_IN', 'COGS_PROV')) AS frt_a,
           COALESCE(SUM(base) FILTER (WHERE fpa_line IN ('REV_SVC', 'REV_OTH')), 0) AS svc_b,
           COALESCE(SUM(actual) FILTER (WHERE fpa_line IN ('REV_SVC', 'REV_OTH')), 0) AS svc_a,
           SUM(base) FILTER (WHERE fpa_line = 'OPEX_PERS') AS pers_b, SUM(actual) FILTER (WHERE fpa_line = 'OPEX_PERS') AS pers_a,
           SUM(base) FILTER (WHERE fpa_line = 'OPEX_LOG') AS log_b, SUM(actual) FILTER (WHERE fpa_line = 'OPEX_LOG') AS log_a,
           SUM(base) FILTER (WHERE fpa_line = 'OPEX_GRP') AS grp_b, SUM(actual) FILTER (WHERE fpa_line = 'OPEX_GRP') AS grp_a,
           COALESCE(SUM(base) FILTER (WHERE fpa_line IN ('OPEX_FAC', 'OPEX_IT', 'OPEX_PROF', 'OPEX_TRV', 'OPEX_OTH', 'ALLOC')), 0) AS oth_b,
           COALESCE(SUM(actual) FILTER (WHERE fpa_line IN ('OPEX_FAC', 'OPEX_IT', 'OPEX_PROF', 'OPEX_TRV', 'OPEX_OTH', 'ALLOC')), 0) AS oth_a,
           SUM(base) AS ebitda_b, SUM(actual) AS ebitda_a
    FROM lines GROUP BY ALL),
steps AS (
    SELECT comparison_code, 0 AS step_order, 'start' AS step_kind, 'Base EBITDA' AS step_en, 'EBITDA de partida' AS step_pt, ebitda_b AS amount_eur FROM w
    UNION ALL SELECT comparison_code, 1, 'delta', 'Revenue volume and mix (at base margin)', 'Volume e mix de vendas (à margem de partida)',
                     (rev_a - rev_b) * (1 + cogs_b / rev_b) FROM w
    UNION ALL SELECT comparison_code, 2, 'delta', 'Purchase price and FX', 'Preço de compra e câmbio', pur_a - rev_a * pur_b / rev_b FROM w
    UNION ALL SELECT comparison_code, 3, 'delta', 'Customs duty', 'Direitos aduaneiros', duty_a - rev_a * duty_b / rev_b FROM w
    UNION ALL SELECT comparison_code, 4, 'delta', 'Inbound freight and stock provisions', 'Fretes de compra e imparidades de stock',
                     frt_a - rev_a * frt_b / rev_b FROM w
    UNION ALL SELECT comparison_code, 5, 'delta', 'Services income', 'Prestações de serviços', svc_a - svc_b FROM w
    UNION ALL SELECT comparison_code, 6, 'delta', 'Personnel', 'Pessoal', pers_a - pers_b FROM w
    UNION ALL SELECT comparison_code, 7, 'delta', 'Outbound logistics', 'Logística de distribuição', log_a - log_b FROM w
    UNION ALL SELECT comparison_code, 8, 'delta', 'Group royalties and fees', 'Royalties e taxas do grupo', grp_a - grp_b FROM w
    UNION ALL SELECT comparison_code, 9, 'delta', 'Other operating costs', 'Outros gastos operacionais', oth_a - oth_b FROM w
    UNION ALL SELECT comparison_code, 10, 'end', 'Actual EBITDA', 'EBITDA real', ebitda_a FROM w)
SELECT p.comparison_code, p.comparison_en, p.comparison_pt, s.step_order, s.step_kind, s.step_en, s.step_pt, s.amount_eur
FROM steps s JOIN pairs p USING (comparison_code)
ORDER BY p.comparison_code, s.step_order;

-- Product revenue FY2026 against FY2025: price, volume (order lines) and mix across categories
CREATE VIEW vw_price_volume_mix AS
WITH c AS (
    SELECT category_code,
           SUM(net_eur) FILTER (WHERE period LIKE '2025%') AS rev25, SUM(net_eur) FILTER (WHERE period LIKE '2026%') AS rev26,
           SUM(lines) FILTER (WHERE period LIKE '2025%') AS lines25, SUM(lines) FILTER (WHERE period LIKE '2026%') AS lines26
    FROM fact_sales_month GROUP BY ALL),
t AS (SELECT SUM(lines25) AS l25, SUM(lines26) AS l26, SUM(rev25) AS r25 FROM c),
e AS (
    SELECT c.category_code, c.rev25, c.rev26,
           c.lines26 * (c.rev26 / c.lines26 - c.rev25 / c.lines25)                    AS price_eur,
           (t.l26 - t.l25) * c.lines25 / t.l25 * (c.rev25 / c.lines25)                AS volume_eur,
           t.l26 * (c.lines26 / t.l26 - c.lines25 / t.l25) * (c.rev25 / c.lines25)    AS mix_eur
    FROM c CROSS JOIN t)
SELECT e.*, k.name_en, k.name_pt, k.product_group, e.rev26 - e.rev25 AS change_eur
FROM e JOIN dim_product_category k USING (category_code);

-- ============================================================================ balance sheet and working capital

CREATE VIEW vw_balance_sheet AS
WITH periods AS (SELECT DISTINCT period FROM dim_date),
bs AS (
    SELECT p.period, a.fpa_line, SUM(j.amount_eur) AS debit_balance
    FROM periods p JOIN fact_gl_journal j ON j.period <= p.period
    JOIN dim_account a USING (account_code)
    WHERE a.statement = 'BS' GROUP BY ALL),
result AS (
    SELECT p.period, SUM(j.amount_eur) AS debit_balance
    FROM periods p JOIN fact_gl_journal j ON j.period <= p.period
    JOIN dim_account a USING (account_code)
    WHERE a.statement IN ('PL', 'MGMT') GROUP BY ALL)
SELECT b.period, b.fpa_line, l.name_en, l.name_pt, l.sort_order,
       CASE WHEN l.sign = 1 THEN 'asset' ELSE 'liability_or_equity' END AS side,
       (b.debit_balance + CASE WHEN b.fpa_line = 'BS_EQ' THEN r.debit_balance ELSE 0 END) * l.sign AS balance_eur
FROM bs b JOIN dim_fpa_line l ON l.line_code = b.fpa_line JOIN result r USING (period);

CREATE VIEW vw_working_capital AS
WITH periods AS (SELECT DISTINCT period, last_day(strptime(period || '-01', '%Y-%m-%d')) AS month_end FROM dim_date),
bal AS (
    SELECT p.period,
           SUM(j.amount_eur) FILTER (WHERE j.account_code IN ('2111', '2112', '2113'))   AS trade_receivables,
           SUM(j.amount_eur) FILTER (WHERE j.account_code IN ('2111'))                   AS public_receivables,
           SUM(j.amount_eur) FILTER (WHERE j.account_code IN ('3211', '3212', '3213'))   AS inventory,
           -SUM(j.amount_eur) FILTER (WHERE j.account_code IN ('2211', '2212', '2213', '2214')) AS trade_payables,
           SUM(j.amount_eur) FILTER (WHERE j.account_code = '2721')                      AS unbilled_revenue,
           SUM(j.amount_eur) FILTER (WHERE j.account_code = '2114')                      AS group_receivables,
           SUM(j.amount_eur) FILTER (WHERE j.account_code = '2781')                      AS cash_pool
    FROM periods p JOIN fact_gl_journal j ON j.period <= p.period GROUP BY ALL),
flows AS (
    SELECT period,
           SUM(amount_eur) FILTER (WHERE journal_type = 'invoicing' AND account_code IN ('2111', '2112', '2113')) AS invoiced,
           SUM(amount_eur) FILTER (WHERE journal_type = 'invoicing' AND account_code = '2111')                   AS invoiced_public,
           -SUM(amount_eur) FILTER (WHERE journal_type = 'cogs' AND account_code IN ('3211', '3212', '3213'))    AS cogs,
           -SUM(amount_eur) FILTER (WHERE journal_type = 'payables' AND account_code IN ('2211', '2212', '2213', '2214')) AS purchases
    FROM fact_gl_journal GROUP BY ALL),
roll AS (
    SELECT period,
           AVG(invoiced) OVER w * 3 AS invoiced_3m, AVG(invoiced_public) OVER w * 3 AS invoiced_public_3m,
           AVG(cogs) OVER w * 3 AS cogs_3m, AVG(purchases) OVER w * 3 AS purchases_3m
    FROM flows WINDOW w AS (ORDER BY period ROWS BETWEEN 2 PRECEDING AND CURRENT ROW))
SELECT b.*, 91 * b.trade_receivables / r.invoiced_3m AS dso_days,
       91 * b.public_receivables / r.invoiced_public_3m AS dso_public_days,
       91 * b.inventory / r.cogs_3m AS dio_days, 91 * b.trade_payables / r.purchases_3m AS dpo_days,
       91 * b.trade_receivables / r.invoiced_3m + 91 * b.inventory / r.cogs_3m - 91 * b.trade_payables / r.purchases_3m AS ccc_days,
       b.trade_receivables + b.inventory + b.unbilled_revenue - b.trade_payables AS trade_working_capital
FROM bal b JOIN roll r USING (period);

CREATE VIEW vw_ar_ageing AS
WITH ends AS (SELECT DISTINCT period, last_day(strptime(period || '-01', '%Y-%m-%d')) AS month_end FROM dim_date)
SELECT e.period, i.segment_code,
       CASE WHEN i.due_date >= e.month_end THEN '0 not due'
            WHEN e.month_end - i.due_date <= 30 THEN '1 1-30'
            WHEN e.month_end - i.due_date <= 60 THEN '2 31-60'
            WHEN e.month_end - i.due_date <= 90 THEN '3 61-90'
            WHEN e.month_end - i.due_date <= 180 THEN '4 91-180'
            ELSE '5 over 180' END AS bucket,
       COUNT(*) AS invoices, SUM(i.gross_eur) AS open_eur, SUM(i.gross_eur) FILTER (WHERE i.disputed = 1) AS disputed_eur
FROM ends e JOIN fact_ar_invoice i ON i.invoice_date <= e.month_end AND (i.paid_date IS NULL OR i.paid_date > e.month_end)
GROUP BY ALL;

CREATE VIEW vw_ap_month AS
SELECT strftime(invoice_date, '%Y-%m') AS period, invoice_type, COUNT(*) AS invoices,
       100 * AVG(touchless) AS touchless_pct, 100 * AVG(po_matched) AS po_matched_pct,
       AVG(posted_date - received_date) AS days_to_post, 100 * AVG(paid_late) AS paid_late_pct,
       SUM(discount_available_eur) AS discount_available_eur, SUM(discount_taken_eur) AS discount_taken_eur,
       SUM(amount_eur) AS amount_eur
FROM fact_ap_invoice WHERE invoice_date >= DATE '2025-01-01'
GROUP BY ALL;

-- ============================================================================ teams and people

CREATE VIEW vw_team_month AS
WITH ends AS (SELECT DISTINCT period, last_day(strptime(period || '-01', '%Y-%m-%d')) AS month_end FROM dim_date),
heads AS (
    SELECT e.period, x.team_code, COUNT(*) AS heads, SUM(x.fte) AS fte
    FROM ends e JOIN dim_employee x ON x.hire_date <= e.month_end AND (x.leave_date IS NULL OR x.leave_date > e.month_end)
    GROUP BY ALL),
att AS (SELECT team_code, period, SUM(contracted_h) AS contracted_h, SUM(absence_h) AS absence_h,
               SUM(productive_h) AS productive_h, SUM(training_h) AS training_h, SUM(overtime_h) AS overtime_h
        FROM fact_attendance_month GROUP BY ALL),
wk AS (SELECT team_code, period, SUM(items) AS items, SUM(earned_min) AS earned_min, SUM(worked_min) AS worked_min,
              SUM(rework_items) AS rework_items, SUM(items) FILTER (WHERE complexity = 'complex') AS complex_items
       FROM fact_work_month GROUP BY ALL),
cost AS (SELECT team_code, period,
                -SUM(amount_eur) FILTER (WHERE fpa_line = 'OPEX_PERS') AS personnel_cost,
                -SUM(amount_eur) FILTER (WHERE fpa_line LIKE 'OPEX%' OR fpa_line IN ('ALLOC', 'DA')) AS operating_cost
         FROM vw_pl_actual WHERE team_code IS NOT NULL GROUP BY ALL),
bud AS (SELECT c.team_code, p.period, -SUM(p.amount_eur) AS budget_cost
        FROM fact_plan p JOIN dim_cost_centre c USING (cc_code)
        WHERE (p.fpa_line LIKE 'OPEX%' OR p.fpa_line IN ('ALLOC', 'DA'))
          AND p.scenario_code = CASE WHEN p.period < '2026-01' THEN 'BUD25' ELSE 'BUD26' END
          AND c.team_code IS NOT NULL
        GROUP BY ALL)
SELECT t.team_code, t.room_code, r.site_code, e.period, t.headcount AS planned_heads, h.heads, h.fte,
       a.contracted_h, 100 * a.absence_h / a.contracted_h AS absence_pct, a.productive_h, a.training_h, a.overtime_h,
       w.items, w.earned_min, w.worked_min, 100 * w.earned_min / w.worked_min AS productivity_pct,
       100 * (1 - w.rework_items / w.items) AS ftr_pct, 100 * w.complex_items / w.items AS complex_share_pct,
       c.personnel_cost, c.operating_cost, b.budget_cost, c.operating_cost / NULLIF(w.items, 0) AS cost_per_item
FROM dim_team t JOIN dim_room r USING (room_code) CROSS JOIN ends e
LEFT JOIN heads h ON h.team_code = t.team_code AND h.period = e.period
LEFT JOIN att a ON a.team_code = t.team_code AND a.period = e.period
LEFT JOIN wk w ON w.team_code = t.team_code AND w.period = e.period
LEFT JOIN cost c ON c.team_code = t.team_code AND c.period = e.period
LEFT JOIN bud b ON b.team_code = t.team_code AND b.period = e.period;

CREATE VIEW vw_person_month AS
WITH p AS (
    SELECT employee_id, team_code, period, SUM(items) AS items, SUM(earned_min) AS earned_min, SUM(worked_min) AS worked_min,
           SUM(rework_items) AS rework_items,
           SUM(items) FILTER (WHERE complexity = 'simple') AS simple_items,
           SUM(items) FILTER (WHERE complexity = 'medium') AS medium_items,
           SUM(items) FILTER (WHERE complexity = 'complex') AS complex_items,
           SUM(earned_min) FILTER (WHERE complexity = 'complex') / NULLIF(SUM(worked_min) FILTER (WHERE complexity = 'complex'), 0) AS complex_productivity
    FROM fact_work_month GROUP BY ALL),
q AS (SELECT *, earned_min / worked_min AS productivity, 1 - rework_items / NULLIF(items, 0) AS ftr FROM p)
SELECT q.*, 100 * q.productivity AS productivity_pct, 100 * q.ftr AS ftr_pct,
       100 * q.complex_items / NULLIF(q.items, 0) AS complex_share_pct,
       100 * q.productivity / MEDIAN(q.productivity) OVER (PARTITION BY q.team_code, q.period) AS productivity_vs_team_pct,
       100 * q.complex_productivity / MEDIAN(q.complex_productivity) OVER (PARTITION BY q.team_code, q.period) AS complex_productivity_vs_team_pct
FROM q;

CREATE VIEW vw_person_profile AS
WITH ev AS (
    SELECT employee_id, LIST(overall_rating ORDER BY semester) FILTER (WHERE rated = 1) AS ratings,
           ARG_MAX(overall_rating, semester) FILTER (WHERE rated = 1) AS latest_rating,
           ARG_MAX(potential, semester) FILTER (WHERE rated = 1) AS latest_potential,
           AVG(overall_rating) FILTER (WHERE rated = 1) AS average_rating
    FROM fact_evaluation GROUP BY ALL),
tr AS (SELECT employee_id, SUM(hours) AS training_hours, COUNT(*) FILTER (WHERE status = 'completed') AS courses_completed
       FROM fact_training GROUP BY ALL),
sk AS (SELECT employee_id, AVG(level) AS avg_skill_level FROM fact_skill_semester s
       WHERE semester = (SELECT MAX(semester) FROM fact_skill_semester x WHERE x.employee_id = s.employee_id) GROUP BY ALL),
wk AS (SELECT employee_id, 100 * SUM(earned_min) / SUM(worked_min) AS productivity_12m_pct,
              100 * (1 - SUM(rework_items) / SUM(items)) AS ftr_12m_pct,
              100 * SUM(items) FILTER (WHERE complexity = 'complex') / SUM(items) AS complex_share_12m_pct
       FROM fact_work_month w JOIN dim_employee e USING (employee_id)
       WHERE w.period > strftime(COALESCE(e.leave_date, DATE '2026-12-31') - INTERVAL 12 MONTH, '%Y-%m')
       GROUP BY ALL)
SELECT e.employee_id, e.display_name, e.team_code, e.room_code, e.site_code, e.title_en, e.title_pt, e.grade, e.status,
       e.hire_date, e.leave_date, e.shift, e.contract_type, e.nationality, e.languages,
       date_diff('day', e.hire_date, COALESCE(e.leave_date, DATE '2026-12-31')) / 365.25 AS tenure_years,
       ev.ratings, ev.latest_rating, ev.latest_potential, ev.average_rating,
       tr.training_hours, tr.courses_completed, sk.avg_skill_level,
       wk.productivity_12m_pct, wk.ftr_12m_pct, wk.complex_share_12m_pct
FROM dim_employee e
LEFT JOIN ev USING (employee_id) LEFT JOIN tr USING (employee_id) LEFT JOIN sk USING (employee_id) LEFT JOIN wk USING (employee_id);

-- ============================================================================ services centre and logistics

CREATE VIEW vw_service_entity_month AS
SELECT f.entity_code, e.country_code, f.period, s.process, COUNT(*) AS services,
       SUM(f.charge_eur) AS charge_eur, SUM(f.charge_eur) FILTER (WHERE f.internal = 0) AS external_charge_eur,
       100 * AVG(f.sla_met) AS sla_met_pct
FROM fact_service_month f JOIN dim_gbs_service s USING (service_code) JOIN dim_entity e USING (entity_code)
GROUP BY ALL;

CREATE VIEW vw_cost_to_serve AS
WITH c AS (
    SELECT entity_code, CAST(substr(period, 1, 4) AS INTEGER) AS fiscal_year, SUM(charge_eur) AS catalogue_charges_eur,
           100 * AVG(sla_met) AS sla_met_pct
    FROM fact_service_month GROUP BY ALL)
SELECT c.*, COALESCE(t.correction_eur, 0) AS year_end_correction_eur, COALESCE(t.disputed, 0) AS disputed,
       c.catalogue_charges_eur + COALESCE(t.correction_eur, 0) AS cost_to_serve_eur,
       e.headcount_fy2025, e.product_sales_fy2025_eur_m,
       (c.catalogue_charges_eur + COALESCE(t.correction_eur, 0)) / e.headcount_fy2025 AS cost_per_employee_served_eur,
       100 * (c.catalogue_charges_eur + COALESCE(t.correction_eur, 0)) / (e.product_sales_fy2025_eur_m * 1e6) AS cost_pct_of_sales
FROM c JOIN dim_entity e USING (entity_code)
LEFT JOIN fact_service_trueup t ON t.entity_code = c.entity_code AND t.fiscal_year = c.fiscal_year;

CREATE VIEW vw_shipment_month AS
SELECT strftime(CASE WHEN direction = 'inbound' THEN arrival_date ELSE departure_date END, '%Y-%m') AS period,
       direction, trade_flow, mode, owner_entity, COUNT(*) AS shipments, SUM(orders_count) AS orders,
       SUM(pallets) AS pallets, SUM(freight_eur) AS freight_eur, SUM(freight_eur) / SUM(pallets) AS freight_per_pallet_eur,
       SUM(duty_eur) AS duty_eur, SUM(import_vat_eur) AS import_vat_eur, SUM(demurrage_eur) AS demurrage_eur,
       AVG(clearance_hours) AS avg_clearance_hours, 100 * AVG(inspected) AS inspected_pct, 100 * AVG(held_for_docs) AS held_pct,
       100 * SUM(on_time_orders) / NULLIF(SUM(orders_count), 0) AS on_time_pct
FROM fact_shipment
WHERE CASE WHEN direction = 'inbound' THEN arrival_date ELSE departure_date END <= DATE '2026-12-31'
GROUP BY ALL;

-- ============================================================================ KPIs and storylines

CREATE VIEW vw_kpi_scorecard AS
WITH h AS (SELECT family, metric_code AS headline_metric FROM dim_metric WHERE headline = 1)
SELECT k.team_code, k.period, COUNT(*) AS metrics,
       COUNT(*) FILTER (WHERE k.status = 'green') AS green, COUNT(*) FILTER (WHERE k.status = 'amber') AS amber,
       COUNT(*) FILTER (WHERE k.status = 'red') AS red,
       ANY_VALUE(h.headline_metric) AS headline_metric,
       MAX(k.value) FILTER (WHERE k.metric_code = h.headline_metric) AS headline_value,
       MAX(k.status) FILTER (WHERE k.metric_code = h.headline_metric) AS headline_status
FROM fact_metric_month k JOIN dim_team t USING (team_code) LEFT JOIN h ON h.family = t.family
GROUP BY ALL;

CREATE VIEW vw_storyline_trace AS
WITH st AS (SELECT story_id, title_en, title_pt, polarity, primary_metric, UNNEST(STRING_SPLIT(team_codes, ';')) AS team_code
            FROM ref_storyline WHERE primary_metric IS NOT NULL)
SELECT st.story_id, st.title_en, st.title_pt, st.polarity, st.team_code, k.metric_code, k.period, k.value, k.target,
       k.status, k.source
FROM st JOIN fact_metric_month k ON k.team_code = st.team_code AND k.metric_code = st.primary_metric;
