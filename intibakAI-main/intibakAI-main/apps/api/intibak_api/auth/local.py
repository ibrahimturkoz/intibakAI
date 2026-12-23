from intibak_api.auth.base import AuthNotConfiguredError, Principal, Role, SessionToken
from intibak_api.auth.service import AuthService


class LocalAuthProvider:
    """Email + password (+ TOTP for staff) sessions backed by the database."""

    name = "local"

    def __init__(self, service: AuthService) -> None:
        self._service = service

    def login(self, role: Role) -> SessionToken:
        raise AuthNotConfiguredError("Local mode signs in via POST /auth/login.")

    def get_principal(self, access_token: str) -> Principal | None:
        return self._service.resolve_access_token(access_token)
