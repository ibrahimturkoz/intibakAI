from dataclasses import dataclass
from typing import Literal, Protocol
from uuid import UUID

Role = Literal[
    "student",
    "commission_member",
    "commission_chair",
    "faculty_admin",
    "system_admin",
]

ALL_ROLES: tuple[Role, ...] = (
    "student",
    "commission_member",
    "commission_chair",
    "faculty_admin",
    "system_admin",
)
STAFF_ROLES: frozenset[str] = frozenset(
    {"commission_member", "commission_chair", "faculty_admin", "system_admin"}
)
MFA_REQUIRED_ROLES: frozenset[str] = STAFF_ROLES


class AuthNotConfiguredError(RuntimeError):
    """Raised when SSO is selected before BT integration details exist."""


@dataclass(frozen=True)
class Principal:
    subject: str
    role: Role
    display_name: str
    user_id: UUID | None = None
    session_id: UUID | None = None


@dataclass(frozen=True)
class SessionToken:
    access_token: str
    token_type: str
    principal: Principal


class AuthProvider(Protocol):
    name: str

    def login(self, role: Role) -> SessionToken:
        """Create a development or SSO session for the given role."""

    def get_principal(self, access_token: str) -> Principal | None:
        """Resolve a bearer token to a principal, or None if invalid."""
