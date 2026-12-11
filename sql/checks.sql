-- Integrity checks. Each block returns the rows that break the rule; any row fails the build.
-- Format: a line starting with "-- check: " opens a block.

-- check: C01 Team headcount targets add up to each site target
SELECT s.site_code, s.headcount_target, SUM(t.headcount) AS teams_total
FROM dim_site s
JOIN dim_room r USING (site_code)
JOIN dim_team t USING (room_code)
GROUP BY ALL
HAVING SUM(t.headcount) <> s.headcount_target;

-- check: C02 Active headcount at the snapshot equals each team target
SELECT t.team_code, t.headcount, COUNT(e.employee_id) AS active
FROM dim_team t
LEFT JOIN dim_employee e ON e.team_code = t.team_code AND e.status = 'active'
GROUP BY ALL
HAVING COUNT(e.employee_id) <> t.headcount;

-- check: C03 Every room has exactly one active head, sitting in the room's home team
SELECT r.room_code, COUNT(e.employee_id) AS heads
FROM dim_room r
LEFT JOIN dim_employee e ON e.room_code = r.room_code AND e.is_room_head = 1 AND e.status = 'active'
LEFT JOIN dim_team t ON t.team_code = e.team_code AND t.is_home_team = 1
GROUP BY ALL
HAVING COUNT(e.employee_id) <> 1 OR COUNT(t.team_code) <> 1;

-- check: C04 Every team has exactly one active team lead
SELECT t.team_code, COUNT(e.employee_id) AS leads
FROM dim_team t
LEFT JOIN dim_employee e ON e.team_code = t.team_code AND e.is_team_lead = 1 AND e.status = 'active'
GROUP BY ALL
HAVING COUNT(e.employee_id) <> 1;

-- check: C05 Exactly two roots: the Country Managing Director and the Services Centre Director
SELECT COUNT(*) AS roots, LIST(role_code ORDER BY role_code) AS roles
FROM dim_employee
WHERE manager_id IS NULL
HAVING COUNT(*) <> 2 OR LIST(role_code ORDER BY role_code) <> ['CD', 'MD'];

-- check: C06 Active employees report to an active manager
SELECT e.employee_id, e.manager_id, m.status
FROM dim_employee e
JOIN dim_employee m ON m.employee_id = e.manager_id
WHERE e.status = 'active' AND m.status <> 'active';

-- check: C07 Room reporting lines point to existing rooms and match the heads' managers
SELECT r.room_code, r.reports_to_room
FROM dim_room r
LEFT JOIN dim_room p ON p.room_code = r.reports_to_room
LEFT JOIN dim_employee h ON h.room_code = r.room_code AND h.is_room_head = 1 AND h.status = 'active'
LEFT JOIN dim_employee ph ON ph.room_code = r.reports_to_room AND ph.is_room_head = 1 AND ph.status = 'active'
WHERE (r.reports_to_room IS NOT NULL AND (p.room_code IS NULL OR h.manager_id IS DISTINCT FROM ph.employee_id))
   OR (r.reports_to_room IS NULL AND h.manager_id IS NOT NULL);

-- check: C08 Salaries sit inside the grade band
SELECT e.employee_id, e.grade, e.base_salary_eur, g.min_annual_eur, g.max_annual_eur
FROM dim_employee e
JOIN dim_grade g USING (grade)
WHERE e.base_salary_eur NOT BETWEEN g.min_annual_eur AND g.max_annual_eur;

-- check: C09 Grade matches the role
SELECT e.employee_id, e.role_code, e.grade, r.grade AS role_grade
FROM dim_employee e
JOIN dim_role r USING (role_code)
WHERE e.grade <> r.grade;

-- check: C10 Active employees have a seat in their own room and team; leavers have none
SELECT e.employee_id, e.status, e.seat_id, s.room_code, s.team_code
FROM dim_employee e
LEFT JOIN dim_seat s USING (seat_id)
WHERE (e.status = 'active' AND (s.seat_id IS NULL OR s.room_code <> e.room_code OR s.team_code <> e.team_code))
   OR (e.status = 'leaver' AND e.seat_id IS NOT NULL);

-- check: C11 No seat is used twice in the same shift
SELECT seat_id, shift, COUNT(*) AS occupants
FROM dim_employee
WHERE status = 'active'
GROUP BY ALL
HAVING COUNT(*) > 1;

