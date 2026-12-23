import hashlib
from datetime import UTC, datetime

import httpx
from intibak_api.auth import totp
from intibak_api.auth.captcha import SiteverifyCaptchaVerifier
from intibak_api.auth.passwords import (
    HIBPBreachChecker,
    check_password_policy,
    hash_password,
    verify_password,
)
from intibak_api.auth.ratelimit import InMemoryRateLimiter
from intibak_api.auth.service import is_allowed_domain


def test_argon2id_hash_and_verify() -> None:
    hashed = hash_password("Correct-Horse-Battery-42")
    assert hashed.startswith("$argon2id$")
    assert verify_password(hashed, "Correct-Horse-Battery-42")
    assert not verify_password(hashed, "wrong-password-123")
    assert not verify_password("not-a-hash", "anything")


def test_password_policy() -> None:
    assert check_password_policy("Correct-Horse-Battery-42", "ali@bartin.edu.tr") == []
    assert check_password_policy("short1!", None)
    assert check_password_policy("aaaaaaaaaaaaaaaa", None)
    assert check_password_policy("password1234", None)
    assert check_password_policy("veli.yilmaz-2026-secure", "veli.yilmaz@bartin.edu.tr")


def test_hibp_uses_k_anonymity_prefix_only() -> None:
    password = "Correct-Horse-Battery-42"
    digest = hashlib.sha1(password.encode(), usedforsecurity=False).hexdigest().upper()
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, text=f"{digest[5:]}:3\r\nABCDEF0123456789ABCDEF0123456789ABC:0")

    checker = HIBPBreachChecker(client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert checker.is_breached(password)
    assert seen == [f"https://api.pwnedpasswords.com/range/{digest[:5]}"]
    assert digest[5:] not in seen[0]


def test_hibp_fails_open_on_network_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    checker = HIBPBreachChecker(client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert not checker.is_breached("Correct-Horse-Battery-42")


def test_totp_rfc6238_vector_and_replay() -> None:
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # base32("12345678901234567890")
    moment = datetime.fromtimestamp(59, UTC)
    assert totp.code_at_step(secret, totp.step_for(moment)) == "287082"
    step = totp.verify(secret, "287082", at=moment)
    assert step == 1
    assert totp.verify(secret, "287082", at=moment, last_used_step=step) is None
    assert totp.verify(secret, "000000", at=moment) is None
    assert totp.verify(secret, "abc", at=moment) is None
    assert totp.provisioning_uri(secret, "a@bartin.edu.tr").startswith("otpauth://totp/")


def test_rate_limiter_window() -> None:
    now = [0.0]
    limiter = InMemoryRateLimiter(clock=lambda: now[0])
    assert limiter.hit("k", 2, 60)
    assert limiter.hit("k", 2, 60)
    assert not limiter.hit("k", 2, 60)
    now[0] = 61.0
    assert limiter.hit("k", 2, 60)
    limiter.reset("k")
    assert not limiter.is_blocked("k", 1, 60)


def test_corporate_domain_check_is_strict() -> None:
    allowed = ["bartin.edu.tr"]
    assert is_allowed_domain("a@bartin.edu.tr", allowed)
    assert is_allowed_domain("a@ogr.bartin.edu.tr", allowed)
    assert not is_allowed_domain("a@evilbartin.edu.tr", allowed)
    assert not is_allowed_domain("a@bartin.edu.tr.evil.com", allowed)
    assert not is_allowed_domain("bartin.edu.tr", allowed)


def test_captcha_verifier_fails_closed() -> None:
    def ok(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"success": True})

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    url = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
    good = SiteverifyCaptchaVerifier(url, "s", httpx.Client(transport=httpx.MockTransport(ok)))
    bad = SiteverifyCaptchaVerifier(url, "s", httpx.Client(transport=httpx.MockTransport(down)))
    assert good.verify("token", "1.2.3.4")
    assert not good.verify(None, "1.2.3.4")
    assert not bad.verify("token", "1.2.3.4")
