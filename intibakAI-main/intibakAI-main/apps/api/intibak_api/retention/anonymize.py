from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from intibak_api.models.entities import Application, DecisionRecord, Student, Transcript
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
    application.student.retention_expires_at = expires
    for transcript in application.transcripts:
        transcript.retention_expires_at = expires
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
            selectinload(Application.student),
            selectinload(Application.transcripts),
            selectinload(Application.decisions),
        )
    ).all()

    processed = 0
    for application in applications:
        _anonymize_student(application.student, moment)
        for transcript in application.transcripts:
            _purge_transcript(transcript, storage, moment)
        for decision in application.decisions:
            _mark_decision_retained(decision, moment)
        application.anonymized_at = moment
        application.deleted_at = moment
        processed += 1

    session.commit()
    return processed


def _anonymize_student(student: Student, moment: datetime) -> None:
    student.first_name = None
    student.last_name = None
    student.national_id = None
    student.student_number = None
    student.email = None
    student.phone = None
    student.anonymized_at = moment
    student.deleted_at = moment


def _purge_transcript(transcript: Transcript, storage: ObjectStorage, moment: datetime) -> None:
    if transcript.storage_key:
        storage.delete(transcript.storage_key)
        transcript.storage_key = None
    transcript.raw_text = None
    transcript.anonymized_at = moment
    transcript.deleted_at = moment


def _mark_decision_retained(decision: DecisionRecord, moment: datetime) -> None:
    decision.anonymized_at = moment
