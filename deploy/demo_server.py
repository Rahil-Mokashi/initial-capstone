"""Public READ-ONLY demo entry point. Not used by the desktop app.

What it does, on every container start:
  1. Builds a brand-new SQLite database from scripts/seed_demo_data.py (made-up data only).
  2. Replaces every seeded password (the seeder prints publicly known defaults) with
     DEMO_PASSWORD, or with a random one printed once to the container log.
  3. Serves the built web UI + API on 0.0.0.0 through a gateway that
       - rejects every write (anything but GET/HEAD/OPTIONS) except sign-in / sign-out,
       - blocks backups, mail and device endpoints,
       - supplies the internal launch secret itself, so browsers never need it.
The existing api/ code is imported unchanged (api/main.py only binds loopback, so it is not used here).
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import secrets
import sys
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MIN_PASSWORD_LENGTH = 12
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
WRITES_ALLOWED = {"/api/auth/login", "/api/auth/logout"}  # sessions only; no business data changes
BLOCKED_PREFIXES = ("/api/backups", "/api/mail", "/api/devices", "/api/system/shutdown")


class RateLimiter:
    """Sliding-window limiter per client key. In-memory, single process (the demo runs one worker)."""

    def __init__(self, limit: int, window_seconds: float = 60.0, clock=time.monotonic):
        self.limit, self.window, self.clock = limit, window_seconds, clock
        self.hits: dict[str, deque] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = self.clock()
        q = self.hits[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if not q:
            self.hits.pop(key, None)
            q = self.hits[key]
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True


def resolve_password(env: dict[str, str] | None = None) -> tuple[str, bool]:
    """Return (password, was_generated). Never a built-in default."""
    env = os.environ if env is None else env
    supplied = env.get("DEMO_PASSWORD", "")
    if supplied:
        if len(supplied) < MIN_PASSWORD_LENGTH:
            raise ValueError(f"DEMO_PASSWORD must be at least {MIN_PASSWORD_LENGTH} characters.")
        return supplied, False
    return secrets.token_urlsafe(15), True


def build_database(password: str) -> list[str]:
    """Seed fake data into a fresh DB (PETROL_PUMP_DB_PATH must already be set) and rotate all passwords.
    Returns the usernames that can sign in."""
    sys.path.insert(0, str(REPO_ROOT))
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import seed_demo_data  # noqa: E402  (scripts/seed_demo_data.py: fake data only)

    from app.core.security import hash_password
    from app.database import connection
    from app.models.user import User

    db_path = Path(connection.DB_PATH)
    for suffix in ("", "-wal", "-shm"):
        Path(str(db_path) + suffix).unlink(missing_ok=True)

    with contextlib.redirect_stdout(io.StringIO()):  # the seeder prints its well-known default logins
        seed_demo_data.main()

    session = connection.SessionLocal()
    try:
        new_hash = hash_password(password)
        users = session.query(User).all()
        for user in users:
            user.password_hash = new_hash
            user.must_change_password = False
            user.failed_attempts = 0
            user.is_locked = False
            user.pin_hash = None
        session.commit()
        return sorted(u.username for u in users)
    finally:
        session.close()


class DemoGateway:
    """ASGI wrapper: read-only policy + the internal headers the sidecar API expects."""

    def __init__(self, app, launch_secret: str, limiter: RateLimiter | None = None, login_limiter: RateLimiter | None = None):
        self.app = app
        self.launch_secret = launch_secret.encode()
        self.limiter = limiter
        self.login_limiter = login_limiter

    @staticmethod
    def _client(scope) -> str:
        # uvicorn (proxy_headers=True) already resolved X-Forwarded-For into scope["client"]
        client = scope.get("client")
        return client[0] if client else "unknown"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path, method = scope["path"], scope["method"]
        if path.startswith("/api"):
            who = self._client(scope)
            if self.login_limiter and path == "/api/auth/login" and not self.login_limiter.allow(who):
                await self._deny(send, 429, "Too many sign-in attempts; try again in a minute.", "demo_rate_limited")
                return
            if self.limiter and not self.limiter.allow(who):
                await self._deny(send, 429, "Too many requests; slow down.", "demo_rate_limited")
                return
            if path.startswith(BLOCKED_PREFIXES) or (method not in SAFE_METHODS and path not in WRITES_ALLOWED):
                await self._deny(send)
                return
            # The API only trusts Host=localhost and a launch secret; this demo is the only caller, so it supplies both.
            drop = {b"host", b"x-launch-secret"}
            headers = [(k, v) for k, v in scope["headers"] if k.lower() not in drop]
            headers += [(b"host", b"localhost"), (b"x-launch-secret", self.launch_secret)]
            scope = {**scope, "headers": headers}
        await self.app(scope, receive, send)

    @staticmethod
    async def _deny(send, status: int = 403, detail: str = "This is a read-only public demo; changes are disabled.", code: str = "demo_read_only") -> None:
        body = json.dumps({"detail": detail, "code": code}).encode()
        await send({"type": "http.response.start", "status": status, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})


def build_app(web_dir: Path | None):
    from api.app import create_app

    launch_secret = secrets.token_urlsafe(32)  # internal only, never sent to a browser
    per_min = int(os.environ.get("DEMO_RATE_LIMIT_PER_MIN", "300"))
    login_per_min = int(os.environ.get("DEMO_LOGIN_LIMIT_PER_MIN", "10"))
    return DemoGateway(create_app(launch_secret, web_dir=web_dir), launch_secret, RateLimiter(per_min), RateLimiter(login_per_min))


def schedule_reset(hours: float, exit_fn=os._exit) -> threading.Timer | None:
    """Scheduled reset: exit after `hours` so the container restart policy (restart: always) re-seeds a pristine DB.
    0 disables it. Sessions are the only thing that changes while running, so this mainly rotates the generated password."""
    if hours <= 0:
        return None
    timer = threading.Timer(hours * 3600, lambda: exit_fn(0))
    timer.daemon = True
    timer.start()
    return timer


def main() -> int:
    os.environ.setdefault("PETROL_PUMP_DB_PATH", "/tmp/pperp-demo.db")
    try:
        password, generated = resolve_password()
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    usernames = build_database(password)
    print("DEMO READY (fake data, read-only). Usernames:", ", ".join(usernames), flush=True)
    if generated:
        print(f"Generated demo password (shown once, same for every user): {password}", flush=True)
    else:
        print("Demo password taken from DEMO_PASSWORD.", flush=True)

    schedule_reset(float(os.environ.get("DEMO_RESET_HOURS", "24")))

    import uvicorn

    web_dir = Path(os.environ.get("PPERP_WEB_DIR", REPO_ROOT / "web" / "dist"))
    app = build_app(web_dir if web_dir.is_dir() else None)
    uvicorn.run(app, host=os.environ.get("DEMO_HOST", "0.0.0.0"), port=int(os.environ.get("PORT", "8000")), log_level="warning", proxy_headers=True, forwarded_allow_ips="*")
    return 0


if __name__ == "__main__":
    sys.exit(main())
