"""Unit tests for the deterministic rule engine: ECTS, grades, merge and multi-target."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from intibak_api.agents.grade import (
    band_from_coeff,
    convert_grade,
    letter_from_hundred,
    yok_coeff_to_hundred,
)
from intibak_api.agents.policy import apply_policy
from intibak_api.agents.rules import RulesLoadError, RuleTable, load_rule_table
from intibak_api.agents.schemas import (
    CourseRecord,
    MatcherOutput,
    MatchProposal,
    ParsedCase,
    PolicyOutput,
    RequestedMap,
    SignalScores,
    SourceRef,
)
from intibak_api.config import Settings
from pydantic import ValidationError

RULES = load_rule_table(settings=Settings(llm_provider="mock"))


def _course(code: str, ects: float | None = 5, grade: str | None = "BB") -> CourseRecord:
    return CourseRecord(code=code, name=code, ects=ects, grade_raw=grade)


def _run(
    sources: list[CourseRecord],
    targets: list[CourseRecord],
    maps: list[RequestedMap],
    *,
    program_ects: float = 240,
    score: float = 0.95,
    ambiguous: bool = False,
    rules: RuleTable = RULES,
) -> PolicyOutput:
    parsed = ParsedCase(
        case_id="unit",
        application_type="muafiyet",
        degree_level="bachelor",
        target_program_ects=program_ects,
        source_courses=sources,
        target_courses=targets,
        requested_maps=maps,
        rule_5_8_context=False,
        closed_faculty_package=False,
        transcript_document_id="unit-doc",
    )
    matches = MatcherOutput(
        matches=[
            MatchProposal(
                source_codes=item.source_codes,
                source_names=item.source_codes,
                target_code=item.target_code,
                target_name=item.target_code,
                signals=SignalScores(
                    weekly_topics=score,
                    learning_outcomes=score,
                    topic_ects_hours=score,
                    combined=score,
                ),
                rationale="unit",
                sources=[SourceRef(document_id="unit-doc", page=1)],
                name_exact_match=False,
                ambiguous=ambiguous,
            )
            for item in maps
        ]
    )
    return apply_policy(parsed, matches, rules)


def _single(source: CourseRecord, target: CourseRecord, **kwargs: object) -> PolicyOutput:
    mapping = RequestedMap(source_codes=[source.code], target_code=target.code)
    return _run([source], [target], [mapping], **kwargs)  # type: ignore[arg-type]


def test_rule_table_loads_defaults_and_rejects_unknown_rule() -> None:
    assert RULES.defaults.human_decision_required is True
    assert RULES.defaults.max_ects_deficit == 1
    assert RULES.defaults.min_grade_coeff_ug == 2.0
    assert RULES.defaults.max_merged_source_courses == 2
    assert RULES.defaults.one_source_maps_to_many_targets is False
    with pytest.raises(KeyError):
        RULES.rule("R-MISSING")


@pytest.mark.parametrize(
    "content",
    ["- not a mapping", "version: '1'", "defaults: {}"],
)
def test_malformed_rule_table_is_rejected(tmp_path: Path, content: str) -> None:
    path = tmp_path / "rules.yaml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises((RulesLoadError, KeyError)):
        load_rule_table(path)


def test_clean_mapping_is_a_suggestion_with_rule_version() -> None:
    result = _single(_course("S1"), _course("T1"))
    assert result.rule_version == RULES.version
    assert result.items[0].disposition == "muaf_onerisi"
    assert result.items[0].flags == []
    assert result.cap_exceeded is False


def test_thresholds_follow_the_rule_table() -> None:
    stricter = replace(RULES, defaults=replace(RULES.defaults, min_grade_coeff_ug=3.5))
    result = _single(_course("S1", grade="BB"), _course("T1"), rules=stricter)
    assert result.items[0].disposition == "ret_onerisi"
    assert "not_yetersiz" in result.items[0].flags


def test_low_content_score_is_a_rejection_suggestion() -> None:
    item = _single(_course("S1"), _course("T1"), score=0.4).items[0]
    assert item.disposition == "ret_onerisi"
    assert "icerik_esik_alti" in item.flags
    assert "R-EVAL-05" in item.rule_ids


@pytest.mark.parametrize(
    ("source_ects", "target_ects", "flagged"),
    [(5, 5, False), (6, 5, False), (4, 5, False), (3.5, 5, True), (0, 5, True)],
)
def test_ects_deficit_boundary(source_ects: float, target_ects: float, flagged: bool) -> None:
    item = _single(_course("S1", source_ects), _course("T1", target_ects)).items[0]
    assert item.ects_sum == source_ects
    assert ("akts_farki" in item.flags) is flagged
    assert item.disposition == ("ret_onerisi" if flagged else "muaf_onerisi")


def test_merged_sources_sum_ects() -> None:
    sources = [_course("S1", 3), _course("S2", 2)]
    mapping = RequestedMap(source_codes=["S1", "S2"], target_code="T1")
    item = _run(sources, [_course("T1", 5)], [mapping]).items[0]
    assert item.ects_sum == 5
    assert item.disposition == "muaf_onerisi"


def test_exempt_ratio_counts_only_suggested_targets() -> None:
    sources = [_course("S1", 6), _course("S2", 6, grade="FF")]
    targets = [_course("T1", 6), _course("T2", 6)]
    maps = [
        RequestedMap(source_codes=["S1"], target_code="T1"),
        RequestedMap(source_codes=["S2"], target_code="T2"),
    ]
    result = _run(sources, targets, maps, program_ects=60)
    assert result.exempt_ects_ratio == 0.1


def test_ects_cap_is_exceeded_only_above_half() -> None:
    at_cap = _single(_course("S1", 10), _course("T1", 10), program_ects=20)
    assert at_cap.exempt_ects_ratio == 0.5
    assert at_cap.cap_exceeded is False
    over = _single(_course("S1", 11), _course("T1", 11), program_ects=20)
    assert over.cap_exceeded is True
    assert over.exception_candidate is True
    assert over.items[0].cap_ratio == 0.55
    assert over.items[0].disposition == "komisyona_birak"


@pytest.mark.parametrize(
    ("coeff", "hundred"),
    [(4.0, 100.0), (3.0, 76.67), (2.0, 53.33), (1.0, 30.0), (0.0, 30.0), (5.0, 100.0)],
)
def test_yok_formula(coeff: float, hundred: float) -> None:
    assert yok_coeff_to_hundred(coeff) == hundred


@pytest.mark.parametrize(
    ("hundred", "letter"),
    [
        (100, "AA"),
        (85, "AA"),
        (84.5, "BA"),
        (75, "BA"),
        (65, "BB"),
        (64.9, "CB"),
        (60, "CB"),
        (55, "CC"),
        (50, "DC"),
        (45, "DD"),
        (44.5, "FF"),
        (0, "FF"),
    ],
)
def test_university_table_bands(hundred: float, letter: str) -> None:
    band = letter_from_hundred(RULES.grade_table_ug, hundred)
    assert band is not None
    assert band.letter == letter


@pytest.mark.parametrize("value", [-1, 100.5, float("nan"), float("inf")])
def test_university_table_rejects_out_of_range(value: float) -> None:
    assert letter_from_hundred(RULES.grade_table_ug, value) is None


def test_coeff_lookup() -> None:
    band = band_from_coeff(RULES.grade_table_ug, 2.4)
    assert band is not None and band.letter == "CC"
    assert band_from_coeff((), 2.0) is None
    assert letter_from_hundred((), 50) is None


@pytest.mark.parametrize(
    ("raw", "table", "letter", "coeff"),
    [
        ("AA", "yok_four_to_hundred", "AA", 4.0),
        ("cc", "yok_four_to_hundred", "CC", 2.0),
        ("FF", "yok_four_to_hundred", "FF", 0.0),
        ("2,5", "yok_four_to_hundred", "CB", 2.5),
        ("78", "source_hundred", "BA", 3.5),
        ("57,5", "source_hundred", "CC", 2.0),
        ("BAŞARILI", "pass_only", "CC", 2.0),
        ("YT", "pass_only", "CC", 2.0),
    ],
)
def test_grade_conversion_keeps_raw_and_table(
    raw: str, table: str, letter: str, coeff: float
) -> None:
    converted = convert_grade(raw, RULES)
    assert converted.raw == raw
    assert converted.table == table
    assert converted.converted_letter == letter
    assert converted.converted_coeff == coeff


def test_explicit_grade_inputs() -> None:
    assert convert_grade("x", RULES, grade_hundred=90).converted_letter == "AA"
    assert convert_grade(None, RULES, grade_coeff=3.0).converted_letter == "BB"
    ranged = convert_grade("B", RULES, source_letter_upper=74)
    assert ranged.table == "source_letter_range"
    assert ranged.converted_letter == "BB"


@pytest.mark.parametrize("raw", [None, "", "  ", "XYZ", "150", "-3", "nan", "inf"])
def test_unreadable_grade_is_not_converted(raw: str | None) -> None:
    converted = convert_grade(raw, RULES)
    assert converted.table == "none"
    assert converted.converted_coeff is None


def test_invalid_explicit_grades_are_not_converted() -> None:
    assert convert_grade("x", RULES, grade_hundred=120).table == "none"
    assert convert_grade("x", RULES, grade_coeff=7).table == "none"


def test_minimum_passing_grade_survives_policy() -> None:
    item = _single(_course("S1", grade="CC"), _course("T1")).items[0]
    assert item.disposition == "muaf_onerisi"
    assert item.suggested_letter == "CC"
    assert item.grade.table == "yok_four_to_hundred"
    assert item.grade.converted_hundred == 53.33


def test_failing_and_unknown_grades() -> None:
    failing = _single(_course("S1", grade="DC"), _course("T1")).items[0]
    assert failing.disposition == "ret_onerisi"
    assert "R-EVAL-06" in failing.rule_ids
    unknown = _single(_course("S1", grade=None), _course("T1")).items[0]
    assert unknown.disposition == "komisyona_birak"
    assert "not_belirsiz" in unknown.flags


def test_merged_grade_is_the_average() -> None:
    mapping = RequestedMap(source_codes=["S1", "S2"], target_code="T1")
    letters = [_course("S1", 3, "BA"), _course("S2", 2, "CB")]
    item = _run(letters, [_course("T1")], [mapping]).items[0]
    assert item.grade.raw == "BA+CB"
    assert item.grade.converted_coeff == 3.0
    assert item.suggested_letter == "BB"
    numbers = [_course("S1", 3, "80"), _course("S2", 2, "70")]
    item = _run(numbers, [_course("T1")], [mapping]).items[0]
    assert item.grade.table == "source_hundred"
    assert item.grade.converted_hundred == 75
    assert item.suggested_letter == "BA"
    partial = [_course("S1", 3, "AA"), _course("S2", 2, None)]
    item = _run(partial, [_course("T1")], [mapping]).items[0]
    assert item.disposition == "komisyona_birak"


def test_merge_over_two_requires_commission_rationale() -> None:
    sources = [_course("S1", 2), _course("S2", 2), _course("S3", 2)]
    codes = ["S1", "S2", "S3"]
    target = [_course("T1", 6)]
    plain = _run(sources, target, [RequestedMap(source_codes=codes, target_code="T1")]).items[0]
    assert plain.disposition == "komisyona_birak"
    assert "birlestirme_gerekce_yok" in plain.flags
    blank = RequestedMap(source_codes=codes, target_code="T1", commission_merge_rationale="   ")
    assert _run(sources, target, [blank]).items[0].disposition == "komisyona_birak"
    justified = RequestedMap(
        source_codes=codes, target_code="T1", commission_merge_rationale="Komisyon gerekcesi"
    )
    item = _run(sources, target, [justified]).items[0]
    assert item.disposition == "muaf_onerisi"
    assert "birlestirme_komisyon" in item.flags
    assert "R-EVAL-07" in item.rule_ids


def test_duplicate_source_cannot_inflate_ects() -> None:
    with pytest.raises(ValidationError):
        RequestedMap(source_codes=["S1", "S1"], target_code="T1")


def test_multi_target_requires_rationale_on_each_mapping() -> None:
    sources = [_course("S1")]
    targets = [_course("T1"), _course("T2")]
    plain = [RequestedMap(source_codes=["S1"], target_code=t.code) for t in targets]
    result = _run(sources, targets, plain)
    assert [item.disposition for item in result.items] == ["ret_onerisi", "ret_onerisi"]
    assert all("R-EVAL-08" in item.rule_ids for item in result.items)
    assert result.exempt_ects_ratio == 0

    justified = [
        RequestedMap(
            source_codes=["S1"],
            target_code=t.code,
            commission_multi_target_rationale="Komisyon gerekcesi",
        )
        for t in targets
    ]
    result = _run(sources, targets, justified)
    assert all("coklu_hedef_komisyon" in item.flags for item in result.items)
    assert all(item.disposition == "muaf_onerisi" for item in result.items)


def test_human_gate_wins_over_rejection() -> None:
    item = _single(_course("S1", 1, "FF"), _course("T1", 5), ambiguous=True).items[0]
    assert item.disposition == "komisyona_birak"
    assert {"belirsiz_esleme", "akts_farki", "not_yetersiz"} <= set(item.flags)
