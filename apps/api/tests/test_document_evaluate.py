from pathlib import Path

from intibak_api.config import Settings
from intibak_api.documents.evaluate import EvalReport, run, score_document, to_markdown
from intibak_api.documents.extraction import TranscriptExtractor
from intibak_api.llm.mock import MockLLMProvider

GOLDEN = Path(__file__).resolve().parents[3] / "docs" / "urun" / "ocr-golden-sentetik.json"


def test_score_counts_fields_missing_and_extra_rows() -> None:
    report = EvalReport()
    expected = [
        {"course_code": "MAT101", "course_name": "Matematik I", "ects": 6, "grade": "AA"},
        {"course_code": "FIZ101", "course_name": "Fizik I", "ects": 6, "grade": "BA"},
    ]
    actual = [
        {"course_code": "mat 101", "course_name": "matematik  i", "ects": "6.0", "grade": "BA"},
        {"course_code": "XYZ999", "course_name": "Uydurma", "ects": 1, "grade": "AA"},
    ]
    score = score_document("d1", expected, actual, report)
    assert (score.correct, score.total, score.missing_rows, score.extra_rows) == (3, 8, 1, 1)
    assert report.per_field["grade"] == [0, 2]
    assert report.per_field["ects"] == [1, 2]


def test_synthetic_golden_set_runs_end_to_end() -> None:
    settings = Settings()
    report = run(GOLDEN, TranscriptExtractor(MockLLMProvider(), settings), settings, False)
    assert len(report.documents) == 5
    assert report.n_courses == 18
    assert 0.0 <= report.accuracy <= 1.0
    markdown = to_markdown(report, golden=GOLDEN.name, settings=settings, mode="metin katmanı")
    assert "| **toplam** |" in markdown
