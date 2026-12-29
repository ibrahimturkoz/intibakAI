"""Build a report snapshot. AI suggestion and commission decision stay in separate fields."""

from __future__ import annotations

from typing import Any

from intibak_api.applications.schemas import AI_DISCLAIMER
from intibak_api.models.entities import Application, Decision
from intibak_api.reports.language import assert_safe_report_text
from intibak_api.reports.metrics import measurement_appendix

INSTITUTION = "Bartın Üniversitesi"
REPORT_TITLE = "İntibak / denklik karar destek raporu"
WORKLOAD_NOTE = (
    "Bu çıktı ön inceleme yükünün azalmasına yardımcı olan karar destek raporudur. "
    "Nihai değerlendirme komisyondadır."
)
SYNTHETIC_NOTE = (
    "Bu rapor sentetik geliştirme verisiyle üretilmiştir. "
    "Gerçek veya anonim vaka, veri izni gelmeden rapora konmaz."
)
OFFICIAL_FILE_NOTE = (
    "Sistem rapor kopyası resmî öğrenci dosyasından ayrıdır. Resmî dosya YÖD-0006 sürecinde kalır."
)
TYPE_LABELS = {
    "muafiyet": "Ders muafiyeti",
    "dgs": "DGS",
    "yatay_gecis": "Yatay geçiş",
}
DISPOSITION_LABELS = {
    "muaf_onerisi": "Muafiyet önerisi",
    "ret_onerisi": "Ret önerisi",
    "komisyona_birak": "Komisyona bırak",
}
OUTCOME_LABELS = {
    "onay": "Onay",
    "red": "Red",
    "degisiklik": "Değişiklik",
    "istisna": "İstisna",
}
TABLE_LABELS = {
    "yok_four_to_hundred": "YÖK 4'lük dönüşüm",
    "source_hundred": "Üniversite 100'lük tablo",
    "source_letter_range": "Üniversite harf aralığı",
    "pass_only": "Başarılı/geçer",
    "none": "Dönüşüm yok",
}
EXCEPTION_LABELS = {
    "ects_cap": "%50 AKTS istisnası",
    "merge": "2'den fazla kaynak birleştirme",
    "multi_target": "Bir kaynağın birden fazla hedefe sayılması",
}
PENDING_DECISION = "Komisyon kararı bekleniyor"


class ReportBuildError(ValueError):
    """Raised when a report cannot be built from the current application."""


def is_synthetic_application(application: Application) -> bool:
    payload = application.draft_payload or {}
    case_id = str(payload.get("case_id") or "")
    return case_id.startswith("synth")


def _live_decisions(application: Application) -> list[Decision]:
    return [
        row for row in application.decisions if row.deleted_at is None and row.undone_at is None
    ]


def _course_name(payload: dict[str, Any], key: str, code: str) -> str:
    for course in payload.get(key, []):
        if course.get("code") == code:
            return str(course.get("name") or code)
    return code


def _match_decision(item: dict[str, Any], decisions: list[Decision]) -> Decision | None:
    source = "+".join(str(code) for code in item.get("source_codes", []))
    target = str(item.get("target_code") or "")
    exact = [
        row
        for row in decisions
        if row.exception_kind is None
        and row.target_course_code == target
        and row.source_course_code == source
    ]
    if exact:
        return sorted(exact, key=lambda row: row.created_at)[-1]
    fallback = [
        row for row in decisions if row.exception_kind is None and row.target_course_code == target
    ]
    if fallback:
        return sorted(fallback, key=lambda row: row.created_at)[-1]
    return None


def _grade_fields(item: dict[str, Any], payload: dict[str, Any]) -> dict[str, str]:
    grade = item.get("grade") or {}
    raw = grade.get("raw")
    if not raw:
        codes = item.get("source_codes") or []
        raws = []
        for course in payload.get("source_courses", []):
            if course.get("code") in codes and course.get("grade_raw"):
                raws.append(str(course["grade_raw"]))
        raw = ", ".join(raws) if raws else None
    table = str(grade.get("table") or "none")
    converted_letter = grade.get("converted_letter")
    converted_hundred = grade.get("converted_hundred")
    converted = "—"
    if converted_letter or converted_hundred is not None:
        hundred = converted_hundred if converted_hundred is not None else "—"
        converted = f"{converted_letter or '—'} / {hundred}"
    return {
        "raw_grade": str(raw) if raw else "—",
        "grade_table": table,
        "grade_table_label": TABLE_LABELS.get(table, table),
        "converted_grade": converted,
    }


def build_report_snapshot(application: Application) -> dict[str, Any]:
    if application.recommendation_payload is None:
        raise ReportBuildError("recommendation_required")
    if not is_synthetic_application(application):
        raise ReportBuildError("synthetic_only")
    recommendation = application.recommendation_payload
    if recommendation.get("final_decision") is not None or recommendation.get("kind") != "oneri":
        raise ReportBuildError("ai_output_cannot_be_decision")
    payload = application.draft_payload or {}
    decisions = _live_decisions(application)
    rows: list[dict[str, Any]] = []
    for item in recommendation.get("items", []):
        decision = _match_decision(item, decisions)
        source_codes = [str(code) for code in item.get("source_codes", [])]
        target_code = str(item.get("target_code") or "")
        disposition = str(item.get("disposition") or "")
        commission_outcome = decision.outcome if decision else None
        commission_label = (
            OUTCOME_LABELS.get(commission_outcome, commission_outcome)
            if commission_outcome
            else PENDING_DECISION
        )
        built = {
            "source_codes": source_codes,
            "source_names": [
                _course_name(payload, "source_courses", code) for code in source_codes
            ],
            "target_code": target_code,
            "target_name": _course_name(payload, "target_courses", target_code),
            "ai_suggestion": disposition,
            "ai_suggestion_label": DISPOSITION_LABELS.get(disposition, disposition),
            "ai_rationale": str(item.get("rationale") or ""),
            "commission_decision": commission_outcome,
            "commission_decision_label": commission_label,
            "commission_rationale": (decision.rationale if decision else None),
            **_grade_fields(item, payload),
        }
        if built["ai_suggestion_label"] == built["commission_decision_label"]:
            raise ReportBuildError("ai_suggestion_must_not_look_like_decision")
        rows.append(built)
    exceptions = []
    for decision_row in decisions:
        if not decision_row.exception_kind:
            continue
        exceptions.append(
            {
                "kind": decision_row.exception_kind,
                "kind_label": EXCEPTION_LABELS.get(
                    decision_row.exception_kind, decision_row.exception_kind
                ),
                "source_course_code": decision_row.source_course_code,
                "target_course_code": decision_row.target_course_code,
                "commission_rationale": decision_row.rationale,
            }
        )
    snapshot = {
        "institution": INSTITUTION,
        "title": REPORT_TITLE,
        "application_id": str(application.id),
        "application_type": application.application_type,
        "application_type_label": TYPE_LABELS.get(
            application.application_type, application.application_type
        ),
        "rule_version": str(recommendation.get("rule_version") or ""),
        "synthetic": True,
        "synthetic_note": SYNTHETIC_NOTE,
        "ai_disclaimer": AI_DISCLAIMER,
        "workload_note": WORKLOAD_NOTE,
        "official_file_note": OFFICIAL_FILE_NOTE,
        "commission_status": (
            "Komisyon işlemi kaydedildi" if application.status == "decided" else PENDING_DECISION
        ),
        "rows": rows,
        "exceptions": exceptions,
        "metrics": measurement_appendix(),
        "pii": None,
    }
    blob = str(snapshot)
    assert_safe_report_text(blob)
    return snapshot
