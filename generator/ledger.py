"""General ledger of LifeWithin Portugal S.A., derived from the subledgers (D-036).

Every journal is balanced when it is posted. Amounts are in EUR, debit positive.
Journals are kept at period x journal type x account x cost centre.

Flows:
  revenue      sales by month: Dr unbilled revenue (2721) and discounts, Cr sales by category
  invoicing    customer invoices: Dr receivables, Cr unbilled revenue and output VAT
  collections  Dr bank, Cr receivables
  cogs         Dr cost of sales (purchase, duty, inbound freight), Cr inventory
  receipts     Dr inventory (landed), Cr goods received not invoiced (2251) and duty payable (2481)
  payables     supplier invoices: Dr 2251 or expense, Dr input VAT, Cr payables
  payments     Dr payables, Cr bank, early payment discounts and FX differences
  payroll      salaries, accrued allowances, overtime, social security, insurance and their payments
  services     services centre and logistics charges to group entities; internal allocation for PT01
  assets       capex and depreciation from seeds/fixed_assets.csv
  taxes        VAT settlement, customs duty and import VAT, corporate income tax
  treasury     group cash pool sweep and interest
  trueup       year-end correction of services centre charges to cost plus 5% (S08)
"""
from datetime import date, timedelta

from .rng import stream
from .timeline import PERIODS, month_bounds

AR_ACCOUNT = {"PUB": "2111", "PRV": "2112", "ACA": "2112", "EXP": "2113"}
AP_ACCOUNT = {"PT": "2211", "EU": "2212", "US": "2213", "CN": "2213", "GRP": "2214"}
INV_ACCOUNT = {"CON": "3211", "REA": "3212", "INS": "3213"}
SEG_TEAM = {"PUB": "MAI-COM-HOS", "PRV": "MAI-COM-LAB", "ACA": "MAI-COM-ACA", "EXP": "MAI-COM-EXP"}
ENTITY_CC = "CC-PT01"
FIN_CC = "CC-MAI-FIN-CTL"
PAY_RISE_FY2026 = 0.035
SS_EMPLOYER, SS_EMPLOYEE, IRS_RATE, WORK_INSURANCE = 0.2375, 0.11, 0.14, 0.010
TRAINING_COST_PER_HOUR = 38.0
TAX_RATE = 0.225
POOL_RATE = 0.02
CASH_TARGET = 3_000_000
OPENING_CASH = 4_000_000
OPENING_SHARE_CAPITAL = 5_000_000
OPENING_TAX_PAYABLE = 3_200_000
DISPUTING_ENTITIES = ("DE01", "FR01", "NL01")


def cc(team_code):
    return f"CC-{team_code}"


def _next_period(p):
    i = PERIODS.index(p)
    return PERIODS[i + 1] if i + 1 < len(PERIODS) else None


def _period(d):
    return d[:7] if isinstance(d, str) else f"{d.year}-{d.month:02d}"


class Ledger:
    def __init__(self):
        self.lines = {}

    def post(self, period, jtype, lines):
        total = sum(a for _, _, a in lines)
        if abs(total) > 0.005:
            raise SystemExit(f"Unbalanced journal {jtype} {period}: {total:.4f}")
        if period not in PERIODS:
            return
        for account, centre, amount in lines:
            if amount:
                key = (period, jtype, account, centre)
                self.lines[key] = self.lines.get(key, 0.0) + amount

    def balance(self, accounts, upto):
        return sum(a for (p, _, acc, _), a in self.lines.items() if acc in accounts and p <= upto)

    def rows(self):
        out = []
        for (p, j, acc, centre), a in self.lines.items():
            a = round(a, 2)
            if a:
                out.append({"period": p, "journal_type": j, "account_code": acc, "cc_code": centre, "amount_eur": a})
        # rounding to the cent can leave a residue per period: post it explicitly
        residue = {}
        for r in out:
            residue[r["period"]] = residue.get(r["period"], 0.0) + r["amount_eur"]
        for p, v in residue.items():
            v = round(v, 2)
            if v:
                out.append({"period": p, "journal_type": "rounding", "account_code": "7888", "cc_code": ENTITY_CC,
                            "amount_eur": -v})
        out.sort(key=lambda r: (r["period"], r["journal_type"], r["account_code"], r["cc_code"]))
        return out


