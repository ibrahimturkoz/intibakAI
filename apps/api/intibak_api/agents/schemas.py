"""Structured contracts for parser, matcher, policy and summary agents."""

from __future__ import annotations

import unicodedata
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from intibak_api.agents.injection import has_hidden_characters
from intibak_api.agents.scope import ApplicationType

SuggestionKind = Literal["oneri"]
CommissionStatus = Literal["komisyon karari bekleniyor"]
ItemDisposition = Literal["muaf_onerisi", "ret_onerisi", "komisyona_birak"]
PROMPT_VERSION = "v1"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


def _identifier(value: str) -> str:
    if has_hidden_characters(value):
        raise ValueError("identifier contains hidden or control characters")
    return unicodedata.normalize("NFC", value)


class SourceRef(StrictModel):
    document_id: str = Field(min_length=1, max_length=128)
    page: int = Field(ge=1)
    excerpt: str = Field(default="", max_length=500)

    @field_validator("document_id")
    @classmethod
    def _clean_document_id(cls, value: str) -> str:
        return _identifier(value)


class CourseContent(StrictModel):
    weekly_topics: list[str] = Field(default_factory=list, max_length=32)
    learning_outcomes: list[str] = Field(default_factory=list, max_length=32)
    theory_hours: int | None = Field(default=None, ge=0, le=40)
    practice_hours: int | None = Field(default=None, ge=0, le=40)
    language: str = Field(default="tr", max_length=8)
    approved_turkish: bool = True
    source: SourceRef | None = None


class CourseRecord(StrictModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=255)
    ects: float | None = Field(default=None, ge=0, le=60)
    grade_raw: str | None = Field(default=None, max_length=16)
    grade_letter: str | None = Field(default=None, max_length=8)
    grade_coeff: float | None = Field(default=None, ge=0, le=4)
    grade_hundred: float | None = Field(default=None, ge=0, le=100)
    year: int | None = Field(default=None, ge=1990, le=2100)
    content: CourseContent = Field(default_factory=CourseContent)
    source: SourceRef | None = None

    @field_validator("code")
    @classmethod
    def _clean_code(cls, value: str) -> str:
        return _identifier(value)


class RequestedMap(StrictModel):
    source_codes: list[str] = Field(min_length=1, max_length=8)
    target_code: str = Field(min_length=1, max_length=64)
    commission_merge_rationale: str | None = Field(default=None, max_length=1000)
    commission_multi_target_rationale: str | None = Field(default=None, max_length=1000)

    @field_validator("source_codes")
    @classmethod
    def _unique_sources(cls, value: list[str]) -> list[str]:
        cleaned = [_identifier(code) for code in value]
        if len(set(cleaned)) != len(cleaned):
            raise ValueError("duplicate source course in one mapping")
        return cleaned

    @field_validator("target_code")
    @classmethod
    def _clean_target(cls, value: str) -> str:
        return _identifier(value)


class CaseInput(StrictModel):
    case_id: str = Field(min_length=1, max_length=64)
    application_type: str
    degree_level: str = "bachelor"
    target_program_ects: float = Field(gt=0, le=400)
    source_courses: list[CourseRecord] = Field(min_length=1, max_length=200)
    target_courses: list[CourseRecord] = Field(min_length=1, max_length=200)
    requested_maps: list[RequestedMap] = Field(min_length=1, max_length=200)
    rule_5_8_context: bool = False
    closed_faculty_package: bool = False
    transcript_document_id: str = "synth-transcript"
    notes: str = Field(default="", max_length=2000)

    @field_validator("application_type")
    @classmethod
    def _type_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("application_type is required")
        return value

    @model_validator(mode="after")
    def _unique_courses(self) -> CaseInput:
        for courses in (self.source_courses, self.target_courses):
            codes = [course.code for course in courses]
            if len(set(codes)) != len(codes):
                raise ValueError("duplicate course code")
        maps = [(tuple(item.source_codes), item.target_code) for item in self.requested_maps]
        if len(set(maps)) != len(maps):
            raise ValueError("duplicate requested mapping")
        return self


class ParsedCase(StrictModel):
    case_id: str
    application_type: ApplicationType
    degree_level: str
    target_program_ects: float
    source_courses: list[CourseRecord]
    target_courses: list[CourseRecord]
    requested_maps: list[RequestedMap]
    rule_5_8_context: bool
    closed_faculty_package: bool
    transcript_document_id: str
    injection_flags: list[str] = Field(default_factory=list)


class SignalScores(StrictModel):
    weekly_topics: float | None = Field(default=None, ge=0, le=1)
    learning_outcomes: float | None = Field(default=None, ge=0, le=1)
    topic_ects_hours: float | None = Field(default=None, ge=0, le=1)
    combined: float | None = Field(default=None, ge=0, le=1)
    missing_signals: list[str] = Field(default_factory=list)


class MatchProposal(StrictModel):
    source_codes: list[str]
    source_names: list[str]
    target_code: str
    target_name: str
    signals: SignalScores
    rationale: str = Field(min_length=1, max_length=2000)
    sources: list[SourceRef] = Field(min_length=1)
    name_exact_match: bool
    ambiguous: bool


class MatcherOutput(StrictModel):
    matches: list[MatchProposal]


class GradeConversion(StrictModel):
    raw: str | None
    table: Literal[
        "source_hundred", "source_letter_range", "yok_four_to_hundred", "pass_only", "none"
    ]
    converted_letter: str | None
    converted_hundred: float | None
    converted_coeff: float | None


class PolicyItem(StrictModel):
    source_codes: list[str]
    target_code: str
    disposition: ItemDisposition
    suggested_letter: str | None = None
    flags: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    rule_ids: list[str] = Field(default_factory=list)
    grade: GradeConversion
    ects_sum: float | None = None
    cap_ratio: float | None = None


class PolicyOutput(StrictModel):
    items: list[PolicyItem]
    exempt_ects_ratio: float
    cap_exceeded: bool
    exception_candidate: bool
    rule_version: str


class RecommendationItem(StrictModel):
    source_codes: list[str]
    target_code: str
    disposition: ItemDisposition
    rationale: str
    sources: list[SourceRef]
    signals: SignalScores
    flags: list[str]
    grade: GradeConversion
    rule_ids: list[str]


class Recommendation(StrictModel):
    case_id: str
    kind: SuggestionKind = "oneri"
    commission_status: CommissionStatus = "komisyon karari bekleniyor"
    final_decision: None = None
    application_type: ApplicationType
    rule_version: str
    prompt_version: str = PROMPT_VERSION
    model_name: str
    items: list[RecommendationItem]
    flags: list[str] = Field(default_factory=list)
    summary: str

    @model_validator(mode="after")
    def _never_final(self) -> Recommendation:
        if self.final_decision is not None:
            raise ValueError("AI output cannot contain a final decision")
        if self.kind != "oneri":
            raise ValueError("AI output must remain a suggestion")
        return self
