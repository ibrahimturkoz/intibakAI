from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from fastapi import FastAPI
from intibak_api.auth import totp
from intibak_api.auth.deps import ACCESS_COOKIE, REFRESH_COOKIE
from intibak_api.auth.mailer import OutboxMailer
from intibak_api.auth.service import ClientInfo
from intibak_api.models.entities import AuditLog
from sqlalchemy import select

from auth_helpers import (
    TEST_PASSWORD,
    bearer_for,
    client_for,
    create_user,
    make_local_app,
    service_of,
)

OTHER_DEVICE = ClientInfo(ip="203.0.113.9", user_agent="OtherBrowser/1.0")


def _outbox(app: FastAPI) -> OutboxMailer:
    mailer = service_of(app).mailer
    assert isinstance(mailer, OutboxMailer)
    return mailer


def _last_token(app: FastAPI) -> str:
    return parse_qs(urlparse(_outbox(app).sent[-1].body).query)["token"][0]


def _audit_actions(app: FastAPI) -> list[str]:
    with app.state.session_factory() as db:
        return list(db.scalars(select(AuditLog.action)).all())


def test_register_verify_login_refresh_logout(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    client = client_for(app)

    bad_domain = client.post(
        "/auth/register", json={"email": "x@gmail.com", "password": TEST_PASSWORD}
    )
    assert bad_domain.status_code == 422
    weak = client.post("/auth/register", json={"email": "a@ogr.bartin.edu.tr", "password": "x"})
    assert weak.status_code == 422

    email = "ayse@ogr.bartin.edu.tr"
    assert (
        client.post("/auth/register", json={"email": email, "password": TEST_PASSWORD}).status_code
        == 202
    )
    login_body = {"email": email, "password": TEST_PASSWORD}
    assert client.post("/auth/login", json=login_body).status_code == 403

    token = _last_token(app)
    assert client.post("/auth/verify-email", json={"token": token}).status_code == 200
    assert client.post("/auth/verify-email", json={"token": token}).status_code == 400

    login = client.post("/auth/login", json=login_body)
    assert login.status_code == 200
    set_cookie = login.headers.get_list("set-cookie")
    assert all("HttpOnly" in c and "Secure" in c and "SameSite=strict" in c for c in set_cookie)
    assert client.get("/auth/me").json()["role"] == "student"

    old_refresh = client.cookies.get(REFRESH_COOKIE)
    assert client.post("/auth/refresh").status_code == 200
    assert client.cookies.get(REFRESH_COOKIE) != old_refresh
    assert client.get("/auth/me").status_code == 200

    replay = client_for(app).post(
        "/auth/refresh", headers={"Cookie": f"{REFRESH_COOKIE}={old_refresh}"}
    )
    assert replay.status_code == 401
    assert client.get("/auth/me").status_code == 401

    second = client_for(app)
    assert second.post("/auth/login", json=login_body).status_code == 200
    assert second.post("/auth/logout").status_code == 204
    access = second.cookies.get(ACCESS_COOKIE)
    assert access is None or second.get("/auth/me").status_code == 401

    actions = _audit_actions(app)
    for expected in (
        "auth.register",
        "auth.login_unverified",
        "auth.email_verified",
        "auth.login_success",
        "auth.refresh",
        "auth.refresh_reuse",
        "auth.logout",
    ):
        assert expected in actions


def test_staff_login_requires_totp(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    client = client_for(app)
    create_user(app, "hoca@bartin.edu.tr", "commission_member")

    login = client.post(
        "/auth/login", json={"email": "hoca@bartin.edu.tr", "password": TEST_PASSWORD}
    )
    assert login.status_code == 200
    body = login.json()
    assert body["status"] == "mfa_required" and body["setup_required"] is True
    assert ACCESS_COOKIE not in client.cookies

    challenge = body["challenge_token"]
    setup = client.post("/auth/mfa/totp/setup", json={"challenge_token": challenge}).json()
    wrong = client.post(
        "/auth/mfa/totp/verify", json={"challenge_token": challenge, "code": "000000"}
    )
    assert wrong.status_code == 401

    code = totp.code_at_step(setup["secret"], totp.step_for(datetime.now(UTC)))
    ok = client.post("/auth/mfa/totp/verify", json={"challenge_token": challenge, "code": code})
    assert ok.status_code == 200
    assert client.get("/auth/me").json()["role"] == "commission_member"
    reused = client.post("/auth/mfa/totp/verify", json={"challenge_token": challenge, "code": code})
    assert reused.status_code == 400
    assert "auth.mfa_enabled" in _audit_actions(app)


def test_staff_session_without_mfa_is_rejected(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    user_id = create_user(app, "admin@bartin.edu.tr", "system_admin")
    headers = bearer_for(app, user_id, mfa_verified=False)
    assert client_for(app).get("/auth/me", headers=headers).status_code == 401


def test_brute_force_is_throttled_per_account(tmp_path: Path) -> None:
    app = make_local_app(tmp_path, login_max_attempts_per_account=3)
    client = client_for(app)
    create_user(app, "ogr@ogr.bartin.edu.tr", "student")
    bad = {"email": "ogr@ogr.bartin.edu.tr", "password": "Wrong-Password-000"}
    assert [client.post("/auth/login", json=bad).status_code for _ in range(3)] == [401] * 3
    blocked = client.post(
        "/auth/login", json={"email": "ogr@ogr.bartin.edu.tr", "password": TEST_PASSWORD}
    )
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"]
    unknown = client.post(
        "/auth/login", json={"email": "nobody@bartin.edu.tr", "password": TEST_PASSWORD}
    )
    assert unknown.status_code == 401
    assert unknown.json()["detail"] == "Invalid email or password"
    assert "auth.login_throttled" in _audit_actions(app)


def test_captcha_required_when_configured(tmp_path: Path) -> None:
    app = make_local_app(tmp_path, captcha_provider="turnstile", captcha_secret_key="test")
    response = client_for(app).post(
        "/auth/login", json={"email": "a@bartin.edu.tr", "password": TEST_PASSWORD}
    )
    assert response.status_code == 400


def test_password_reset_is_single_use_and_revokes_sessions(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    client = client_for(app)
    user_id = create_user(app, "reset@ogr.bartin.edu.tr", "student")
    headers = bearer_for(app, user_id)

    assert (
        client.post("/auth/password/forgot", json={"email": "unknown@bartin.edu.tr"}).status_code
        == 202
    )
    assert _outbox(app).sent == []
    client.post("/auth/password/forgot", json={"email": "reset@ogr.bartin.edu.tr"})
    first = _last_token(app)
    client.post("/auth/password/forgot", json={"email": "reset@ogr.bartin.edu.tr"})
    token = _last_token(app)

    new_password = "Another-Strong-Pass-77"
    stale = client.post("/auth/password/reset", json={"token": first, "new_password": new_password})
    assert stale.status_code == 400
    weak = client.post("/auth/password/reset", json={"token": token, "new_password": "short"})
    assert weak.status_code == 422
    body = {"token": token, "new_password": new_password}
    assert client.post("/auth/password/reset", json=body).status_code == 200
    assert client.post("/auth/password/reset", json=body).status_code == 400
    assert client.get("/auth/me", headers=headers).status_code == 401
    login = client.post(
        "/auth/login", json={"email": "reset@ogr.bartin.edu.tr", "password": new_password}
    )
    assert login.status_code == 200


def test_sessions_list_remote_logout_and_idor(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    client = client_for(app)
    alice = create_user(app, "alice@ogr.bartin.edu.tr", "student")
    bob = create_user(app, "bob@ogr.bartin.edu.tr", "student")
    alice_headers = bearer_for(app, alice)
    alice_other = service_of(app).issue_session(alice, OTHER_DEVICE, mfa_verified=False)
    bob_headers = bearer_for(app, bob)

    sessions = client.get("/auth/sessions", headers=alice_headers).json()
    assert len(sessions) == 2
    assert sum(1 for item in sessions if item["current"]) == 1
    new_device_mails = [m for m in _outbox(app).sent if "yeni bir cihazdan" in m.subject]
    assert len(new_device_mails) == 1

    target = str(alice_other.session_id)
    assert client.delete(f"/auth/sessions/{target}", headers=bob_headers).status_code == 403
    assert client.delete(f"/auth/sessions/{target}", headers=alice_headers).status_code == 204
    other_headers = {"Authorization": f"Bearer {alice_other.access_token}"}
    assert client.get("/auth/me", headers=other_headers).status_code == 401
    assert "auth.login_new_device" in _audit_actions(app)
    assert "authz.denied" in _audit_actions(app)