# --------------------------------------------------------------------------- payroll

def payroll_lines(staff, attendance, cal):
    """Monthly payroll cost per employee (agency workers are paid through the agency supplier)."""
    by_id = {p["employee_id"]: p for p in staff}
    wd_total = {p: len(cal.working_days(p)) for p in PERIODS}
    out = []
    for a in attendance:
        p = by_id[a["employee_id"]]
        if p["worker_type"] == "agency":
            continue
        period = a["period"]
        annual = p["base_salary_eur"] / (1 + PAY_RISE_FY2026) if period < "2026-01" else p["base_salary_eur"]
        presence = a["working_days"] / wd_total[period]
        monthly = annual / 14 * presence
        overtime = a["overtime_h"] * annual / 14 / 173.33 * 1.5
        out.append({
            "employee_id": p["employee_id"], "team_code": a["team_code"], "period": period,
            "salary": monthly, "allowance_accrual": monthly * 2 / 12, "overtime": overtime,
            "annual": annual, "in_post_at_end": p["leave_date"] is None or p["leave_date"] > month_bounds(period)[1],
        })
    return out


# --------------------------------------------------------------------------- main build

def build_ledger(sales, receivables, inventory, payables, shipments, staff, attendance, training, service_rows,
                 logistics_rows, assets, teams, rooms, suppliers, fx, cal):
    led = Ledger()
    sup_by = {s["supplier_code"]: s for s in suppliers}
    teams_by = {t["team_code"]: t for t in teams}
    room_area = {r["room_code"]: r["area"] for r in rooms}
    centre_teams = {t["team_code"] for t in teams if room_area[t["room_code"]] == "services_centre"}

    def ap_account(code):
        return AP_ACCOUNT[sup_by[code]["origin_zone"]]

    # ---------------- revenue, invoicing, collections
    for s in sales:
        acct = {"CON": "7111", "REA": "7112", "INS": "7113"}[s["category_code"][:3]]
        team = cc(SEG_TEAM[s["segment_code"]])
        led.post(s["period"], "revenue", [("2721", ENTITY_CC, s["net_eur"]), ("7181", team, s["gross_eur"] - s["net_eur"]),
                                          (acct, team, -s["gross_eur"])])
        led.post(s["period"], "cogs", [
            ("6111", team, s["purchase_cost_eur"]), ("6112", team, s["duty_eur"]),
            ("6113", team, s["cogs_eur"] - s["purchase_cost_eur"] - s["duty_eur"]),
            (INV_ACCOUNT[s["category_code"][:3]], ENTITY_CC, -s["cogs_eur"])])
    for r in receivables:
        acct = AR_ACCOUNT[r["segment_code"]]
        if r["settlement_tag"] != "opening":
            led.post(_period(r["invoice_date"]), "invoicing",
                     [(acct, ENTITY_CC, r["gross_eur"]), ("2721", ENTITY_CC, -r["net_eur"]),
                      ("2433", ENTITY_CC, -(r["gross_eur"] - r["net_eur"]))])
        if r["paid_date"]:
            led.post(_period(r["paid_date"]), "collections", [("1201", ENTITY_CC, r["gross_eur"]), (acct, ENTITY_CC, -r["gross_eur"])])

    # ---------------- inventory receipts and write-offs
    duty_payable = {}
    for i in inventory:
        acct = INV_ACCOUNT[i["category_code"][:3]]
        led.post(i["period"], "receipts", [
            (acct, ENTITY_CC, i["purchases_eur"]),
            ("2251", ENTITY_CC, -(i["purchases_eur"] - i["duty_component_eur"])),
            ("2481", ENTITY_CC, -i["duty_component_eur"])])
        duty_payable[i["period"]] = duty_payable.get(i["period"], 0.0) + i["duty_component_eur"]
        team = cc("MAT-CLD-CLD") if i["category_code"] in ("REA-IVD", "REA-MOL") else cc("MAT-STO-INV")
        led.post(i["period"], "cogs", [("6521", team, i["write_off_eur"]), (acct, ENTITY_CC, -i["write_off_eur"])])

    # ---------------- payables and payments
    input_vat = {}
    for a in payables:
        acct = ap_account(a["supplier_code"])
        gross = a["amount_eur"] + a["vat_eur"]
        if not a["ap_invoice_id"].startswith("AP2024O"):
            debit = "2251" if a["invoice_type"] in ("goods", "freight_in") else a["account_code"]
            centre = ENTITY_CC if debit == "2251" else cc(a["cost_centre_team"])
            p = _period(a["invoice_date"])
            led.post(p, "payables", [(debit, centre, a["amount_eur"]), ("2432", ENTITY_CC, a["vat_eur"]),
                                     (acct, ENTITY_CC, -gross)])
            input_vat[p] = input_vat.get(p, 0.0) + a["vat_eur"]
        if a["paid_date"]:
            p = _period(a["paid_date"])
            paid_eur = a["amount_eur"]
            if a["currency"] == "USD" and p in fx:
                paid_eur = a["amount_ccy"] / fx[p][0]
            diff = paid_eur - a["amount_eur"]
            lines = [(acct, ENTITY_CC, gross), ("1201", ENTITY_CC, -(paid_eur + a["vat_eur"] - a["discount_taken_eur"])),
                     ("7821", FIN_CC, -a["discount_taken_eur"])]
            lines.append(("6863" if diff > 0 else "7863", FIN_CC, diff))
            led.post(p, "payments", lines)

    # ---------------- customs: import VAT, duty payments
    import_vat = {}
    for s in shipments:
        if s["trade_flow"] == "import" and s["import_vat_eur"]:
            p = _period(s["arrival_date"])
            import_vat[p] = import_vat.get(p, 0.0) + s["import_vat_eur"]
    for p in PERIODS:
        iv = import_vat.get(p, 0.0)
        led.post(p, "taxes", [("2432", ENTITY_CC, iv), ("2481", ENTITY_CC, -iv)])
        input_vat[p] = input_vat.get(p, 0.0) + iv
        nxt = _next_period(p)
        due = duty_payable.get(p, 0.0) + iv
        if nxt:
            led.post(nxt, "taxes", [("2481", ENTITY_CC, due), ("1201", ENTITY_CC, -due)])

    # ---------------- VAT settlement two months later
    output_vat = {}
    for r in receivables:
        if r["settlement_tag"] != "opening":
            p = _period(r["invoice_date"])
            output_vat[p] = output_vat.get(p, 0.0) + r["gross_eur"] - r["net_eur"]
    for i, p in enumerate(PERIODS):
        if i + 2 >= len(PERIODS):
            continue
        out_v, in_v = output_vat.get(p, 0.0), input_vat.get(p, 0.0)
        led.post(PERIODS[i + 2], "taxes", [("2433", ENTITY_CC, out_v), ("2432", ENTITY_CC, -in_v),
                                           ("1201", ENTITY_CC, -(out_v - in_v))])

    # ---------------- payroll
    pay = payroll_lines(staff, attendance, cal)
    statutory_due = {}
    for r in pay:
        p, centre = r["period"], cc(r["team_code"])
        paid_gross = r["salary"] + r["overtime"]
        gross_cost = paid_gross + r["allowance_accrual"]
        ss_er = gross_cost * SS_EMPLOYER
        ins = gross_cost * WORK_INSURANCE
        lines = [("6321", centre, r["salary"]), ("6322", centre, r["allowance_accrual"]), ("6323", centre, r["overtime"]),
                 ("6351", centre, ss_er), ("6361", centre, ins),
                 ("2722", ENTITY_CC, -r["allowance_accrual"]), ("1201", ENTITY_CC, -ins),
                 ("2311", ENTITY_CC, -paid_gross * (1 - SS_EMPLOYEE - IRS_RATE)),
                 ("2421", ENTITY_CC, -paid_gross * IRS_RATE), ("2451", ENTITY_CC, -(paid_gross * SS_EMPLOYEE + ss_er))]
        payout = 0.0
        if p[5:] in ("06", "11") and r["in_post_at_end"]:
            payout = r["annual"] / 14
            lines += [("2722", ENTITY_CC, payout), ("2311", ENTITY_CC, -payout * (1 - SS_EMPLOYEE - IRS_RATE)),
                      ("2421", ENTITY_CC, -payout * IRS_RATE), ("2451", ENTITY_CC, -payout * SS_EMPLOYEE)]
        net = (paid_gross + payout) * (1 - SS_EMPLOYEE - IRS_RATE)
        lines += [("2311", ENTITY_CC, net), ("1201", ENTITY_CC, -net)]
        led.post(p, "payroll", lines)
        sd = statutory_due.setdefault(p, [0.0, 0.0])
        sd[0] += (paid_gross + payout) * IRS_RATE
        sd[1] += (paid_gross + payout) * SS_EMPLOYEE + ss_er
    for p in PERIODS:
        nxt = _next_period(p)
        if nxt and p in statutory_due:
            irs, ss = statutory_due[p]
            led.post(nxt, "payroll", [("2421", ENTITY_CC, irs), ("2451", ENTITY_CC, ss), ("1201", ENTITY_CC, -(irs + ss))])
    team_of = {p["employee_id"]: p["team_code"] for p in staff}
    for t in training:
        cost = t["hours"] * TRAINING_COST_PER_HOUR
        led.post(t["period"], "payroll", [("6381", cc(team_of[t["employee_id"]]), cost), ("1201", ENTITY_CC, -cost)])

    consumers = [t for t in teams if t["team_code"] not in centre_teams]
    weight = sum(int(t["headcount"]) for t in consumers)
    return led, pay, centre_teams, consumers, weight


