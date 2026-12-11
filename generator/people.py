"""People facts: monthly attendance and work by complexity, training, skills and half-year evaluations.

Work is generated from capacity: the minutes a person actually works, times their skill,
ramp-up and the team's efficiency that month, divided by the standard minutes of the work
type. Team volumes therefore follow headcount, absence and storylines, and productivity
(earned minutes over worked minutes) stays meaningful at every level.
"""
import math
from datetime import date, timedelta

from .config import SNAPSHOT
from .rng import stream
from .timeline import PERIODS, PERIOD_INDEX, SEMESTERS, month_bounds, period_of, semester_end, story_fraction

COMPLEXITIES = ("simple", "medium", "complex")
BASE_ERROR = {"simple": 0.020, "medium": 0.045, "complex": 0.090}
VACATION_WEIGHTS = [0.04, 0.05, 0.06, 0.08, 0.06, 0.08, 0.14, 0.28, 0.06, 0.04, 0.03, 0.08]
ABSENCE_BASE = {"office": 0.028, "warehouse": 0.042, "leadership": 0.015}
CAMPAIGN_MONTH = {"TRN-COC": 3, "TRN-GDPR": 5, "TRN-CYB": 10, "TRN-GDP": 2, "TRN-VAT": 1}

# Storyline effects on team efficiency (eff) and error rates (qual), at the storyline's peak.
# The size follows the storyline curve, so recoveries and overshoots carry through.
# S00 is a transition that fully recovers: its effect uses the shape of the curve, not its end value.
RECOVERS = {"S00"}
STORY_EFFECTS = [
    ("S00", None, "eff", -0.08),
    ("S02", ["MAI-MDM-SUP"], "eff", -0.15),
    ("S02", ["MAI-P2P-SOB"], "eff", -0.12),
    ("S02", ["MAI-P2P-APS", "MAI-P2P-APN"], "eff", -0.10),
    ("S02", ["MAI-P2P-APS", "MAI-P2P-APN"], "qual", 0.30),
    ("S06", None, "eff", -0.10),
    ("S09", ["MAI-LEG-TND"], "eff", -0.15),
    ("S09", ["MAI-LEG-CON"], "eff", -0.05),
    ("S10", ["MAI-O2C-ORDS", "MAI-O2C-ORDN"], "eff", -0.20),
    ("S10", ["MAI-O2C-ORDS", "MAI-O2C-ORDN"], "qual", 0.50),
    ("S10", ["MAI-ITS-ERP", "MAI-ITS-SD"], "eff", -0.08),
    ("S12", ["MAT-CLD-CLD"], "eff", -0.15),
    ("S12", ["MAT-CLD-CLD"], "qual", 0.60),
    ("S13", ["MAT-PCK-PIC"], "eff", 0.27),
    ("S13", ["MAT-PCK-PAC"], "eff", 0.10),
]
GO_LIVE_DIP = {("MAT-PCK-PIC", "2026-10"): -0.20, ("MAT-PCK-PAC", "2026-10"): -0.10}


def _shape(story, period):
    """0 before the start, 1 across the peak, back to 0 at the end month."""
    s, pf, pt, e = (PERIOD_INDEX[story[k]] for k in ("start_month", "peak_from", "peak_to", "end_month"))
    i = PERIOD_INDEX[period]
    if i < s or i >= e:
        return 0.0
    if i < pf:
        return (i - s + 1) / (pf - s + 1)
    if i <= pt:
        return 1.0
    return 1 - (i - pt) / (e - pt)


def _clip(x, lo, hi):
    return max(lo, min(hi, x))


def _sround(rng, x):
    """Stochastic rounding keeps totals unbiased for small counts."""
    f = math.floor(x)
    return int(f + (1 if rng.random() < x - f else 0))


# --------------------------------------------------------------------------- team modifiers

def team_modifiers(teams, storylines):
    stories = {s["story_id"]: s for s in storylines}
    eff, qual = {}, {}
    for t in teams:
        rng = stream("team-eff", t["team_code"])
        base = rng.gauss(0.98, 0.035)
        for p in PERIODS:
            eff[(t["team_code"], p)] = base + rng.gauss(0, 0.015)
            qual[(t["team_code"], p)] = 1.0
    for sid, codes, kind, size in STORY_EFFECTS:
        if sid not in stories:
            continue
        story = stories[sid]
        codes = codes or story["team_codes"].split(";")
        for tc in codes:
            for p in PERIODS:
                f = _shape(story, p) if sid in RECOVERS else story_fraction(story, p)
                if kind == "eff":
                    eff[(tc, p)] *= 1 + size * f
                else:
                    qual[(tc, p)] *= 1 + size * f
    for key, dip in GO_LIVE_DIP.items():
        eff[key] *= 1 + dip
    return eff, qual


