import io
from dataclasses import dataclass
from typing import Literal

import pymupdf
from PIL import Image, ImageOps, UnidentifiedImageError

ContentType = Literal["application/pdf", "image/png", "image/jpeg"]
ALLOWED_CONTENT_TYPES: tuple[ContentType, ...] = ("application/pdf", "image/png", "image/jpeg")

_MAGIC: tuple[tuple[bytes, ContentType], ...] = (
    (b"%PDF-", "application/pdf"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
)
_PIL_FORMATS: dict[ContentType, str] = {"image/png": "PNG", "image/jpeg": "JPEG"}

pymupdf.TOOLS.mupdf_display_errors(False)
pymupdf.TOOLS.mupdf_display_warnings(False)


class FileRejectedError(ValueError):
    """Upload failed validation. `code` is safe to show to the user."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class SanitizedFile:
    data: bytes
    content_type: ContentType
    page_count: int


def detect_content_type(data: bytes) -> ContentType | None:
    for signature, content_type in _MAGIC:
        if data.startswith(signature):
            return content_type
    return None


def validate_upload(data: bytes, declared_type: str, max_bytes: int) -> ContentType:
    if not data:
        raise FileRejectedError("empty_file")
    if len(data) > max_bytes:
        raise FileRejectedError("file_too_large")
    detected = detect_content_type(data)
    if detected is None:
        raise FileRejectedError("unsupported_type")
    if detected != declared_type:
        raise FileRejectedError("type_mismatch")
    return detected


def sanitize(
    data: bytes,
    content_type: ContentType,
    *,
    max_pages: int,
    max_image_pixels: int,
) -> SanitizedFile:
    if content_type == "application/pdf":
        return sanitize_pdf(data, max_pages=max_pages)
    return sanitize_image(data, content_type, max_pixels=max_image_pixels)


def sanitize_pdf(data: bytes, *, max_pages: int) -> SanitizedFile:
    """Rebuild page content only: drops JavaScript, open actions, links, forms, attachments."""
    try:
        source = pymupdf.open(stream=data, filetype="pdf")
    except (pymupdf.FileDataError, pymupdf.EmptyFileError, RuntimeError) as exc:
        raise FileRejectedError("corrupt_file") from exc
    with source:
        if source.needs_pass or source.is_encrypted:
            raise FileRejectedError("encrypted_pdf")
        if source.page_count == 0:
            raise FileRejectedError("corrupt_file")
        if source.page_count > max_pages:
            raise FileRejectedError("too_many_pages")
        rebuilt = pymupdf.open()
        with rebuilt:
            try:
                rebuilt.insert_pdf(source, links=False, annots=False, widgets=False)
            except RuntimeError as exc:
                raise FileRejectedError("corrupt_file") from exc
            rebuilt.scrub()
            clean = rebuilt.tobytes(garbage=4, deflate=True, clean=True)
            page_count = rebuilt.page_count
    return SanitizedFile(data=clean, content_type="application/pdf", page_count=page_count)


def sanitize_image(data: bytes, content_type: ContentType, *, max_pixels: int) -> SanitizedFile:
    """Re-encode pixels only, so metadata and trailing payloads are discarded."""
    expected = _PIL_FORMATS.get(content_type)
    if expected is None:
        raise FileRejectedError("unsupported_type")
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format != expected:
                raise FileRejectedError("type_mismatch")
            width, height = image.size
            if width * height > max_pixels:
                raise FileRejectedError("image_too_large")
            image.load()
            upright = ImageOps.exif_transpose(image)
            mode = "L" if upright.mode in {"1", "L", "LA", "I", "I;16"} else "RGB"
            converted = upright.convert(mode)
            buffer = io.BytesIO()
            converted.save(buffer, format=expected)
    except FileRejectedError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise FileRejectedError("corrupt_file") from exc
    return SanitizedFile(data=buffer.getvalue(), content_type=content_type, page_count=1)
