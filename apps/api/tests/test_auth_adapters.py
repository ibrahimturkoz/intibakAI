import smtplib
from email.message import EmailMessage
from typing import Any

import fakeredis
import pytest
from intibak_api.auth import mailer as mailer_module
from intibak_api.auth.mailer import OutboxMailer, SmtpMailer, create_mailer
from intibak_api.auth.ratelimit import (
    InMemoryRateLimiter,
    RedisRateLimiter,
    create_rate_limiter,
)
from intibak_api.config import Settings


def _redis_limiter(now: list[float]) -> RedisRateLimiter:
    return RedisRateLimiter(fakeredis.FakeRedis(), max_window_seconds=60, clock=lambda: now[0])


def test_redis_limiter_sliding_window() -> None:
    now = [1000.0]
    limiter = _redis_limiter(now)
    for _ in range(3):
        assert not limiter.is_blocked("login:ip:1.2.3.4", 3, 60)
        limiter.record("login:ip:1.2.3.4")
    assert limiter.is_blocked("login:ip:1.2.3.4", 3, 60)
    now[0] += 61
    assert not limiter.is_blocked("login:ip:1.2.3.4", 3, 60)


def test_redis_limiter_hit_and_reset() -> None:
    now = [1000.0]
    limiter = _redis_limiter(now)
    assert limiter.hit("register:ip:x", 2, 60)
    assert limiter.hit("register:ip:x", 2, 60)
    assert not limiter.hit("register:ip:x", 2, 60)
    limiter.reset("register:ip:x")
    assert limiter.hit("register:ip:x", 2, 60)


def test_redis_limiter_is_shared_between_instances() -> None:
    client = fakeredis.FakeRedis()
    first = RedisRateLimiter(client, max_window_seconds=60)
    second = RedisRateLimiter(client, max_window_seconds=60)
    first.record("login:account:abc")
    first.record("login:account:abc")
    assert second.is_blocked("login:account:abc", 2, 60)


def test_redis_limiter_keys_expire() -> None:
    client = fakeredis.FakeRedis()
    limiter = RedisRateLimiter(client, max_window_seconds=60)
    limiter.record("k")
    assert 0 < client.ttl("intibak:ratelimit:k") <= 60


def test_create_rate_limiter_backends() -> None:
    assert isinstance(
        create_rate_limiter(Settings(rate_limit_backend="memory")), InMemoryRateLimiter
    )
    redis_limiter = create_rate_limiter(
        Settings(rate_limit_backend="redis", redis_url="redis://localhost:6379/0")
    )
    assert isinstance(redis_limiter, RedisRateLimiter)


class _FakeSMTP:
    instances: list["_FakeSMTP"] = []

    def __init__(self, host: str, port: int, timeout: float, **kwargs: Any) -> None:
        self.host, self.port, self.kwargs = host, port, kwargs
        self.calls: list[str] = []
        self.messages: list[EmailMessage] = []
        _FakeSMTP.instances.append(self)

    def __enter__(self) -> "_FakeSMTP":
        return self

    def __exit__(self, *exc: object) -> None:
        self.calls.append("quit")

    def starttls(self, context: Any) -> None:
        self.calls.append("starttls")

    def login(self, username: str, password: str) -> None:
        self.calls.append(f"login:{username}")

    def send_message(self, message: EmailMessage) -> None:
        self.calls.append("send")
        self.messages.append(message)


@pytest.fixture
def fake_smtp(monkeypatch: pytest.MonkeyPatch) -> type[_FakeSMTP]:
    _FakeSMTP.instances = []
    monkeypatch.setattr(mailer_module.smtplib, "SMTP", _FakeSMTP)
    monkeypatch.setattr(mailer_module.smtplib, "SMTP_SSL", _FakeSMTP)
    return _FakeSMTP


def test_smtp_mailer_starttls_before_login(fake_smtp: type[_FakeSMTP]) -> None:
    SmtpMailer("smtp.example.edu", 587, "noreply@example.edu", username="u", password="p").send(
        "ali@bartin.edu.tr", "Konu", "Gövde"
    )
    smtp = fake_smtp.instances[0]
    assert smtp.calls == ["starttls", "login:u", "send", "quit"]
    message = smtp.messages[0]
    assert message["To"] == "ali@bartin.edu.tr"
    assert message["From"] == "noreply@example.edu"
    assert message["Subject"] == "Konu"
    assert message.get_content().strip() == "Gövde"


def test_smtp_mailer_implicit_tls_without_auth(fake_smtp: type[_FakeSMTP]) -> None:
    SmtpMailer("smtp.example.edu", 465, "noreply@example.edu", security="ssl").send(
        "ali@bartin.edu.tr", "Konu", "Gövde"
    )
    smtp = fake_smtp.instances[0]
    assert "context" in smtp.kwargs
    assert smtp.calls == ["send", "quit"]


def test_smtp_mailer_propagates_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: Any, **kwargs: Any) -> None:
        raise smtplib.SMTPConnectError(421, "unavailable")

    monkeypatch.setattr(mailer_module.smtplib, "SMTP", refuse)
    with pytest.raises(smtplib.SMTPConnectError):
        SmtpMailer("smtp.example.edu", 587, "noreply@example.edu").send("a@b.c", "s", "b")


def test_create_mailer() -> None:
    assert isinstance(create_mailer(Settings(mail_backend="outbox")), OutboxMailer)
    smtp = create_mailer(
        Settings(mail_backend="smtp", smtp_host="smtp.example.edu", smtp_from="n@example.edu")
    )
    assert isinstance(smtp, SmtpMailer)
    with pytest.raises(ValueError, match="SMTP_HOST"):
        create_mailer(Settings(mail_backend="smtp", smtp_host="", smtp_from=""))
    with pytest.raises(ValueError, match="production"):
        create_mailer(Settings(app_env="production", mail_backend="outbox"))
