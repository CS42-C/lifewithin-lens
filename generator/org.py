"""Organisation: employees (current and leavers), reporting lines, seats, cost centres.

Every team draws from its own random stream, so adding a team at the end of
seeds/teams.csv never changes the people already generated (D-013).
"""
import math
from datetime import date, timedelta

from .config import SNAPSHOT, WINDOW_START
from .names import LANGUAGE, make_name
from .rng import stream

OPENING = {
    "head_office": date(2008, 3, 1),
    "logistics": date(2012, 5, 1),
    "services_centre": date(2015, 9, 1),
}
ATTRITION = {"office": 0.11, "warehouse": 0.16, "leadership": 0.05}
LEAVE_REASONS = [
    ("resignation", 0.70),
    ("end_of_fixed_term", 0.14),
    ("mutual_agreement", 0.06),
    ("internal_transfer_group", 0.06),
    ("retirement", 0.04),
]
SPACING = {"office": (1.6, 3.0), "warehouse": (3.5, 4.0)}
SHIFTS = {"office": ["day"], "day": ["day"], "2shift": ["morning", "afternoon"],
          "3shift": ["morning", "afternoon", "night"]}
SHIFT_WEIGHTS = {2: [0.55, 0.45], 3: [0.40, 0.35, 0.25]}
NORTH = {"FR", "BE", "NL", "DE", "PL", "SE"}


# --------------------------------------------------------------------------- helpers

def _date_between(rng, start: date, end: date) -> date:
    return start + timedelta(days=rng.randint(0, max(0, (end - start).days)))


def _weighted(rng, pairs):
    r = rng.random()
    acc = 0.0
    for value, w in pairs:
        acc += w
        if r <= acc:
            return value
    return pairs[-1][0]


def _tenure_years(d_from: date, d_to: date) -> float:
    return max(0.0, (d_to - d_from).days / 365.25)


def _salary(rng, grade_row, tenure, premium):
    lo, hi = int(grade_row["min_annual_eur"]), int(grade_row["max_annual_eur"])
    pos = min(1.0, max(0.0, 0.20 + 0.05 * tenure + rng.gauss(0, 0.12)))
    value = (lo + pos * (hi - lo)) * premium
    value = min(hi, max(lo, value))
    return int(round(value / 50.0) * 50)


def _compose(team, room):
    """Ordered list of role codes for a team. The first is the team lead (or room head)."""
    n = int(team["headcount"])
    track = team["track"]
    if team["is_home_team"] == "1":
        first = room["head_role"]
    elif track == "warehouse":
        first = "WH-SUP"
    else:
        first = "OF-SLEAD" if n >= 10 else "OF-LEAD"
    roles = [first]
    if team["is_home_team"] == "1" and track == "warehouse" and n >= 15:
        # Large home teams: the room head runs the room, a second lead runs the team day to day.
        roles.append("WH-SUP")
    elif team["is_home_team"] == "1" and track == "office" and n >= 10:
        roles.append("OF-SLEAD")
    rest = n - len(roles)
    if track == "leadership":
        roles += [["OF-EXP", "OF-SNR", "OF-ASC"][i % 3] for i in range(rest)]
    elif track == "warehouse":
        shifts = len(SHIFTS[team["shift_pattern"]])
        tl = shifts - 1 if rest >= 6 else 0
        sop = round((rest - tl) * 0.2)
        roles += ["WH-TL"] * tl + ["WH-SOP"] * sop + ["WH-OP"] * (rest - tl - sop)
    else:
        exp = round(rest * 0.08)
        snr = round(rest * 0.25)
        r = rest - exp - snr
        anl = round(r * 0.65)
        roles += ["OF-EXP"] * exp + ["OF-SNR"] * snr + ["OF-ANL"] * anl + ["OF-ASC"] * (r - anl)
    return roles


def _nationality(rng, team, is_lead):
    desk = [c for c in team["desk_countries"].split(";") if c]
    natives = [c for c in desk if c != "PT"]
    if not natives:
        return "PT"
    share = 0.60 if (set(natives) <= NORTH and "PT" not in desk) else 0.35
    if is_lead:
        share /= 2
    return rng.choice(natives) if rng.random() < share else "PT"


