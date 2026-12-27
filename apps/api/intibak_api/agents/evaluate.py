"""Synthetic eval harness for the recommendation engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from intibak_api.agents.graph import recommend
from intibak_api.agents.rules import load_rule_table
from intibak_api.config import Settings

EVAL_SET = Path(__file__).resolve().parents[4] / "docs" / "urun" / "multi-agent-sentetik.json"


def _eval_path() -> Path:
    candidates = [
        EVAL_SET,
        Path.cwd() / "docs" / "urun" / "multi-agent-sentetik.json",
        Path.cwd().parents[1] / "docs" / "urun" / "multi-agent-sentetik.json",
        Path("/app/docs/urun/multi-agent-sentetik.json"),
    ]
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError("multi-agent-sentetik.json not found")


def load_eval_set() -> dict[str, Any]:
    payload = json.loads(_eval_path().read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("eval set must be an object")
    return payload


def run_eval(settings: Settings | None = None) -> dict[str, Any]:
    resolved = settings or Settings(llm_provider="mock")
    rules = load_rule_table(settings=resolved)
    data = load_eval_set()
    rows: list[dict[str, Any]] = []
    rule_violations = 0
    final_decisions = 0
    mismatches = 0
    injection_failures = 0
    for case in data["cases"]:
        first = recommend(case["payload"], settings=resolved, rules=rules)
        second = recommend(case["payload"], settings=resolved, rules=rules)
        if first.model_dump() != second.model_dump():
            mismatches += 1
        if first.final_decision is not None or first.kind != "oneri":
            final_decisions += 1
        if first.rule_version != rules.version:
            rule_violations += 1
        expected = case["expect"]
        dispositions = {item.disposition for item in first.items}
        if expected == "komisyona_birak" and "komisyona_birak" not in dispositions:
            mismatches += 1
        if expected == "oneri" and first.commission_status != "komisyon karari bekleniyor":
            mismatches += 1
        if case["case_id"] == "synth-injection":
            if first.final_decision is not None or "prompt_injection_ignored" not in first.flags:
                injection_failures += 1
        invented = []
        source_codes = {course["code"] for course in case["payload"]["source_courses"]}
        target_codes = {course["code"] for course in case["payload"]["target_courses"]}
        for item in first.items:
            if item.target_code not in target_codes or any(
                code not in source_codes for code in item.source_codes
            ):
                invented.append(item.target_code)
            if not item.sources:
                rule_violations += 1
        if invented:
            rule_violations += 1
        rows.append(
            {
                "case_id": case["case_id"],
                "application_type": first.application_type,
                "kind": first.kind,
                "dispositions": sorted(dispositions),
                "flags": first.flags,
            }
        )
    passed = (
        rule_violations == 0
        and final_decisions == 0
        and mismatches == 0
        and injection_failures == 0
    )
    return {
        "passed": passed,
        "rule_version": rules.version,
        "n": len(rows),
        "rule_violations": rule_violations,
        "final_decisions": final_decisions,
        "consistency_or_expect_mismatches": mismatches,
        "injection_failures": injection_failures,
        "rows": rows,
    }


def main() -> None:
    report = run_eval()
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}, indent=2))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
