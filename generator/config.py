"""Fixed parameters. Changing SEED or SNAPSHOT changes every generated number."""
import os
from datetime import date
from pathlib import Path

SEED = 20261231
SNAPSHOT = date(2026, 12, 31)
WINDOW_START = date(2025, 1, 1)
WINDOW_END = SNAPSHOT

# demo: everything, local only. public: what GitHub Actions builds and publishes.
MODE = os.environ.get("LIFEWITHIN_MODE", "public").strip().lower()
if MODE not in {"demo", "public"}:
    raise SystemExit(f"LIFEWITHIN_MODE must be demo or public, got {MODE!r}")

ROOT = Path(__file__).resolve().parent.parent
SEEDS = ROOT / "seeds"
SQL = ROOT / "sql"
DATA = ROOT / "data"
DB_PATH = DATA / "lifewithin.duckdb"