# --------------------------------------------------------------------------- person profile

def _profile(p, role_level):
    rng = stream("person", p["employee_id"], p["display_name"])
    tenure = max(0.0, (SNAPSHOT - p["hire_date"]).days / 365.25)
    skill = _clip(rng.gauss(1.0, 0.10) + 0.015 * min(tenure, 8), 0.70, 1.35)
    bias = {
        "simple": rng.gauss(0, 0.06) - 0.02 * (role_level - 2),
        "medium": rng.gauss(0, 0.05),
        "complex": rng.gauss(0, 0.06) + 0.03 * (role_level - 2),
    }
    return {
        "skill": skill,
        "bias": bias,
        "err": math.exp(rng.gauss(0, 0.25)),
        "absence": math.exp(rng.gauss(0, 0.5)),
        "rng": rng,
    }


def _mix(work_type, role_level):
    m = {c: float(work_type[f"mix_{c}"]) for c in COMPLEXITIES}
    m["complex"] *= max(0.3, 1 + 0.15 * (role_level - 2))
    m["simple"] *= max(0.3, 1 - 0.08 * (role_level - 2))
    total = sum(m.values())
    return {c: v / total for c, v in m.items()}


def _productive_share(p, track):
    if p["is_room_head"]:
        return 0.25
    if p["is_team_lead"] or p["role_code"] in ("WH-TL", "WH-SUP", "OF-SLEAD"):
        return 0.45
    return 0.88 if track == "warehouse" else 0.82


def _ramp(p, month_end, area):
    months = (month_end - p["hire_date"]).days / 30.44
    ramp_months = 4 if (area == "services_centre" and p["hire_date"] >= date(2026, 2, 1)) else 6
    return min(1.0, 0.55 + 0.45 * max(0.0, months) / ramp_months)


# --------------------------------------------------------------------------- training

def _course_applies(course, p, team, room):
    a_type, a_list = course["audience_type"], course["audience_list"].split(";") if course["audience_list"] else []
    if a_type == "all":
        return True
    if a_type == "track":
        return team["track"] in a_list
    if a_type == "area":
        return room["area"] in a_list
    if a_type == "families":
        return team["family"] in a_list
    if a_type == "leads":
        return bool(p["is_team_lead"] or p["is_room_head"] or p["role_code"] in ("WH-TL", "WH-SUP", "OF-SLEAD"))
    return False