def _languages(rng, team, nationality):
    desk = [c for c in team["desk_countries"].split(";") if c and c != "PT"]
    if nationality == "PT":
        langs = ["pt"]
        if team["track"] != "warehouse" or rng.random() < 0.4:
            langs.append("en")
        if desk:
            langs.append(LANGUAGE[rng.choice(desk)])
        elif rng.random() < 0.25:
            langs.append("es")
    else:
        native = rng.choice(["nl", "fr"]) if nationality == "BE" else LANGUAGE[nationality]
        langs = [native, "en"]
        if rng.random() < 0.5:
            langs.append("pt")
    seen = []
    for lang in langs:
        if lang not in seen:
            seen.append(lang)
    return ";".join(seen)


def _title(role_row, room, team, lang):
    pattern = role_row[f"title_pattern_{lang}"]
    if "{room_title}" in pattern:
        return room[f"head_title_{lang}"]
    return pattern.replace("{noun}", team[f"role_noun_{lang}"])


# --------------------------------------------------------------------------- people

def _person(rng, team, room, role_code, roles, grades, shift, history_tag=""):
    role = roles[role_code]
    is_lead = role["is_lead"] == "1"
    nationality = _nationality(rng, team, is_lead)
    first, last, display = make_name(rng, nationality)
    opening = OPENING[room["area"]]
    # People in post at the snapshot who are not replacements or growth hires were already
    # employed before the window opened: anyone joining during FY2025 or FY2026 does so
    # through _rehire (replacement or storyline), so headcount stays close to plan (D-023).
    mean = 1.5 + 0.9 * int(role["level_order"])
    max_years = _tenure_years(opening, SNAPSHOT - timedelta(days=14))
    tenure = min(max_years, 2.05 + rng.expovariate(1 / mean))
    hire = SNAPSHOT - timedelta(days=int(tenure * 365.25))
    hire = min(max(hire, opening), SNAPSHOT - timedelta(days=14))
    premium = 1.0
    if nationality != "PT":
        premium = 1.08
    elif set(team["desk_countries"].split(";")) & NORTH:
        premium = 1.04
    if is_lead or team["track"] == "leadership":
        contract = "permanent"
    elif team["track"] == "warehouse":
        r = rng.random()
        contract = "agency" if r < 0.12 else ("fixed_term" if r < 0.26 else "permanent")
    else:
        contract = "fixed_term" if rng.random() < 0.08 else "permanent"
    fte = 0.8 if (team["track"] == "office" and not is_lead and rng.random() < 0.06) else 1.0
    return {
        "employee_id": None,
        "first_name": first,
        "last_name": last,
        "display_name": display,
        "nationality": nationality,
        "languages": _languages(rng, team, nationality),
        "site_code": room["site_code"],
        "room_code": room["room_code"],
        "team_code": team["team_code"],
        "role_code": role_code,
        "grade": role["grade"],
        "title_en": _title(role, room, team, "en"),
        "title_pt": _title(role, room, team, "pt"),
        "is_room_head": 0,
        "is_team_lead": 0,
        "manager_id": None,
        "reports_off_stage": "",
        "org_level": None,
        "status": "active",
        "hire_date": hire,
        "leave_date": None,
        "leave_reason": "",
        "worker_type": "agency" if contract == "agency" else "employee",
        "contract_type": contract,
        "shift": shift,
        "fte": fte,
        "base_salary_eur": _salary(rng, grades[role["grade"]], _tenure_years(hire, SNAPSHOT), premium),
        "seat_id": None,
        "history_tag": history_tag,
        "_premium": premium,
        "_grade_row": grades[role["grade"]],
    }


def _assign_shifts(rng, team, role_codes):
    pattern = SHIFTS[team["shift_pattern"]]
    if len(pattern) == 1:
        return [pattern[0]] * len(role_codes)
    out = []
    tl_shifts = iter(pattern[1:])
    weights = SHIFT_WEIGHTS[len(pattern)]
    for i, rc in enumerate(role_codes):
        if i == 0:
            out.append(pattern[0])
        elif rc == "WH-TL":
            out.append(next(tl_shifts))
        else:
            out.append(rng.choices(pattern, weights=weights)[0])
    return out


