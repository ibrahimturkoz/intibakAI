import pytest
from intibak_api.audit import AuditLogImmutableError, append_audit_log
from intibak_api.db import init_db, make_engine, make_session_factory
from intibak_api.models.entities import AuditLog
from sqlalchemy import select


def test_audit_log_is_append_only() -> None:
    engine = make_engine("sqlite:///:memory:")
    init_db(engine)
    session = make_session_factory(engine)()
    entry = append_audit_log(
        session,
        action="application.read",
        resource_type="application",
        resource_id="abc",
        details={"ok": True},
    )
    session.commit()

    stored = session.scalar(select(AuditLog).where(AuditLog.id == entry.id))
    assert stored is not None
    stored.action = "tamper"
    with pytest.raises(AuditLogImmutableError):
        session.flush()
    session.rollback()

    stored = session.scalar(select(AuditLog).where(AuditLog.id == entry.id))
    assert stored is not None
    session.delete(stored)
    with pytest.raises(AuditLogImmutableError):
        session.flush()
