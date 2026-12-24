from collections.abc import Callable
from enum import StrEnum
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from intibak_api.auth.base import Principal, Role
from intibak_api.auth.deps import get_current_principal
from intibak_api.auth.events import record_security_event


class Permission(StrEnum):
    APPLICATION_CREATE = "application:create"
    APPLICATION_READ_OWN = "application:read_own"
    APPLICATION_REVIEW = "application:review"
    DECISION_APPROVE = "decision:approve"
    FACULTY_REPORT_READ = "faculty_report:read"
    AUDIT_READ = "audit:read"
    USER_ROLE_ASSIGN = "user_role:assign"


ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    "student": frozenset({Permission.APPLICATION_CREATE, Permission.APPLICATION_READ_OWN}),
    "commission_member": frozenset({Permission.APPLICATION_REVIEW}),
    "commission_chair": frozenset({Permission.APPLICATION_REVIEW, Permission.DECISION_APPROVE}),
    "faculty_admin": frozenset({Permission.FACULTY_REPORT_READ, Permission.AUDIT_READ}),
    "system_admin": frozenset({Permission.AUDIT_READ, Permission.USER_ROLE_ASSIGN}),
}


def has_permission(role: Role, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, frozenset())


def require_permission(permission: Permission) -> Callable[..., Principal]:
    def dependency(
        request: Request,
        principal: Annotated[Principal, Depends(get_current_principal)],
    ) -> Principal:
        if not has_permission(principal.role, permission):
            record_security_event(
                request,
                action="authz.denied",
                principal=principal,
                details={"permission": permission.value},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return principal

    return dependency


def require_any_permission(*permissions: Permission) -> Callable[..., Principal]:
    def dependency(
        request: Request,
        principal: Annotated[Principal, Depends(get_current_principal)],
    ) -> Principal:
        if not any(has_permission(principal.role, permission) for permission in permissions):
            record_security_event(
                request,
                action="authz.denied",
                principal=principal,
                details={"permission": "|".join(p.value for p in permissions)},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return principal

    return dependency
