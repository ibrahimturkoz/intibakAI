"""Load the versioned regulation table. Thresholds stay out of application code."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from intibak_api.config import Settings, get_settings


class RulesLoadError(RuntimeError):
    """Raised when the regulation YAML cannot be found or parsed."""


@dataclass(frozen=True)
class RuleDefaults:
    min_content_overlap_ratio: float
    max_ects_deficit: float
    max_exempt_ects_ratio: float
    min_grade_letter_ug: str
    min_grade_coeff_ug: float
    max_merged_source_courses: int
    one_source_maps_to_many_targets: bool
    human_decision_required: bool
    ambiguous_score_low: float
    ambiguous_score_high: float
    course_age_years: int


@dataclass(frozen=True)
class GradeBand:
    minimum: float
    maximum: float
    letter: str
    coeff: float


@dataclass(frozen=True)
class RuleTable:
    version: str
    defaults: RuleDefaults
    grade_table_ug: tuple[GradeBand, ...]
    rules: tuple[dict[str, Any], ...]
    raw: dict[str, Any]

    def rule(self, rule_id: str) -> dict[str, Any]:
        for item in self.rules:
            if item.get("id") == rule_id:
                return item
        raise KeyError(rule_id)


def _candidate_paths(settings: Settings) -> list[Path]:
    configured = Path(settings.rules_path) if settings.rules_path else None
    here = Path(__file__).resolve()
    repo_docs = here.parents[4] / "docs" / "mevzuat" / "intibak-kurallari.yaml"
    docker_docs = Path("/app/docs/mevzuat/intibak-kurallari.yaml")
    cwd_docs = Path.cwd() / "docs" / "mevzuat" / "intibak-kurallari.yaml"
    cwd_parent = Path.cwd().parents[1] / "docs" / "mevzuat" / "intibak-kurallari.yaml"
    paths = [path for path in (configured, repo_docs, docker_docs, cwd_docs, cwd_parent) if path]
    return paths


def resolve_rules_path(settings: Settings | None = None) -> Path:
    resolved = settings or get_settings()
    for path in _candidate_paths(resolved):
        if path.is_file():
            return path
    raise RulesLoadError("intibak-kurallari.yaml was not found")


def load_rule_table(path: Path | None = None, settings: Settings | None = None) -> RuleTable:
    rules_path = path or resolve_rules_path(settings)
    payload = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise RulesLoadError("regulation YAML must be a mapping")
    defaults_raw = payload.get("defaults")
    if not isinstance(defaults_raw, dict):
        raise RulesLoadError("regulation YAML is missing defaults")
    defaults = RuleDefaults(
        min_content_overlap_ratio=float(defaults_raw["min_content_overlap_ratio"]),
        max_ects_deficit=float(defaults_raw["max_ects_deficit"]),
        max_exempt_ects_ratio=float(defaults_raw["max_exempt_ects_ratio"]),
        min_grade_letter_ug=str(defaults_raw["min_grade_letter_ug"]),
        min_grade_coeff_ug=float(defaults_raw["min_grade_coeff_ug"]),
        max_merged_source_courses=int(defaults_raw["max_merged_source_courses"]),
        one_source_maps_to_many_targets=bool(defaults_raw["one_source_maps_to_many_targets"]),
        human_decision_required=bool(defaults_raw["human_decision_required"]),
        ambiguous_score_low=float(defaults_raw["ambiguous_score_low"]),
        ambiguous_score_high=float(defaults_raw["ambiguous_score_high"]),
        course_age_years=int(defaults_raw["course_age_years"]),
    )
    bands = tuple(
        GradeBand(
            minimum=float(row["min"]),
            maximum=float(row["max"]),
            letter=str(row["letter"]),
            coeff=float(row["coeff"]),
        )
        for row in payload.get("grade_table_ug", [])
    )
    rules = tuple(item for item in payload.get("rules", []) if isinstance(item, dict))
    version = str(payload.get("version", ""))
    if not version:
        raise RulesLoadError("regulation YAML is missing version")
    return RuleTable(
        version=version,
        defaults=defaults,
        grade_table_ug=bands,
        rules=rules,
        raw=payload,
    )


@lru_cache
def get_rule_table() -> RuleTable:
    return load_rule_table()
