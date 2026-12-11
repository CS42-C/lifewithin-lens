"""Floor plan of one site: rooms, seats, who sits where, and each person's monthly productivity against the team."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "loaders"))
from lensdata import connect, emit, param, rows  # noqa: E402

site = param("site")
con = connect()
out = {"site": rows(con, "SELECT * FROM dim_site WHERE site_code = ?", [site])[0]}
out["rooms"] = rows(con, "SELECT * FROM dim_room WHERE site_code = ? ORDER BY floor, room_code", [site])
out["teams"] = rows(con, """SELECT t.team_code, t.room_code, t.name_en, t.headcount, t.track, t.shift_pattern FROM dim_team t
                            JOIN dim_room r USING (room_code) WHERE r.site_code = ? ORDER BY t.team_code""", [site])
out["seats"] = rows(con, "SELECT seat_id, room_code, team_code, floor, x, y, kind FROM dim_seat WHERE site_code = ? ORDER BY seat_id", [site])
out["people"] = rows(con, """
    SELECT employee_id, display_name, title_en, team_code, room_code, seat_id, shift, is_team_lead, is_room_head
    FROM dim_employee WHERE site_code = ? AND status = 'active' ORDER BY employee_id""", [site])
pm = rows(con, """
    SELECT p.employee_id, p.period, p.productivity_vs_team_pct FROM vw_person_month p
    JOIN dim_employee e USING (employee_id) WHERE e.site_code = ? AND e.status = 'active'""", [site])
by = {}
for r in pm:
    by.setdefault(r["employee_id"], {})[r["period"]] = r["productivity_vs_team_pct"]
out["vs_team"] = by
emit(out)