def finish_ledger(led, pay, centre_teams, consumers, weight, service_rows, logistics_rows, services, assets, staff,
                  opening_ar, opening_ap, inventory, suppliers):
    team_of_service = {s["service_code"]: s["team_code"] for s in services}
    ic_by_period = {}
    for r in service_rows:
        p, provider = r["period"], cc(team_of_service[r["service_code"]])
        if r["internal"]:
            lines = [("9102", provider, -r["charge_eur"])]
            for t in consumers:
                lines.append(("9101", cc(t["team_code"]), r["charge_eur"] * int(t["headcount"]) / weight))
            led.post(p, "services", lines)
        else:
            led.post(p, "services", [("2114", ENTITY_CC, r["charge_eur"]), ("7211", provider, -r["charge_eur"])])
            ic_by_period[p] = ic_by_period.get(p, 0.0) + r["charge_eur"]
    for r in logistics_rows:
        led.post(r["period"], "services", [("2114", ENTITY_CC, r["charge_eur"]), ("7212", cc_for_logistics(r), -r["charge_eur"])])
        ic_by_period[r["period"]] = ic_by_period.get(r["period"], 0.0) + r["charge_eur"]
    for p, v in ic_by_period.items():
        nxt = _next_period(p)
        if nxt:
            led.post(nxt, "services", [("1201", ENTITY_CC, v), ("2114", ENTITY_CC, -v)])

    # ---------------- fixed assets
    window_start = date(2025, 1, 1)
    open_cost, open_dep = {}, 0.0
    for a in assets:
        acq = date.fromisoformat(a["acquisition_date"])
        cost, life = float(a["cost_eur"]), int(a["useful_life_months"])
        monthly = cost / life
        dep_acct = "6431" if a["account_code"] == "4421" else "6421"
        start = (acq.replace(day=1) + timedelta(days=32)).replace(day=1)  # depreciation starts the month after
        if acq < window_start:
            open_cost[a["account_code"]] = open_cost.get(a["account_code"], 0.0) + cost
            months_before = max(0, (window_start.year - start.year) * 12 + window_start.month - start.month)
            open_dep += min(life, months_before) * monthly
        else:
            led.post(_period(a["acquisition_date"]), "assets", [(a["account_code"], ENTITY_CC, cost), ("1201", ENTITY_CC, -cost)])
        for p in PERIODS:
            y, m = int(p[:4]), int(p[5:])
            idx = (y - start.year) * 12 + m - start.month
            if 0 <= idx < life:
                led.post(p, "assets", [(dep_acct, cc(a["cost_centre_team"]), monthly), ("4381", ENTITY_CC, -monthly)])

    # ---------------- opening balances at 1 January 2025
    sup_by = {s["supplier_code"]: s for s in suppliers}
    lines = [("1201", ENTITY_CC, OPENING_CASH)]
    for r in opening_ar:
        lines.append((AR_ACCOUNT[r["segment_code"]], ENTITY_CC, r["gross_eur"]))
    for a in opening_ap:
        lines.append((AP_ACCOUNT[sup_by[a["supplier_code"]]["origin_zone"]], ENTITY_CC, -(a["amount_eur"] + a["vat_eur"])))
    for i in inventory:
        if i["period"] == PERIODS[0]:
            lines.append((INV_ACCOUNT[i["category_code"][:3]], ENTITY_CC, i["opening_eur"]))
    for acct, v in open_cost.items():
        lines.append((acct, ENTITY_CC, v))
    lines.append(("4381", ENTITY_CC, -open_dep))
    jan = [r for r in pay if r["period"] == PERIODS[0]]
    dec_irs = sum((r["salary"] + r["overtime"]) * IRS_RATE for r in jan)
    dec_ss = sum((r["salary"] + r["overtime"] + r["allowance_accrual"]) * SS_EMPLOYER + (r["salary"] + r["overtime"]) * SS_EMPLOYEE for r in jan)
    lines += [("2421", ENTITY_CC, -dec_irs), ("2451", ENTITY_CC, -dec_ss), ("2411", ENTITY_CC, -OPENING_TAX_PAYABLE),
              ("51", ENTITY_CC, -OPENING_SHARE_CAPITAL)]
    lines.append(("56", ENTITY_CC, -sum(a for _, _, a in lines)))
    led.post(PERIODS[0], "opening", lines)
    led.post(PERIODS[0], "payroll", [("2421", ENTITY_CC, dec_irs), ("2451", ENTITY_CC, dec_ss), ("1201", ENTITY_CC, -(dec_irs + dec_ss))])
    led.post("2025-05", "taxes", [("2411", ENTITY_CC, OPENING_TAX_PAYABLE), ("1201", ENTITY_CC, -OPENING_TAX_PAYABLE)])


