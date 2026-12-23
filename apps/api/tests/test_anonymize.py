from datetime import datetime, timedelta
from pathlib import Path

from intibak_api.db import init_db, make_engine, make_session_factory
from intibak_api.models.entities import Application, Decision, Document, Role, User
from intibak_api.retention.anonymize import anonymize_expired_records, schedule_retention
from intibak_api.storage.local import LocalFileStorage
from sqlalchemy.orm import Session


def _session() -> Session:
    engine = make_engine("sqlite:///:memory:")
    init_db(engine)
    return make_session_factory(engine)()


def test_anonymize_expired_records_keeps_anonymous_decision(tmp_path: Path) -> None:
    session = _session()
    storage = LocalFileStorage(tmp_path)
    storage.put("transcripts/a.pdf", b"%PDF-demo")

    role = Role(name="student")
    user = User(
        role=role,
        auth_subject="test-student",
        first_name="Ayse",
        last_name="Yilmaz",
        national_id="10000000146",
        student_number="202312345",
        email="ayse@example.com",
        phone="05321234567",
    )
    application = Application(user=user, status="decided")
    document = Document(
        application=application,
        storage_key="transcripts/a.pdf",
        raw_text="Ayse Yilmaz 10000000146",
    )
    decision = Decision(
        application=application,
        source_course_code="MAT101",
        source_course_name="Matematik I",
        target_course_code="MAT110",
        target_course_name="Genel Matematik",
        outcome="counted",
        ai_suggested=False,
    )
    session.add_all([role, user, application, document, decision])
    session.flush()

    decided_at = datetime(2026, 1, 1)
    schedule_retention(application, decided_at, retention_days=90)
    session.commit()

    skipped = anonymize_expired_records(
        session,
        storage,
        now=decided_at + timedelta(days=10),
    )
    assert skipped == 0
    session.refresh(user)
    assert user.first_name == "Ayse"

    processed = anonymize_expired_records(
        session,
        storage,
        now=decided_at + timedelta(days=91),
    )
    assert processed == 1
    session.refresh(user)
    session.refresh(document)
    session.refresh(decision)
    session.refresh(application)

    assert user.first_name is None
    assert user.last_name is None
    assert user.national_id is None
    assert user.student_number is None
    assert user.email is None
    assert user.phone is None
    assert user.anonymized_at is not None
    assert document.raw_text is None
    assert document.storage_key is None
    assert document.deleted_at is not None
    assert not storage.exists("transcripts/a.pdf")
    assert decision.source_course_code == "MAT101"
    assert decision.target_course_code == "MAT110"
    assert decision.outcome == "counted"
    assert application.anonymized_at is not None