def _rehire(rng, person, hire_date, tag):
    """Turn an active employee into a recent joiner hired on hire_date."""
    person["hire_date"] = hire_date
    person["history_tag"] = tag
    person["base_salary_eur"] = _salary(rng, person["_grade_row"], _tenure_years(hire_date, SNAPSHOT), person["_premium"])


def _leaver_from(rng, replacement, team, room, roles, grades, leave_date, reason, tag):
    leaver = _person(rng, team, room, replacement["role_code"], roles, grades, replacement["shift"], tag)
    opening = OPENING[room["area"]]
    tenure = max(0.25, rng.expovariate(1 / 3.0))
    hire = max(opening, leave_date - timedelta(days=int(tenure * 365.25)))
    leaver.update({
        "status": "leaver",
        "hire_date": hire,
        "leave_date": leave_date,
        "leave_reason": reason,
        "base_salary_eur": _salary(rng, leaver["_grade_row"], _tenure_years(hire, leave_date), leaver["_premium"]),
        "_replaced_by": replacement,
    })
    return leaver


def build_people(rooms, teams, roles, grades, storylines):
    rooms_by = {r["room_code"]: r for r in rooms}
    roles_by = {r["role_code"]: r for r in roles}
    grades_by = {g["grade"]: g for g in grades}
    stories = {s["story_id"] for s in storylines}

    active, members_by_team = [], {}
    for t in teams:
        rng = stream("team", t["team_code"])
        room = rooms_by[t["room_code"]]
        role_codes = _compose(t, room)
        shifts = _assign_shifts(rng, t, role_codes)
        people = [_person(rng, t, room, rc, roles_by, grades_by, sh) for rc, sh in zip(role_codes, shifts)]
        people[0]["is_team_lead"] = 1
        if t["is_home_team"] == "1":
            people[0]["is_room_head"] = 1
        members_by_team[t["team_code"]] = people
        active += people

    for i, p in enumerate(active, start=1):
        p["employee_id"] = f"LW{i:05d}"

    _build_reporting_lines(rooms, teams, members_by_team)
    leavers = _build_history(rooms_by, teams, roles_by, grades_by, members_by_team, stories)
    for i, p in enumerate(leavers, start=1):
        p["employee_id"] = f"LX{i:05d}"
        p["manager_id"] = p.pop("_replaced_by")["manager_id"]
    everyone = active + leavers
    _set_levels(everyone)
    return everyone, members_by_team


def _build_reporting_lines(rooms, teams, members_by_team):
    head_of_room = {}
    for t in teams:
        if t["is_home_team"] == "1":
            head_of_room[t["room_code"]] = members_by_team[t["team_code"]][0]
    for r in rooms:
        head = head_of_room[r["room_code"]]
        if r["reports_to_room"]:
            head["manager_id"] = head_of_room[r["reports_to_room"]]["employee_id"]
        elif r["room_code"] == "MAI-GBS":
            head["reports_off_stage"] = "Group CFO, LifeWithin Group"
    for t in teams:
        people = members_by_team[t["team_code"]]
        lead = people[0]
        if t["is_home_team"] != "1":
            lead["manager_id"] = head_of_room[t["room_code"]]["employee_id"]
        shift_leads = {p["shift"]: p for p in people[1:] if p["role_code"] == "WH-TL"}
        floor_sup = next((p for p in people[1:] if p["role_code"] in ("WH-SUP", "OF-SLEAD")), None)
        for p in people[1:]:
            if p["role_code"] in ("WH-TL", "WH-SUP", "OF-SLEAD"):
                p["manager_id"] = (floor_sup if floor_sup and p is not floor_sup else lead)["employee_id"]
            elif p["shift"] in shift_leads:
                p["manager_id"] = shift_leads[p["shift"]]["employee_id"]
            elif floor_sup:
                p["manager_id"] = floor_sup["employee_id"]
            else:
                p["manager_id"] = lead["employee_id"]


