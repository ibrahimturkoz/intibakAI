"""Development-only schema and synthetic accounts. Never loads real personal data."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from intibak_api.auth.mock import MOCK_USERS
from intibak_api.config import Settings
from intibak_api.db import init_db
from intibak_api.models.entities import Application, Institution, Program, Role, User


def bootstrap_development(settings: Settings, factory: sessionmaker[Session]) -> None:
    if settings.app_env != "development":
        return
    engine = factory.kw["bind"]
    url = str(engine.url)
    if url.startswith("sqlite:///"):
        db_path = Path(url.removeprefix("sqlite:///"))
        if db_path.name != ":memory:":
            db_path.parent.mkdir(parents=True, exist_ok=True)
    init_db(engine)
    with factory() as db:
        _ensure_mock_accounts(db, demo_mode=settings.demo_mode)
        db.commit()


def _ensure_role(db: Session, name: str) -> Role:
    role = db.scalar(select(Role).where(Role.name == name))
    if role is None:
        role = Role(name=name)
        db.add(role)
        db.flush()
    return role


def _ensure_mock_accounts(db: Session, *, demo_mode: bool = False) -> None:
    institution = db.scalar(select(Institution).where(Institution.name == "Demo Universite"))
    if institution is None:
        institution = Institution(name="Demo Universite", country_code="TR")
        db.add(institution)
        db.flush()
    program = db.scalar(select(Program).where(Program.name == "Demo Bilgisayar Muhendisligi"))
    if program is None:
        program = Program(
            institution=institution,
            name="Demo Bilgisayar Muhendisligi",
            degree_level="bachelor",
        )
        db.add(program)
        db.flush()

    emails = {
        "student": "demo.ogrenci@example.com",
        "commission_member": "demo.uye@example.com",
        "commission_chair": "demo.komisyon@example.com",
        "faculty_admin": "demo.fakulte@example.com",
        "system_admin": "demo.admin@example.com",
    }
    student: User | None = None
    for principal in MOCK_USERS.values():
        role = _ensure_role(db, principal.role)
        user = db.scalar(select(User).where(User.auth_subject == principal.subject))
        if user is None:
            first, _, last = principal.display_name.partition(" ")
            user = User(
                role=role,
                auth_subject=principal.subject,
                email=emails[principal.role],
                first_name=first,
                last_name=last or principal.display_name,
                program_id=program.id if principal.role == "student" else None,
            )
            db.add(user)
            db.flush()
        if principal.role == "student":
            student = user

    if student is not None and not demo_mode:
        existing = db.scalar(select(Application).where(Application.user_id == student.id))
        if existing is None:
            db.add(
                Application(
                    user=student,
                    source_institution_id=institution.id,
                    target_program_id=program.id,
                    status="draft",
                    application_type="muafiyet",
                    draft_payload={},
                )
            )
