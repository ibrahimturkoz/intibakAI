import json
from typing import Literal
from uuid import uuid4

from redis import Redis
from redis.exceptions import RedisError

from intibak_api.auth.base import AuthNotConfiguredError, Principal, Role, SessionToken
from intibak_api.config import Settings

MockRole = Literal[
    "student",
    "commission_member",
    "commission_chair",
    "faculty_admin",
    "system_admin",
]

MOCK_USERS: dict[str, Principal] = {
    "student": Principal(
        subject="mock-student",
        role="student",
        display_name="Demo Ogrenci",
    ),
    "commission_member": Principal(
        subject="mock-commission-member",
        role="commission_member",
        display_name="Demo Komisyon Uyesi",
    ),
    "commission_chair": Principal(
        subject="mock-commission-chair",
        role="commission_chair",
        display_name="Demo Komisyon Baskani",
    ),
    "faculty_admin": Principal(
        subject="mock-faculty-admin",
        role="faculty_admin",
        display_name="Demo Fakulte Yoneticisi",
    ),
    "system_admin": Principal(
        subject="mock-system-admin",
        role="system_admin",
        display_name="Demo Sistem Yoneticisi",
    ),
}


class MockAuthProvider:
    name = "mock"

    def __init__(self, settings: Settings | None = None) -> None:
        self._sessions: dict[str, Principal] = {}
        self._ttl = (settings.access_token_ttl_minutes * 60) if settings else 900
        self._redis: Redis | None = None
        if settings is not None:
            try:
                client = Redis.from_url(
                    settings.redis_url,
                    decode_responses=True,
                    socket_connect_timeout=0.2,
                    socket_timeout=0.2,
                )
                client.ping()
                self._redis = client
            except (RedisError, OSError, ValueError):
                self._redis = None

    def login(self, role: Role) -> SessionToken:
        principal = MOCK_USERS.get(role)
        if principal is None:
            raise AuthNotConfiguredError(f"Mock login has no user for role {role}")
        token = f"mock.{role}.{uuid4()}"
        self._store(token, principal)
        return SessionToken(access_token=token, token_type="bearer", principal=principal)

    def get_principal(self, access_token: str) -> Principal | None:
        cached = self._sessions.get(access_token)
        if cached is not None:
            return cached
        if self._redis is None:
            return None
        try:
            raw = self._redis.get(self._key(access_token))
        except RedisError:
            return None
        if not isinstance(raw, str):
            return None
        payload = json.loads(raw)
        principal = Principal(
            subject=str(payload["subject"]),
            role=payload["role"],
            display_name=str(payload["display_name"]),
        )
        self._sessions[access_token] = principal
        return principal

    def logout(self, access_token: str) -> None:
        self._sessions.pop(access_token, None)
        if self._redis is None:
            return
        try:
            self._redis.delete(self._key(access_token))
        except RedisError:
            return

    def _store(self, token: str, principal: Principal) -> None:
        self._sessions[token] = principal
        if self._redis is None:
            return
        try:
            self._redis.set(
                self._key(token),
                json.dumps(
                    {
                        "subject": principal.subject,
                        "role": principal.role,
                        "display_name": principal.display_name,
                    }
                ),
                ex=self._ttl,
            )
        except RedisError:
            return

    def _key(self, token: str) -> str:
        return f"intibak:mocksession:{token}"