def _build_history(rooms_by, teams, roles_by, grades_by, members_by_team, stories):
    """Leavers over FY2025 and FY2026, each replaced by a current employee who joined later."""
    used = set()
    leavers = []
    team_by = {t["team_code"]: t for t in teams}

    def candidates(team_code, shifts=None):
        return [p for p in members_by_team[team_code][1:]
                if id(p) not in used and p["role_code"] not in ("WH-TL", "WH-SUP", "OF-SLEAD")
                and (shifts is None or p["shift"] in shifts)]

    def replace(rng, team_code, leave_date, hire_date, reason, tag, shifts=None):
        pool = candidates(team_code, shifts)
        if not pool:
            return False
        repl = rng.choice(pool)
        used.add(id(repl))
        t = team_by[team_code]
        room = rooms_by[t["room_code"]]
        leavers.append(_leaver_from(rng, repl, t, room, roles_by, grades_by, leave_date, reason, tag))
        _rehire(rng, repl, hire_date, tag or "replacement")
        return True

    forced = {}
    # S05: commercial vacancies. Leavers in winter, replacements only in the third quarter.
    if "S05" in stories:
        for team_code in ("MAI-COM-HOS", "MAI-COM-LAB"):
            rng = stream("story", "S05", team_code)
            for _ in range(2):
                leave = _date_between(rng, date(2025, 12, 5), date(2026, 2, 20))
                hire = _date_between(rng, date(2026, 7, 1), date(2026, 9, 30))
                if replace(rng, team_code, leave, hire, "resignation", "S05"):
                    forced[team_code] = forced.get(team_code, 0) + 1
    # S14: night and late shift attrition in cold rooms and picking.
    if "S14" in stories:
        for team_code in ("MAT-CLD-CLD", "MAT-PCK-PIC"):
            rng = stream("story", "S14", team_code)
            for _ in range(3):
                leave = _date_between(rng, date(2026, 3, 1), date(2026, 10, 31))
                hire = min(SNAPSHOT - timedelta(days=10), leave + timedelta(days=rng.randint(25, 70)))
                if replace(rng, team_code, leave, hire, "resignation", "S14", shifts={"afternoon", "night"}):
                    forced[team_code] = forced.get(team_code, 0) + 1
    # S00: northern desks hire ahead of the Swedish transition (growth hires, no leaver).
    if "S00" in stories:
        rng = stream("story", "S00")
        north = [t["team_code"] for t in teams if "SE" in t["desk_countries"].split(";")]
        pool = [p for tc in north for p in candidates(tc)]
        for p in rng.sample(pool, min(6, len(pool))):
            used.add(id(p))
            _rehire(rng, p, _date_between(rng, date(2025, 3, 1), date(2025, 6, 30)), "S00")

    # Baseline attrition for every team.
    for t in teams:
        rng = stream("leavers", t["team_code"])
        n = int(t["headcount"])
        expected = n * ATTRITION[t["track"]] * 2 * rng.uniform(0.75, 1.25)
        count = max(0, round(expected) - forced.get(t["team_code"], 0))
        for _ in range(count):
            leave = _date_between(rng, date(2025, 1, 15), SNAPSHOT - timedelta(days=45))
            hire = min(SNAPSHOT - timedelta(days=10), leave + timedelta(days=rng.randint(20, 110)))
            reason = _weighted(rng, LEAVE_REASONS)
            replace(rng, t["team_code"], leave, hire, reason, "")
    return leavers


def _set_levels(people):
    by_id = {p["employee_id"]: p for p in people}
    for p in people:
        level, cur, seen = 0, p, set()
        while cur["manager_id"]:
            if cur["employee_id"] in seen:
                raise SystemExit(f"Reporting cycle at {cur['employee_id']}")
            seen.add(cur["employee_id"])
            cur = by_id[cur["manager_id"]]
            level += 1
        p["org_level"] = level


# --------------------------------------------------------------------------- seats

