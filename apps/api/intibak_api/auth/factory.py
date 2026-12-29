from intibak_api.auth.base import AuthProvider
from intibak_api.auth.local import LocalAuthProvider
from intibak_api.auth.mock import MockAuthProvider
from intibak_api.auth.service import AuthService
from intibak_api.auth.sso import SSOAuthProvider
from intibak_api.config import Settings


def create_auth_provider(settings: Settings, service: AuthService | None = None) -> AuthProvider:
    if settings.auth_mode == "mock":
        return MockAuthProvider(settings)
    if settings.auth_mode == "local":
        if service is None:
            raise ValueError("AUTH_MODE=local requires an AuthService")
        return LocalAuthProvider(service)
    if settings.auth_mode == "sso":
        return SSOAuthProvider()
    raise ValueError(f"Unsupported AUTH_MODE: {settings.auth_mode}")
