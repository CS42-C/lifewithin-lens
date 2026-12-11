"""Shared helpers for the app's Python data loaders.

Loaders read the DuckDB model built by `python -m generator` and print JSON to stdout.
LIFEWITHIN_MODE decides what leaves the database: public builds never carry individual
evaluations, pay grades, salaries or absence (D-010, D-050).
"""
import json
import math
import os
import sys
from datetime import date, datetime
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data" / "lifewithin.duckdb"
MODE = os.environ.get("LIFEWITHIN_MODE", "public").strip().lower()
PUBLIC = MODE != "demo"


def connect():
    if not DB.exists():
        sys.exit("data/lifewithin.duckdb is missing: run `python -m generator` from the repository root first.")
    return duckdb.connect(str(DB), read_only=True)


def rows(con, sql, params=None):
    cur = con.execute(sql, params or [])
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _clean(v):
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return None
        return round(v, 4)
    if isinstance(v, (date, datetime)):
        return v.isoformat()[:10]
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    return v


def emit(obj):
    # write UTF-8 bytes directly: on Windows the default pipe encoding cannot carry every name
    sys.stdout.buffer.write(json.dumps(_clean(obj), ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def param(name):
    for a in sys.argv[1:]:
        if a.startswith(f"--{name}="):
            return a.split("=", 1)[1]
    sys.exit(f"missing --{name}")
