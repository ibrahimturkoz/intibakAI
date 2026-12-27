from __future__ import annotations

import re
from typing import Any

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+90|0)?[\s.-]*\(?5\d{2}\)?[\s.-]*\d{3}[\s.-]*\d{2}[\s.-]*\d{2}\b")
TCKN_CANDIDATE_RE = re.compile(r"\b[1-9]\d{10}\b")
STUDENT_NO_RE = re.compile(
    r"(?i)(?:(?:öğrenci|ogrenci)\s*(?:no|numarası|numarasi)|"
    r"student\s*(?:no|id|number))"
    r"\s*[:\-]?\s*\d{5,12}"
)
LABELED_NAME_RE = re.compile(
    r"(?i)((?:adı?\s*soyadı?|ad\s*soyad|(?:öğrenci|ogrenci)(?:nin)?\s*adı|"
    r"full\s*name|name)[ \t]*[:\-][ \t]*)"
    r"([A-Za-zÀ-ÿĞÜŞİÖÇğüşıöç]+(?:[ \t]+[A-Za-zÀ-ÿĞÜŞİÖÇğüşıöç]+){0,3})"
)

LLM_ALLOWED_KEYS = frozenset(
    {
        "course_name",
        "course_code",
        "credits",
        "credit",
        "ects",
        "akts",
        "content",
        "syllabus",
        "learning_outcomes",
        "source_course",
        "target_course",
        "courses",
        "items",
        "weekly_topics",
        "theory_hours",
        "practice_hours",
        "grade",
        "grade_raw",
        "grade_letter",
        "grade_coeff",
        "grade_hundred",
        "year",
        "language",
        "page",
        "document_id",
        "source_codes",
        "target_code",
        "target_program_ects",
        "application_type",
        "requested_maps",
        "source_courses",
        "target_courses",
    }
)

PII_FIELD_KEYS = frozenset(
    {
        "first_name",
        "last_name",
        "full_name",
        "name",
        "ad",
        "soyad",
        "ad_soyad",
        "national_id",
        "tckn",
        "tc",
        "tc_kimlik",
        "student_number",
        "student_no",
        "ogrenci_no",
        "email",
        "phone",
        "telefon",
        "address",
        "adres",
    }
)

REDACTED = "[REDACTED]"


def is_valid_tckn(value: str) -> bool:
    if not re.fullmatch(r"[1-9]\d{10}", value):
        return False
    digits = [int(char) for char in value]
    tenth = ((sum(digits[0:9:2]) * 7) - sum(digits[1:8:2])) % 10
    eleventh = sum(digits[:10]) % 10
    return tenth == digits[9] and eleventh == digits[10]


class PIIRedactor:
    """Rule-based local scrubber. LLM calls must go through this first."""

    def redact_text(self, text: str) -> str:
        redacted = EMAIL_RE.sub(REDACTED, text)
        redacted = PHONE_RE.sub(REDACTED, redacted)
        redacted = STUDENT_NO_RE.sub(REDACTED, redacted)
        redacted = LABELED_NAME_RE.sub(rf"\1{REDACTED}", redacted)
        redacted = TCKN_CANDIDATE_RE.sub(self._redact_tckn, redacted)
        return redacted

    def sanitize_for_llm(self, payload: Any) -> Any:
        return self._sanitize(payload)

    def _sanitize(self, value: Any) -> Any:
        if isinstance(value, dict):
            clean: dict[str, Any] = {}
            for key, item in value.items():
                normalized = str(key).strip().lower()
                if normalized in PII_FIELD_KEYS:
                    continue
                if normalized not in LLM_ALLOWED_KEYS:
                    continue
                clean[key] = self._sanitize(item)
            return clean
        if isinstance(value, list):
            return [self._sanitize(item) for item in value]
        if isinstance(value, str):
            return self.redact_text(value)
        return value

    @staticmethod
    def _redact_tckn(match: re.Match[str]) -> str:
        candidate = match.group(0)
        if is_valid_tckn(candidate):
            return REDACTED
        return candidate
