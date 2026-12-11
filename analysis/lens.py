"""Shared helpers for the LifeWithin Lens notebooks: database access, mode, formatting and chart style.

Charts follow one system: a fixed categorical order, one hue light to dark for magnitude,
blue and red around a grey midpoint for variances, reserved status colours, thin marks,
recessive grid, and titles that say what the chart shows.
"""
import os
from pathlib import Path

import duckdb
import matplotlib as mpl
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "lifewithin.duckdb"
MODE = os.environ.get("LIFEWITHIN_MODE", "public").strip().lower()

# Categorical slots in fixed order (never cycled), sequential blue, diverging blue/red, status.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
POSITIVE, NEGATIVE, NEUTRAL = "#257de0", "#ec4647", "#bdbdbd"
STATUS = {"green": "#0aac23", "amber": "#fbb315", "red": "#dc3c3d"}
TEXT, TEXT_2, GRID = "#191919", "#666666", "#e6e6e6"


def connect():
    if not DB_PATH.exists():
        raise SystemExit("Run `python -m generator` first: data/lifewithin.duckdb is missing.")
    return duckdb.connect(str(DB_PATH), read_only=True)


_con = None


def q(sql, **params):
    """Run SQL against the model and return a DataFrame. Named parameters use $name."""
    global _con
    if _con is None:
        _con = connect()
    return _con.execute(sql, params).fetchdf() if params else _con.execute(sql).fetchdf()


def style():
    mpl.rcParams.update({
        "figure.figsize": (8.5, 3.6), "figure.dpi": 110, "savefig.dpi": 110, "figure.facecolor": "white",
        "axes.facecolor": "white", "axes.edgecolor": GRID, "axes.labelcolor": TEXT_2, "axes.titlecolor": TEXT,
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 10,
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.prop_cycle": mpl.cycler(color=SERIES), "lines.linewidth": 2.0, "lines.markersize": 6,
        "xtick.color": TEXT_2, "ytick.color": TEXT_2, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
        "font.size": 9.5, "legend.frameon": False, "legend.fontsize": 8.5, "text.color": TEXT,
    })
    pd.set_option("display.max_columns", 30)
    pd.set_option("display.width", 160)


def eur_m(x, decimals=1):
    return f"EUR {x / 1e6:,.{decimals}f}m"


def eur_k(x):
    return f"EUR {x / 1e3:,.0f}k"


def pct(x, decimals=1):
    return f"{x:,.{decimals}f}%"


def month_axis(ax, periods, every=3):
    labels = [p if i % every == 0 else "" for i, p in enumerate(periods)]
    ax.set_xticks(range(len(periods)))
    ax.set_xticklabels(labels)


def end_label(ax, x, y, text, color=TEXT_2, dx=0.3):
    ax.annotate(text, (x, y), xytext=(dx * 10, 0), textcoords="offset points", va="center", fontsize=8.5, color=color)


def caption(fig, text):
    fig.text(0.01, -0.02, text, fontsize=8, color=TEXT_2, ha="left", va="top")


def waterfall(ax, labels, values, start_label, end_label_text):
    """Bridge chart: first and last bars are totals, the rest are deltas coloured by sign."""
    running, bottoms, heights, colors = values[0], [0], [values[0]], [BLUE_RAMP[5]]
    for v in values[1:-1]:
        bottoms.append(running if v >= 0 else running + v)
        heights.append(abs(v))
        colors.append(POSITIVE if v >= 0 else NEGATIVE)
        running += v
    bottoms.append(0)
    heights.append(values[-1])
    colors.append(BLUE_RAMP[5])
    x = range(len(values))
    ax.bar(x, heights, bottom=bottoms, color=colors, width=0.62, edgecolor="white", linewidth=2)
    for i, (b, h, v) in enumerate(zip(bottoms, heights, values)):
        text = f"{v / 1e6:+.1f}" if 0 < i < len(values) - 1 else f"{v / 1e6:.1f}"
        ax.text(i, b + h, text, ha="center", va="bottom", fontsize=8, color=TEXT)
    ax.set_xticks(list(x))
    ax.set_xticklabels([start_label] + labels + [end_label_text], rotation=0, fontsize=7.8, wrap=True)
    ax.set_ylabel("EUR m")
    ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v / 1e6:.0f}"))


def person_label(row, i):
    """Public mode shows names and roles but never ratings or pay (D-010)."""
    return row["display_name"]


def public():
    return MODE == "public"
