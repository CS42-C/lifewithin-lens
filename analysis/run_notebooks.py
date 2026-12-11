"""Execute the analysis notebooks.

    python -m analysis.run_notebooks deep-dives          re-run 01 to 06 in place (public mode, outputs committed)
    python -m analysis.run_notebooks team-packs          one pack per team into reports/teams (not committed)
    python -m analysis.run_notebooks team-packs --team MAT-PCK-PIC --period 2026-12

Team packs follow LIFEWITHIN_MODE: in demo mode they include ratings and pay (D-010), so they are
written to reports/, which is ignored by git.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

import papermill as pm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEEP_DIVES = ["01_results_and_outlook", "02_working_capital", "03_procure_to_pay", "04_services_centre",
              "05_logistics_platform", "06_people"]


def deep_dives():
    os.environ["LIFEWITHIN_MODE"] = "public"  # committed outputs never carry person-level grades or pay
    for name in DEEP_DIVES:
        path = HERE / f"{name}.ipynb"
        print(f"running {name}")
        pm.execute_notebook(str(path), str(path), cwd=str(HERE), log_output=False, progress_bar=False)


def team_packs(team=None, period="2026-12", html=True):
    import duckdb
    con = duckdb.connect(str(ROOT / "data" / "lifewithin.duckdb"), read_only=True)
    teams = [team] if team else [r[0] for r in con.execute("SELECT team_code FROM dim_team ORDER BY 1").fetchall()]
    con.close()
    mode = os.environ.get("LIFEWITHIN_MODE", "public")
    out_dir = ROOT / "reports" / "teams" / mode
    out_dir.mkdir(parents=True, exist_ok=True)
    for code in teams:
        out = out_dir / f"{code}.ipynb"
        print(f"team pack {code} ({mode})")
        pm.execute_notebook(str(HERE / "00_standard_team_pack.ipynb"), str(out), cwd=str(HERE),
                            parameters={"team_code": code, "period": period}, log_output=False, progress_bar=False)
        if html:
            subprocess.run([sys.executable, "-m", "nbconvert", "--to", "html", "--no-input", "--log-level", "WARN", str(out)],
                           check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["deep-dives", "team-packs"])
    ap.add_argument("--team")
    ap.add_argument("--period", default="2026-12")
    ap.add_argument("--no-html", action="store_true")
    a = ap.parse_args()
    if a.what == "deep-dives":
        deep_dives()
    else:
        team_packs(a.team, a.period, not a.no_html)


if __name__ == "__main__":
    main()
