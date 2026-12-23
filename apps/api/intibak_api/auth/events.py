import logging
from typing import Any

from fastapi import Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from intibak_api.audit import append_audit_log
from intibak_api.auth.base import Principal

logger = logging.getLogger(__name__)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def record_security_event(
    request: Request,
    *,
    action: str,
    principal: Principal | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    factory: sessionmaker[Session] | None = getattr(request.app.state, "session_factory", None)
    if factory is None:
        return
    payload = {"ip": client_ip(request), "path": request.url.path, **(details or {})}
    if principal is not None:
        payload["role"] = principal.role
    try:
        with factory() as db:
            append_audit_log(
                db,
                action=action,
                resource_type="auth",
                resource_id=str(principal.user_id) if principal and principal.user_id else None,
                actor_user_id=principal.user_id if principal else None,
                details=payload,
            )
            db.commit()
    except SQLAlchemyError:
        logger.warning("Security audit write failed", extra={"action": action})
