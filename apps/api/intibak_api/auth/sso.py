from intibak_api.auth.base import AuthNotConfiguredError, Principal, Role, SessionToken


class SSOAuthProvider:
    """Placeholder for BARU OAuth2 / SAML / LDAP. Wire after BT delivers metadata."""

    name = "sso"

    def login(self, role: Role) -> SessionToken:
        raise AuthNotConfiguredError(
            "SSO is not configured yet. Keep AUTH_MODE=mock until BT provides IdP details."
        )

    def get_principal(self, access_token: str) -> Principal | None:
        raise AuthNotConfiguredError("SSO token validation is not configured yet.")

    def authorization_url(self) -> str:
        raise AuthNotConfiguredError("OIDC/SAML authorization URL is not configured.")

    def exchange_code(self, code: str) -> SessionToken:
        raise AuthNotConfiguredError("OAuth2 authorization-code exchange is not configured.")
