"""Golden question set. Every ground-truth answer AND every supporting doc id is
COMPUTED from the DB by code (docs.py aggregate functions) - nothing hand-typed.
Only the question *templates* are written by hand. Sampling uses a fixed seed, so
the same DB gives the same set every time.
"""
import random
from dataclasses import asdict, dataclass
from datetime import date

from .docs import FUELS, connect, credit_facts, long_date, month_name, payroll_facts, shift_facts, tank_facts


@dataclass
class Question:
    id: str
    category: str
    question: str
    truth: str          # number as plain "1234.56" or an entity string
    kind: str           # "number" | "entity"
    gold_docs: list[str]

    def to_dict(self):
        return asdict(self)


def _fmt_date(iso: str, style: int) -> str:
    d = date.fromisoformat(iso)
    return [iso, long_date(iso), f"{d.day} {d.strftime('%b %Y')}", f"{d.strftime('%B')} {d.day}, {d.year}"][style % 4]


def _num(x: float) -> str:
    return f"{x:.2f}"


def build_golden(db_path, seed: int = 7) -> list[Question]:
    rng = random.Random(seed)
    con = connect(db_path)
    try:
        shifts, tanks, credit, payroll = shift_facts(con), tank_facts(con), credit_facts(con), payroll_facts(con)
    finally:
        con.close()
    qs: list[Question] = []

    def add(cat, text, truth, kind, gold):
        qs.append(Question(f"q{len(qs) + 1:03d}", cat, text, truth, kind, gold))

    dates = sorted(shifts)
    sold_dates = [d for d in dates if shifts[d]["litres"] > 0]
    recon_dates = [d for d in dates if shifts[d]["recon"]]
    pick = rng.sample(sold_dates, 30)
    style = iter(range(1000))

    def D(iso):
        return _fmt_date(iso, next(style))

    for iso in pick[0:7]:
        f = shifts[iso]
        add("shift_total_litres", f"How many litres of fuel were sold on {D(iso)}?", _num(f["litres"]), "number", [f"shift:{iso}"])
    for iso in pick[7:11]:
        f = shifts[iso]
        add("shift_total_amount", f"What was the total sales amount on {D(iso)}?", _num(f["amount"]), "number", [f"shift:{iso}"])
    for i, iso in enumerate(pick[11:19]):
        ft = FUELS[i % 2]  # Petrol / Diesel (Power never sells in the seed data)
        f = shifts[iso]
        if i % 2 == 0:
            add("shift_fuel_litres", f"How many litres of {ft} were sold on {D(iso)}?", _num(f["fuel"][ft]["litres"]), "number", [f"shift:{iso}"])
        else:
            add("shift_fuel_amount", f"What was the {ft} sales revenue on {D(iso)}?", _num(f["fuel"][ft]["amount"]), "number", [f"shift:{iso}"])
    for i, iso in enumerate(pick[19:23]):
        m = ["cash", "card", "upi", "credit"][i]
        label = {"cash": "cash", "card": "card", "upi": "UPI", "credit": "credit"}[m]
        add("shift_tender", f"How much was sold by {label} on {D(iso)}?", _num(shifts[iso]["tender"][m]), "number", [f"shift:{iso}"])
    for iso in pick[23:26]:
        add("shift_top_fuel", f"Which fuel sold the most litres on {D(iso)}?", shifts[iso]["top_fuel"], "entity", [f"shift:{iso}"])
    for iso in pick[26:28]:
        add("shift_txns", f"How many transactions were there on {D(iso)}?", str(shifts[iso]["txns"]), "number", [f"shift:{iso}"])
    for iso in rng.sample(recon_dates, min(4, len(recon_dates))):
        add("shift_recon", f"What was the reconciliation total variance for the shift on {D(iso)}?",
            _num(shifts[iso]["recon"]["variance"]), "number", [f"shift:{iso}"])

    for code, t in tanks.items():
        add("tank", f"What is the current recorded stock in tank {code}?", _num(t["recorded"]), "number", [f"tank:{code}"])
    for code in sorted(tanks)[:2]:
        add("tank", f"What is the fill level percent of tank {code}?", _num(tanks[code]["fill_pct"]), "number", [f"tank:{code}"])
    low = min(tanks.values(), key=lambda t: (t["recorded"], t["code"]))
    add("tank_entity", "Which tank has the lowest stock?", low["code"], "entity", ["summary:tanks"])

    for name, c in credit.items():
        add("credit", f"What is the outstanding balance of {name}?", _num(c["outstanding"]), "number", [f"credit:{'-'.join(name.lower().split())}"])
    names = sorted(credit)
    add("credit", f"What is the credit limit of {names[0]}?", _num(credit[names[0]]["limit"]), "number", [f"credit:{'-'.join(names[0].lower().split())}"])
    top = max(credit.values(), key=lambda c: (c["outstanding"], c["name"]))
    add("credit_entity", "Which customer has the highest outstanding balance?", top["name"], "entity", ["summary:credit"])

    for ym, p in payroll.items():
        add("payroll_total", f"What was the total net pay for {month_name(ym)}?", _num(p["total_net"]), "number", [f"payroll:{ym}"])
        add("payroll_entity", f"Who had the highest net pay in {month_name(ym)}?", p["top"]["name"], "entity", [f"payroll:{ym}"])
    months = sorted(payroll)
    for i, l in enumerate(rng.sample(payroll[months[0]]["lines"], 3)):
        ym = months[i % 2]
        l = next(x for x in payroll[ym]["lines"] if x["code"] == l["code"])
        add("payroll_line", f"What was the net pay of {l['name']} in {month_name(ym)}?", _num(l["net"]), "number", [f"payroll:{ym}:{l['code']}"])
    for ym in months:
        l = payroll[ym]["lines"][rng.randrange(len(payroll[ym]["lines"]))]
        add("payroll_line", f"How many days was {l['name']} present in {month_name(ym)}?", f"{l['days_present']:g}", "number", [f"payroll:{ym}:{l['code']}"])
    return qs
