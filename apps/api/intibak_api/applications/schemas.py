from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from intibak_api.documents.schemas import DocumentOut

ApplicationType = Literal["muafiyet", "dgs", "yatay_gecis"]
DecisionOutcome = Literal["onay", "red", "degisiklik"]
ExceptionKind = Literal["ects_cap", "merge", "multi_target"]
ConsentPurpose = Literal["pilot_metrics", "notifications"]

AI_DISCLAIMER = "AI önerisi, nihai karar komisyonundur"
KVKK_NOTICE_VERSION = "taslak-2026-12"
KVKK_LEGAL_BASIS = "kanun_hukuki_yukumluluk_ogrenci_hakki"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ApplicationCreate(StrictModel):
    application_type: ApplicationType = "muafiyet"


class DraftPatch(StrictModel):
    application_type: ApplicationType | None = None
    draft_payload: dict[str, Any] | None = None
    synthetic_case_id: str | None = Field(default=None, max_length=64)


class SubmitRequest(StrictModel):
    idempotency_key: str | None = Field(default=None, max_length=64)


class SubmitAccepted(BaseModel):
    job_id: str
    application_id: UUID
    status: str
    accepted: bool = True


class SyntheticAttach(StrictModel):
    case_id: str = Field(min_length=1, max_length=64)


class DecisionWrite(StrictModel):
    target_code: str = Field(min_length=1, max_length=64)
    source_codes: list[str] = Field(min_length=1, max_length=8)
    outcome: DecisionOutcome
    rationale: str = Field(min_length=8, max_length=2000)
    target_course_name: str | None = Field(default=None, max_length=255)


class ExceptionWrite(StrictModel):
    kind: ExceptionKind
    rationale: str = Field(min_length=8, max_length=2000)
    source_codes: list[str] = Field(default_factory=list, max_length=8)
    target_codes: list[str] = Field(default_factory=list, max_length=8)


class ConsentWrite(StrictModel):
    purpose: ConsentPurpose
    granted: bool


class FeedbackWrite(StrictModel):
    message: str = Field(min_length=4, max_length=2000)
    page: str = Field(default="/", max_length=160)


class ApplicationSummary(BaseModel):
    id: UUID
    application_type: str
    status: str
    missing_docs: bool
    submitted_at: datetime | None
    decided_at: datetime | None
    created_at: datetime
    updated_at: datetime
    ai_disclaimer: str = AI_DISCLAIMER


class DecisionOut(BaseModel):
    id: UUID
    source_course_code: str
    source_course_name: str
    target_course_code: str
    target_course_name: str
    outcome: str
    rationale: str | None
    ai_suggested: bool
    exception_kind: str | None
    undone_at: datetime | None
    created_at: datetime


class ApplicationDetail(ApplicationSummary):
    draft_payload: dict[str, Any]
    recommendation: dict[str, Any] | None
    review_flags: list[Any]
    documents: list[DocumentOut]
    decisions: list[DecisionOut]
    commission_status: str
    next_step: str
