"""Turn rows of the FAKE demo DB into text documents with stable ids.

Ids never use DB uuids (they differ per seeding run); they are built from
business keys: shift date, tank code, customer name, payroll month/employee code.
"""
import sqlite3
from dataclasses import dataclass
from datetime import date

FUELS = ["Petrol", "Diesel", "Power"]


@dataclass(frozen=True)
class Doc:
    id: str
    kind: str  # shift | tank | credit | payroll_month | payroll_line | summary
    text: str


def money(x: float) -> str:
    return f"{x:,.2f}"


def long_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


def month_name(ym: str) -> str:
    y, m = ym.split("-")
    return date(int(y), int(m), 1).strftime("%B %Y")


def slug(name: str) -> str:
    return "-".join(name.lower().split())


def connect(db_path) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


# ---- shared aggregate queries (also used by golden.py so truth == doc source) ----

def shift_facts(con) -> dict:
    """{iso_date: facts} for every shift, computed from sales (completed only)."""
    out = {}
    for s in con.execute("select id, shift_date, shift_label, status from shifts where is_deleted=0 order by shift_date"):
        f = {"date": s["shift_date"], "label": s["shift_label"], "status": s["status"]}
        rows = con.execute(
            "select f.fuel_type ft, sum(s.quantity) q, sum(s.amount) a, count(*) n from sales s"
            " join fuels f on f.id=s.fuel_id where s.shift_id=? and s.status='completed' group by f.fuel_type",
            (s["id"],),
        ).fetchall()
        f["fuel"] = {ft: {"litres": 0.0, "amount": 0.0} for ft in FUELS}
        f["txns"] = 0
        for r in rows:
            f["fuel"][r["ft"]] = {"litres": round(r["q"], 2), "amount": round(r["a"], 2)}
            f["txns"] += r["n"]
        f["litres"] = round(sum(v["litres"] for v in f["fuel"].values()), 2)
        f["amount"] = round(sum(v["amount"] for v in f["fuel"].values()), 2)
        f["tender"] = {m: 0.0 for m in ["cash", "card", "upi", "credit"]}
        for r in con.execute(
            "select payment_method m, sum(amount) a from sales where shift_id=? and status='completed' group by 1", (s["id"],)
        ):
            f["tender"][r["m"]] = round(r["a"], 2)
        # top fuel by litres: ties broken by FUELS order; None if nothing sold
        f["top_fuel"] = max(FUELS, key=lambda x: (f["fuel"][x]["litres"], -FUELS.index(x))) if f["litres"] > 0 else None
        rec = con.execute(
            "select r.status st, r.classification cl, sum(l.variance) v from shift_reconciliations r"
            " join shift_reconciliation_lines l on l.shift_reconciliation_id=r.id where r.shift_id=? group by r.id",
            (s["id"],),
        ).fetchone()
        f["recon"] = {"status": rec["st"], "classification": rec["cl"], "variance": round(rec["v"], 2)} if rec else None
        out[s["shift_date"]] = f
    return out


def tank_facts(con) -> dict:
    out = {}
    for t in con.execute(
        "select t.id, t.code, f.fuel_type ft, t.capacity, t.opening_stock, t.current_stock from tanks t"
        " join fuels f on f.id=t.fuel_id where t.is_deleted=0 order by t.code"
    ):
        sold = con.execute(
            "select coalesce(sum(s.quantity),0) from sales s join nozzles n on n.id=s.nozzle_id"
            " where n.tank_id=? and s.status='completed'", (t["id"],),
        ).fetchone()[0]
        expected = round(t["opening_stock"] - sold, 2)
        out[t["code"]] = {
            "code": t["code"], "fuel": t["ft"], "capacity": t["capacity"], "opening": t["opening_stock"],
            "sold": round(sold, 2), "expected": expected, "recorded": round(t["current_stock"], 2),
            "variance": round(t["current_stock"] - expected, 2),
            "fill_pct": round(100 * t["current_stock"] / t["capacity"], 2),
        }
    return out


def credit_facts(con) -> dict:
    out = {}
    for c in con.execute(
        "select c.id, c.name, a.credit_limit, a.payment_due_days from customers c"
        " join credit_accounts a on a.customer_id=c.id where c.is_deleted=0 order by c.name"
    ):
        sales = con.execute(
            "select coalesce(sum(amount),0), count(*) from sales where customer_id=? and payment_method='credit'"
            " and status='completed'", (c["id"],)).fetchone()
        paid = con.execute("select coalesce(sum(amount),0), max(payment_date) from customer_payments where customer_id=?",
                           (c["id"],)).fetchone()
        outstanding = round(sales[0] - paid[0], 2)
        out[c["name"]] = {
            "name": c["name"], "limit": c["credit_limit"], "due_days": c["payment_due_days"],
            "credit_sales": round(sales[0], 2), "credit_txns": sales[1], "paid": round(paid[0], 2),
            "last_payment": paid[1], "outstanding": outstanding,
            "utilisation_pct": round(100 * outstanding / c["credit_limit"], 2),
        }
    return out