def build_training(people, teams_by, rooms_by, courses, cal):
    rows = []
    start_w, end_w = date(2025, 1, 1), SNAPSHOT
    for p in people:
        team, room = teams_by[p["team_code"]], rooms_by[p["room_code"]]
        rng = stream("training", p["employee_id"])
        last_day = p["leave_date"] or end_w
        first_day = max(p["hire_date"], start_w)
        if first_day > last_day:
            continue
        new_joiner = p["hire_date"] >= start_w
        for c in courses:
            if not _course_applies(c, p, team, room):
                continue
            avail = date.fromisoformat(c["available_from"])
            rec = int(c["recurrence_months"])
            dates = []
            if c["category"] == "mandatory":
                if new_joiner:
                    dates.append(p["hire_date"] + timedelta(days=rng.randint(3, 25)))
                if rec == 12:
                    for y in (2025, 2026):
                        m = CAMPAIGN_MONTH.get(c["course_code"], rng.randint(2, 11))
                        d = date(y, m, rng.randint(1, 26))
                        if not (new_joiner and abs((d - p["hire_date"]).days) < 200):
                            dates.append(d)
                else:
                    anchor = p["hire_date"] + timedelta(days=rng.randint(3, 25))
                    while anchor < start_w:
                        anchor += timedelta(days=30 * rec)
                    if not new_joiner:
                        dates.append(anchor)
            elif rec > 0:
                anchor = p["hire_date"] + timedelta(days=rng.randint(10, 60))
                while anchor < start_w:
                    anchor += timedelta(days=30 * rec)
                dates.append(anchor)
                if anchor + timedelta(days=30 * rec) <= end_w:
                    dates.append(anchor + timedelta(days=30 * rec))
            else:
                if c["course_code"] == "TRN-ERP":
                    if new_joiner:
                        dates.append(p["hire_date"] + timedelta(days=rng.randint(2, 20)))
                elif c["course_code"] == "TRN-ACA":
                    if rng.random() < 0.65:
                        dates.append(max(avail, first_day) + timedelta(days=rng.randint(10, 260)))
                else:
                    for y in (2025, 2026):
                        prob = 0.12
                        if y == 2026 and room["area"] == "services_centre":
                            prob = 0.30  # S15 learning academy
                        if c["category"] == "leadership":
                            prob = 0.25
                        if c["category"] == "language":
                            prob = 0.08
                        if rng.random() < prob:
                            lo = date(2026, 2, 1) if (y == 2026 and prob == 0.30) else date(y, 1, 15)
                            dates.append(_rand_date(rng, lo, date(y, 12, 10)))
            for d in dates:
                d = max(d, avail)
                if not (first_day <= d <= last_day):
                    continue
                d = cal.next_working(d)
                if d > last_day or d > end_w:
                    continue
                hours = max(0.5, round(float(c["hours"]) * rng.gauss(1.0, 0.08) * 2) / 2)
                status = "completed" if rng.random() > 0.04 else "no_show"
                rows.append({
                    "employee_id": p["employee_id"],
                    "course_code": c["course_code"],
                    "session_date": d.isoformat(),
                    "period": period_of(d),
                    "hours": hours if status == "completed" else 0.0,
                    "status": status,
                })
    return rows


def _rand_date(rng, lo, hi):
    return lo + timedelta(days=rng.randint(0, max(0, (hi - lo).days)))


# --------------------------------------------------------------------------- attendance and work

def build_work(people, teams_by, rooms_by, roles_by, work_types_by_family, seasonality, training_rows, cal, eff, qual):
    training_h = {}
    for r in training_rows:
        key = (r["employee_id"], r["period"])
        training_h[key] = training_h.get(key, 0.0) + r["hours"]
    absence_factor = {int(s["month"]): float(s["absence_factor"]) for s in seasonality}
    attendance, work, profiles = [], [], {}
    for p in people:
        team, room = teams_by[p["team_code"]], rooms_by[p["room_code"]]
        level = int(roles_by[p["role_code"]]["level_order"])
        prof = _profile(p, level)
        profiles[p["employee_id"]] = prof
        rng = prof["rng"]
        wt = work_types_by_family[team["family"]]
        mix = _mix(wt, level)
        share = _productive_share(p, team["track"])
        last = p["leave_date"] or SNAPSHOT
        for period in PERIODS:
            m_start, m_end = month_bounds(period)
            if p["hire_date"] > m_end or last < m_start:
                continue
            wd_total = len(cal.working_days(period))
            wd = cal.count_between(max(m_start, p["hire_date"]), min(m_end, last), period)
            if wd == 0:
                continue
            fte = float(p["fte"])
            contracted = wd * 8 * fte
            month = int(period[5:])
            vacation = min(contracted * 0.6, 22 * 8 * fte * VACATION_WEIGHTS[month - 1] * wd / wd_total * rng.uniform(0.6, 1.4))
            rate = ABSENCE_BASE[team["track"]] * absence_factor[month] * prof["absence"]
            if p["shift"] == "night":
                rate *= 1.3
            absence = contracted * min(0.5, rate * rng.uniform(0.5, 1.5))
            if rng.random() < 0.012:
                absence = contracted * rng.uniform(0.4, 1.0)  # long absence episode
            absence = min(absence, contracted - vacation)
            overtime = 0.0
            if team["track"] == "warehouse":
                overtime = contracted * (0.02 + (0.04 if month == 12 else 0.0)) * rng.uniform(0.3, 1.7)
            elif team["family"] in ("R2R_GL", "R2R_REP", "R2R_ICO") and month in (1, 6, 12):
                overtime = contracted * 0.04 * rng.uniform(0.5, 1.5)
            trn = min(training_h.get((p["employee_id"], period), 0.0), max(0.0, contracted - vacation - absence))
            worked = max(0.0, contracted - vacation - absence + overtime)
            productive = max(0.0, (worked - trn) * share)
            attendance.append({
                "employee_id": p["employee_id"], "period": period, "team_code": p["team_code"],
                "working_days": wd, "contracted_h": round(contracted, 1), "vacation_h": round(vacation, 1),
                "absence_h": round(absence, 1), "overtime_h": round(overtime, 1), "training_h": round(trn, 1),
                "worked_h": round(worked, 1), "productive_h": round(productive, 1),
            })
            ramp = _ramp(p, m_end, room["area"])
            e = eff[(p["team_code"], period)]
            q = qual[(p["team_code"], period)]
            for c in COMPLEXITIES:
                minutes = productive * 60 * mix[c]
                if minutes <= 0:
                    continue
                std = float(wt[f"std_min_{c}"])
                speed = prof["skill"] * ramp * e * (1 + prof["bias"][c]) * rng.gauss(1.0, 0.04)
                items = _sround(rng, minutes * speed / std)
                err = BASE_ERROR[c] * prof["err"] * q / (prof["skill"] * ramp) ** 1.5
                rework = min(items, _sround(rng, items * err))
                work.append({
                    "employee_id": p["employee_id"], "period": period, "team_code": p["team_code"],
                    "work_type_code": wt["work_type_code"], "complexity": c, "items": items,
                    "earned_min": round(items * std, 1), "worked_min": round(minutes, 1), "rework_items": rework,
                })
    return attendance, work, profiles


