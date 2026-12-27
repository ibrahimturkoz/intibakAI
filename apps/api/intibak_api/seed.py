from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from intibak_api.auth.base import ALL_ROLES
from intibak_api.models.entities import (
    Application,
    Course,
    Institution,
    Program,
    RegulationRule,
    Role,
    Syllabus,
    User,
)

ROLE_NAMES = ALL_ROLES


def seed_fake_data(session: Session) -> dict[str, str]:
    """Insert synthetic development rows. Never loads real personal data."""
    roles = {name: _get_or_create_role(session, name) for name in ROLE_NAMES}

    institution = session.scalar(select(Institution).where(Institution.name == "Demo Universite"))
    if institution is None:
        institution = Institution(name="Demo Universite", country_code="TR")
        session.add(institution)
        session.flush()

    program = session.scalar(select(Program).where(Program.name == "Demo Bilgisayar Muhendisligi"))
    if program is None:
        program = Program(
            institution=institution,
            name="Demo Bilgisayar Muhendisligi",
            degree_level="bachelor",
        )
        session.add(program)
        session.flush()

    course = session.scalar(select(Course).where(Course.code == "DEMO101"))
    if course is None:
        course = Course(
            program=program,
            code="DEMO101",
            name="Demo Programlama",
            credits=3,
            ects=5,
        )
        session.add(course)
        session.flush()
        session.add(
            Syllabus(
                course=course,
                version=1,
                academic_year="2026-2027",
                content="Sentetik izlence: degiskenler, donguler, fonksiyonlar.",
            )
        )

    student = _get_or_create_user(
        session,
        auth_subject="mock-student",
        role=roles["student"],
        email="demo.ogrenci@example.com",
        first_name="Demo",
        last_name="Ogrenci",
        national_id="10000000146",
        student_number="000000001",
        program_id=program.id,
    )
    _get_or_create_user(
        session,
        auth_subject="mock-commission-chair",
        role=roles["commission_chair"],
        email="demo.komisyon@example.com",
        first_name="Demo",
        last_name="Komisyon",
        national_id=None,
        student_number=None,
        program_id=None,
    )

    application = session.scalar(select(Application).where(Application.user_id == student.id))
    if application is None:
        session.add(
            Application(
                user=student,
                source_institution_id=institution.id,
                target_program_id=program.id,
                status="draft",
                application_type="muafiyet",
            )
        )

    rule = session.scalar(
        select(RegulationRule).where(
            RegulationRule.code == "CONTENT_SIMILARITY",
            RegulationRule.version == 1,
        )
    )
    if rule is None:
        session.add(
            RegulationRule(
                code="CONTENT_SIMILARITY",
                version=1,
                title="Icerik uyumu esigi (sentetik)",
                payload={"min_ratio": 0.75},
                effective_from=datetime(2026, 1, 1, tzinfo=UTC),
                is_active=True,
            )
        )
        session.add(
            RegulationRule(
                code="ECTS_CAP",
                version=1,
                title="Muaf AKTS tavani (sentetik)",
                payload={"max_ratio": 0.50},
                effective_from=datetime(2026, 1, 1, tzinfo=UTC),
                is_active=True,
            )
        )

    session.commit()
    return {"student_id": str(student.id), "program_id": str(program.id)}


def _get_or_create_role(session: Session, name: str) -> Role:
    role = session.scalar(select(Role).where(Role.name == name))
    if role is None:
        role = Role(name=name)
        session.add(role)
        session.flush()
    return role


def _get_or_create_user(
    session: Session,
    *,
    auth_subject: str,
    role: Role,
    email: str,
    first_name: str,
    last_name: str,
    national_id: str | None,
    student_number: str | None,
    program_id: UUID | None,
) -> User:
    user = session.scalar(select(User).where(User.auth_subject == auth_subject))
    if user is None:
        user = User(
            role=role,
            auth_subject=auth_subject,
            email=email,
            first_name=first_name,
            last_name=last_name,
            national_id=national_id,
            student_number=student_number,
            program_id=program_id,
        )
        session.add(user)
        session.flush()
    return user