-- check: C12 Seats sit inside their room and rooms sit inside the floor plate
SELECT s.seat_id, s.x, s.y, r.room_code
FROM dim_seat s
JOIN dim_room r USING (room_code)
WHERE s.x < r.x OR s.x > r.x + r.w OR s.y < r.y OR s.y > r.y + r.h
UNION ALL
SELECT r.room_code, r.x + r.w, r.y + r.h, si.site_code
FROM dim_room r
JOIN dim_site si USING (site_code)
WHERE r.x < 0 OR r.y < 0 OR r.x + r.w > si.floor_width_m OR r.y + r.h > si.floor_depth_m
   OR r.floor >= si.floors;

-- check: C13 Rooms on the same floor do not overlap
SELECT a.room_code, b.room_code
FROM dim_room a
JOIN dim_room b ON a.site_code = b.site_code AND a.floor = b.floor AND a.room_code < b.room_code
WHERE a.x < b.x + b.w AND b.x < a.x + a.w AND a.y < b.y + b.h AND b.y < a.y + a.h;

-- check: C14 Employment dates are consistent with status and the window
SELECT employee_id, status, hire_date, leave_date
FROM dim_employee
WHERE hire_date > DATE '2026-12-31'
   OR (status = 'active' AND leave_date IS NOT NULL)
   OR (status = 'leaver' AND (leave_date IS NULL OR leave_date <= hire_date
       OR leave_date NOT BETWEEN DATE '2025-01-01' AND DATE '2026-12-31'));

-- check: C15 Nobody was hired before their site or area opened
SELECT e.employee_id, e.hire_date, r.area
FROM dim_employee e
JOIN dim_room r USING (room_code)
WHERE e.hire_date < CASE r.area WHEN 'head_office' THEN DATE '2008-03-01'
                                WHEN 'logistics' THEN DATE '2012-05-01'
                                ELSE DATE '2015-09-01' END;

-- check: C16 Every team family has metrics, a work type, and every metric family is used
SELECT t.family, 'team family without metrics or work type' AS issue
FROM (SELECT DISTINCT family FROM dim_team) t
WHERE t.family NOT IN (SELECT family FROM dim_metric)
   OR t.family NOT IN (SELECT family FROM dim_work_type)
UNION ALL
SELECT m.family, 'metric family not used by any team'
FROM (SELECT DISTINCT family FROM dim_metric WHERE family <> 'ALL') m
WHERE m.family NOT IN (SELECT family FROM dim_team);

-- check: C17 Every family has exactly one headline metric
SELECT family, SUM(headline) AS headlines
FROM dim_metric
WHERE family <> 'ALL'
GROUP BY ALL
HAVING SUM(headline) <> 1;

-- check: C18 Red thresholds sit on the bad side of the target
SELECT metric_code, direction, target, red_threshold FROM dim_metric
WHERE (direction = 'higher' AND red_threshold >= target) OR (direction = 'lower' AND red_threshold <= target)
UNION ALL
SELECT o.team_code || ':' || o.metric_code, m.direction, o.target, o.red_threshold
FROM map_metric_override o JOIN dim_metric m USING (metric_code)
WHERE (m.direction = 'higher' AND o.red_threshold >= o.target) OR (m.direction = 'lower' AND o.red_threshold <= o.target);

-- check: C19 Overrides only touch metrics that apply to the team
SELECT o.team_code, o.metric_code
FROM map_metric_override o
JOIN dim_team t USING (team_code)
JOIN dim_metric m USING (metric_code)
WHERE m.family NOT IN ('ALL', t.family);

-- check: C20 Work type mixes add up to 1 and standard minutes rise with complexity
SELECT work_type_code, mix_simple + mix_medium + mix_complex AS mix_total
FROM dim_work_type
WHERE ABS(mix_simple + mix_medium + mix_complex - 1) > 0.001
   OR NOT (std_min_simple < std_min_medium AND std_min_medium < std_min_complex);

-- check: C21 Every services centre team sells at least one catalogue service and only they do
SELECT t.team_code, t.delivery_model, COUNT(s.service_code) AS services
FROM dim_team t
LEFT JOIN dim_gbs_service s USING (team_code)
GROUP BY ALL
HAVING (t.delivery_model = 'services_centre' AND COUNT(s.service_code) = 0)
    OR (t.delivery_model <> 'services_centre' AND COUNT(s.service_code) > 0);

