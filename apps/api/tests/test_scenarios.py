"""Scenario set (md. 6) and rule scenarios (md. 9, 13, 18, 20)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from intibak_api.agents.evaluate import load_eval_set
from intibak_api.agents.graph import recommend
from intibak_api.agents.rules import load_rule_table
from intibak_api.agents.scope import DEFAULT_APPLICATION_TYPES, is_default_flow
from intibak_api.applications.synthetic import synthetic_payload
from intibak_api.config import Settings
from intibak_api.quality.scenarios import (
    REPO_ROOT,
    ScenarioSet,
    load_scenarios,
    run_scenarios,
    scenario_payload,
)
from pydantic import ValidationError

from auth_helpers import bearer_for, client_for, create_user, make_local_app

SETTINGS = Settings(llm_provider="mock", llm_model="mock-local")
RULES = load_rule_table(settings=SETTINGS)


def test_scenario_set_is_limited_to_md6_types() -> None:
    scenario_set = load_scenarios()
    assert {item.application_type for item in scenario_set.scenarios} == DEFAULT_APPLICATION_TYPES
    for case in load_eval_set()["cases"]:
        payload = case["payload"]
        assert is_default_flow(payload["application_type"], degree_level=payload["degree_level"])
    golden = json.loads(
        (REPO_ROOT / "docs" / "urun" / "golden-set-sentetik.json").read_text(encoding="utf-8")
    )
    assert {case["application_type"] for case in golden["cases"]} == DEFAULT_APPLICATION_TYPES


def test_graduate_scenario_cannot_enter_the_set() -> None:
    raw = load_scenarios().model_dump()
    raw["scenarios"][0]["application_type"] = "lisansustu"
    with pytest.raises(ValidationError):
        ScenarioSet.model_validate(raw)
    raw = load_scenarios().model_dump()
    raw["scenarios"] = [s for s in raw["scenarios"] if s["application_type"] != "dgs"]
    with pytest.raises(ValidationError):
        ScenarioSet.model_validate(raw)
    raw = load_scenarios().model_dump()
    raw["scenarios"].append(raw["scenarios"][0])
    with pytest.raises(ValidationError):
        ScenarioSet.model_validate(raw)
    raw = load_scenarios().model_dump()
    raw["allowed_application_types"] = ["muafiyet"]
    with pytest.raises(ValidationError):
        ScenarioSet.model_validate(raw)


def test_every_scenario_matches_its_regression_expectation() -> None:
    report = run_scenarios(SETTINGS, RULES)
    assert report["failures"] == []
    assert report["passed"] is True


def test_scenarios_flow_through_the_api(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = bearer_for(app, create_user(app, "s@ogr.bartin.edu.tr", "student"))
    client = client_for(app)
    for scenario in load_scenarios().scenarios:
        app_id = client.post(
            "/applications", json={"application_type": scenario.application_type}, headers=student
        ).json()["id"]
        saved = client.patch(
            f"/applications/{app_id}",
            json={"draft_payload": scenario_payload(scenario)},
            headers=student,
        )
        assert saved.status_code == 200
        assert client.post(f"/applications/{app_id}/submit", json={}, headers=student).is_success
        detail = client.get(f"/applications/{app_id}", headers=student).json()
        item = detail["recommendation"]["items"][0]
        assert item["disposition"] == scenario.expect_disposition, scenario.id
        assert set(scenario.expect_flags) <= set(detail["review_flags"]), scenario.id


def _recommend(payload: dict[str, Any]) -> Any:
    return recommend(payload, settings=SETTINGS, rules=RULES)


def test_ects_cap_exception_is_flagged_and_recorded_by_commission(tmp_path: Path) -> None:
    payload = synthetic_payload("synth-muafiyet-ok")
    payload["target_program_ects"] = 10
    app = make_local_app(tmp_path)
    student = bearer_for(app, create_user(app, "s@ogr.bartin.edu.tr", "student"))
    chair = bearer_for(app, create_user(app, "c@bartin.edu.tr", "commission_chair"))
    client = client_for(app)
    app_id = client.post("/applications", json={}, headers=student).json()["id"]
    client.patch(f"/applications/{app_id}", json={"draft_payload": payload}, headers=student)
    client.post(f"/applications/{app_id}/submit", json={}, headers=student)
    detail = client.get(f"/commission/applications/{app_id}", headers=chair).json()
    assert {"akts_tavan_asimi", "istisna_adayi"} <= set(detail["review_flags"])
    assert "R-EVAL-04" in detail["recommendation"]["items"][0]["rule_ids"]
    recorded = client.post(
        f"/commission/applications/{app_id}/exceptions",
        json={"kind": "ects_cap", "rationale": "Birim YK istisnasi gerekceli kaydedildi."},
        headers=chair,
    )
    assert recorded.json()["exception_kind"] == "ects_cap"
    detail = client.get(f"/commission/applications/{app_id}", headers=chair).json()
    assert "istisna:ects_cap" in detail["review_flags"]


def test_ambiguous_score_band_goes_to_commission() -> None:
    payload = synthetic_payload("synth-muafiyet-ok")
    target = payload["target_courses"][0]["content"]
    target["learning_outcomes"] = ["limit hesaplar", "turev", "matris kurar"]
    item = _recommend(payload).items[0]
    score = item.signals.combined
    assert score is not None
    assert RULES.defaults.ambiguous_score_low <= score <= RULES.defaults.ambiguous_score_high
    assert item.disposition == "komisyona_birak"
    assert "belirsiz_esleme" in item.flags


def test_rule_5_8_stays_with_commission_for_every_type() -> None:
    assert RULES.rule("R-APP-08")["needs_human"] is True
    for kind in sorted(DEFAULT_APPLICATION_TYPES):
        payload = synthetic_payload("synth-muafiyet-ok", kind)
        payload["rule_5_8_context"] = True
        item = _recommend(payload).items[0]
        assert item.disposition == "komisyona_birak"
        assert "needs_human" in item.flags
        assert "R-APP-08" in item.rule_ids


def test_missing_turkish_content_flags_documents_and_keeps_pre_review(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = bearer_for(app, create_user(app, "s@ogr.bartin.edu.tr", "student"))
    chair = bearer_for(app, create_user(app, "c@bartin.edu.tr", "commission_chair"))
    client = client_for(app)
    app_id = client.post("/applications", json={}, headers=student).json()["id"]
    client.post(
        f"/applications/{app_id}/synthetic-case",
        json={"case_id": "synth-missing-tr"},
        headers=student,
    )
    assert (
        client.post(f"/applications/{app_id}/submit", json={}, headers=student).status_code == 202
    )
    detail = client.get(f"/commission/applications/{app_id}", headers=chair).json()
    assert detail["status"] == "awaiting_commission"
    assert detail["missing_docs"] is True
    item = detail["recommendation"]["items"][0]
    assert item["disposition"] == "komisyona_birak"
    assert item["signals"]["combined"] is not None  # pre-review still ran
    assert "R-APP-11" in item["rule_ids"]
    notes = client.get("/notifications", headers=student).json()
    assert any(note["kind"] == "missing_docs" for note in notes)


def test_approved_turkish_content_is_not_flagged() -> None:
    payload = synthetic_payload("synth-missing-tr")
    payload["source_courses"][0]["content"]["approved_turkish"] = True
    item = _recommend(payload).items[0]
    assert "eksik_evrak" not in item.flags
    assert item.disposition == "muaf_onerisi"
