"""Synthetic regression scenarios limited to exemption, DGS and horizontal transfer."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from intibak_api.agents.graph import recommend
from intibak_api.agents.rules import RuleTable, load_rule_table
from intibak_api.agents.schemas import ItemDisposition
from intibak_api.agents.scope import DEFAULT_APPLICATION_TYPES, ApplicationType
from intibak_api.applications.synthetic import synthetic_payload
from intibak_api.config import Settings

REPO_ROOT = Path(__file__).resolve().parents[4]
SCENARIO_SET = REPO_ROOT / "docs" / "kalite" / "senaryo-seti.json"

Variant = Literal["none", "low_grade", "ects_deficit", "ects_cap", "missing_turkish"]


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    application_type: ApplicationType
    base_case: str = Field(pattern=r"^synth-")
    variant: Variant
    expect_disposition: ItemDisposition
    expect_flags: list[str]
    expect_letter: str


class ScenarioSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    synthetic: Literal[True]
    rule_version: str
    note: str
    allowed_application_types: list[ApplicationType]
    scenarios: list[Scenario] = Field(min_length=1)

    @model_validator(mode="after")
    def _covers_scope(self) -> ScenarioSet:
        if set(self.allowed_application_types) != DEFAULT_APPLICATION_TYPES:
            raise ValueError("scenario scope must be muafiyet, dgs and yatay_gecis")
        if {item.application_type for item in self.scenarios} != DEFAULT_APPLICATION_TYPES:
            raise ValueError("scenario set must cover every allowed application type")
        ids = [item.id for item in self.scenarios]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate scenario id")
        return self


def load_scenarios(path: Path = SCENARIO_SET) -> ScenarioSet:
    return ScenarioSet.model_validate(json.loads(path.read_text(encoding="utf-8")))


def scenario_payload(scenario: Scenario) -> dict[str, Any]:
    payload = synthetic_payload(scenario.base_case, scenario.application_type)
    first = payload["source_courses"][0]
    if scenario.variant == "low_grade":
        first["grade_raw"] = "DC"
        first["grade_letter"] = "DC"
    elif scenario.variant == "ects_deficit":
        payload["target_courses"][0]["ects"] = float(first["ects"]) + 3
    elif scenario.variant == "ects_cap":
        payload["target_program_ects"] = float(payload["target_courses"][0]["ects"])
    elif scenario.variant == "missing_turkish":
        first["content"]["language"] = "en"
        first["content"]["approved_turkish"] = False
    return payload


def run_scenarios(
    settings: Settings | None = None, rules: RuleTable | None = None
) -> dict[str, Any]:
    resolved = settings or Settings(llm_provider="mock")
    table = rules or load_rule_table(settings=resolved)
    scenario_set = load_scenarios()
    failures: list[str] = []
    courses = 0
    for scenario in scenario_set.scenarios:
        result = recommend(scenario_payload(scenario), settings=resolved, rules=table)
        courses += len(result.items)
        ok = (
            result.final_decision is None
            and result.application_type == scenario.application_type
            and bool(result.items)
            and all(
                item.disposition == scenario.expect_disposition
                and set(scenario.expect_flags) <= set(item.flags)
                and item.grade.converted_letter == scenario.expect_letter
                for item in result.items
            )
        )
        if not ok:
            failures.append(scenario.id)
    return {
        "passed": not failures and scenario_set.rule_version == table.version,
        "rule_version": table.version,
        "n": len(scenario_set.scenarios),
        "n_courses": courses,
        "failures": failures,
    }