-- check: C22 Catalogue SLA metrics belong to the selling team's family
SELECT s.service_code, s.sla_metric_code, t.family, m.family
FROM dim_gbs_service s
JOIN dim_team t USING (team_code)
JOIN dim_metric m ON m.metric_code = s.sla_metric_code
WHERE m.family NOT IN ('ALL', t.family);

-- check: C23 FP&A line hierarchy and account mapping are consistent
SELECT line_code, parent_code FROM dim_fpa_line
WHERE parent_code IS NOT NULL AND parent_code NOT IN (SELECT line_code FROM dim_fpa_line)
UNION ALL
SELECT a.account_code, a.fpa_line FROM dim_account a JOIN dim_fpa_line l ON l.line_code = a.fpa_line
WHERE l.is_calculated = 1
   OR (a.statement = 'BS' AND l.statement <> 'BS')
   OR (a.statement IN ('PL', 'MGMT') AND l.statement <> 'PL');

-- check: C24 Calendar is continuous with 13 national holidays a year
SELECT year, COUNT(*) AS days, SUM(is_holiday) AS holidays
FROM dim_date
GROUP BY ALL
HAVING COUNT(*) NOT IN (365, 366) OR SUM(is_holiday) <> 13;

-- check: C25 Storylines reference real teams and metrics, inside the window, in order
WITH t AS (SELECT story_id, UNNEST(STRING_SPLIT(team_codes, ';')) AS team_code FROM ref_storyline)
SELECT story_id, team_code, 'unknown team' FROM t WHERE team_code NOT IN (SELECT team_code FROM dim_team)
UNION ALL
SELECT story_id, primary_metric, 'unknown metric' FROM ref_storyline
WHERE primary_metric IS NOT NULL AND primary_metric NOT IN (SELECT metric_code FROM dim_metric)
UNION ALL
SELECT story_id, start_month, 'months out of order or window' FROM ref_storyline
WHERE NOT (start_month <= peak_from AND peak_from <= peak_to AND peak_to <= end_month
           AND start_month >= '2025-01' AND end_month <= '2026-12');

-- check: C26 Cost centre tree has one root and every parent exists
SELECT cc_code, parent_cc FROM dim_cost_centre
WHERE (parent_cc IS NULL AND cc_level <> 'entity')
   OR (parent_cc IS NOT NULL AND parent_cc NOT IN (SELECT cc_code FROM dim_cost_centre));

-- ============================================================================ M2

-- check: C27 Sales lines: net is gross less discount and COGS is purchase plus duty plus inbound freight
SELECT period, customer_id, category_code
FROM fact_sales_month
WHERE ABS(gross_eur - discount_eur - net_eur) > 0.05
   OR ABS(purchase_cost_eur + duty_eur + inbound_freight_eur - cogs_eur) > 0.05
   OR net_eur <= 0 OR lines < 1;

-- check: C28 Orders add up to sales for every customer and month
WITH s AS (SELECT customer_id, period, SUM(net_eur) AS net FROM fact_sales_month GROUP BY ALL),
     o AS (SELECT customer_id, strftime(order_date, '%Y-%m') AS period, SUM(net_eur) AS net FROM fact_order GROUP BY ALL)
SELECT s.customer_id, s.period, s.net, o.net
FROM s FULL JOIN o USING (customer_id, period)
WHERE ABS(COALESCE(s.net, 0) - COALESCE(o.net, 0)) > 1;

-- check: C29 Every shipped order has one invoice for the same amount; open orders have none
SELECT o.order_id, o.status, COUNT(i.invoice_id) AS invoices
FROM fact_order o
LEFT JOIN fact_ar_invoice i USING (order_id)
GROUP BY ALL
HAVING (o.status = 'shipped' AND (COUNT(i.invoice_id) <> 1 OR ABS(MAX(i.net_eur) - MAX(o.net_eur)) > 0.01))
    OR (o.status = 'open' AND COUNT(i.invoice_id) > 0);

-- check: C30 Customer invoice dates and amounts are consistent
SELECT invoice_id FROM fact_ar_invoice
WHERE due_date < invoice_date OR (paid_date IS NOT NULL AND paid_date <= invoice_date)
   OR paid_date > DATE '2026-12-31' OR ABS(net_eur + vat_eur - gross_eur) > 0.01
   OR (disputed = 1 AND dispute_reason IS NULL) OR (segment_code = 'EXP' AND vat_eur <> 0);

