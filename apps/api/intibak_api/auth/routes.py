from collections.abc import Iterator
from datetime import datetime
from typing import Annotated, Any, cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from intibak_api.audit import append_audit_log
from intibak_api.auth.base import Principal, Role
from intibak_api.auth.deps import ACCESS_COOKIE, REFRESH_COOKIE, get_current_principal
from intibak_api.auth.events import client_ip
from intibak_api.auth.service import AuthFlowError, AuthService, ClientInfo, IssuedSession
from intibak_api.authz.rbac import Permission, require_permission
from intibak_api.config import Settings
from intibak_api.models.entities import AuditLog, User
from intibak_api.models.entities import Role as RoleRow

REFRESH_COOKIE_PATH = "/auth"


class RegisterRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(max_length=256)
    display_name: str | None = Field(default=None, max_length=120)
    captcha_token: str | None = None


class LoginRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(max_length=256)
    captcha_token: str | None = None


class TokenRequest(BaseModel):
    token: str = Field(max_length=128)


class ChallengeRequest(BaseModel):
    challenge_token: str = Field(max_length=128)


class MfaVerifyRequest(ChallengeRequest):
    code: str = Field(max_length=10)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(max_length=255)


class ResetPasswordRequest(BaseModel):
    token: str = Field(max_length=128)
    new_password: str = Field(max_length=256)


class RoleAssignRequest(BaseModel):
    role: Role


class SessionOut(BaseModel):
    id: UUID
    ip: str | None
    user_agent: str | None
    created_at: datetime
    last_used_at: datetime | None
    current: bool


def get_auth_service(request: Request) -> AuthService:
    service = getattr(request.app.state, "auth_service", None)
    if service is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return cast(AuthService, service)


def get_db(request: Request) -> Iterator[Session]:
    factory = cast(sessionmaker[Session], request.app.state.session_factory)
    with factory() as db:
        yield db


def _client(request: Request) -> ClientInfo:
    return ClientInfo(ip=client_ip(request), user_agent=request.headers.get("User-Agent", ""))


def _set_session_cookies(response: Response, issued: IssuedSession, settings: Settings) -> None:
    response.set_cookie(
        ACCESS_COOKIE,
        issued.access_token,
        max_age=settings.access_token_ttl_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        issued.refresh_token,
        max_age=settings.refresh_token_ttl_days * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path=REFRESH_COOKIE_PATH,
    )


def _clear_session_cookies(response: Response, settings: Settings) -> None:
    for name, path in ((ACCESS_COOKIE, "/"), (REFRESH_COOKIE, REFRESH_COOKIE_PATH)):
        response.delete_cookie(
            name, path=path, secure=settings.cookie_secure, httponly=True, samesite="strict"
        )


def _session_body(issued: IssuedSession) -> dict[str, Any]:
    return {"status": "authenticated", "role": issued.principal.role}


def _settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


Service = Annotated[AuthService, Depends(get_auth_service)]
CurrentPrincipal = Annotated[Principal, Depends(get_current_principal)]

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_202_ACCEPTED)
def register(body: RegisterRequest, request: Request, service: Service) -> dict[str, str]:
    service.register(
        body.email, body.password, body.display_name, _client(request), body.captcha_token
    )
    return {"status": "verification_sent"}


@router.post("/verify-email")
def verify_email(body: TokenRequest, service: Service) -> dict[str, str]:
    service.verify_email(body.token)
    return {"status": "verified"}


@router.post("/login")
def login(
    body: LoginRequest, request: Request, response: Response, service: Service
) -> dict[str, Any]:
    result = service.login(body.email, body.password, _client(request), body.captcha_token)
    if isinstance(result, IssuedSession):
        _set_session_cookies(response, result, _settings(request))
        return _session_body(result)
    return {
        "status": "mfa_required",
        "challenge_token": result.challenge_token,
        "setup_required": result.setup_required,
    }


@router.post("/mfa/totp/setup")
def mfa_setup(body: ChallengeRequest, service: Service) -> dict[str, str]:
    secret, uri = service.mfa_setup(body.challenge_token)
    return {"secret": secret, "otpauth_uri": uri}


@router.post("/mfa/totp/verify")
def mfa_verify(
    body: MfaVerifyRequest, request: Request, response: Response, service: Service
) -> dict[str, Any]:
    issued = service.mfa_verify(body.challenge_token, body.code, _client(request))
    _set_session_cookies(response, issued, _settings(request))
    return _session_body(issued)


@router.post("/refresh")
def refresh(request: Request, response: Response, service: Service) -> dict[str, Any]:
    token = request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise AuthFlowError(401, "Invalid refresh token")
    issued = service.refresh(token, _client(request))
    _set_session_cookies(response, issued, _settings(request))
    return _session_body(issued)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request, response: Response, principal: CurrentPrincipal, service: Service
) -> None:
    service.logout(principal)
    _clear_session_cookies(response, _settings(request))


@router.get("/sessions")
def list_sessions(principal: CurrentPrincipal, service: Service) -> list[SessionOut]:
    if principal.user_id is None:
        return []
    return [
        SessionOut(
            id=item.id,
            ip=item.ip,
            user_agent=item.user_agent,
            created_at=item.created_at,
            last_used_at=item.last_used_at,
            current=item.id == principal.session_id,
        )
        for item in service.list_sessions(principal.user_id)
    ]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session(session_id: UUID, principal: CurrentPrincipal, service: Service) -> None:
    service.revoke_session(principal, session_id)


@router.post("/password/forgot", status_code=status.HTTP_202_ACCEPTED)
def forgot_password(
    body: ForgotPasswordRequest, request: Request, service: Service
) -> dict[str, str]:
    service.request_password_reset(body.email, _client(request))
    return {"status": "reset_requested"}


@router.post("/password/reset")
def reset_password(
    body: ResetPasswordRequest, request: Request, service: Service
) -> dict[str, str]:
    service.reset_password(body.token, body.new_password, _client(request))
    return {"status": "password_reset"}


admin_router = APIRouter(prefix="/admin", tags=["admin"])


@admin_router.get("/auth-events")
def auth_events(
    _: Annotated[Principal, Depends(require_permission(Permission.AUDIT_READ))],
    db: Annotated[Session, Depends(get_db)],
) -> list[dict[str, Any]]:
    rows = db.scalars(
        select(AuditLog)
        .where(AuditLog.resource_type == "auth")
        .order_by(AuditLog.created_at.desc())
        .limit(100)
    ).all()
    return [
        {
            "id": str(row.id),
            "created_at": row.created_at.isoformat(),
            "action": row.action,
            "actor_user_id": str(row.actor_user_id) if row.actor_user_id else None,
            "details": row.details,
        }
        for row in rows
    ]


@admin_router.put("/users/{user_id}/role")
def assign_role(
    user_id: UUID,
    body: RoleAssignRequest,
    principal: Annotated[Principal, Depends(require_permission(Permission.USER_ROLE_ASSIGN))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    user = db.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    role = db.scalar(select(RoleRow).where(RoleRow.name == body.role))
    if role is None:
        role = RoleRow(name=body.role)
        db.add(role)
    previous = user.role.name
    user.role = role
    append_audit_log(
        db,
        action="authz.role_changed",
        resource_type="auth",
        resource_id=str(user.id),
        actor_user_id=principal.user_id,
        details={"from": previous, "to": body.role},
    )
    db.commit()
    return {"user_id": str(user.id), "role": body.role}
