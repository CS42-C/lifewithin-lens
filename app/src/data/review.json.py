"""FY2026 in review: storyline traces, KPI health over time, team movers and people flows.
Aggregates only, so the file is the same in both modes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "loaders"))
from lensdata import connect, emit, rows  # noqa: E402

con = connect()
out = {}
out["trace"] = rows(con, "SELECT story_id, team_code, metric_code, period, value, target, status, source FROM vw_storyline_trace ORDER BY 1, 2, 4")
out["health"] = rows(con, """SELECT period, SUM(green) AS green, SUM(amber) AS amber, SUM(red) AS red,
    SUM(CASE WHEN headline_status = 'green' THEN 1 ELSE 0 END) AS headline_green, COUNT(*) AS teams
    FROM vw_kpi_scorecard GROUP BY 1 ORDER BY 1""")
out["movers"] = rows(con, """
    WITH y AS (
      SELECT team_code, LEFT(period, 4) AS fy, AVG(productivity_pct) AS prod, AVG(ftr_pct) AS ftr, AVG(absence_pct) AS abs,
             SUM(items) AS items, SUM(operating_cost) AS cost, SUM(budget_cost) AS budget
      FROM vw_team_month GROUP BY ALL),
    k AS (SELECT team_code, period, green, red, headline_status FROM vw_kpi_scorecard WHERE period IN ('2025-12', '2026-12'))
    SELECT t.team_code, t.name_en AS team, r.site_code, r.name_en AS room,
           a.prod AS prod25, b.prod AS prod26, a.ftr AS ftr25, b.ftr AS ftr26, a.abs AS abs25, b.abs AS abs26,
           a.items AS items25, b.items AS items26, b.cost AS cost26, b.budget AS budget26,
           k1.green AS green25, k2.green AS green26, k1.red AS red25, k2.red AS red26,
           k1.headline_status AS head25, k2.headline_status AS head26
    FROM dim_team t JOIN dim_room r USING (room_code)
    JOIN y a ON a.team_code = t.team_code AND a.fy = '2025' JOIN y b ON b.team_code = t.team_code AND b.fy = '2026'
    JOIN k k1 ON k1.team_code = t.team_code AND k1.period = '2025-12' JOIN k k2 ON k2.team_code = t.team_code AND k2.period = '2026-12'
    ORDER BY t.team_code""")
out["flows"] = rows(con, """
    SELECT YEAR(hire_date) AS fy, site_code, 'joined' AS flow, NULL AS reason, COUNT(*) AS people FROM dim_employee
    WHERE hire_date >= DATE '2025-01-01' GROUP BY ALL
    UNION ALL
    SELECT YEAR(leave_date), site_code, 'left', leave_reason, COUNT(*) FROM dim_employee WHERE leave_date IS NOT NULL GROUP BY ALL
    ORDER BY 1, 2, 3""")
out["training"] = rows(con, """SELECT YEAR(f.session_date) AS fy, c.category, SUM(f.hours) AS hours, COUNT(DISTINCT f.employee_id) AS people
    FROM fact_training f JOIN dim_course c USING (course_code) WHERE f.status = 'completed' GROUP BY ALL ORDER BY 1, 2""")
emit(out)