-- check: C31 Inventory rolls forward month to month
WITH i AS (
  SELECT *, LAG(closing_eur) OVER (PARTITION BY category_code ORDER BY period) AS prev_closing FROM fact_inventory_month)
SELECT period, category_code FROM i
WHERE ABS(opening_eur + purchases_eur - cogs_eur - write_off_eur - closing_eur) > 0.05
   OR (prev_closing IS NOT NULL AND ABS(prev_closing - opening_eur) > 0.05)
   OR closing_eur < 0 OR purchases_eur < 0;

-- check: C32 Inventory cost of sales equals sales cost of sales
SELECT i.period, i.category_code, i.cogs_eur, s.cogs
FROM fact_inventory_month i
JOIN (SELECT period, category_code, SUM(cogs_eur) AS cogs FROM fact_sales_month GROUP BY ALL) s USING (period, category_code)
WHERE ABS(i.cogs_eur - s.cogs) > 1;

-- check: C33 Supplier invoices follow receipt, posting and payment in order
SELECT ap_invoice_id FROM fact_ap_invoice
WHERE received_date < invoice_date OR posted_date < received_date
   OR (paid_date IS NOT NULL AND paid_date <= posted_date)
   OR discount_taken_eur > discount_available_eur + 0.005
   OR (touchless = 1 AND po_matched = 0) OR amount_eur <= 0
   OR (paid_date IS NOT NULL AND paid_late IS DISTINCT FROM (paid_date > due_date)::INTEGER);

-- check: C34 Goods invoices match the goods value bought into inventory each month
WITH ap AS (SELECT strftime(invoice_date, '%Y-%m') AS period, SUM(amount_eur) AS v
            FROM fact_ap_invoice WHERE invoice_type = 'goods' GROUP BY ALL),
     inv AS (SELECT period, SUM(goods_value_eur) AS v FROM fact_inventory_month GROUP BY ALL)
SELECT inv.period, inv.v, ap.v FROM inv LEFT JOIN ap USING (period)
WHERE ABS(inv.v - COALESCE(ap.v, 0)) > 0.005 * inv.v;

-- check: C35 Customs data sits only where it belongs
SELECT shipment_id, trade_flow FROM fact_shipment
WHERE arrival_date < departure_date
   OR (trade_flow = 'import' AND (declaration_id IS NULL OR clearance_hours IS NULL OR customs_value_eur <= 0))
   OR (trade_flow <> 'import' AND (duty_eur <> 0 OR import_vat_eur <> 0 OR clearance_hours IS NOT NULL))
   OR (trade_flow = 'export' AND declaration_id IS NULL)
   OR (trade_flow NOT IN ('import', 'export') AND declaration_id IS NOT NULL)
   OR (direction = 'inbound' AND supplier_code IS NULL);

-- check: C36 Outbound shipments carry exactly the orders linked to them
SELECT s.shipment_id, s.orders_count, COUNT(o.order_id) AS linked
FROM fact_shipment s
LEFT JOIN fact_order o USING (shipment_id)
WHERE s.direction = 'outbound' AND s.owner_entity = 'PT01'
GROUP BY ALL
HAVING COUNT(o.order_id) <> s.orders_count OR s.on_time_orders > s.orders_count;

-- check: C37 Earned minutes equal items times standard minutes, and rework never exceeds items
SELECT w.employee_id, w.period, w.complexity
FROM fact_work_month w
JOIN dim_work_type t USING (work_type_code)
WHERE w.rework_items > w.items
   OR ABS(w.earned_min - w.items * CASE w.complexity WHEN 'simple' THEN t.std_min_simple
                                     WHEN 'medium' THEN t.std_min_medium ELSE t.std_min_complex END) > 0.11;

-- check: C38 Attendance hours add up and work minutes match productive hours
WITH w AS (SELECT employee_id, period, SUM(worked_min) / 60 AS h FROM fact_work_month GROUP BY ALL)
SELECT a.employee_id, a.period
FROM fact_attendance_month a
LEFT JOIN w USING (employee_id, period)
WHERE ABS(a.contracted_h - a.vacation_h - a.absence_h + a.overtime_h - a.worked_h) > 0.35
   OR a.productive_h > a.worked_h + 0.05 OR a.contracted_h <= 0
   OR ABS(COALESCE(w.h, 0) - a.productive_h) > 0.1;

