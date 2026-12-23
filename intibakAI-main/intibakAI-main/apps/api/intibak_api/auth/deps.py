from typing import Annotated, cast

from fastapi import Depends, HTTPException, Request, status

from intibak_api.auth.base import AuthNotConfiguredError, AuthProvider, Principal


def get_auth_provider(request: Request) -> AuthProvider:
    return cast(AuthProvider, request.app.state.auth_provider)


def get_current_principal(
    request: Request,
    provider: Annotated[AuthProvider, Depends(get_auth_provider)],
) -> Principal:
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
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
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session",
        )
    return principal
