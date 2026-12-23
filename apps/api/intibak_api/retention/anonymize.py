from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from intibak_api.models.entities import Application, Decision, Document, User
from intibak_api.storage.base import ObjectStorage


def _naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


def schedule_retention(application: Application, decided_at: datetime, retention_days: int) -> None:
    decided_at = _naive_utc(decided_at)
    expires = decided_at + timedelta(days=retention_days)
    application.decided_at = decided_at
    application.retention_expires_at = expires
    application.user.retention_expires_at = expires
    for document in application.documents:
        document.retention_expires_at = expires
    for decision in application.decisions:
        decision.retention_expires_at = expires


def anonymize_expired_records(
    session: Session,
    storage: ObjectStorage,
    now: datetime | None = None,
) -> int:
    moment = _naive_utc(now or datetime.now(UTC))
    applications = session.scalars(
        select(Application)
        .where(Application.retention_expires_at.is_not(None))
        .where(Application.retention_expires_at <= moment)
        .where(Application.anonymized_at.is_(None))
        .options(
            selectinload(Application.user),
            selectinload(Application.documents),
            selectinload(Application.decisions),
        )
    ).all()

    processed = 0
    for application in applications:
        hard_delete_user_pii(application.user, moment)
        for document in application.documents:
            _purge_document(document, storage, moment)
        for decision in application.decisions:
            _mark_decision_retained(decision, moment)
        application.anonymized_at = moment
        application.deleted_at = moment
        processed += 1

    session.commit()
    return processed


def hard_delete_user_pii(user: User, moment: datetime) -> None:
    """KVKK hard-delete: wipe personal fields; keep the anonymous row."""
    user.first_name = None
    user.last_name = None
    user.national_id = None
    user.student_number = None
    user.email = None
    user.phone = None
    user.anonymized_at = moment
    user.deleted_at = moment


def _purge_document(document: Document, storage: ObjectStorage, moment: datetime) -> None:
    if document.storage_key:
        storage.delete(document.storage_key)
        document.storage_key = None
    document.raw_text = None
    document.anonymized_at = moment
    document.deleted_at = moment


def _mark_decision_retained(decision: Decision, moment: datetime) -> None:
    decision.anonymized_at = moment
