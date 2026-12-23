from dataclasses import dataclass
from typing import Literal, Protocol

Role = Literal["student", "commission_chair"]


class AuthNotConfiguredError(RuntimeError):
    """Raised when SSO is selected before BT integration details exist."""


@dataclass(frozen=True)
class Principal:
    subject: str
    role: Role
    display_name: str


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