-- check: C39 People only have attendance, work and training while employed
SELECT x.employee_id, x.period, 'attendance' FROM fact_attendance_month x JOIN dim_employee e USING (employee_id)
WHERE x.period < strftime(e.hire_date, '%Y-%m') OR x.period > strftime(COALESCE(e.leave_date, DATE '2026-12-31'), '%Y-%m')
UNION ALL
SELECT x.employee_id, x.course_code, 'training' FROM fact_training x JOIN dim_employee e USING (employee_id)
WHERE x.session_date < e.hire_date OR x.session_date > COALESCE(e.leave_date, DATE '2026-12-31')
UNION ALL
SELECT x.employee_id, x.course_code, 'course not yet available' FROM fact_training x JOIN dim_course c USING (course_code)
WHERE x.session_date < c.available_from;

-- check: C40 Evaluations: rated rows are complete and ratings follow the calibration curve
SELECT semester, calibration_group, 'distribution' AS issue
FROM fact_evaluation WHERE rated = 1
GROUP BY ALL
HAVING AVG((overall_rating = 5)::INT) > 0.10 OR AVG((overall_rating = 1)::INT) > 0.07 OR AVG((overall_rating = 3)::INT) < 0.40
UNION ALL
SELECT semester, employee_id, 'incomplete' FROM fact_evaluation
WHERE rated = 1 AND (overall_rating IS NULL OR objectives_score IS NULL OR competencies_score IS NULL OR potential IS NULL);

-- check: C41 Skill levels never fall from one semester to the next
WITH s AS (SELECT *, LAG(level) OVER (PARTITION BY employee_id, skill_code ORDER BY semester) AS prev FROM fact_skill_semester)
SELECT employee_id, skill_code, semester FROM s WHERE level < prev;

-- check: C42 Service charges follow quantity, rate and markup, inside the entity scope
SELECT f.service_code, f.entity_code, f.period
FROM fact_service_month f
JOIN dim_gbs_service s USING (service_code)
JOIN dim_entity e USING (entity_code)
WHERE ABS(f.quantity * f.unit_rate_eur * (1 + f.markup_pct / 100) - f.charge_eur) > 0.01
   OR (f.entity_code = 'PT01') <> (f.internal = 1) OR (f.internal = 1 AND f.markup_pct <> 0)
   OR f.period < strftime(e.served_by_maia_since, '%Y-%m')
   OR (s.entity_scope = 'south' AND e.country_code NOT IN ('PT', 'ES', 'IT'))
   OR (s.entity_scope = 'north' AND e.country_code IN ('PT', 'ES', 'IT'))
   OR f.quantity < 0;

-- check: C43 KPI status agrees with value, target and red threshold
SELECT k.team_code, k.metric_code, k.period, k.value, k.status
FROM fact_metric_month k JOIN dim_metric m USING (metric_code)
WHERE k.status <> CASE
    WHEN m.direction = 'higher' AND k.value >= k.target THEN 'green'
    WHEN m.direction = 'higher' AND k.value <= k.red_threshold THEN 'red'
    WHEN m.direction = 'lower' AND k.value <= k.target THEN 'green'
    WHEN m.direction = 'lower' AND k.value >= k.red_threshold THEN 'red'
    ELSE 'amber' END;

-- check: C44 Every team has a value for every applicable metric in every month
WITH expected AS (
  SELECT t.team_code, m.metric_code, d.period
  FROM dim_team t
  JOIN dim_metric m ON m.family IN ('ALL', t.family)
  CROSS JOIN (SELECT DISTINCT period FROM dim_date) d)
SELECT e.team_code, e.metric_code, COUNT(*) AS missing
FROM expected e LEFT JOIN fact_metric_month k USING (team_code, metric_code, period)
WHERE k.value IS NULL
GROUP BY ALL;

-- check: C45 Planted storylines are visible in the data
SELECT 'S01 public hospital DSO did not peak' AS issue WHERE (
  WITH d AS (SELECT DATE '2026-08-31' AS d)
  SELECT SUM(CASE WHEN invoice_date <= d AND (paid_date IS NULL OR paid_date > d) THEN gross_eur END)
       / SUM(CASE WHEN invoice_date > d - INTERVAL 91 DAY AND invoice_date <= d THEN gross_eur END) * 91
  FROM fact_ar_invoice, d WHERE segment_code = 'PUB') < 120
