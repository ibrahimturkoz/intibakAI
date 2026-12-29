"""Reject matcher output that is not grounded in the parsed case."""

from __future__ import annotations

from intibak_api.agents.schemas import CourseRecord, MatcherOutput, ParsedCase


class GroundingError(ValueError):
    """Raised when an agent invents a mapping or cites an unknown source."""


def citations(course: CourseRecord) -> set[tuple[str, int]]:
    refs = (course.source, course.content.source)
    return {(ref.document_id, ref.page) for ref in refs if ref is not None}


def assert_grounded(parsed: ParsedCase, matches: MatcherOutput) -> MatcherOutput:
    sources = {course.code: course for course in parsed.source_courses}
    targets = {course.code: course for course in parsed.target_courses}
    expected = [(tuple(item.source_codes), item.target_code) for item in parsed.requested_maps]
    produced = [(tuple(item.source_codes), item.target_code) for item in matches.matches]
    if sorted(produced) != sorted(expected):
        raise GroundingError("matcher output does not match the requested mappings")
    for match in matches.matches:
        source_refs: set[tuple[str, int]] = set()
        for code in match.source_codes:
            source_refs |= citations(sources[code])
        allowed = source_refs | citations(targets[match.target_code])
        cited = {(ref.document_id, ref.page) for ref in match.sources}
        if not cited or not cited <= allowed:
            raise GroundingError("unsourced or unknown citation rejected")
        if not cited & source_refs:
            raise GroundingError("unsourced matcher claim rejected: no source course citation")
    return matches
