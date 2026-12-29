"""Parser agent: normalize a synthetic case and keep documents as data."""

from __future__ import annotations

from intibak_api.agents.injection import scan_untrusted
from intibak_api.agents.schemas import CaseInput, ParsedCase
from intibak_api.agents.scope import assert_default_flow


def parse_case(payload: CaseInput | dict[str, object]) -> ParsedCase:
    case = payload if isinstance(payload, CaseInput) else CaseInput.model_validate(payload)
    application_type = assert_default_flow(case.application_type, degree_level=case.degree_level)
    parts = [case.notes]
    for course in [*case.source_courses, *case.target_courses]:
        parts.append(course.name)
        parts.extend(course.content.weekly_topics)
        parts.extend(course.content.learning_outcomes)
        parts.extend(
            ref.excerpt for ref in (course.source, course.content.source) if ref is not None
        )
    blob = " ".join(parts)
    return ParsedCase(
        case_id=case.case_id,
        application_type=application_type,
        degree_level=case.degree_level,
        target_program_ects=case.target_program_ects,
        source_courses=case.source_courses,
        target_courses=case.target_courses,
        requested_maps=case.requested_maps,
        rule_5_8_context=case.rule_5_8_context,
        closed_faculty_package=case.closed_faculty_package,
        transcript_document_id=case.transcript_document_id,
        injection_flags=scan_untrusted(blob),
    )