UNION ALL
SELECT 'S02 touchless rate did not collapse' WHERE (
  SELECT AVG(touchless) FROM fact_ap_invoice WHERE invoice_type = 'goods' AND strftime(invoice_date, '%Y-%m') = '2026-05') > 0.45
UNION ALL
SELECT 'S05 commercial vacancies missing' WHERE (
  SELECT value FROM fact_metric_month WHERE team_code = 'MAI-COM-HOS' AND metric_code = 'ALL-HC' AND period = '2026-04') > 85
UNION ALL
SELECT 'S07 DIO did not fall' WHERE (
  SELECT value FROM fact_metric_month WHERE team_code = 'MAT-STO-INV' AND metric_code = 'INV-DIO' AND period = '2026-12') > 52
UNION ALL
SELECT 'S12 cold chain write-off missing' WHERE (
  SELECT value FROM fact_metric_month WHERE team_code = 'MAT-CLD-CLD' AND metric_code = 'CLD-WO' AND period = '2026-08') < 50
UNION ALL
SELECT 'S13 pick-to-light gain missing' WHERE (
  SELECT value FROM fact_metric_month WHERE team_code = 'MAT-PCK-PIC' AND metric_code = 'PIC-LPH' AND period = '2026-12') < 105;

-- ============================================================================ M3

-- check: C46 Trial balance is zero in every period
SELECT period, ROUND(SUM(amount_eur), 2) AS imbalance
FROM fact_gl_journal GROUP BY ALL HAVING ABS(SUM(amount_eur)) > 0.005;

-- check: C47 Trade receivables in the ledger equal open customer invoices at every month end
WITH ends AS (SELECT DISTINCT period, last_day(strptime(period || '-01', '%Y-%m-%d')) AS d FROM dim_date),
gl AS (SELECT e.period, SUM(j.amount_eur) AS v FROM ends e JOIN fact_gl_journal j ON j.period <= e.period
       WHERE j.account_code IN ('2111', '2112', '2113') GROUP BY ALL),
sl AS (SELECT e.period, SUM(i.gross_eur) AS v FROM ends e JOIN fact_ar_invoice i
       ON i.invoice_date <= e.d AND (i.paid_date IS NULL OR i.paid_date > e.d) GROUP BY ALL)
SELECT gl.period, gl.v, sl.v FROM gl JOIN sl USING (period) WHERE ABS(gl.v - sl.v) > 1;

-- check: C48 Trade payables in the ledger equal open supplier invoices at every month end
WITH ends AS (SELECT DISTINCT period, last_day(strptime(period || '-01', '%Y-%m-%d')) AS d FROM dim_date),
gl AS (SELECT e.period, -SUM(j.amount_eur) AS v FROM ends e JOIN fact_gl_journal j ON j.period <= e.period
       WHERE j.account_code IN ('2211', '2212', '2213', '2214') GROUP BY ALL),
sl AS (SELECT e.period, SUM(a.amount_eur + a.vat_eur) AS v FROM ends e JOIN fact_ap_invoice a
       ON a.invoice_date <= e.d AND (a.paid_date IS NULL OR a.paid_date > e.d) GROUP BY ALL)
SELECT gl.period, gl.v, sl.v FROM gl JOIN sl USING (period) WHERE ABS(gl.v - sl.v) > 1;

-- check: C49 Inventory in the ledger equals the inventory subledger at every month end
WITH gl AS (SELECT d.period, SUM(j.amount_eur) AS v FROM (SELECT DISTINCT period FROM dim_date) d
            JOIN fact_gl_journal j ON j.period <= d.period WHERE j.account_code IN ('3211', '3212', '3213') GROUP BY ALL),
sl AS (SELECT period, SUM(closing_eur) AS v FROM fact_inventory_month GROUP BY ALL)
SELECT gl.period, gl.v, sl.v FROM gl JOIN sl USING (period) WHERE ABS(gl.v - sl.v) > 1;

-- check: C50 Revenue in the ledger equals sales and services charges every month
WITH gl AS (SELECT period, a.fpa_line, -SUM(amount_eur) AS v FROM fact_gl_journal j JOIN dim_account a USING (account_code)
            WHERE a.fpa_line IN ('REV_PROD', 'REV_SVC') GROUP BY ALL),