def build_seats(rooms, teams, members_by_team):
    seats = []
    teams_by_room = {}
    for t in teams:
        teams_by_room.setdefault(t["room_code"], []).append(t)
    for r in rooms:
        dx, dy = SPACING[r["space_type"]]
        x0, y0, w, h = (float(r[k]) for k in ("x", "y", "w", "h"))
        cols = int(math.floor((w - 2) / dx)) + 1
        rows = int(math.floor((h - 2) / dy)) + 1
        positions = [(round(x0 + 1 + c * dx, 2), round(y0 + 1 + k * dy, 2)) for c in range(cols) for k in range(rows)]
        cursor = 0
        for t in teams_by_room.get(r["room_code"], []):
            people = [p for p in members_by_team[t["team_code"]] if p["status"] == "active"]
            by_shift = {}
            for p in people:
                by_shift.setdefault(p["shift"], []).append(p)
            need = math.ceil(max(len(v) for v in by_shift.values()) * 1.1)
            if cursor + need > len(positions):
                raise SystemExit(f"Room {r['room_code']} has no space for team {t['team_code']}")
            team_seats = []
            for i in range(need):
                x, y = positions[cursor + i]
                seat = {
                    "seat_id": f"{r['room_code']}-{cursor + i + 1:03d}",
                    "site_code": r["site_code"],
                    "room_code": r["room_code"],
                    "team_code": t["team_code"],
                    "floor": r["floor"],
                    "x": x,
                    "y": y,
                    "kind": "desk" if r["space_type"] == "office" else "station",
                }
                team_seats.append(seat)
            cursor += need
            seats += team_seats
            for group in by_shift.values():
                group.sort(key=lambda p: (-p["is_room_head"], -p["is_team_lead"], p["employee_id"]))
                for seat, p in zip(team_seats, group):
                    p["seat_id"] = seat["seat_id"]
    return seats


# --------------------------------------------------------------------------- cost centres

def build_cost_centres(entities, sites, rooms, teams):
    out = []
    pt = next(e for e in entities if e["depth"] == "full")
    out.append({"cc_code": f"CC-{pt['entity_code']}", "name_en": pt["legal_name"], "name_pt": pt["legal_name"],
                "cc_level": "entity", "parent_cc": "", "entity_code": pt["entity_code"], "site_code": "",
                "room_code": "", "team_code": "", "delivery_model": ""})
    for s in sites:
        out.append({"cc_code": f"CC-{s['site_code']}", "name_en": s["name_en"], "name_pt": s["name_pt"],
                    "cc_level": "site", "parent_cc": f"CC-{s['entity_code']}", "entity_code": s["entity_code"],
                    "site_code": s["site_code"], "room_code": "", "team_code": "", "delivery_model": ""})
    for r in rooms:
        out.append({"cc_code": f"CC-{r['room_code']}", "name_en": r["name_en"], "name_pt": r["name_pt"],
                    "cc_level": "room", "parent_cc": f"CC-{r['site_code']}", "entity_code": pt["entity_code"],
                    "site_code": r["site_code"], "room_code": r["room_code"], "team_code": "", "delivery_model": ""})
    room_site = {r["room_code"]: r["site_code"] for r in rooms}
    for t in teams:
        out.append({"cc_code": f"CC-{t['team_code']}", "name_en": t["name_en"], "name_pt": t["name_pt"],
                    "cc_level": "team", "parent_cc": f"CC-{t['room_code']}", "entity_code": pt["entity_code"],
                    "site_code": room_site[t["room_code"]], "room_code": t["room_code"], "team_code": t["team_code"],
                    "delivery_model": t["delivery_model"]})
    return out


def employee_rows(people):
    cols = ["employee_id", "first_name", "last_name", "display_name", "nationality", "languages", "site_code",
            "room_code", "team_code", "role_code", "grade", "title_en", "title_pt", "is_room_head", "is_team_lead",
            "manager_id", "reports_off_stage", "org_level", "status", "hire_date", "leave_date", "leave_reason",
            "worker_type", "contract_type", "shift", "fte", "base_salary_eur", "seat_id", "history_tag"]
    rows = []
    for p in people:
        row = {c: p[c] for c in cols}
        for c in ("hire_date", "leave_date"):
            row[c] = row[c].isoformat() if row[c] else ""
        row["manager_id"] = row["manager_id"] or ""
        row["seat_id"] = row["seat_id"] or ""
        rows.append(row)
    return rows
