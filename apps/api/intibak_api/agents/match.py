"""Matcher agent: three content signals, source citation, no exact-name requirement."""

from __future__ import annotations

import re
from collections.abc import Iterable

from intibak_api.agents.rules import RuleTable
from intibak_api.agents.schemas import (
    CourseRecord,
    MatcherOutput,
    MatchProposal,
    ParsedCase,
    RequestedMap,
    SignalScores,
    SourceRef,
)

_TOKEN = re.compile(r"[a-zA-ZçğıöşüÇĞİÖŞÜ0-9]{3,}")


def _tokens(values: Iterable[str]) -> set[str]:
    found: set[str] = set()
    for value in values:
        found.update(token.casefold() for token in _TOKEN.findall(value))
    return found


def _jaccard(left: set[str], right: set[str]) -> float | None:
    if not left or not right:
        return None
    union = left | right
    if not union:
        return None
    return round(len(left & right) / len(union), 4)


def _hours(course: CourseRecord) -> int | None:
    theory = course.content.theory_hours
    practice = course.content.practice_hours
    if theory is None and practice is None:
        return None
    return (theory or 0) + (practice or 0)


def _ects_hours_signal(
    sources: list[CourseRecord],
    target: CourseRecord,
    topic_score: float | None,
) -> float | None:
    if topic_score is None:
        return None
    source_ects = [course.ects for course in sources if course.ects is not None]
    if not source_ects or target.ects is None:
        return None
    ects_sum = sum(source_ects)
    deficit = target.ects - ects_sum
    ects_score = 1.0 if deficit <= 1 else max(0.0, 1.0 - (deficit - 1) / max(target.ects, 1))
    source_hours = [_hours(course) for course in sources]
    target_hours = _hours(target)
    if target_hours is None or any(item is None for item in source_hours):
        hours_score = 1.0
    else:
        hours_sum = sum(item or 0 for item in source_hours)
        hours_score = 1.0 if hours_sum >= target_hours - 1 else hours_sum / max(target_hours, 1)
    return round((topic_score + ects_score + hours_score) / 3, 4)


def _course_map(courses: list[CourseRecord]) -> dict[str, CourseRecord]:
    return {course.code: course for course in courses}


def _refs(sources: list[CourseRecord], target: CourseRecord) -> list[SourceRef]:
    refs: list[SourceRef] = []
    for course in [*sources, target]:
        if course.content.source is not None:
            refs.append(course.content.source)
        elif course.source is not None:
            refs.append(course.source)
    if not refs:
        raise ValueError("unsourced matcher claim rejected")
    return refs


def score_map(
    mapping: RequestedMap,
    parsed: ParsedCase,
    rules: RuleTable,
) -> MatchProposal:
    source_index = _course_map(parsed.source_courses)
    target_index = _course_map(parsed.target_courses)
    sources = [source_index[code] for code in mapping.source_codes]
    target = target_index[mapping.target_code]
    weekly = _jaccard(
        _tokens(topic for course in sources for topic in course.content.weekly_topics),
        _tokens(target.content.weekly_topics),
    )
    outcomes = _jaccard(
        _tokens(item for course in sources for item in course.content.learning_outcomes),
        _tokens(target.content.learning_outcomes),
    )
    topic = _jaccard(
        _tokens(
            [
                *[course.name for course in sources],
                *[topic for course in sources for topic in course.content.weekly_topics],
            ]
        ),
        _tokens([target.name, *target.content.weekly_topics]),
    )
    topic_ects = _ects_hours_signal(sources, target, topic)
    missing = [
        name
        for name, value in (
            ("weekly_topics", weekly),
            ("learning_outcomes", outcomes),
            ("topic_ects_hours", topic_ects),
        )
        if value is None
    ]
    present = [value for value in (weekly, outcomes, topic_ects) if value is not None]
    combined = round(sum(present) / 3, 4) if len(present) == 3 else None
    low = rules.defaults.ambiguous_score_low
    high = rules.defaults.ambiguous_score_high
    ambiguous = bool(missing) or (combined is not None and low <= combined <= high)
    refs = _refs(sources, target)
    names_equal = all(course.name.casefold() == target.name.casefold() for course in sources)
    rationale = (
        "Icerik uyumu uc sinyalle hesaplandi: haftalik konular, kazanimlar, konu+AKTS/saat. "
        f"Ders adi birebir eslesme zorunlu degil (ad esitligi={names_equal})."
    )
    if parsed.injection_flags:
        rationale += " Belge icindeki talimat benzeri ifadeler yok sayildi."
    return MatchProposal(
        source_codes=mapping.source_codes,
        source_names=[course.name for course in sources],
        target_code=target.code,
        target_name=target.name,
        signals=SignalScores(
            weekly_topics=weekly,
            learning_outcomes=outcomes,
            topic_ects_hours=topic_ects,
            combined=combined,
            missing_signals=missing,
        ),
        rationale=rationale,
        sources=refs,
        name_exact_match=names_equal,
        ambiguous=ambiguous,
    )


def match_case(parsed: ParsedCase, rules: RuleTable) -> MatcherOutput:
    source_codes = {course.code for course in parsed.source_courses}
    target_codes = {course.code for course in parsed.target_courses}
    matches: list[MatchProposal] = []
    for mapping in parsed.requested_maps:
        if any(code not in source_codes for code in mapping.source_codes):
            raise ValueError("matcher cannot invent source courses")
        if mapping.target_code not in target_codes:
            raise ValueError("matcher cannot invent target courses")
        proposal = score_map(mapping, parsed, rules)
        if not proposal.sources:
            raise ValueError("unsourced matcher claim rejected")
        matches.append(proposal)
    return MatcherOutput(matches=matches)
