import hashlib
import logging
from typing import Protocol

import httpx
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from intibak_api.net.safe_url import assert_safe_outbound_url

logger = logging.getLogger(__name__)

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128
HIBP_RANGE_URL = "https://api.pwnedpasswords.com/range/"
_COMMON_PASSWORDS = frozenset(
    {
        "password1234",
        "123456789012",
        "qwertyuiop12",
        "bartin123456",
        "intibak12345",
        "sifre1234567",
    }
)

# argon2-cffi defaults to Argon2id with RFC 9106 low-memory parameters.
_hasher = PasswordHasher()
_DUMMY_HASH = _hasher.hash("dummy-password-for-timing")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def burn_verify_time(password: str) -> None:
    verify_password(_DUMMY_HASH, password)


def check_password_policy(password: str, email: str | None = None) -> list[str]:
    problems: list[str] = []
    if len(password) < MIN_PASSWORD_LENGTH:
        problems.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters")
    if len(password) > MAX_PASSWORD_LENGTH:
        problems.append(f"Password must be at most {MAX_PASSWORD_LENGTH} characters")
    if len(set(password)) < 5:
        problems.append("Password is too repetitive")
    lowered = password.lower()
    if lowered in _COMMON_PASSWORDS:
        problems.append("Password is too common")
    if email:
        local_part = email.split("@", 1)[0].lower()
        if len(local_part) >= 3 and local_part in lowered:
            problems.append("Password must not contain the email name")
    return problems


class BreachChecker(Protocol):
    def is_breached(self, password: str) -> bool: ...


class NullBreachChecker:
    def is_breached(self, password: str) -> bool:
        return False


class HIBPBreachChecker:
    """k-anonymity lookup: only the first 5 SHA-1 hex chars leave the server."""

    def __init__(self, client: httpx.Client | None = None, timeout: float = 5.0) -> None:
        self._client = client or httpx.Client(timeout=timeout, follow_redirects=False)
        assert_safe_outbound_url(
            HIBP_RANGE_URL,
            allowed_hosts=frozenset({"api.pwnedpasswords.com"}),
        )

    def is_breached(self, password: str) -> bool:
        digest = hashlib.sha1(password.encode("utf-8"), usedforsecurity=False).hexdigest().upper()
        prefix, suffix = digest[:5], digest[5:]
        try:
            response = self._client.get(
                f"{HIBP_RANGE_URL}{prefix}",
                headers={"Add-Padding": "true", "User-Agent": "IntibakAI"},
            )
            response.raise_for_status()
        except httpx.HTTPError:
            logger.warning("HIBP range lookup failed; breach check skipped")
            return False
        for line in response.text.splitlines():
            candidate, _, count = line.strip().partition(":")
            if candidate == suffix and count.strip().isdigit() and int(count) > 0:
                return True
        return False
