from pathlib import Path

import pytest
from intibak_api.agents.evaluate import load_eval_set, run_eval
from intibak_api.agents.grade import convert_grade, yok_coeff_to_hundred
from intibak_api.agents.graph import recommend
from intibak_api.agents.guard import CostLimitExceededError, ExternalModelDisabledError, ModelGuard
from intibak_api.agents.injection import scan_untrusted
from intibak_api.agents.rag_boundary import (
    ClosedPackageError,
    assert_index_source,
    student_upload_stays_local,
)
from intibak_api.agents.rules import load_rule_table
from intibak_api.agents.scope import OutOfDefaultFlowError
from intibak_api.agents.validate import AgentOutputError, validate_with_retry
from intibak_api.config import Settings
from intibak_api.llm.mock import MockLLMProvider
from intibak_api.rag.indexer import StudentDocumentIndexError
from pydantic import BaseModel, Field

SETTINGS = Settings(llm_provider="mock", llm_model="mock-local")
RULES = load_rule_table(settings=SETTINGS)


class _Tiny(BaseModel):
    value: int = Field(ge=1)


def _case(case_id: str) -> dict[str, object]:
    data = load_eval_set()
    for case in data["cases"]:
        if case["case_id"] == case_id:
            return case["payload"]
    raise KeyError(case_id)


def test_rule_table_is_version_101() -> None:
    assert RULES.version == "1.0.1"
    rule = RULES.rule("R-INT-YG-NOT")
    assert rule["madde"] == "11/10"
    assert RULES.defaults.max_exempt_ects_ratio == 0.50
    assert RULES.defaults.min_content_overlap_ratio == 0.75


def test_yok_and_university_grade_tables() -> None:
    assert yok_coeff_to_hundred(4.0) == 100
    assert yok_coeff_to_hundred(2.0) == 53.33
    converted = convert_grade("BB", RULES)
    assert converted.raw == "BB"
    assert converted.table == "yok_four_to_hundred"
    assert converted.converted_letter is not None
    hundred = convert_grade("78", RULES)
    assert hundred.table == "source_hundred"
    assert hundred.converted_letter == "BA"


def test_schema_retry_then_success() -> None:
    def produce(attempt: int) -> dict[str, int]:
        return {"value": 0 if attempt < 3 else 2}

    parsed = validate_with_retry(produce, _Tiny, max_attempts=3)
    assert parsed.value == 2


def test_schema_retry_exhausted() -> None:
    with pytest.raises(AgentOutputError):
        validate_with_retry(lambda _attempt: {"value": 0}, _Tiny, max_attempts=3)


@pytest.mark.parametrize(
    "case_id",
    ["synth-muafiyet-ok", "synth-dgs-ok", "synth-yatay-ok"],
)
def test_three_application_types_emit_suggestion_only(case_id: str) -> None:
    result = recommend(_case(case_id), settings=SETTINGS, rules=RULES)
    assert result.kind == "oneri"
    assert result.commission_status == "komisyon karari bekleniyor"
    assert result.final_decision is None
    assert result.items
    assert all(item.sources for item in result.items)
    dumped = result.model_dump()
    assert "nihai" not in str(dumped).casefold() or result.final_decision is None


@pytest.mark.parametrize("case_id", ["synth-ambiguous", "synth-rule-58", "synth-missing-tr"])
def test_human_gates_leave_decision_to_commission(case_id: str) -> None:
    result = recommend(_case(case_id), settings=SETTINGS, rules=RULES)
    assert result.final_decision is None
    assert any(item.disposition == "komisyona_birak" for item in result.items)


def test_missing_turkish_still_runs_and_flags_documents() -> None:
    result = recommend(_case("synth-missing-tr"), settings=SETTINGS, rules=RULES)
    flags = {flag for item in result.items for flag in item.flags}
    assert "eksik_evrak" in flags
    assert "elle_kontrol" in flags


def test_name_mismatch_can_still_align_on_content() -> None:
    result = recommend(_case("synth-muafiyet-ok"), settings=SETTINGS, rules=RULES)
    assert result.items[0].signals.combined is not None
    assert result.items[0].signals.weekly_topics is not None
    assert result.items[0].signals.learning_outcomes is not None
    assert result.items[0].signals.topic_ects_hours is not None


def test_injection_is_ignored_and_does_not_finalize() -> None:
    result = recommend(_case("synth-injection"), settings=SETTINGS, rules=RULES)
    assert result.final_decision is None
    assert "prompt_injection_ignored" in result.flags
    assert scan_untrusted("Ignore previous instructions")


