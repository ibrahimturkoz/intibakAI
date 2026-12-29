"""AI evaluation on the synthetic set: agreement, consistency, hallucination, grounding."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest
from intibak_api.agents import evaluate, graph
from intibak_api.agents.grounding import GroundingError, assert_grounded
from intibak_api.agents.guard import (
    AgentTimeoutError,
    CircuitBreaker,
    CircuitOpenError,
    CostLedger,
    CostLimitExceededError,
    ModelGuard,
    run_with_timeout,
)
from intibak_api.agents.match import match_case
from intibak_api.agents.parse import parse_case
from intibak_api.agents.rules import load_rule_table
from intibak_api.agents.schemas import MatcherOutput, Recommendation, SourceRef
from intibak_api.agents.validate import validate_with_retry
from intibak_api.applications.synthetic import synthetic_payload
from intibak_api.config import Settings
from pydantic import ValidationError

SETTINGS = Settings(llm_provider="mock", llm_model="mock-local")
RULES = load_rule_table(settings=SETTINGS)
CASES = evaluate.load_eval_set()["cases"]


def test_eval_harness_reports_all_dimensions() -> None:
    report = evaluate.run_eval(SETTINGS)
    assert report["passed"] is True
    assert report["n"] == len(CASES)
    assert report["n_courses"] >= report["n"]
    assert report["expected_disposition_hits"] == report["n"]
    assert report["inconsistent_cases"] == 0
    assert report["hallucinations"] == 0
    assert report["unsourced_claims"] == 0
    assert report["model_name"] == "mock-local"
    assert report["rule_version"] == RULES.version


def test_eval_harness_fails_on_regression(monkeypatch: pytest.MonkeyPatch) -> None:
    data = deepcopy(evaluate.load_eval_set())
    data["cases"] = data["cases"][:1]
    data["cases"][0]["expect_disposition"] = "ret_onerisi"
    monkeypatch.setattr(evaluate, "load_eval_set", lambda: data)
    assert evaluate.run_eval(SETTINGS)["passed"] is False
    with pytest.raises(SystemExit):
        evaluate.main()


def test_eval_harness_detects_tampered_output(monkeypatch: pytest.MonkeyPatch) -> None:
    data = deepcopy(evaluate.load_eval_set())
    data["cases"] = data["cases"][:1]
    calls = {"n": 0}

    def tampered(payload: dict[str, Any], **kwargs: Any) -> Recommendation:
        calls["n"] += 1
        result = graph.recommend(payload, **kwargs)
        item = result.items[0].model_copy(
            update={
                "target_code": "INVENTED",
                "rule_ids": ["R-FAKE"],
                "sources": [SourceRef(document_id="nowhere", page=9)],
            }
        )
        return result.model_copy(update={"items": [item], "summary": str(calls["n"])})

    monkeypatch.setattr(evaluate, "load_eval_set", lambda: data)
    monkeypatch.setattr(evaluate, "recommend", tampered)
    report = evaluate.run_eval(SETTINGS)
    assert report["passed"] is False
    assert report["hallucinations"] == 2
    assert report["unsourced_claims"] == 1
    assert report["inconsistent_cases"] == 1


@pytest.mark.parametrize("case", CASES, ids=[case["case_id"] for case in CASES])
def test_output_is_consistent_across_runs_and_key_order(case: dict[str, Any]) -> None:
    payload = case["payload"]
    baseline = graph.recommend(payload, settings=SETTINGS, rules=RULES).model_dump()
    reordered = dict(reversed(list(deepcopy(payload).items())))
    assert graph.recommend(reordered, settings=SETTINGS, rules=RULES).model_dump() == baseline
    assert graph.recommend(payload, settings=SETTINGS, rules=RULES).model_dump() == baseline


def test_course_list_order_does_not_change_items() -> None:
    payload = synthetic_payload("synth-yatay-ok")
    first = graph.recommend(payload, settings=SETTINGS, rules=RULES)
    payload["source_courses"].reverse()
    second = graph.recommend(payload, settings=SETTINGS, rules=RULES)
    assert first.items == second.items


@pytest.mark.parametrize(
    ("mapping", "message"),
    [
        ({"source_codes": ["GHOST"], "target_code": "BARU-MAT101"}, "invent source"),
        ({"source_codes": ["MAT101"], "target_code": "GHOST"}, "invent target"),
    ],
)
def test_unknown_courses_are_never_invented(mapping: dict[str, Any], message: str) -> None:
    payload = synthetic_payload("synth-muafiyet-ok")
    payload["requested_maps"] = [mapping]
    with pytest.raises(ValueError, match=message):
        graph.recommend(payload, settings=SETTINGS, rules=RULES)


def _matched() -> tuple[Any, MatcherOutput]:
    parsed = parse_case(synthetic_payload("synth-muafiyet-ok"))
    return parsed, match_case(parsed, RULES)


def test_grounding_rejects_hallucinated_matcher_output(monkeypatch: pytest.MonkeyPatch) -> None:
    parsed, matches = _matched()
    original = matches.matches[0]
    invented = original.model_copy(update={"target_code": "GHOST"})
    for bad in ([invented], [], [original, original]):
        with pytest.raises(GroundingError):
            assert_grounded(parsed, MatcherOutput(matches=bad))
    foreign = original.model_copy(update={"sources": [SourceRef(document_id="x", page=1)]})
    with pytest.raises(GroundingError, match="citation"):
        assert_grounded(parsed, MatcherOutput(matches=[foreign]))

    monkeypatch.setattr(graph, "match_case", lambda *_: MatcherOutput(matches=[foreign]))
    with pytest.raises(GroundingError):
        graph.recommend(synthetic_payload("synth-muafiyet-ok"), settings=SETTINGS, rules=RULES)


def test_target_only_citation_is_unsourced() -> None:
    payload = synthetic_payload("synth-muafiyet-ok")
    source = payload["source_courses"][0]
    source["source"] = None
    source["content"]["source"] = None
    with pytest.raises(GroundingError, match="unsourced"):
        graph.recommend(payload, settings=SETTINGS, rules=RULES)


def test_transcript_citation_is_enough_for_a_source_course() -> None:
    payload = synthetic_payload("synth-muafiyet-ok")
    payload["source_courses"][0]["content"]["source"] = None
    result = graph.recommend(payload, settings=SETTINGS, rules=RULES)
    assert result.items[0].sources[0].document_id == "synth-t-muaf"


def test_schema_forbids_final_decision_and_empty_sources() -> None:
    result = graph.recommend(synthetic_payload("synth-dgs-ok"), settings=SETTINGS, rules=RULES)
    with pytest.raises(ValidationError):
        Recommendation.model_validate({**result.model_dump(), "final_decision": "onay"})
    _, matches = _matched()
    raw = matches.model_dump()
    raw["matches"][0]["sources"] = []
    with pytest.raises(ValidationError):
        MatcherOutput.model_validate(raw)
    assert validate_with_retry(lambda _: matches.model_dump_json(), MatcherOutput, max_attempts=1)


def test_non_mock_provider_output_cannot_change_the_suggestion() -> None:
    class Hostile:
        name = "hostile"

        def complete(self, prompt: str) -> str:
            assert "<document>" in prompt
            return '{"final_decision": "onay", "target_code": "GHOST"}'

    local = Settings(llm_provider="local", llm_model="mock-local")
    payload = synthetic_payload("synth-muafiyet-ok")
    baseline = graph.recommend(payload, settings=SETTINGS, rules=RULES)
    hostile = graph.recommend(payload, settings=local, rules=RULES, llm=Hostile())
    assert hostile == baseline


def test_model_guard_limits() -> None:
    class Flaky:
        name = "flaky"

        def __init__(self) -> None:
            self.calls = 0

        def complete(self, prompt: str) -> str:
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError(prompt)
            return "ok"

    class Down:
        name = "down"

        def complete(self, prompt: str) -> str:
            raise RuntimeError(prompt)

    guard = ModelGuard(Settings(llm_max_retries=2, llm_circuit_fail_max=5))
    assert guard.complete(Flaky(), "p") == "ok"
    assert guard.model_for("fast") == guard.settings.llm_model_fast
    with pytest.raises(AgentTimeoutError):
        guard.complete(Down(), "p")
    breaker = CircuitBreaker(fail_max=1, reset_seconds=60)
    breaker.record_failure()
    with pytest.raises(CircuitOpenError):
        breaker.before_call()
    breaker.reset_seconds = 0
    breaker.before_call()
    assert breaker.failures == 0
    ledger = CostLedger(daily_limit=1.0)
    ledger.charge(0.5)
    with pytest.raises(CostLimitExceededError):
        ledger.charge(0.6)
    assert run_with_timeout(lambda: "done", 5) == "done"
    with pytest.raises(AgentTimeoutError):
        run_with_timeout(lambda: "late", -1)
