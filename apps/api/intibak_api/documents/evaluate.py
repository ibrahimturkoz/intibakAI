"""Field-level extraction accuracy against a golden set (see docs/urun/basari-metrikleri.md)."""

import argparse
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import cv2
import pymupdf

from intibak_api.config import Settings, get_settings
from intibak_api.documents.extraction import EXTRACTOR_VERSION
from intibak_api.documents.files import SanitizedFile, detect_content_type, sanitize
from intibak_api.documents.ocr import pixmap_gray
from intibak_api.documents.pipeline import Extractor
from intibak_api.runtime import assert_runtime_gates

FIELDS = ("course_code", "course_name", "ects", "grade")


def _normalize(name: str, value: Any) -> str | None:
    if value is None:
        return None
    if name == "ects":
        try:
            return str(Decimal(str(value).replace(",", ".")).normalize())
        except InvalidOperation:
            return str(value)
    text = re.sub(r"\s+", " ", str(value)).strip().casefold()
    return text.replace(" ", "").replace("-", "") if name == "course_code" else text


@dataclass
class DocumentScore:
    document_id: str
    correct: int
    total: int
    missing_rows: int
    extra_rows: int

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0


@dataclass
class EvalReport:
    per_field: dict[str, list[int]] = field(default_factory=lambda: {f: [0, 0] for f in FIELDS})
    documents: list[DocumentScore] = field(default_factory=list)

    @property
    def n_courses(self) -> int:
        return self.per_field[FIELDS[0]][1]

    @property
    def accuracy(self) -> float:
        correct = sum(c for c, _ in self.per_field.values())
        total = sum(t for _, t in self.per_field.values())
        return correct / total if total else 0.0


def score_document(
    document_id: str,
    expected: list[dict[str, Any]],
    actual: list[dict[str, Any]],
    report: EvalReport,
) -> DocumentScore:
    by_code = {_normalize("course_code", row.get("course_code")): row for row in actual}
    correct = total = missing = 0
    for row in expected:
        found = by_code.pop(_normalize("course_code", row.get("course_code")), None)
        if found is None:
            missing += 1
        for name in FIELDS:
            hit = found is not None and _normalize(name, found.get(name)) == _normalize(
                name, row.get(name)
            )
            report.per_field[name][0] += int(hit)
            report.per_field[name][1] += 1
            correct += int(hit)
            total += 1
    score = DocumentScore(document_id, correct, total, missing, len(by_code))
    report.documents.append(score)
    return score


def render_synthetic(lines: list[str], *, scanned: bool, dpi: int = 200) -> SanitizedFile:
    doc = pymupdf.open()
    page = doc.new_page()
    for index, line in enumerate(lines):
        page.insert_text((50, 72 + index * 16), line, fontsize=10)
    if scanned:
        ok, png = cv2.imencode(".png", pixmap_gray(page, dpi))
        doc.close()
        if not ok:
            raise RuntimeError("could not render synthetic scan")
        return SanitizedFile(png.tobytes(), "image/png", 1)
    data = doc.tobytes()
    doc.close()
    return SanitizedFile(data, "application/pdf", 1)


def load_case(case: dict[str, Any], base: Path, settings: Settings, scanned: bool) -> SanitizedFile:
    if case.get("file"):
        if not settings.real_pilot_data:
            raise PermissionError("real transcripts need the REAL_PILOT_DATA gate (md. 23, 25)")
        assert_runtime_gates(settings)
        data = (base / case["file"]).read_bytes()
        content_type = detect_content_type(data)
        if content_type is None:
            raise ValueError(f"unsupported golden file: {case['file']}")
        return sanitize(
            data,
            content_type,
            max_pages=settings.upload_max_pages,
            max_image_pixels=settings.upload_max_image_pixels,
        )
    return render_synthetic(case["lines"], scanned=scanned)


def run(golden_path: Path, extractor: Extractor, settings: Settings, scanned: bool) -> EvalReport:
    golden = json.loads(golden_path.read_text(encoding="utf-8"))
    report = EvalReport()
    for case in golden["documents"]:
        file = load_case(case, golden_path.parent, settings, scanned)
        outcome = extractor.extract(file, lambda _: None)
        score_document(case["id"], case["courses"], outcome.payload["courses"], report)
    return report


def to_markdown(report: EvalReport, *, golden: str, settings: Settings, mode: str) -> str:
    accuracies = [doc.accuracy for doc in report.documents]
    lines = [
        f"- Tarih: {datetime.now(UTC).date().isoformat()}",
        f"- Altın set: `{golden}` ({mode})",
        f"- Çıkarıcı: `{EXTRACTOR_VERSION}`, LLM: `{settings.llm_provider}/{settings.llm_model}`",
        f"- n belge: {len(report.documents)}, n ders: {report.n_courses}",
        f"- Belge başına doğruluk min/max: {min(accuracies, default=0):.3f} / "
        f"{max(accuracies, default=0):.3f}",
        f"- Eksik satır: {sum(d.missing_rows for d in report.documents)}, "
        f"fazla satır: {sum(d.extra_rows for d in report.documents)}",
        "",
        "| Alan | Doğru | Toplam | Doğruluk |",
        "|---|---|---|---|",
    ]
    for name, (correct, total) in report.per_field.items():
        lines.append(f"| {name} | {correct} | {total} | {correct / total if total else 0:.3f} |")
    lines.append(f"| **toplam** | | | **{report.accuracy:.3f}** |")
    return "\n".join(lines) + "\n"


def main() -> None:
    from intibak_api.documents.extraction import TranscriptExtractor
    from intibak_api.llm.factory import create_llm_provider

    parser = argparse.ArgumentParser(description="Measure extraction accuracy on a golden set")
    parser.add_argument("--golden", required=True, type=Path)
    parser.add_argument("--scanned", action="store_true", help="rasterize synthetic cases (OCR)")
    args = parser.parse_args()
    settings = get_settings()
    extractor = TranscriptExtractor(create_llm_provider(settings), settings)
    report = run(args.golden, extractor, settings, args.scanned)
    mode = "taranmış (OCR)" if args.scanned else "metin katmanı"
    print(to_markdown(report, golden=args.golden.name, settings=settings, mode=mode))


if __name__ == "__main__":
    main()
