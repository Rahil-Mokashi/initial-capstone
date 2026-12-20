"""Create the fake demo SQLite DB (deterministic) via the repo's own seeder."""
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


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
    return db_path
