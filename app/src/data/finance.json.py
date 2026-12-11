"""LifeWithin Portugal finance: P&L by scenario, outlook, bridges, working capital, balance sheet,
cost to serve. Entity-level figures only, so the file is the same in both modes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "loaders"))
from lensdata import connect, emit, rows  # noqa: E402

con = connect()
out = {}
out["lines"] = rows(con, """SELECT line_code, name_en, parent_code, sort_order, is_calculated
    FROM dim_fpa_line WHERE statement = 'PL' ORDER BY sort_order""")
out["scenarios"] = rows(con, "SELECT scenario_code, name_en, scenario_type, fiscal_year, actual_months FROM dim_scenario ORDER BY scenario_code")
# P&L by scenario, month and leaf line (management sign: income positive, cost negative).
out["pl"] = rows(con, """
    SELECT scenario_code, period, fpa_line, ROUND(SUM(amount_eur), 2) AS amount
    FROM vw_pl_scenarios GROUP BY ALL HAVING ABS(SUM(amount_eur)) > 0.5 ORDER BY 1, 2, 3""")
# Year totals by site and room for actual and budgets.
out["pl_room"] = rows(con, """
    SELECT scenario_code, fiscal_year, site_code, room_code, fpa_line, ROUND(SUM(amount_eur), 2) AS amount
    FROM vw_pl_scenarios WHERE scenario_code IN ('ACT', 'BUD25', 'BUD26') AND room_code IS NOT NULL
    GROUP BY ALL HAVING ABS(SUM(amount_eur)) > 0.5""")
out["outlook"] = rows(con, "SELECT * FROM vw_outlook_evolution ORDER BY actual_months")
out["bridges"] = rows(con, "SELECT comparison_code, comparison_en, step_order, step_kind, step_en AS label, amount_eur AS value FROM vw_ebitda_bridge ORDER BY 1, step_order")
out["pvm"] = rows(con, "SELECT * FROM vw_price_volume_mix ORDER BY change_eur DESC")
out["wc"] = rows(con, "SELECT * FROM vw_working_capital ORDER BY period")
out["ageing"] = rows(con, """SELECT period, segment_code, bucket, SUM(open_eur) AS open_eur, SUM(disputed_eur) AS disputed_eur
    FROM vw_ar_ageing GROUP BY ALL ORDER BY 1, 2, 3""")
out["segments"] = rows(con, "SELECT segment_code, name_en FROM dim_customer_segment ORDER BY 1")
out["ap"] = rows(con, "SELECT * FROM vw_ap_month ORDER BY period, invoice_type")
out["bs"] = rows(con, "SELECT period, fpa_line, name_en, sort_order, side, balance_eur FROM vw_balance_sheet ORDER BY period, sort_order")
out["cts"] = rows(con, "SELECT * FROM vw_cost_to_serve ORDER BY fiscal_year, entity_code")
out["cts_process"] = rows(con, """SELECT entity_code, CAST(LEFT(period, 4) AS INT) AS fiscal_year, process,
    SUM(charge_eur) AS charge_eur, AVG(sla_met_pct) AS sla_met_pct FROM vw_service_entity_month GROUP BY ALL ORDER BY 1, 2, 3""")
out["entities"] = rows(con, "SELECT entity_code, legal_name, country_name FROM dim_entity ORDER BY 1")
emit(out)