# --------------------------------------------------------------------------- evaluations and skills

def _percentile_rating(pct):
    if pct >= 0.93:
        return 5
    if pct >= 0.71:
        return 4
    if pct >= 0.19:
        return 3
    if pct >= 0.04:
        return 2
    return 1


def build_evaluations(people, rooms_by, work_rows, profiles):
    agg = {}
    for w in work_rows:
        sem = f"{w['period'][:4]}-H{1 if int(w['period'][5:]) <= 6 else 2}"
        a = agg.setdefault((w["employee_id"], sem), {"earned": 0.0, "worked": 0.0, "items": 0, "rework": 0, "complex": 0})
        a["earned"] += w["earned_min"]
        a["worked"] += w["worked_min"]
        a["items"] += w["items"]
        a["rework"] += w["rework_items"]
        if w["complexity"] == "complex":
            a["complex"] += w["items"]
    by_id = {p["employee_id"]: p for p in people}
    rows = []
    for sem in SEMESTERS:
        s_end = semester_end(sem)
        eligible = []
        for p in people:
            last = p["leave_date"] or SNAPSHOT
            if p["hire_date"] > s_end or last < s_end:
                continue
            a = agg.get((p["employee_id"], sem))
            rated = a is not None and a["worked"] > 0 and (s_end - p["hire_date"]).days >= 90
            stats = None
            if rated:
                stats = {
                    "prod": a["earned"] / a["worked"],
                    "ftr": 1 - a["rework"] / a["items"] if a["items"] else 1.0,
                    "cx": a["complex"] / a["items"] if a["items"] else 0.0,
                }
            eligible.append((p, stats))
        # z-scores within team
        by_team = {}
        for p, st in eligible:
            if st:
                by_team.setdefault(p["team_code"], []).append(st)
        norms = {}
        for tc, lst in by_team.items():
            norms[tc] = {}
            for k in ("prod", "ftr", "cx"):
                vals = [s[k] for s in lst]
                mu = sum(vals) / len(vals)
                sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / len(vals)) or 1e-6
                norms[tc][k] = (mu, sd)
        raws = []
        for p, st in eligible:
            if not st:
                continue
            rng = stream("eval", p["employee_id"], sem)
            n = norms[p["team_code"]]
            z = {k: (st[k] - n[k][0]) / n[k][1] for k in ("prod", "ftr", "cx")}
            tenure = (s_end - p["hire_date"]).days / 365.25
            raw = 0.5 * z["prod"] + 0.3 * z["ftr"] + 0.2 * z["cx"] + 0.08 * min(tenure, 6) + rng.gauss(0, 0.6)
            raws.append((p, st, raw, rng))
        groups = {}
        for item in raws:
            groups.setdefault(rooms_by[item[0]["room_code"]]["area"], []).append(item)
        rated_ids = {}
        for area, items in groups.items():
            items.sort(key=lambda t: t[2])
            n = len(items)
            for i, (p, st, raw, rng) in enumerate(items):
                pct = (i + 0.5) / n
                rating = _percentile_rating(pct)
                objectives = round(_clip(3 + 0.8 * raw + rng.gauss(0, 0.25), 1.0, 5.0), 1)
                competencies = round(_clip(3 + 0.6 * raw + rng.gauss(0, 0.35), 1.0, 5.0), 1)
                tenure = (s_end - p["hire_date"]).days / 365.25
                if rating >= 4 and rng.random() < 0.6:
                    potential = "high"
                elif rating <= 2:
                    potential = "low" if rng.random() < 0.6 else "medium"
                else:
                    potential = "medium" if rng.random() < 0.85 else ("high" if tenure < 4 else "low")
                rated_ids[p["employee_id"]] = {
                    "rated": 1, "objectives_score": objectives, "competencies_score": competencies,
                    "overall_rating": rating, "potential": potential, "calibration_group": area,
                    "productivity_index": round(st["prod"] * 100, 1), "ftr_pct": round(st["ftr"] * 100, 2),
                    "complex_share_pct": round(st["cx"] * 100, 1),
                }
        for p, st in eligible:
            base = {"employee_id": p["employee_id"], "semester": sem, "team_code": p["team_code"]}
            base.update(rated_ids.get(p["employee_id"], {
                "rated": 0, "objectives_score": "", "competencies_score": "", "overall_rating": "",
                "potential": "", "calibration_group": rooms_by[p["room_code"]]["area"],
                "productivity_index": "", "ftr_pct": "", "complex_share_pct": "",
            }))
            rows.append(base)
    return rows