src AS (SELECT period, 'REV_PROD' AS fpa_line, SUM(net_eur) AS v FROM fact_sales_month GROUP BY ALL
        UNION ALL
        SELECT period, 'REV_SVC', SUM(v) FROM (
          SELECT period, charge_eur AS v FROM fact_service_month WHERE internal = 0
          UNION ALL SELECT period, charge_eur FROM fact_logistics_charge
          UNION ALL SELECT fiscal_year || '-12', booked_eur FROM fact_service_trueup) GROUP BY ALL)
SELECT gl.period, gl.fpa_line, gl.v, src.v FROM gl JOIN src USING (period, fpa_line) WHERE ABS(gl.v - src.v) > 1;

-- check: C51 Internal allocations net to zero and loaded personnel cost per FTE is plausible
WITH fte AS (SELECT substr(a.period, 1, 4) AS y, SUM(a.contracted_h) / (8 * 21 * 12) AS fte
             FROM fact_attendance_month a JOIN dim_employee e USING (employee_id)
             WHERE e.worker_type = 'employee' GROUP BY ALL),
cost AS (SELECT substr(period, 1, 4) AS y, SUM(amount_eur) AS v FROM fact_gl_journal
         WHERE account_code BETWEEN '6321' AND '6361' GROUP BY ALL)
SELECT y, 'cost per FTE' AS issue, cost.v / fte.fte AS value FROM cost JOIN fte USING (y)
WHERE NOT (cost.v / fte.fte BETWEEN 18000 AND 60000)
UNION ALL
SELECT period, 'allocation', SUM(amount_eur) FROM fact_gl_journal WHERE account_code IN ('9101', '9102')
GROUP BY ALL HAVING ABS(SUM(amount_eur)) > 1;

-- check: C52 Forecast actual months equal the ledger actuals
WITH act AS (SELECT period, a.fpa_line, cc_code, -SUM(amount_eur) AS v FROM fact_gl_journal j JOIN dim_account a USING (account_code)
             WHERE a.statement IN ('PL', 'MGMT') AND period >= '2026-01' GROUP BY ALL)
SELECT s.scenario_code, f.period, f.fpa_line, f.cc_code
FROM fact_plan f JOIN dim_scenario s USING (scenario_code)
LEFT JOIN act USING (period, fpa_line, cc_code)
WHERE s.scenario_type = 'forecast' AND CAST(substr(f.period, 6, 2) AS INTEGER) <= s.actual_months
  AND ABS(f.amount_eur - COALESCE(act.v, 0)) > 0.02;

-- check: C53 Every plan covers twelve months, and the last forecast lands within 3% of actual EBITDA
SELECT scenario_code, COUNT(DISTINCT period) AS months, 'months' AS issue FROM fact_plan GROUP BY ALL HAVING COUNT(DISTINCT period) <> 12
UNION ALL
SELECT 'FC26_11', NULL, 'last forecast too far from actual EBITDA' WHERE (
  WITH f AS (SELECT SUM(amount_eur) AS v FROM fact_plan WHERE scenario_code = 'FC26_11' AND fpa_line NOT IN ('DA', 'FIN', 'TAX_IT')),
       a AS (SELECT -SUM(amount_eur) AS v FROM fact_gl_journal j JOIN dim_account x USING (account_code)
             WHERE x.statement IN ('PL', 'MGMT') AND x.fpa_line NOT IN ('DA', 'FIN', 'TAX_IT') AND period >= '2026-01')
  SELECT ABS(f.v - a.v) / a.v FROM f, a) > 0.03;

-- check: C54 Year-end correction arithmetic, and the FY2026 dispute (S08)
SELECT fiscal_year, entity_code, 'arithmetic' FROM fact_service_trueup
WHERE ABS(target_cost_plus_eur - charges_at_catalogue_eur - correction_eur) > 1
   OR (disputed = 1 AND booked_eur <> 0) OR (disputed = 0 AND ABS(booked_eur - correction_eur) > 0.01)
UNION ALL
SELECT 2026, NULL, 'no disputed correction in FY2026' WHERE (SELECT SUM(disputed) FROM fact_service_trueup WHERE fiscal_year = 2026) = 0;

