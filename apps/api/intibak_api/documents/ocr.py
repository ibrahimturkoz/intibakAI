import string
from dataclasses import dataclass
from typing import Literal

import cv2
import numpy as np
import pymupdf
import pytesseract
from cv2.typing import MatLike

from intibak_api.config import Settings
from intibak_api.documents.files import SanitizedFile

_READABLE = set(string.ascii_letters + string.digits + string.whitespace + string.punctuation)
_READABLE.update("ÇĞİÖŞÜçğıöşüÂâÎîÛû°–—’“”")
_MAX_DESKEW_DEGREES = 15.0


class OcrUnavailableError(RuntimeError):
    """Tesseract binary or language data is missing on this worker."""


@dataclass(frozen=True)
class PageText:
    page: int
    text: str
    source: Literal["text", "ocr"]
    quality: float


def text_quality(text: str) -> float:
    """Share of characters that look like real transcript text (penalizes mojibake)."""
    visible = [char for char in text if not char.isspace()]
    if not visible:
        return 0.0
    good = sum(1 for char in visible if char in _READABLE or char.isalnum())
    return good / len(visible)


def readability_score(pages: list[PageText]) -> float:
    if not pages:
        return 0.0
    weights = [max(len(page.text.strip()), 1) for page in pages]
    total = sum(page.quality * weight for page, weight in zip(pages, weights, strict=True))
    return round(total / sum(weights), 3)


def estimate_skew(gray: MatLike) -> float:
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = cv2.findNonZero(binary)
    if coords is None or len(coords) < 50:
        return 0.0
    (_, _), (width, height), angle = cv2.minAreaRect(coords)
    if width < height:
        angle -= 90.0
    if angle < -45.0:
        angle += 90.0
    if angle > 45.0:
        angle -= 90.0
    return float(angle) if abs(angle) <= _MAX_DESKEW_DEGREES else 0.0


def rotate(gray: MatLike, degrees: float) -> MatLike:
    height, width = gray.shape[:2]
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), degrees, 1.0)
    return cv2.warpAffine(
        gray,
        matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(255,),
    )


def preprocess(gray: MatLike) -> MatLike:
    """Deskew, remove speckle noise and sharpen a scanned page before OCR."""
    angle = estimate_skew(gray)
    upright = rotate(gray, angle) if abs(angle) >= 0.3 else gray
    denoised = cv2.medianBlur(upright, 3)
    blurred = cv2.GaussianBlur(denoised, (0, 0), 3)
    return cv2.addWeighted(denoised, 1.5, blurred, -0.5, 0)


def ocr_image(gray: MatLike, settings: Settings) -> tuple[str, float]:
    try:
        data = pytesseract.image_to_data(
            gray,
            lang=settings.ocr_languages,
            config="--psm 6",
            output_type=pytesseract.Output.DICT,
            timeout=settings.ocr_timeout_seconds,
        )
    except pytesseract.TesseractNotFoundError as exc:
        raise OcrUnavailableError("tesseract is not installed") from exc
    lines: dict[tuple[int, int, int], list[str]] = {}
    confidences: list[float] = []
    for index, word in enumerate(data["text"]):
        confidence = float(data["conf"][index])
        if confidence < 0 or not str(word).strip():
            continue
        key = (data["block_num"][index], data["par_num"][index], data["line_num"][index])
        lines.setdefault(key, []).append(str(word))
        confidences.append(confidence)
    text = "\n".join(" ".join(words) for _, words in sorted(lines.items()))
    mean = sum(confidences) / len(confidences) / 100 if confidences else 0.0
    return text, mean


def _ocr_page(gray: MatLike, page_number: int, settings: Settings) -> PageText:
    text, confidence = ocr_image(preprocess(gray), settings)
    quality = round(confidence * text_quality(text), 3) if text else 0.0
    return PageText(page=page_number, text=text, source="ocr", quality=quality)


def _pixmap_gray(page: pymupdf.Page, dpi: int) -> MatLike:
    pixmap = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
    buffer = np.frombuffer(pixmap.samples, dtype=np.uint8)
    return buffer.reshape(pixmap.height, pixmap.stride)[:, : pixmap.width].copy()


def extract_pages(file: SanitizedFile, settings: Settings) -> list[PageText]:
    if file.content_type != "application/pdf":
        gray = cv2.imdecode(np.frombuffer(file.data, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        if gray is None:
            raise ValueError("sanitized image could not be decoded")
        return [_ocr_page(gray, 1, settings)]

    pages: list[PageText] = []
    with pymupdf.open(stream=file.data, filetype="pdf") as doc:
        for index, page in enumerate(doc, start=1):
            text = str(page.get_text("text", sort=True))
            if len(text.strip()) >= settings.ocr_min_text_chars:
                pages.append(
                    PageText(page=index, text=text, source="text", quality=text_quality(text))
                )
            else:
                pages.append(_ocr_page(_pixmap_gray(page, settings.ocr_dpi), index, settings))
    return pages
