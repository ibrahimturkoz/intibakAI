from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from intibak_api.crypto.fields import EncryptedStr
from intibak_api.models.base import Base, SoftDeleteMixin, TimestampMixin
from intibak_api.models.retention import RetentionMixin

JsonType = JSON().with_variant(JSONB(), "postgresql")


class Role(TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "roles"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)

    users: Mapped[list["User"]] = relationship(back_populates="role")


class Institution(TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "institutions"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    country_code: Mapped[str] = mapped_column(String(2), nullable=False, default="TR")

    programs: Mapped[list["Program"]] = relationship(back_populates="institution")


class Program(TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "programs"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    institution_id: Mapped[UUID] = mapped_column(ForeignKey("institutions.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    degree_level: Mapped[str] = mapped_column(String(32), nullable=False, default="bachelor")

    institution: Mapped[Institution] = relationship(back_populates="programs")
    courses: Mapped[list["Course"]] = relationship(back_populates="program")


class Course(TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "courses"
    __table_args__ = (UniqueConstraint("program_id", "code", name="uq_courses_program_code"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    program_id: Mapped[UUID] = mapped_column(ForeignKey("programs.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    credits: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    ects: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)

    program: Mapped[Program] = relationship(back_populates="courses")
    syllabi: Mapped[list["Syllabus"]] = relationship(back_populates="course")


class Syllabus(TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "syllabi"
    __table_args__ = (UniqueConstraint("course_id", "version", name="uq_syllabi_course_version"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    course_id: Mapped[UUID] = mapped_column(ForeignKey("courses.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    academic_year: Mapped[str | None] = mapped_column(String(16), nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)

    course: Mapped[Course] = relationship(back_populates="syllabi")


class User(TimestampMixin, RetentionMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_created_at", "created_at"),
        Index("ix_users_role_id", "role_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id"), nullable=False)
    auth_subject: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    national_id: Mapped[str | None] = mapped_column(EncryptedStr(), nullable=True)
    student_number: Mapped[str | None] = mapped_column(EncryptedStr(), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    program_id: Mapped[UUID | None] = mapped_column(ForeignKey("programs.id"), nullable=True)

    role: Mapped[Role] = relationship(back_populates="users")
    applications: Mapped[list["Application"]] = relationship(back_populates="user")


class Application(TimestampMixin, RetentionMixin, Base):
    __tablename__ = "applications"
    __table_args__ = (
        CheckConstraint(
            "application_type IN ('muafiyet', 'dgs', 'yatay_gecis')",
            name="ck_applications_application_type",
        ),
        Index("ix_applications_status", "status"),
        Index("ix_applications_user_id", "user_id"),
        Index("ix_applications_created_at", "created_at"),
        Index("ix_applications_status_created_at", "status", "created_at"),
        Index("ix_applications_application_type", "application_type"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    source_institution_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("institutions.id"),
        nullable=True,
    )
    target_program_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("programs.id"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    application_type: Mapped[str] = mapped_column(String(32), nullable=False, default="muafiyet")
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    draft_payload: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False, default=dict)
    recommendation_payload: Mapped[dict[str, Any] | None] = mapped_column(JsonType, nullable=True)
    submit_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    missing_docs: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    review_flags: Mapped[list[Any]] = mapped_column(JsonType, nullable=False, default=list)

    user: Mapped[User] = relationship(back_populates="applications")
    documents: Mapped[list["Document"]] = relationship(back_populates="application")
    matches: Mapped[list["Match"]] = relationship(back_populates="application")
    decisions: Mapped[list["Decision"]] = relationship(back_populates="application")
    reports: Mapped[list["Report"]] = relationship(back_populates="application")


class Document(TimestampMixin, RetentionMixin, Base):
    """Uploaded file. Original filenames are never stored (they often contain names)."""

    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_application_id", "application_id"),
        Index("ix_documents_content_sha256", "content_sha256"),
        Index("ix_documents_status", "status"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(32), nullable=False, default="transcript")
    storage_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending_upload")
    scan_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    progress: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    readability_score: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    needs_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)

    application: Mapped[Application] = relationship(back_populates="documents")
    extractions: Mapped[list["Extraction"]] = relationship(back_populates="document")


class Extraction(TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "extractions"
    __table_args__ = (Index("ix_extractions_document_id", "document_id"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    document_id: Mapped[UUID] = mapped_column(ForeignKey("documents.id"), nullable=False)
    extractor_version: Mapped[str] = mapped_column(String(64), nullable=False, default="v1")
    payload: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False, default=dict)
    confidence: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    needs_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    document: Mapped[Document] = relationship(back_populates="extractions")


class Match(TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "matches"
    __table_args__ = (Index("ix_matches_application_id", "application_id"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), nullable=False)
    source_course_code: Mapped[str] = mapped_column(String(64), nullable=False)
    source_course_name: Mapped[str] = mapped_column(String(255), nullable=False)
    target_course_id: Mapped[UUID | None] = mapped_column(ForeignKey("courses.id"), nullable=True)
    target_course_code: Mapped[str] = mapped_column(String(64), nullable=False)
    target_course_name: Mapped[str] = mapped_column(String(255), nullable=False)
    content_score: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)
    ects_score: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)

    application: Mapped[Application] = relationship(back_populates="matches")
    decisions: Mapped[list["Decision"]] = relationship(back_populates="match")


class Decision(TimestampMixin, RetentionMixin, Base):
    """Anonymous academic outcome kept after PII purge. Human review is required."""

    __tablename__ = "decisions"
    __table_args__ = (Index("ix_decisions_application_id", "application_id"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), nullable=False)
    match_id: Mapped[UUID | None] = mapped_column(ForeignKey("matches.id"), nullable=True)
    reviewer_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    source_course_code: Mapped[str] = mapped_column(String(64), nullable=False)
    source_course_name: Mapped[str] = mapped_column(String(255), nullable=False)
    target_course_code: Mapped[str] = mapped_column(String(64), nullable=False)
    target_course_name: Mapped[str] = mapped_column(String(255), nullable=False)
    outcome: Mapped[str] = mapped_column(String(64), nullable=False)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_suggested: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    exception_kind: Mapped[str | None] = mapped_column(String(32), nullable=True)
    undone_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    application: Mapped[Application] = relationship(back_populates="decisions")
    match: Mapped[Match | None] = relationship(back_populates="decisions")


class Report(TimestampMixin, RetentionMixin, Base):
    """System copy of a decision-support report. Official student files stay in YÖD-0006."""

    __tablename__ = "reports"
    __table_args__ = (
        Index("ix_reports_application_id", "application_id"),
        CheckConstraint(
            "status IN ('pending', 'ready', 'superseded', 'failed')",
            name="ck_reports_status",
        ),
        CheckConstraint("copy_scope = 'system_copy'", name="ck_reports_copy_scope"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), nullable=False)
    generated_by_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    storage_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    excel_storage_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    server_signature: Mapped[str | None] = mapped_column(String(64), nullable=True)
    snapshot_payload: Mapped[dict[str, Any] | None] = mapped_column(JsonType, nullable=True)
    copy_scope: Mapped[str] = mapped_column(String(32), nullable=False, default="system_copy")
    official_archive: Mapped[str] = mapped_column(String(32), nullable=False, default="YOD-0006")
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    application: Mapped[Application] = relationship(back_populates="reports")


class AuditLog(Base):
    """Append-only audit trail. Updates and deletes are blocked."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_created_at", "created_at"),
        Index("ix_audit_logs_actor_user_id", "actor_user_id"),
        Index("ix_audit_logs_resource", "resource_type", "resource_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    actor_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False, default=dict)


class RegulationRule(TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "regulation_rules"
    __table_args__ = (
        UniqueConstraint("code", "version", name="uq_regulation_rules_code_version"),
        Index("ix_regulation_rules_code_active", "code", "is_active"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False, default=dict)
    effective_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class KvkkAcknowledgement(TimestampMixin, Base):
    """Aydinlatma okundu kaydi. Isleme dayanagi acik riza degildir."""

    __tablename__ = "kvkk_acknowledgements"
    __table_args__ = (
        UniqueConstraint("user_id", "notice_version", name="uq_kvkk_ack_user_version"),
        Index("ix_kvkk_ack_user_id", "user_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    notice_version: Mapped[str] = mapped_column(String(32), nullable=False)
    legal_basis: Mapped[str] = mapped_column(String(64), nullable=False)


class OptionalConsent(TimestampMixin, Base):
    """Yalniz istege bagli isler: anonim pilot olcumu ve bildirim."""

    __tablename__ = "optional_consents"
    __table_args__ = (
        UniqueConstraint("user_id", "purpose", name="uq_optional_consent_user_purpose"),
        Index("ix_optional_consents_user_id", "user_id"),
        CheckConstraint(
            "purpose IN ('pilot_metrics', 'notifications')",
            name="ck_optional_consents_purpose",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    purpose: Mapped[str] = mapped_column(String(32), nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Notification(TimestampMixin, Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_id", "user_id"),
        Index("ix_notifications_user_read", "user_id", "read_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    application_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("applications.id"), nullable=True
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str] = mapped_column(String(500), nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Feedback(TimestampMixin, Base):
    __tablename__ = "feedback"
    __table_args__ = (Index("ix_feedback_user_id", "user_id"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    page: Mapped[str] = mapped_column(String(160), nullable=False, default="/")
    message: Mapped[str] = mapped_column(String(2000), nullable=False)


class UsageCost(TimestampMixin, Base):
    """Per-application OCR/LLM usage. estimated_usd is 0 until unit prices are configured."""

    __tablename__ = "usage_costs"
    __table_args__ = (
        Index("ix_usage_costs_application_id", "application_id"),
        Index("ix_usage_costs_created_at", "created_at"),
        CheckConstraint("kind IN ('ocr', 'llm')", name="ck_usage_costs_kind"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    units: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unit_name: Mapped[str] = mapped_column(String(32), nullable=False)
    estimated_usd: Mapped[float] = mapped_column(Numeric(12, 6), nullable=False, default=0)
    provider: Mapped[str] = mapped_column(String(32), nullable=False, default="mock")