def payroll_facts(con) -> dict:
    out = {}
    for r in con.execute("select id, month, status, days_in_month from payroll_runs order by month"):
        lines = con.execute(
            "select e.employee_code code, l.employee_name nm, e.designation d, l.monthly_salary sal, l.days_present dp,"
            " l.gross g, l.advance_deduction adv, l.shortage_deduction sh, l.net n from payroll_lines l"
            " join employees e on e.id=l.employee_id where l.run_id=? order by e.employee_code", (r["id"],)).fetchall()
        ls = [dict(code=x["code"], name=x["nm"], designation=x["d"], salary=x["sal"], days_present=x["dp"],
                   gross=round(x["g"], 2), advance=round(x["adv"], 2), shortage=round(x["sh"], 2), net=round(x["n"], 2))
              for x in lines]
        top = max(ls, key=lambda x: (x["net"], x["code"]))
        out[r["month"]] = {
            "month": r["month"], "status": r["status"], "days": r["days_in_month"], "lines": ls,
            "total_gross": round(sum(x["gross"] for x in ls), 2), "total_net": round(sum(x["net"] for x in ls), 2),
            "total_deductions": round(sum(x["advance"] + x["shortage"] for x in ls), 2),
            "headcount": len(ls), "top": top,
        }
    return out


# ---- document rendering ----

def build_documents(db_path) -> list[Doc]:
    con = connect(db_path)
    try:
        shifts, tanks, credit, payroll = shift_facts(con), tank_facts(con), credit_facts(con), payroll_facts(con)
    finally:
        con.close()
    docs: list[Doc] = []

    for iso, f in shifts.items():
        d = date.fromisoformat(iso)
        lines = [
            f"Daily shift summary for {long_date(iso)} ({iso}), {d.strftime('%A')}. Shift: {f['label']}. Status: {f['status']}.",
            f"Total litres sold: {money(f['litres'])}",
            f"Total sales amount: {money(f['amount'])}",
            f"Number of transactions: {f['txns']}",
        ]
        for ft in FUELS:
            lines.append(f"{ft} litres sold: {money(f['fuel'][ft]['litres'])}")
            lines.append(f"{ft} sales amount: {money(f['fuel'][ft]['amount'])}")
        lines.append(f"Top fuel by litres: {f['top_fuel'] or 'none'}")
        for m, label in [("cash", "Cash"), ("card", "Card"), ("upi", "UPI"), ("credit", "Credit")]:
            lines.append(f"{label} sales amount: {money(f['tender'][m])}")
        if f["recon"]:
            lines.append(f"Reconciliation status: {f['recon']['status']}, classification {f['recon']['classification']}")
            lines.append(f"Reconciliation total variance: {money(f['recon']['variance'])}")
        else:
            lines.append("Reconciliation: not performed")
        docs.append(Doc(f"shift:{iso}", "shift", "\n".join(lines)))

    for code, t in tanks.items():
        docs.append(Doc(f"tank:{code}", "tank", "\n".join([
            f"Tank {code} stock and variance note. Fuel: {t['fuel']}.",
            f"Tank capacity litres: {money(t['capacity'])}",
            f"Opening stock litres: {money(t['opening'])}",
            f"Litres sold from tank: {money(t['sold'])}",
            f"Expected stock litres: {money(t['expected'])}",
            f"Current recorded stock litres: {money(t['recorded'])}",
            f"Stock variance litres: {money(t['variance'])}",
            f"Fill level percent: {money(t['fill_pct'])}",
        ])))
    low = min(tanks.values(), key=lambda t: (t["recorded"], t["code"]))
    high = max(tanks.values(), key=lambda t: (t["recorded"], t["code"]))
    docs.append(Doc("summary:tanks", "summary", "\n".join([
        "Tank stock overview across all tanks.",
        f"Lowest stock tank: {low['code']}",
        f"Highest stock tank: {high['code']}",
        f"Total recorded stock litres: {money(sum(t['recorded'] for t in tanks.values()))}",
        "Tanks: " + "; ".join(f"{t['code']} ({t['fuel']}) {money(t['recorded'])} litres" for t in tanks.values()),
    ])))

    for name, c in credit.items():
        docs.append(Doc(f"credit:{slug(name)}", "credit", "\n".join([
            f"Credit customer balance for {name}.",
            f"Credit limit: {money(c['limit'])}",
            f"Payment due days: {c['due_days']}",
            f"Total credit sales: {money(c['credit_sales'])}",
            f"Payments received: {money(c['paid'])}",
            f"Last payment date: {c['last_payment']}",
            f"Outstanding balance: {money(c['outstanding'])}",
            f"Credit limit utilisation percent: {money(c['utilisation_pct'])}",
        ])))
    top_c = max(credit.values(), key=lambda c: (c["outstanding"], c["name"]))
    docs.append(Doc("summary:credit", "summary", "\n".join([
        "Credit customers overview.",
        f"Highest outstanding customer: {top_c['name']}",
        f"Total outstanding balance: {money(sum(c['outstanding'] for c in credit.values()))}",
        "Customers: " + "; ".join(f"{c['name']} {money(c['outstanding'])}" for c in credit.values()),
    ])))

    for ym, p in payroll.items():
        docs.append(Doc(f"payroll:{ym}", "payroll_month", "\n".join([
            f"Payroll summary for {month_name(ym)} ({ym}). Run status: {p['status']}.",
            f"Employees paid: {p['headcount']}",
            f"Total gross pay: {money(p['total_gross'])}",
            f"Total deductions: {money(p['total_deductions'])}",
            f"Total net pay: {money(p['total_net'])}",
            f"Highest net pay employee: {p['top']['name']}",
        ])))
        for l in p["lines"]:
            docs.append(Doc(f"payroll:{ym}:{l['code']}", "payroll_line", "\n".join([
                f"Payroll line for {l['name']} ({l['code']}, {l['designation']}) in {month_name(ym)} ({ym}).",
                f"Monthly salary: {money(l['salary'])}",
                f"Days present: {l['days_present']:g}",
                f"Gross pay: {money(l['gross'])}",
                f"Advance deduction: {money(l['advance'])}",
                f"Shortage deduction: {money(l['shortage'])}",
                f"Net pay: {money(l['net'])}",
            ])))
    return docs
