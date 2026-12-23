from typing import Any
from uuid import UUID

from sqlalchemy import event
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Mapper, Session

from intibak_api.models.entities import AuditLog


class AuditLogImmutableError(RuntimeError):
    """Raised when code attempts to update or delete an audit log row."""


def append_audit_log(
    session: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    actor_user_id: UUID | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
    )
    session.add(entry)
    return entry


@event.listens_for(AuditLog, "before_update")
def _block_audit_update(
    mapper: Mapper[AuditLog],
    connection: Connection,
    target: AuditLog,
) -> None:
    raise AuditLogImmutableError("audit_logs is append-only")


@event.listens_for(AuditLog, "before_delete")
def _block_audit_delete(
    mapper: Mapper[AuditLog],
    connection: Connection,
    target: AuditLog,
) -> None:
    raise AuditLogImmutableError("audit_logs is append-only")


@event.listens_for(Session, "before_flush")
def _block_dirty_audit_logs(
    session: Session,
    flush_context: object,
    instances: object,
) -> None:
    for obj in session.dirty:
        if isinstance(obj, AuditLog) and session.is_modified(obj, include_collections=False):
            raise AuditLogImmutableError("audit_logs is append-only")
    for obj in session.deleted:
        if isinstance(obj, AuditLog):
            raise AuditLogImmutableError("audit_logs is append-only")
