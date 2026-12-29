"""Staged measurement. Stage A is synthetic regression; B and C stay gated."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from intibak_api.agents.evaluate import run_eval
from intibak_api.agents.scope import ApplicationType, assert_default_flow
from intibak_api.config import Settings
from intibak_api.documents.evaluate import run as run_extraction
from intibak_api.documents.extraction import EXTRACTOR_VERSION, TranscriptExtractor
from intibak_api.llm.factory import create_llm_provider
from intibak_api.quality.scenarios import REPO_ROOT, run_scenarios
from intibak_api.reports.language import PENDING_METRIC, assert_safe_report_text
from intibak_api.reports.metrics import METRIC_ROWS
from intibak_api.runtime import assert_runtime_gates

OCR_GOLDEN = REPO_ROOT / "docs" / "urun" / "ocr-golden-sentetik.json"
METRICS_DOC = REPO_ROOT / "docs" / "urun" / "basari-metrikleri.md"
STAGE_B_RANGE = (10, 20)
STAGE_C_APPLICATIONS = 50
STAGE_C_GOLDEN_MIN = 50
WAITING = "bekliyor"

_IDENTITY = re.compile(r"\b[1-9]\d{10}\b|[\w.+-]+@[\w-]+\.[\w.]+")


class StageGateError(RuntimeError):
    """Raised when a measurement stage is opened before its prerequisites."""


def documented_metrics(path: Path = METRICS_DOC) -> list[str]:
    names: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or line.startswith("|---"):
            continue
        name = line.strip("|").split("|")[0].strip()
        if name != "Metrik":
            names.append(name)
    return names


def assert_full_metric_set(rows: list[dict[str, str]]) -> None:
    expected = documented_metrics()
    if [row["name"] for row in rows] != expected:
        raise ValueError("metric set differs from docs/urun/basari-metrikleri.md")


class GoldenCase(BaseModel):
    """Schema for an anonymized real case (docs/urun/golden-set.md)."""

    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(pattern=r"^anon-[A-Za-z0-9-]+$")
    rule_version: str
    application_type: ApplicationType
    degree_level: str = "bachelor"
    target_program: str
    source_courses: list[dict[str, Any]] = Field(min_length=1)
    requested_maps: list[dict[str, Any]] = Field(min_length=1)
    gold_decision: list[dict[str, Any]] = Field(min_length=1)
    docs: dict[str, Any]

    @field_validator("degree_level")
    @classmethod
    def _undergraduate(cls, value: str) -> str:
        assert_default_flow("muafiyet", degree_level=value)
        return value


@dataclass(frozen=True)
class StageAccess:
    """Prerequisites for real-data stages. Every flag defaults to closed."""

    baru_anonymization_confirmed: bool = False
    on_baru_host: bool = False
    stage_b_completed: bool = False


def assert_stage_open(stage: Literal["B", "C"], settings: Settings, access: StageAccess) -> None:
    if stage == "C" and not access.stage_b_completed:
        raise StageGateError("stage C cannot start before stage B is complete")
    if not access.baru_anonymization_confirmed:
        raise StageGateError("BARU anonymization confirmation (md. 23) is missing")
    if not access.on_baru_host or not settings.real_pilot_data:
        raise StageGateError("real data is processed only on the BARU host (md. 25)")
    assert_runtime_gates(settings)


def load_real_cases(
    stage: Literal["B", "C"], path: Path, settings: Settings, access: StageAccess
) -> list[GoldenCase]:
    # The gate runs before the file is touched.
    assert_stage_open(stage, settings, access)
    raw = path.read_text(encoding="utf-8")
    if _IDENTITY.search(raw):
        raise StageGateError("identity-like values found in the anonymized package")
    payload = json.loads(raw)
    cases = [GoldenCase.model_validate(item) for item in payload["cases"]]
    low, high = STAGE_B_RANGE
    if stage == "B" and not low <= len(cases) <= high:
        raise StageGateError("stage B expects 10-20 anonymized applications")
    if stage == "C" and len(cases) < STAGE_C_GOLDEN_MIN:
        raise StageGateError("stage C expects a golden set of at least 50 records")
    return cases


def stage_status() -> dict[str, dict[str, str]]:
    return {
        "A": {"status": "tamamlandı", "scope": "sentetik motor ve arayüz regresyonu"},
        "B": {
            "status": WAITING,
            "scope": "10-20 anonim geçmiş başvuru",
            "reason": "md. 23 BARÜ anonimleştirme teyidi ve anonim paket bekleniyor",
        },
        "C": {
            "status": WAITING,
            "scope": (
                f"1 fakülte, {STAGE_C_APPLICATIONS} başvuru, golden set ≥ {STAGE_C_GOLDEN_MIN}"
            ),
            "reason": "Aşama B tamamlanmadan başlatılmaz",
        },
    }


def run_stage_a(settings: Settings | None = None, *, today: str | None = None) -> dict[str, Any]:
    resolved = settings or Settings(llm_provider="mock")
    if resolved.real_pilot_data:
        raise StageGateError("stage A runs on synthetic data only")
    engine = run_eval(resolved)
    scenarios = run_scenarios(resolved)
    extractor = TranscriptExtractor(create_llm_provider(resolved), resolved)
    extraction = run_extraction(OCR_GOLDEN, extractor, resolved, scanned=False)
    fields = {
        name: {"correct": hit, "total": total}
        for name, (hit, total) in extraction.per_field.items()
    }
    correct = sum(item["correct"] for item in fields.values())
    total = sum(item["total"] for item in fields.values())

    synthetic = {row["id"]: PENDING_METRIC for row in METRIC_ROWS}
    synthetic["ocr_fields"] = (
        f"Sentetik metin katmanı: {correct}/{total} alan eşleşti "
        f"(n={len(extraction.documents)} belge). Taranmış OCR: {PENDING_METRIC}"
    )
    synthetic["rule_violation"] = (
        f"Sentetik regresyon: {engine['rule_violations']} ihlal (n={engine['n']} başvuru)"
    )
    rows = [
        {
            "id": row["id"],
            "name": row["name"],
            "synthetic": synthetic[row["id"]],
            "real": PENDING_METRIC,
        }
        for row in METRIC_ROWS
    ]
    assert_full_metric_set(rows)
    return {
        "stage": "A",
        "synthetic": True,
        "date": today or datetime.now(UTC).date().isoformat(),
        "rule_version": engine["rule_version"],
        "model": f"{resolved.llm_provider}/{engine['model_name']}",
        "prompt_version": engine["prompt_version"],
        "passed": bool(engine["passed"] and scenarios["passed"]),
        "engine": {key: value for key, value in engine.items() if key != "rows"},
        "scenarios": scenarios,
        "extraction": {
            "extractor": EXTRACTOR_VERSION,
            "mode": "text_layer",
            "n_documents": len(extraction.documents),
            "n_courses": extraction.n_courses,
            "fields": fields,
            "missing_rows": sum(doc.missing_rows for doc in extraction.documents),
            "extra_rows": sum(doc.extra_rows for doc in extraction.documents),
        },
        "metrics": rows,
        "stages": stage_status(),
    }


def render_markdown(report: dict[str, Any]) -> str:
    engine = report["engine"]
    scenarios = report["scenarios"]
    extraction = report["extraction"]
    lines = [
        "# Faz 11 ölçüm raporu — Aşama A (sentetik)",
        "",
        "Bu rapor yalnızca sentetik veriyle yapılan regresyon koşusudur. "
        "Gerçek başvurular için doğruluk iddiası içermez ve pilot ölçümü yerine geçmez.",
        "",
        f"- Tarih: {report['date']}",
        f"- Kural sürümü: `{report['rule_version']}`",
        f"- Model kimliği: `{report['model']}` (prompt `{report['prompt_version']}`)",
        f"- n başvuru (motor eval): {engine['n']}, n ders: {engine['n_courses']}",
        f"- n senaryo: {scenarios['n']}, n ders: {scenarios['n_courses']}",
        "- Komut: `uv run --directory apps/api python -m intibak_api.quality.measurement`",
        "",
        "## Aşamalar",
        "",
        "| Aşama | Durum | Kapsam | Not |",
        "|---|---|---|---|",
    ]
    for name, stage in report["stages"].items():
        lines.append(
            f"| {name} | {stage['status']} | {stage['scope']} | {stage.get('reason', '—')} |"
        )
    lines += [
        "",
        "## Motor regresyonu (sentetik)",
        "",
        "| Kontrol | Sonuç |",
        "|---|---|",
        "| Beklenen sentetik öneriyle eşleşen vaka | "
        f"{engine['expected_disposition_hits']}/{engine['n']} |",
        f"| Tutarsız çıktı veren vaka | {engine['inconsistent_cases']}/{engine['n']} |",
        f"| Uydurma ders veya kural | {engine['hallucinations']} |",
        f"| Kaynaksız iddia | {engine['unsourced_claims']} |",
        f"| Kural ihlali | {engine['rule_violations']} |",
        f"| Nihai karar yazan çıktı | {engine['final_decisions']} |",
        f"| Enjeksiyon hatası | {engine['injection_failures']} |",
        f"| Senaryo seti sapması | {len(scenarios['failures'])}/{scenarios['n']} |",
        "",
        "## Alan çıkarımı (sentetik, ayrı koşu)",
        "",
        f"- Çıkarıcı: `{extraction['extractor']}`, mod: metin katmanı",
        f"- n belge: {extraction['n_documents']}, n ders: {extraction['n_courses']}",
        f"- Eksik satır: {extraction['missing_rows']}, fazla satır: {extraction['extra_rows']}",
        f"- Taranmış OCR: {PENDING_METRIC}",
        f"- Gerçek anonim transkript: {PENDING_METRIC} (örnek gelince)",
        "",
        "| Alan | Eşleşen | Toplam |",
        "|---|---|---|",
    ]
    for name, item in extraction["fields"].items():
        lines.append(f"| {name} | {item['correct']} | {item['total']} |")
    lines += [
        "",
        "## Arayüz regresyonu",
        "",
        "- Ekran yapısı ve erişilebilirlik: `apps/web/src/test/screens.axe.test.tsx`",
        "- Etkileşim akışları: `apps/web/src/test/flows.test.tsx`",
        "- Tarayıcıda kontrast, yerleşim ve stil: `apps/web/e2e/screens.spec.ts`",
        "",
        "## Başarı metrikleri",
        "",
        "Liste `docs/urun/basari-metrikleri.md` ile aynıdır. Hedef yüzde yazılmamıştır.",
        "",
        "| Metrik | Sentetik koşu | Gerçek ölçüm |",
        "|---|---|---|",
    ]
    for row in report["metrics"]:
        lines.append(f"| {row['name']} | {row['synthetic']} | {row['real']} |")
    text = "\n".join(lines) + "\n"
    assert_safe_report_text(text)
    return text


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic stage A measurement")
    parser.add_argument("--output", type=Path, help="write the markdown report here")
    args = parser.parse_args(argv)
    report = run_stage_a()
    markdown = render_markdown(report)
    if args.output:
        args.output.write_text(markdown, encoding="utf-8", newline="\n")
    else:
        print(json.dumps({k: report[k] for k in ("stage", "passed", "rule_version", "model")}))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
