from typing import Literal
from uuid import uuid4

from intibak_api.auth.base import AuthNotConfiguredError, Principal, Role, SessionToken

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

    def logout(self, access_token: str) -> None:
        self._sessions.pop(access_token, None)