def cc_for_logistics(r):
    return cc({"SVC-LOG-01": "MAT-INB-RCV", "SVC-LOG-02": "MAT-STO-PUT", "SVC-LOG-03": "MAT-PCK-PIC",
               "SVC-LOG-04": "MAT-PCK-PAC", "SVC-LOG-05": "MAT-DSP-DSP"}[r["service_code"]])


# --------------------------------------------------------------------------- year end and treasury

def _pl_sum(led, period=None, year=None, centres=None, prefix=("6", "7")):
    total = 0.0
    for (p, j, acc, centre), a in led.lines.items():
        if period and p != period:
            continue
        if year and not p.startswith(year):
            continue
        if centres is not None and centre not in centres:
            continue
        if acc.startswith(prefix):
            total += a
    return total


def centre_cost(led, year, centre_teams):
    """Services centre cost for the year-end correction: its own cost centres plus its share of Maia site costs."""
    direct = _pl_sum(led, year=year, centres={cc(t) for t in centre_teams}, prefix=("6",))
    fac = cc("MAI-FAC-WPL")
    share = {"6261": 1.0, "6241": 1 / 3, "6223": 0.5, "6267": 0.5}
    site = sum(a * share[acc] for (p, j, acc, centre), a in led.lines.items()
               if p.startswith(year) and centre == fac and acc in share)
    return direct + 0.85 * site