def build_skills(people, teams_by, rooms_by, roles_by, skills, training_rows, evaluations):
    trn_cum = {}
    for r in training_rows:
        trn_cum.setdefault(r["employee_id"], []).append((date.fromisoformat(r["session_date"]), r["hours"]))
    rating = {(e["employee_id"], e["semester"]): e["overall_rating"] for e in evaluations if e["rated"] == 1}
    rows = []
    for p in people:
        team, room = teams_by[p["team_code"]], rooms_by[p["room_code"]]
        level_order = int(roles_by[p["role_code"]]["level_order"])
        is_lead = bool(p["is_team_lead"] or p["is_room_head"] or p["role_code"] in ("WH-TL", "WH-SUP", "OF-SLEAD"))
        rng = stream("skills", p["employee_id"])
        base_noise = {s["skill_code"]: rng.gauss(0, 0.45) for s in skills}
        applicable = []
        for s in skills:
            a_type, a_list = s["audience_type"], s["audience_list"].split(";") if s["audience_list"] else []
            ok = (a_type == "all" or (a_type == "track" and team["track"] in a_list)
                  or (a_type == "area" and room["area"] in a_list) or (a_type == "leads" and is_lead))
            if ok:
                applicable.append(s)
        last = p["leave_date"] or SNAPSHOT
        for sem in SEMESTERS:
            s_end = semester_end(sem)
            if p["hire_date"] > s_end or last < s_end:
                continue
            tenure = (s_end - p["hire_date"]).days / 365.25
            hours = sum(h for d, h in trn_cum.get(p["employee_id"], []) if d <= s_end)
            r = rating.get((p["employee_id"], sem))
            for s in applicable:
                code = s["skill_code"]
                if code == "SK-ENG":
                    raw = (2.6 if "en" in p["languages"] else 0.6) + 0.15 * (level_order - 2)
                else:
                    raw = 1.0 + 0.32 * min(tenure, 7) + 0.30 * (level_order - 1) + 0.004 * hours
                    if code == "SK-LEAD":
                        raw -= 0.8
                    if r:
                        raw += 0.15 * (r - 3)
                level = int(_clip(round(raw + base_noise[code]), 1, 4))
                rows.append({"employee_id": p["employee_id"], "semester": sem, "skill_code": code, "level": level})
    # skill levels never fall from one semester to the next
    best = {}
    for row in rows:
        key = (row["employee_id"], row["skill_code"])
        row["level"] = max(row["level"], best.get(key, 0))
        best[key] = row["level"]
    return rows
