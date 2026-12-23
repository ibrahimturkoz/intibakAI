from typing import Annotated, cast

from fastapi import Depends, HTTPException, Request, status

from intibak_api.auth.base import AuthNotConfiguredError, AuthProvider, Principal
from intibak_api.auth.events import record_security_event

ACCESS_COOKIE = "intibak_access"
REFRESH_COOKIE = "intibak_refresh"


def get_auth_provider(request: Request) -> AuthProvider:
    return cast(AuthProvider, request.app.state.auth_provider)


def _extract_token(request: Request) -> str | None:
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() == "bearer" and token:
        return token
    return request.cookies.get(ACCESS_COOKIE) or None


def get_current_principal(
    request: Request,
    provider: Annotated[AuthProvider, Depends(get_auth_provider)],
) -> Principal:
    token = _extract_token(request)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    try:
        principal = provider.get_principal(token)
    except AuthNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=str(exc),
        ) from exc
    if principal is None:
        record_security_event(request, action="auth.invalid_session")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session",
        )
    return principal
