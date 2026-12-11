"""Periods, working days and storyline curves shared by every generator."""
from datetime import date, timedelta

from .config import WINDOW_END, WINDOW_START


def periods():
    out, y, m = [], WINDOW_START.year, WINDOW_START.month
    while date(y, m, 1) <= WINDOW_END:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def month_bounds(period):
    y, m = int(period[:4]), int(period[5:])
    start = date(y, m, 1)
    end = (date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)) - timedelta(days=1)
    return start, end


def period_of(d: date) -> str:
    return f"{d.year}-{d.month:02d}"


def semester_end(semester):
    y, h = int(semester[:4]), semester[-1]
    return date(y, 6, 30) if h == "1" else date(y, 12, 31)


SEMESTERS = ["2025-H1", "2025-H2", "2026-H1", "2026-H2"]


PERIODS = periods()
PERIOD_INDEX = {p: i for i, p in enumerate(PERIODS)}


class Calendar:
    """Working-day lookups built from dim_date rows. Outside the window, weekdays count as working days."""

    def __init__(self, date_rows):
        self.working = sorted(date.fromisoformat(r["date"]) for r in date_rows if int(r["is_working_day"]))
        self.holidays = {date.fromisoformat(r["date"]) for r in date_rows if int(r["is_holiday"])}
        self.by_period = {}
        for d in self.working:
            self.by_period.setdefault(period_of(d), []).append(d)

    def is_working(self, d: date) -> bool:
        return d.weekday() < 5 and d not in self.holidays

    def working_days(self, period):
        return self.by_period[period]

    def count_between(self, start: date, end: date, period: str) -> int:
        return sum(1 for d in self.by_period[period] if start <= d <= end)

    def next_working(self, d: date) -> date:
        while not self.is_working(d):
            d += timedelta(days=1)
        return d

    def add_working_days(self, d: date, n: int) -> date:
        d = self.next_working(d)
        for _ in range(n):
            d = self.next_working(d + timedelta(days=1))
        return d


def story_value(story, period):
    """Storyline value in its own units: baseline, then a ramp to the peak, a plateau, then a ramp to the end value."""
    base, peak, end = float(story["baseline_value"]), float(story["peak_value"]), float(story["end_value"])
    s, pf, pt, e = (PERIOD_INDEX[story[k]] for k in ("start_month", "peak_from", "peak_to", "end_month"))
    i = PERIOD_INDEX[period]
    if i < s:
        return base
    if i < pf:
        return base + (peak - base) * (i - s + 1) / (pf - s + 1)
    if i <= pt:
        return peak
    if i < e:
        return peak + (end - peak) * (i - pt) / (e - pt)
    return end


def story_fraction(story, period):
    """0 at baseline, 1 at the peak, (end - baseline) / (peak - baseline) after the end."""
    base, peak = float(story["baseline_value"]), float(story["peak_value"])
    if peak == base:
        return 0.0
    return (story_value(story, period) - base) / (peak - base)
