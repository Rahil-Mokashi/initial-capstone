"""Create the FAKE demo SQLite DB (deterministic) via the repo's own seeder.

Step 1: scripts/seed_demo_data.py runs with a frozen clock (see seed_frozen.py).
Step 2: that seeder creates no payroll, so `add_fake_payroll` inserts two fake
        payroll runs (2026-10, 2026-11) with a fixed RNG seed. Everything here is
        invented demo data; nothing is read from a real pump.
"""
import random
import sqlite3
import subprocess
import sys
import uuid
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PAYROLL_MONTHS = [("2026-10", 31), ("2026-11", 30)]
SALARY_BY_DESIGNATION = {"Manager": 45000, "Accountant": 38000, "Shift Supervisor": 28000}
DEFAULT_SALARY = 18000


def _q(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def add_fake_payroll(db_path: Path, seed: int = 20261201) -> None:
    rng = random.Random(seed)
    con = sqlite3.connect(db_path)
    try:
        admin = con.execute("select id from users where username='admin'").fetchone()[0]
        emps = con.execute(
            "select id, first_name, last_name, designation from employees where is_deleted=0 order by employee_code"
        ).fetchall()
        now = "2026-12-01 09:00:00.000000"
        for month, dim in PAYROLL_MONTHS:
            run_id = str(uuid.UUID(int=rng.getrandbits(128)))
            con.execute(
                "insert into payroll_runs (id, month, status, days_in_month, leave_paid, holiday_paid,"
                " prepared_by_id, prepared_at, approved_by_id, approved_at, paid_at)"
                " values (?,?,?,?,?,?,?,?,?,?,?)",
                (run_id, month, "paid", dim, "off", "off", admin, now, admin, now, now),
            )
            for eid, fn, ln, desig in emps:
                salary = _q(SALARY_BY_DESIGNATION.get(desig, DEFAULT_SALARY))
                present = Decimal(rng.randint(2 * (dim - 6), 2 * dim)) / 2  # 0.5-day steps
                paid_days = present
                gross = _q(salary * paid_days / dim)
                adv = _q(rng.choice([0, 0, 500, 1000, 2000]))
                short = _q(rng.choice([0, 0, 0, 150, 300]))
                other = _q(0)
                net = float(gross) - float(adv) - float(short) - float(other)  # same float order SQLite's CHECK uses
                con.execute(
                    "insert into payroll_lines (id, run_id, employee_id, employee_name, monthly_salary,"
                    " days_in_month, days_present, paid_days, gross, advance_deduction, shortage_deduction,"
                    " other_deduction, other_note, net) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (str(uuid.UUID(int=rng.getrandbits(128))), run_id, eid, f"{fn} {ln}", float(salary), dim,
                     float(present), float(paid_days), float(gross), float(adv), float(short), float(other),
                     None, net),
                )
        con.commit()
    finally:
        con.close()


def build_demo_db(db_path: str | Path) -> Path:
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [sys.executable, "-m", "ai.erp_assistant.seed_frozen", str(db_path)],
        cwd=REPO_ROOT, capture_output=True, text=True,
    )
    if proc.returncode != 0 or not db_path.exists():
        raise RuntimeError(f"seeding failed:\n{proc.stdout[-1500:]}\n{proc.stderr[-1500:]}")
    add_fake_payroll(db_path)
    return db_path
