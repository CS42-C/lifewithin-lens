"""Calendar with Portuguese national public holidays (municipal holidays excluded, D-008)."""
from datetime import date, timedelta

from .config import WINDOW_START, WINDOW_END


def easter(year: int) -> date:
    # Anonymous Gregorian algorithm
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def holidays(year: int) -> dict:
    e = easter(year)
    return {
        date(year, 1, 1): "Ano Novo",
        e - timedelta(days=2): "Sexta-feira Santa",
        e: "Páscoa",
        date(year, 4, 25): "Dia da Liberdade",
        date(year, 5, 1): "Dia do Trabalhador",
        e + timedelta(days=60): "Corpo de Deus",
        date(year, 6, 10): "Dia de Portugal",
        date(year, 8, 15): "Assunção de Nossa Senhora",
        date(year, 10, 5): "Implantação da República",
        date(year, 11, 1): "Dia de Todos-os-Santos",
        date(year, 12, 1): "Restauração da Independência",
        date(year, 12, 8): "Imaculada Conceição",
        date(year, 12, 25): "Natal",
    }


def build_dates() -> list[dict]:
    hol = {}
    for y in range(WINDOW_START.year, WINDOW_END.year + 1):
        hol.update(holidays(y))
    rows = []
    d = WINDOW_START
    while d <= WINDOW_END:
        is_weekend = d.weekday() >= 5
        is_hol = d in hol
        rows.append({
            "date": d.isoformat(),
            "year": d.year,
            "quarter": (d.month - 1) // 3 + 1,
            "month": d.month,
            "period": f"{d.year}-{d.month:02d}",
            "semester": f"{d.year}-H{1 if d.month <= 6 else 2}",
            "iso_week": d.isocalendar()[1],
            "weekday": d.isoweekday(),
            "is_weekend": int(is_weekend),
            "is_holiday": int(is_hol),
            "holiday_name": hol.get(d, ""),
            "is_working_day": int(not is_weekend and not is_hol),
        })
        d += timedelta(days=1)
    # working day of month, and number of working days in the month
    by_period = {}
    for r in rows:
        by_period.setdefault(r["period"], []).append(r)
    for days in by_period.values():
        n = 0
        for r in days:
            if r["is_working_day"]:
                n += 1
                r["working_day_of_month"] = n
            else:
                r["working_day_of_month"] = ""
        for r in days:
            r["working_days_in_month"] = n
    return rows
