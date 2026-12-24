import io
from typing import Any

import pymupdf
import pytest
from intibak_api.documents.files import (
    FileRejectedError,
    detect_content_type,
    sanitize_image,
    sanitize_pdf,
    validate_upload,
)
from PIL import Image, PngImagePlugin

from doc_helpers import make_pdf


def _png(size: tuple[int, int] = (40, 20), *, text_chunk: str | None = None) -> bytes:
    info = PngImagePlugin.PngInfo()
    if text_chunk:
        info.add_text("Comment", text_chunk)
    buffer = io.BytesIO()
    Image.new("RGB", size, "white").save(buffer, format="PNG", pnginfo=info)
    return buffer.getvalue()


def _rejected(code: str) -> Any:
    return pytest.raises(FileRejectedError, match=f"^{code}$")


def test_magic_bytes_decide_type_not_extension() -> None:
    assert detect_content_type(make_pdf(["x"])) == "application/pdf"
    assert detect_content_type(_png()) == "image/png"
    assert detect_content_type(b"\xff\xd8\xff\xe0rest") == "image/jpeg"
    assert detect_content_type(b"MZ\x90\x00 windows exe") is None


@pytest.mark.parametrize(
    ("data", "declared", "code"),
    [
        (b"", "application/pdf", "empty_file"),
        (b"MZ\x90\x00", "application/pdf", "unsupported_type"),
        (_png(), "application/pdf", "type_mismatch"),
        (b"%PDF-" + b"0" * 2000, "application/pdf", "file_too_large"),
    ],
)
def test_validate_upload_rejects(data: bytes, declared: str, code: str) -> None:
    with _rejected(code):
        validate_upload(data, declared, max_bytes=1024)


def _malicious_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 72), "MAT101 Matematik I 3 0 6 AA", fontsize=10)
    page.insert_link(
        {
            "kind": pymupdf.LINK_URI,
            "from": pymupdf.Rect(50, 60, 200, 80),
            "uri": "https://evil.test",
        }
    )
    doc.embfile_add("payload.exe", b"MZ fake binary")
    catalog = doc.pdf_catalog()
    js = doc.get_new_xref()
    doc.update_object(js, "<< /S /JavaScript /JS (app.alert('pwned')) >>")
    doc.xref_set_key(catalog, "OpenAction", f"{js} 0 R")
    doc.xref_set_key(catalog, "AA", f"<< /WC {js} 0 R >>")
    data = doc.tobytes()
    doc.close()
    return data


def test_sanitize_pdf_strips_active_content_and_keeps_text() -> None:
    original = _malicious_pdf()
    assert b"JavaScript" in original
    clean = sanitize_pdf(original, max_pages=5)
    assert b"JavaScript" not in clean.data
    assert b"evil.test" not in clean.data
    assert b"OpenAction" not in clean.data
    with pymupdf.open(stream=clean.data, filetype="pdf") as doc:
        assert doc.embfile_count() == 0
        assert doc[0].get_links() == []
        assert "MAT101" in doc[0].get_text()
    assert clean.page_count == 1


def test_sanitize_pdf_rejects_corrupt_file() -> None:
    with _rejected("corrupt_file"):
        sanitize_pdf(b"%PDF-1.7\n" + bytes(range(256)) * 20, max_pages=5)


def test_sanitize_pdf_rejects_too_many_pages() -> None:
    with _rejected("too_many_pages"):
        sanitize_pdf(make_pdf(["x"], pages=3), max_pages=2)


def test_sanitize_pdf_rejects_encrypted_file() -> None:
    doc = pymupdf.open()
    doc.new_page()
    data = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="u", owner_pw="o")
    doc.close()
    with _rejected("encrypted_pdf"):
        sanitize_pdf(data, max_pages=5)


def test_sanitize_image_drops_metadata_and_trailing_payload() -> None:
    data = _png(text_chunk="Ad Soyad: Ali Veli") + b"<script>alert(1)</script>"
    clean = sanitize_image(data, "image/png", max_pixels=10_000)
    assert b"Ali Veli" not in clean.data
    assert b"<script>" not in clean.data
    with Image.open(io.BytesIO(clean.data)) as image:
        assert image.size == (40, 20)


def test_sanitize_image_rejects_pixel_bomb_and_truncated_file() -> None:
    with _rejected("image_too_large"):
        sanitize_image(_png((200, 200)), "image/png", max_pixels=10_000)
    jpeg = io.BytesIO()
    Image.new("RGB", (64, 64), "red").save(jpeg, format="JPEG")
    with _rejected("corrupt_file"):
        sanitize_image(jpeg.getvalue()[:200], "image/jpeg", max_pixels=10_000)


def test_sanitize_image_rejects_disguised_format() -> None:
    with _rejected("type_mismatch"):
        sanitize_image(_png(), "image/jpeg", max_pixels=10_000)
