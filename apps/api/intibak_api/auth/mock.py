from typing import Literal
from uuid import uuid4

from intibak_api.auth.base import AuthNotConfiguredError, Principal, Role, SessionToken

MockRole = Literal["student", "commission_chair"]

MOCK_USERS: dict[str, Principal] = {
    "student": Principal(
        subject="mock-student",
        role="student",
        display_name="Demo Ogrenci",
    ),
    "commission_chair": Principal(
        subject="mock-commission-chair",
        role="commission_chair",
        display_name="Demo Komisyon Baskani",
    ),
}


class MockAuthProvider:
    name = "mock"

    def __init__(self) -> None:
        self._sessions: dict[str, Principal] = {}

    def login(self, role: Role) -> SessionToken:
        principal = MOCK_USERS.get(role)
        if principal is None:
            raise AuthNotConfiguredError(f"Mock login has no user for role {role}")
        token = f"mock.{role}.{uuid4()}"
        self._sessions[token] = principal
        return SessionToken(access_token=token, token_type="bearer", principal=principal)

    def get_principal(self, access_token: str) -> Principal | None:
        return self._sessions.get(access_token)
