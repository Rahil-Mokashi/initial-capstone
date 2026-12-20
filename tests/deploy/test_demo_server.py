"""Tests for deploy/demo_server.py (public read-only demo). No Qt needed."""

import asyncio
import importlib.util
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("demo_server", ROOT / "deploy" / "demo_server.py")
demo_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_server)


def test_password_from_env_is_used():
    assert demo_server.resolve_password({"DEMO_PASSWORD": "a-long-enough-pass"}) == ("a-long-enough-pass", False)


def test_short_password_rejected():
    with pytest.raises(ValueError):
        demo_server.resolve_password({"DEMO_PASSWORD": "short"})


def test_generated_password_is_random_and_not_the_known_defaults():
    first, generated = demo_server.resolve_password({})
    second, _ = demo_server.resolve_password({})
    assert generated and first != second and len(first) >= demo_server.MIN_PASSWORD_LENGTH
    assert first not in ("Admin@123", "Passw0rd!")


def _call(path, method="GET", headers=None, limiter=None, login_limiter=None, client=("1.2.3.4", 1)):
    seen, sent = {}, []

    async def inner(scope, receive, send):
        seen.update(scope)
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "path": path, "method": method, "headers": headers or [], "client": client}
    asyncio.run(demo_server.DemoGateway(inner, "s3cret", limiter, login_limiter)(scope, None, send))
    return sent[0]["status"], seen


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_writes_are_denied(method):
    assert _call("/api/sales", method)[0] == 403


@pytest.mark.parametrize("path", ["/api/auth/login", "/api/auth/logout"])
def test_sign_in_and_out_are_allowed(path):
    assert _call(path, "POST")[0] == 200


@pytest.mark.parametrize("path", ["/api/backups", "/api/backups/restore", "/api/mail/send", "/api/devices", "/api/system/shutdown"])
def test_sensitive_endpoints_blocked_even_for_get(path):
    assert _call(path, "GET")[0] == 403


def test_reads_pass_with_host_and_secret_overridden():
    status, scope = _call("/api/dashboard", "GET", [(b"host", b"demo.example.com"), (b"x-launch-secret", b"attacker")])
    headers = dict(scope["headers"])
    assert status == 200 and headers[b"host"] == b"localhost" and headers[b"x-launch-secret"] == b"s3cret"
    assert [k for k, _ in scope["headers"]].count(b"host") == 1


def test_static_files_untouched():
    status, scope = _call("/index.html", "GET", [(b"host", b"demo.example.com")])
    assert status == 200 and dict(scope["headers"])[b"host"] == b"demo.example.com"


def test_seeded_database_has_rotated_credentials(tmp_path):
    """Run in a subprocess: the DB path is fixed when app.database.connection is first imported."""
    code = textwrap.dedent(
        f"""
        import importlib.util, json
        spec = importlib.util.spec_from_file_location("ds", r"{ROOT / 'deploy' / 'demo_server.py'}")
        ds = importlib.util.module_from_spec(spec); spec.loader.exec_module(ds)
        names = ds.build_database("rotated-demo-pass-1")
        from app.core.security import verify_password
        from app.database import connection
        from app.models.user import User
        s = connection.SessionLocal()
        out = {{"names": names, "old_admin": [], "new_ok": [], "must_change": []}}
        for u in s.query(User).all():
            out["old_admin"].append(verify_password("Admin@123", u.password_hash) or verify_password("Passw0rd!", u.password_hash))
            out["new_ok"].append(verify_password("rotated-demo-pass-1", u.password_hash))
            out["must_change"].append(u.must_change_password)
        print("RESULT" + json.dumps(out))
        """
    )
    env = {**os.environ, "PETROL_PUMP_DB_PATH": str(tmp_path / "demo.db"), "PYTHONPATH": str(ROOT)}
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=tmp_path, timeout=600)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "Admin@123" not in proc.stdout  # the seeder's own banner is suppressed
    result = json.loads(proc.stdout.split("RESULT", 1)[1])
    assert "admin" in result["names"] and len(result["names"]) >= 6
    assert not any(result["old_admin"]) and all(result["new_ok"]) and not any(result["must_change"])


def test_rate_limiter_window():
    now = [0.0]
    rl = demo_server.RateLimiter(2, 60, clock=lambda: now[0])
    assert rl.allow("a") and rl.allow("a") and not rl.allow("a")
    assert rl.allow("b")
    now[0] = 61
    assert rl.allow("a")


def test_gateway_rate_limits_per_client_and_login_separately():
    rl = demo_server.RateLimiter(3, 60)
    login = demo_server.RateLimiter(1, 60)
    codes = [_call("/api/dashboard", limiter=rl)[0] for _ in range(4)]
    assert codes == [200, 200, 200, 429]
    assert _call("/api/dashboard", limiter=rl, client=("9.9.9.9", 1))[0] == 200
    rl2 = demo_server.RateLimiter(100, 60)
    assert _call("/api/auth/login", "POST", limiter=rl2, login_limiter=login)[0] == 200
    assert _call("/api/auth/login", "POST", limiter=rl2, login_limiter=login)[0] == 429


def test_static_files_not_rate_limited():
    rl = demo_server.RateLimiter(0, 60)
    assert _call("/index.html", limiter=rl)[0] == 200


def test_schedule_reset_disabled_and_enabled():
    assert demo_server.schedule_reset(0) is None
    called = []
    timer = demo_server.schedule_reset(0.00001, exit_fn=called.append)
    timer.join(2)
    assert called == [0]
