import shutil

import cv2
import numpy as np
import pymupdf
import pytest
from cv2.typing import MatLike
from intibak_api.config import Settings
from intibak_api.documents import ocr
from intibak_api.documents.files import SanitizedFile
from intibak_api.documents.ocr import (
    PageText,
    estimate_skew,
    extract_pages,
    preprocess,
    readability_score,
    rotate,
    text_quality,
)

from doc_helpers import make_pdf

ROWS = ["MAT101 Matematik I 3 0 6 AA", "FIZ102 Fizik II 2 2 5 BB", "TUR101 Turk Dili I 2 0 2 CC"]


def _text_image(lines: list[str]) -> MatLike:
    image = np.full((900, 1400), 255, dtype=np.uint8)
    for index, line in enumerate(lines * 4):
        y = 120 + index * 60
        cv2.putText(image, line, (80, y), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0,), 3)
    return image


def test_deskew_straightens_rotated_scan() -> None:
    page = _text_image(ROWS)
    skewed = rotate(page, 4.0)
    assert abs(abs(estimate_skew(skewed)) - 4.0) < 1.0
    assert abs(estimate_skew(preprocess(skewed))) < 1.0


def test_text_quality_penalizes_garbage() -> None:
    assert text_quality("Matematik I – Öğretim Dönemi 2025/26 AKTS: 6") == 1.0
    assert text_quality("\ufffd\ufffd\ufffd ab") < 0.5
    assert text_quality("   ") == 0.0


def test_readability_is_weighted_by_text_length() -> None:
    pages = [
        PageText(page=1, text="x" * 900, source="text", quality=1.0),
        PageText(page=2, text="y" * 100, source="ocr", quality=0.5),
    ]
    assert readability_score(pages) == 0.95
    assert readability_score([]) == 0.0


def test_text_layer_pages_skip_ocr(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_: object) -> tuple[str, float]:
        raise AssertionError("OCR must not run for text pages")

    monkeypatch.setattr(ocr, "ocr_image", fail)
    data = make_pdf(ROWS)
    pages = extract_pages(SanitizedFile(data, "application/pdf", 1), Settings())
    assert pages[0].source == "text"
    assert "MAT101" in pages[0].text
    assert pages[0].quality == 1.0


def test_scanned_pages_are_rasterized_and_ocred(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[int, ...]] = []

    def fake_ocr(gray: MatLike, settings: Settings) -> tuple[str, float]:
        seen.append(gray.shape)
        return ROWS[0], 0.9

    monkeypatch.setattr(ocr, "ocr_image", fake_ocr)
    ok, png = cv2.imencode(".png", _text_image(ROWS))
    assert ok
    doc = pymupdf.open()
    doc.new_page().insert_image(pymupdf.Rect(0, 0, 595, 842), stream=png.tobytes())
    data = doc.tobytes()
    doc.close()

    pages = extract_pages(SanitizedFile(data, "application/pdf", 1), Settings(ocr_dpi=150))
    assert pages[0].source == "ocr"
    assert pages[0].quality == pytest.approx(0.9)
    assert seen and seen[0][1] > 1000


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract binary not installed")
def test_real_tesseract_reads_course_codes() -> None:
    ok, png = cv2.imencode(".png", rotate(_text_image(ROWS), 3.0))
    assert ok
    pages = extract_pages(SanitizedFile(png.tobytes(), "image/png", 1), Settings())
    assert "MAT101" in pages[0].text.replace(" ", "")
    assert pages[0].quality > 0.5
