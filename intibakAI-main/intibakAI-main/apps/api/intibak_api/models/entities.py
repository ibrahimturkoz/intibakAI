from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from intibak_api.models.base import Base
from intibak_api.models.retention import RetentionMixin


def _uuid() -> str:
    return str(uuid4())


class Student(RetentionMixin, Base):
    __tablename__ = "students"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    first_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    national_id: Mapped[str | None] = mapped_column(String(11), nullable=True)
    student_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)

    applications: Mapped[list["Application"]] = relationship(back_populates="student")


class Application(RetentionMixin, Base):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    student: Mapped[Student] = relationship(back_populates="applications")
    transcripts: Mapped[list["Transcript"]] = relationship(back_populates="application")
    decisions: Mapped[list["DecisionRecord"]] = relationship(back_populates="application")


class Transcript(RetentionMixin, Base):
    __tablename__ = "transcripts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    application_id: Mapped[str] = mapped_column(ForeignKey("applications.id"), nullable=False)
    storage_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    application: Mapped[Application] = relationship(back_populates="transcripts")


class DecisionRecord(RetentionMixin, Base):
    """Anonymous academic outcome kept after PII purge."""

    __tablename__ = "decision_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    application_id: Mapped[str] = mapped_column(ForeignKey("applications.id"), nullable=False)
    source_course_code: Mapped[str] = mapped_column(String(64), nullable=False)
    source_course_name: Mapped[str] = mapped_column(String(255), nullable=False)
    target_course_code: Mapped[str] = mapped_column(String(64), nullable=False)
    target_course_name: Mapped[str] = mapped_column(String(255), nullable=False)
    outcome: Mapped[str] = mapped_column(String(64), nullable=False)

    application: Mapped[Application] = relationship(back_populates="decisions")
