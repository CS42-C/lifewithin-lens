"""Everything the Europe, Portugal and site overview pages need, by month."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "loaders"))
from lensdata import MODE, connect, emit, rows  # noqa: E402

con = connect()
out = {"mode": MODE}
out["periods"] = [r["period"] for r in rows(con, "SELECT DISTINCT period FROM dim_date ORDER BY 1")]
out["entities"] = rows(con, "SELECT * FROM dim_entity ORDER BY product_sales_fy2025_eur_m DESC")
out["sites"] = rows(con, "SELECT * FROM dim_site")
out["points"] = rows(con, "SELECT * FROM dim_map_point")
out["rooms"] = rows(con, "SELECT room_code, site_code, floor, name_en, name_pt, area, space_type, x, y, w, h, head_title_en FROM dim_room")
out["teams"] = rows(con, """
    SELECT t.team_code, t.room_code, t.name_en, t.name_pt, t.headcount, t.family, t.track, t.shift_pattern,
           t.delivery_model, t.desk_countries, m.metric_code AS headline_metric, m.name_en AS headline_name, m.unit AS headline_unit
    FROM dim_team t LEFT JOIN dim_metric m ON m.family = t.family AND m.headline = 1 ORDER BY t.team_code""")
out["team_month"] = rows(con, """
    SELECT s.team_code, s.period, s.green, s.amber, s.red, s.headline_value, s.headline_status,
           tm.heads, tm.productivity_pct, tm.ftr_pct, tm.absence_pct, tm.items
    FROM vw_kpi_scorecard s JOIN vw_team_month tm USING (team_code, period) ORDER BY 1, 2""")
out["service_flows"] = rows(con, """
    SELECT entity_code, period, SUM(charge_eur) AS charge_eur, 100 * AVG(sla_met) AS sla_met_pct
    FROM fact_service_month GROUP BY ALL ORDER BY 1, 2""")
out["logistics_flows"] = rows(con, """
    SELECT period, SUM(charge_eur) AS charge_eur FROM fact_logistics_charge GROUP BY 1 ORDER BY 1""")
out["es_trucks"] = rows(con, """
    SELECT period, SUM(shipments) AS trucks, SUM(pallets) AS pallets FROM vw_shipment_month
    WHERE trade_flow = 'intra_eu_dispatch' GROUP BY 1 ORDER BY 1""")
out["pt_month"] = rows(con, """
    WITH a AS (SELECT period, revenue, ebitda, product_sales FROM vw_pl_summary WHERE scenario_code = 'ACT'),
         b AS (SELECT period, revenue AS revenue_budget, ebitda AS ebitda_budget FROM vw_pl_summary
               WHERE scenario_code = CASE WHEN period < '2026-01' THEN 'BUD25' ELSE 'BUD26' END),
         h AS (SELECT period, SUM(heads) AS heads FROM vw_team_month GROUP BY 1),
         w AS (SELECT period, dso_days, dso_public_days, dio_days, ccc_days FROM vw_working_capital),
         g AS (SELECT period, value AS centre_sla FROM fact_metric_month WHERE metric_code = 'GBSL-SLA')
    SELECT * FROM a JOIN b USING (period) JOIN h USING (period) JOIN w USING (period) JOIN g USING (period) ORDER BY 1""")
out["region_month"] = rows(con, """
    SELECT c.region_code, s.period, SUM(s.net_eur) AS revenue, COUNT(DISTINCT s.customer_id) AS customers
    FROM fact_sales_month s JOIN dim_customer c USING (customer_id) GROUP BY ALL ORDER BY 1, 2""")
out["outbound_month"] = rows(con, """
    SELECT destination AS region_code, strftime(departure_date, '%Y-%m') AS period, trade_flow, COUNT(*) AS shipments,
           SUM(pallets) AS pallets, SUM(freight_eur) AS freight_eur, 100 * SUM(on_time_orders) / NULLIF(SUM(orders_count), 0) AS on_time_pct
    FROM fact_shipment WHERE direction = 'outbound' AND owner_entity = 'PT01' AND departure_date <= DATE '2026-12-31'
    GROUP BY ALL ORDER BY 1, 2""")
out["inbound_month"] = rows(con, """
    SELECT CASE mode WHEN 'sea' THEN 'LEIXOES' WHEN 'air' THEN 'OPO' ELSE 'ROAD' END AS gateway,
           strftime(arrival_date, '%Y-%m') AS period, COUNT(*) AS shipments, SUM(pallets) AS pallets,
           SUM(duty_eur) AS duty_eur, AVG(clearance_hours) AS clearance_hours
    FROM fact_shipment WHERE direction = 'inbound' GROUP BY ALL ORDER BY 1, 2""")
out["storylines"] = rows(con, "SELECT * FROM ref_storyline ORDER BY story_id")
emit(out)
