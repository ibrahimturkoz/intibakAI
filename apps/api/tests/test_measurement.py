"""Stage A reporting and the closed gates for stages B and C."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from intibak_api.config import Settings
from intibak_api.documents.evaluate import load_case
from intibak_api.quality import measurement
from intibak_api.quality.measurement import (
    GoldenCase,
    StageAccess,
    StageGateError,
    assert_full_metric_set,
    assert_stage_open,
    documented_metrics,
    load_real_cases,
    render_markdown,
    run_stage_a,
    stage_status,
)
from intibak_api.quality.scenarios import REPO_ROOT
from intibak_api.reports.metrics import METRIC_ROWS
from pydantic import ValidationError

SETTINGS = Settings(llm_provider="mock", llm_model="mock-local")
REPORT_FILE = REPO_ROOT / "docs" / "kalite" / "olcum-raporu-asama-a.md"


@pytest.fixture(scope="module")
def report() -> dict[str, Any]:
    return run_stage_a(SETTINGS, today="2026-12-29")


def test_metric_set_is_complete() -> None:
    names = documented_metrics()
    assert len(names) == 9
    assert [row["name"] for row in METRIC_ROWS] == names
    with pytest.raises(ValueError):
        assert_full_metric_set([dict(row) for row in METRIC_ROWS[:-1]])


def test_stage_a_report_has_required_metadata(report: dict[str, Any]) -> None:
    assert report["passed"] is True
    assert report["synthetic"] is True
    assert report["rule_version"] == "1.0.1"
    assert report["model"] == "mock/mock-local"
    assert report["engine"]["n"] > 0 and report["engine"]["n_courses"] > 0
    assert all(row["real"] == "ölçülecek" for row in report["metrics"])
    markdown = render_markdown(report)
    for label in ("Kural sürümü", "Model kimliği", "n başvuru", "n ders"):
        assert label in markdown
    assert not re.search(r"%\s*\d|\d\s*%", markdown)


def test_committed_report_matches_current_run(report: dict[str, Any]) -> None:
    committed = REPORT_FILE.read_text(encoding="utf-8")
    strip_date = re.compile(r"^- Tarih: .*$", re.M)
    assert strip_date.sub("", committed) == strip_date.sub("", render_markdown(report))


def test_stage_a_refuses_real_data() -> None:
    with pytest.raises(StageGateError):
        run_stage_a(Settings(real_pilot_data=True))


def test_later_stages_are_waiting() -> None:
    status = stage_status()
    assert status["B"]["status"] == "bekliyor"
    assert status["C"]["status"] == "bekliyor"


def test_real_data_is_not_read_before_the_gate(tmp_path: Path) -> None:
    missing = tmp_path / "never-opened.json"
    with pytest.raises(StageGateError, match="md. 23"):
        load_real_cases("B", missing, SETTINGS, StageAccess())
    confirmed = StageAccess(baru_anonymization_confirmed=True)
    with pytest.raises(StageGateError, match="md. 25"):
        load_real_cases("B", missing, SETTINGS, confirmed)
    with pytest.raises(StageGateError, match="stage B"):
        assert_stage_open("C", SETTINGS, confirmed)
    with pytest.raises(PermissionError):
        load_case({"file": "real.pdf"}, tmp_path, SETTINGS, False)


def _fake_case(index: int, **overrides: Any) -> dict[str, Any]:
    case: dict[str, Any] = {
        "case_id": f"anon-{index:04d}",
        "rule_version": "1.0.1",
        "application_type": "muafiyet",
        "target_program": "anon-program",
        "source_courses": [{"code": "X1"}],
        "requested_maps": [{"source": ["X1"], "target": "T1"}],
        "gold_decision": [{"target": "T1", "result": "muaf"}],
        "docs": {"transcript": "anon-t.pdf"},
    }
    case.update(overrides)
    return case


@pytest.mark.parametrize(
    "overrides",
    [
        {"application_type": "lisansustu"},
        {"degree_level": "master"},
        {"case_id": "student-42"},
        {"gold_decision": []},
    ],
)
def test_golden_schema_rejects_out_of_scope_cases(overrides: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        GoldenCase.model_validate(_fake_case(1, **overrides))


def test_loader_validates_package_shape(tmp_path: Path) -> None:
    # Fabricated fixture only; exercises the skeleton without any real data.
    settings = Settings(app_env="production", real_pilot_data=True, storage_backend="local")
    access = StageAccess(True, True, True)
    path = tmp_path / "package.json"

    def write(cases: list[dict[str, Any]]) -> Path:
        path.write_text(json.dumps({"cases": cases}), encoding="utf-8")
        return path

    assert (
        len(load_real_cases("B", write([_fake_case(i) for i in range(10)]), settings, access)) == 10
    )
    with pytest.raises(StageGateError):
        load_real_cases("B", write([_fake_case(1)]), settings, access)
    with pytest.raises(StageGateError):
        load_real_cases("C", write([_fake_case(i) for i in range(20)]), settings, access)
    leaked = [_fake_case(i, target_program="someone@example.com") for i in range(10)]
    with pytest.raises(StageGateError, match="identity"):
        load_real_cases("B", write(leaked), settings, access)


def test_cli_writes_report_and_fails_on_regression(
    tmp_path: Path,
    report: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(measurement, "run_stage_a", lambda: report)
    output = tmp_path / "report.md"
    measurement.main(["--output", str(output)])
    assert output.read_text(encoding="utf-8").startswith("# Faz 11")
    measurement.main([])
    assert '"passed": true' in capsys.readouterr().out
    monkeypatch.setattr(measurement, "run_stage_a", lambda: {**report, "passed": False})
    with pytest.raises(SystemExit):
        measurement.main([])