def close_books(led, service_rows, centre_teams):
    trueups = []
    for year in ("2025", "2026"):
        ext = {}
        internal = 0.0
        for r in service_rows:
            if r["period"].startswith(year):
                if r["internal"]:
                    internal += r["charge_eur"]
                else:
                    ext[r["entity_code"]] = ext.get(r["entity_code"], 0.0) + r["charge_eur"]
        ext_total = sum(ext.values())
        cost = centre_cost(led, year, centre_teams)
        ext_share = ext_total / (ext_total + internal)
        target = cost * ext_share * 1.05
        correction = target - ext_total
        booked_total = 0.0
        for e, v in sorted(ext.items()):
            part = correction * v / ext_total
            disputed = int(year == "2026" and correction > 0 and e in DISPUTING_ENTITIES)
            booked = 0.0 if disputed else part
            booked_total += booked
            trueups.append({
                "fiscal_year": int(year), "entity_code": e, "charges_at_catalogue_eur": round(v, 2),
                "share_of_charges_pct": round(100 * v / ext_total, 2), "centre_cost_eur": round(cost, 2),
                "external_share_pct": round(100 * ext_share, 2), "target_cost_plus_eur": round(target * v / ext_total, 2),
                "correction_eur": round(part, 2), "disputed": disputed, "booked_eur": round(booked, 2),
                "status": "disputed" if disputed else ("settled" if year == "2025" else "booked"),
            })
        led.post(f"{year}-12", "trueup", [("2114", ENTITY_CC, booked_total), ("7211", cc("MAI-GBS-LDR"), -booked_total)])
        if year == "2025":
            led.post("2026-01", "trueup", [("1201", ENTITY_CC, booked_total), ("2114", ENTITY_CC, -booked_total)])

    fy_tax = {}
    for i, p in enumerate(PERIODS):
        if i > 0:
            pool = led.balance({"2781"}, PERIODS[i - 1])
            interest = pool * POOL_RATE / 12
            if interest >= 0:
                led.post(p, "treasury", [("2781", ENTITY_CC, interest), ("7911", FIN_CC, -interest)])
            else:
                led.post(p, "treasury", [("6911", FIN_CC, -interest), ("2781", ENTITY_CC, interest)])
        ebt = -_pl_sum(led, period=p, prefix=("6", "7"))
        tax = TAX_RATE * ebt
        led.post(p, "taxes", [("8121", FIN_CC, tax), ("2411", ENTITY_CC, -tax)])
        fy_tax[p[:4]] = fy_tax.get(p[:4], 0.0) + tax
        if p == "2026-05":
            led.post(p, "taxes", [("2411", ENTITY_CC, fy_tax["2025"]), ("1201", ENTITY_CC, -fy_tax["2025"])])
        if p == "2026-05":  # dividend to the parent: 80% of the FY2025 net income, paid from the cash pool
            ni = -_pl_sum(led, year="2025", prefix=("6", "7", "8"))
            led.post(p, "equity", [("56", ENTITY_CC, 0.8 * ni), ("2781", ENTITY_CC, -0.8 * ni)])
        if p == "2025-05":
            fy24 = OPENING_TAX_PAYABLE / TAX_RATE * (1 - TAX_RATE)
            led.post(p, "equity", [("56", ENTITY_CC, 0.8 * fy24), ("2781", ENTITY_CC, -0.8 * fy24)])
        bank = led.balance({"1201"}, p)
        sweep = bank - CASH_TARGET
        led.post(p, "treasury", [("2781", ENTITY_CC, sweep), ("1201", ENTITY_CC, -sweep)])
    return trueups
