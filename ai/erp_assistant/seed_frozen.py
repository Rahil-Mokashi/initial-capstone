"""Seed the demo database with the clock frozen, so the data (and therefore the
documents and golden set) is identical on every run.

scripts/seed_demo_data.py builds history relative to date.today(); we replace the
`date` it uses with a subclass whose today() is fixed. The seeder itself is NOT
modified. Run as a subprocess because the app binds its DB path at import time:

    python -m ai.erp_assistant.seed_frozen /path/to/fake.db
"""
import importlib.util
import os
import sys
from datetime import date
from pathlib import Path

FROZEN_TODAY = date(2026, 12, 1)
REPO_ROOT = Path(__file__).resolve().parents[2]


class _FrozenDate(date):
    @classmethod
    def today(cls):
        return FROZEN_TODAY


def main(db_path: str) -> None:
    os.environ["PETROL_PUMP_DB_PATH"] = str(Path(db_path).resolve())
    sys.path.insert(0, str(REPO_ROOT))
    spec = importlib.util.spec_from_file_location("seed_demo_data", REPO_ROOT / "scripts" / "seed_demo_data.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.date = _FrozenDate
    mod.main()


if __name__ == "__main__":
    main(sys.argv[1])