-- check: C55 Cash at bank is swept to the target every month end and accumulated depreciation never exceeds cost
SELECT d.period, SUM(j.amount_eur) AS cash, 'cash' FROM (SELECT DISTINCT period FROM dim_date) d
JOIN fact_gl_journal j ON j.period <= d.period WHERE j.account_code = '1201'
GROUP BY ALL HAVING ABS(SUM(j.amount_eur) - 3000000) > 1
UNION ALL
SELECT d.period, SUM(j.amount_eur), 'depreciation' FROM (SELECT DISTINCT period FROM dim_date) d
JOIN fact_gl_journal j ON j.period <= d.period WHERE j.account_code = '4381'
GROUP BY ALL HAVING -SUM(j.amount_eur) > (SELECT SUM(cost_eur) FROM dim_fixed_asset);

-- ============================================================================ M4 views

-- check: C56 The balance sheet balances at every month end
SELECT period, SUM(balance_eur) FILTER (WHERE side = 'asset') AS assets,
       SUM(balance_eur) FILTER (WHERE side <> 'asset') AS liabilities_and_equity
FROM vw_balance_sheet GROUP BY ALL
HAVING ABS(SUM(balance_eur) FILTER (WHERE side = 'asset') - SUM(balance_eur) FILTER (WHERE side <> 'asset')) > 1;

-- check: C57 Every EBITDA bridge adds up from start to end
SELECT comparison_code,
       SUM(amount_eur) FILTER (WHERE step_kind IN ('start', 'delta')) AS walked,
       SUM(amount_eur) FILTER (WHERE step_kind = 'end') AS actual
FROM vw_ebitda_bridge GROUP BY ALL
HAVING ABS(SUM(amount_eur) FILTER (WHERE step_kind IN ('start', 'delta')) - SUM(amount_eur) FILTER (WHERE step_kind = 'end')) > 1;

-- check: C58 Price, volume and mix add up to the revenue change of every category
SELECT category_code FROM vw_price_volume_mix WHERE ABS(price_eur + volume_eur + mix_eur - change_eur) > 1;

-- check: C59 Team operating cost in the views equals the ledger
SELECT ROUND(SUM(operating_cost)) AS teams,
       (SELECT ROUND(-SUM(amount_eur)) FROM vw_pl_actual
        WHERE team_code IS NOT NULL AND (fpa_line LIKE 'OPEX%' OR fpa_line IN ('ALLOC', 'DA'))) AS ledger
FROM vw_team_month
HAVING ABS(SUM(operating_cost) - (SELECT -SUM(amount_eur) FROM vw_pl_actual
        WHERE team_code IS NOT NULL AND (fpa_line LIKE 'OPEX%' OR fpa_line IN ('ALLOC', 'DA')))) > 1;

-- check: C60 Every analytical view returns rows
SELECT name FROM (VALUES
    ('vw_pl_actual', (SELECT COUNT(*) FROM vw_pl_actual)), ('vw_pl_summary', (SELECT COUNT(*) FROM vw_pl_summary)),
    ('vw_outlook_evolution', (SELECT COUNT(*) FROM vw_outlook_evolution)), ('vw_ebitda_bridge', (SELECT COUNT(*) FROM vw_ebitda_bridge)),
    ('vw_price_volume_mix', (SELECT COUNT(*) FROM vw_price_volume_mix)), ('vw_balance_sheet', (SELECT COUNT(*) FROM vw_balance_sheet)),
    ('vw_working_capital', (SELECT COUNT(*) FROM vw_working_capital)), ('vw_ar_ageing', (SELECT COUNT(*) FROM vw_ar_ageing)),
    ('vw_ap_month', (SELECT COUNT(*) FROM vw_ap_month)), ('vw_team_month', (SELECT COUNT(*) FROM vw_team_month)),
    ('vw_person_month', (SELECT COUNT(*) FROM vw_person_month)), ('vw_person_profile', (SELECT COUNT(*) FROM vw_person_profile)),
    ('vw_service_entity_month', (SELECT COUNT(*) FROM vw_service_entity_month)), ('vw_cost_to_serve', (SELECT COUNT(*) FROM vw_cost_to_serve)),
    ('vw_shipment_month', (SELECT COUNT(*) FROM vw_shipment_month)), ('vw_kpi_scorecard', (SELECT COUNT(*) FROM vw_kpi_scorecard)),
    ('vw_storyline_trace', (SELECT COUNT(*) FROM vw_storyline_trace))) AS t(name, n)
WHERE n = 0;