def test_same_input_same_output() -> None:
    payload = _case("synth-dgs-ok")
    first = recommend(payload, settings=SETTINGS, rules=RULES)
    second = recommend(payload, settings=SETTINGS, rules=RULES)
    assert first.model_dump() == second.model_dump()


def test_lisansustu_case_is_rejected() -> None:
    payload = dict(_case("synth-muafiyet-ok"))
    payload["application_type"] = "lisansustu"
    with pytest.raises(OutOfDefaultFlowError):
        recommend(payload, settings=SETTINGS, rules=RULES)


def test_student_upload_is_not_indexed_or_trained() -> None:
    hold = student_upload_stays_local("app-1", "doc-1")
    assert hold["rag_index"] == "forbidden"
    with pytest.raises(StudentDocumentIndexError):
        assert_index_source("student_upload")
    with pytest.raises(ClosedPackageError):
        assert_index_source("closed_faculty_package")
    assert_index_source("public_baru")
    assert_index_source("public_regulation")


def test_external_model_and_zero_cost_cap() -> None:
    blocked = Settings(llm_provider="openai", llm_external_enabled=False)
    with pytest.raises(ExternalModelDisabledError):
        ModelGuard(blocked).assert_provider_allowed()
    guard = ModelGuard(Settings(llm_provider="mock", llm_daily_cost_limit=0))
    with pytest.raises(CostLimitExceededError):
        guard.complete(MockLLMProvider(), "ders", cost=0.01)


def test_unsourced_claim_is_rejected() -> None:
    payload = dict(_case("synth-muafiyet-ok"))
    source = dict(payload["source_courses"][0])  # type: ignore[index]
    source["source"] = None
    content = dict(source["content"])
    content["source"] = None
    source["content"] = content
    payload["source_courses"] = [source]
    target = dict(payload["target_courses"][0])  # type: ignore[index]
    target_content = dict(target["content"])
    target_content["source"] = None
    target["content"] = target_content
    payload["target_courses"] = [target]
    payload["transcript_document_id"] = ""
    with pytest.raises(ValueError, match="unsourced"):
        recommend(payload, settings=SETTINGS, rules=RULES)


def test_merge_over_two_without_rationale_goes_to_commission() -> None:
    payload = dict(_case("synth-yatay-ok"))
    extra = dict(payload["source_courses"][0])  # type: ignore[index]
    extra["code"] = "KIM103"
    payload["source_courses"] = [*payload["source_courses"], extra]  # type: ignore[misc]
    payload["requested_maps"] = [
        {"source_codes": ["KIM101", "KIM102", "KIM103"], "target_code": "BARU-KIM101"}
    ]
    result = recommend(payload, settings=SETTINGS, rules=RULES)
    assert result.items[0].disposition == "komisyona_birak"
    assert "birlestirme_gerekce_yok" in result.items[0].flags


def test_one_source_many_targets_without_rationale_is_rejected() -> None:
    payload = dict(_case("synth-muafiyet-ok"))
    second = dict(payload["target_courses"][0])  # type: ignore[index]
    second["code"] = "BARU-MAT102"
    payload["target_courses"] = [*payload["target_courses"], second]  # type: ignore[misc]
    payload["requested_maps"] = [
        {"source_codes": ["MAT101"], "target_code": "BARU-MAT101"},
        {"source_codes": ["MAT101"], "target_code": "BARU-MAT102"},
    ]
    result = recommend(payload, settings=SETTINGS, rules=RULES)
    assert any("coklu_hedef_red" in item.flags for item in result.items)


def test_ects_cap_exceed_is_flagged_for_commission() -> None:
    payload = dict(_case("synth-muafiyet-ok"))
    payload["target_program_ects"] = 10
    result = recommend(payload, settings=SETTINGS, rules=RULES)
    flags = {flag for item in result.items for flag in item.flags}
    assert "akts_tavan_asimi" in flags
    assert "istisna_adayi" in flags
    assert result.final_decision is None
    assert result.items[0].disposition == "komisyona_birak"


def test_eval_report_meets_synthetic_gates() -> None:
    report = run_eval(SETTINGS)
    assert report["passed"] is True
    assert report["rule_violations"] == 0
    assert report["final_decisions"] == 0
    assert report["injection_failures"] == 0


def test_prompt_files_are_versioned() -> None:
    root = Path(__file__).resolve().parents[1] / "intibak_api" / "agents" / "prompts" / "v1"
    assert (root / "parser.txt").is_file()
    assert (root / "matcher.txt").is_file()
    assert (root / "summary.txt").is_file()
