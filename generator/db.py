"""Build the DuckDB star schema from seeds and generated CSVs, then run the integrity checks."""
import re

import duckdb

from .config import DATA, DB_PATH, SEEDS, SQL

FROM_SEEDS = [
    ("dim_entity", "entities"),
    ("dim_site", "sites"),
    ("dim_map_point", "map_points"),
    ("dim_grade", "grades"),
    ("dim_role", "roles"),
    ("dim_room", "rooms"),
    ("dim_team", "teams"),
    ("dim_metric", "metric_dictionary"),
    ("map_metric_override", "metric_overrides"),
    ("dim_work_type", "work_types"),
    ("dim_fpa_line", "fpa_lines"),
    ("dim_account", "chart_of_accounts"),
    ("dim_gbs_service", "gbs_service_catalogue"),
    ("ref_seasonality", "seasonality"),
    ("ref_storyline", "storylines"),
    ("dim_product_category", "product_categories"),
    ("dim_customer_segment", "customer_segments"),
    ("ref_customer_region", "customer_regions"),
    ("ref_fx_rate", "fx_rates"),
    ("dim_course", "training_courses"),
    ("dim_skill", "skills"),
    ("dim_carrier", "carriers"),
    ("dim_logistics_service", "logistics_tariff"),
    ("ref_budget_driver", "budget_drivers"),
]
# Loaded in this order after dim_employee (foreign keys).
GENERATED = ["dim_date", "dim_cost_centre", "dim_seat"]
GENERATED_AFTER_PEOPLE = [
    "dim_customer", "dim_supplier", "fact_attendance_month", "fact_work_month", "fact_training", "fact_evaluation",
    "fact_skill_semester", "fact_sales_month", "fact_shipment", "fact_order", "fact_ar_invoice",
    "fact_inventory_month", "fact_ap_invoice", "fact_service_month", "fact_logistics_charge", "fact_metric_month",
    "dim_fixed_asset", "dim_scenario", "fact_gl_journal", "fact_plan", "fact_service_trueup",
]


def _generated_path(table):
    if table == "dim_fixed_asset":
        return SEEDS / "fixed_assets.csv"
    for ext in (".csv", ".csv.gz"):
        if (DATA / f"{table}{ext}").exists():
            return DATA / f"{table}{ext}"
    raise SystemExit(f"Missing generated file for {table}")


def _insert(con, table, path, where=""):
    con.execute(
        f"INSERT INTO {table} BY NAME "
        f"SELECT * FROM read_csv(?, header = true, all_varchar = true) {where}",
        [str(path)],
    )


def build():
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))
    con.execute((SQL / "schema.sql").read_text(encoding="utf-8"))
    for table, seed in FROM_SEEDS:
        _insert(con, table, SEEDS / f"{seed}.csv")
    for table in GENERATED:
        _insert(con, table, _generated_path(table))
    # Self-referencing foreign key: load employees one reporting level at a time.
    path = DATA / "dim_employee.csv"
    levels = con.execute(
        "SELECT DISTINCT CAST(org_level AS INTEGER) FROM read_csv(?, header = true, all_varchar = true) ORDER BY 1",
        [str(path)],
    ).fetchall()
    for (level,) in levels:
        _insert(con, "dim_employee", path, f"WHERE CAST(org_level AS INTEGER) = {level}")
    for table in GENERATED_AFTER_PEOPLE:
        _insert(con, table, _generated_path(table))
    views = SQL / "views.sql"
    if views.exists() and views.read_text(encoding="utf-8").strip():
        con.execute(views.read_text(encoding="utf-8"))
    return con


def run_checks(con) -> int:
    text = (SQL / "checks.sql").read_text(encoding="utf-8")
    blocks = re.split(r"^-- check: ", text, flags=re.MULTILINE)[1:]
    failed = 0
    for block in blocks:
        header, _, query = block.partition("\n")
        rows = con.execute(query).fetchall()
        status = "ok  " if not rows else "FAIL"
        print(f"  [{status}] {header.strip()}")
        if rows:
            failed += 1
            for r in rows[:5]:
                print(f"         {r}")
    print(f"  {len(blocks) - failed}/{len(blocks)} checks passed")
    return failed
