from intibak_api.auth.base import AuthProvider
from intibak_api.auth.mock import MockAuthProvider
from intibak_api.auth.sso import SSOAuthProvider
from intibak_api.config import Settings


def create_auth_provider(settings: Settings) -> AuthProvider:
    if settings.auth_mode == "mock":
        return MockAuthProvider()
    if settings.auth_mode == "sso":
        return SSOAuthProvider()
    raise ValueError(f"Unsupported AUTH_MODE: {settings.auth_mode}")
