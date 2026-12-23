from intibak_api.auth.base import Principal
from intibak_api.models.entities import Application, User

STAFF_ROLES = frozenset({"commission_chair", "commission_member", "admin"})


class AccessDeniedError(PermissionError):
    """Raised when a principal cannot access a resource they do not own."""


def assert_owner(principal: Principal, owner_subject: str) -> None:
    if principal.role in STAFF_ROLES:
        return
    if principal.subject != owner_subject:
        raise AccessDeniedError("Resource ownership check failed")


def assert_application_access(
    principal: Principal,
    application: Application,
    owner: User,
) -> None:
    if application.deleted_at is not None or owner.deleted_at is not None:
        raise AccessDeniedError("Resource is not available")
    assert_owner(principal, owner.auth_subject)
