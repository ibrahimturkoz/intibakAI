from intibak_api.llm.pii_redactor import PIIRedactor, is_valid_tckn

VALID_TCKN = "10000000146"


def test_tckn_checksum() -> None:
    assert is_valid_tckn(VALID_TCKN)
    assert not is_valid_tckn("10000000147")


def test_redact_text_masks_identity_fields() -> None:
    redactor = PIIRedactor()
    text = (
        f"Ad Soyad: Ayse Yilmaz TCKN {VALID_TCKN} "
        "Ogrenci No: 202312345 email ayse@example.com telefon 05321234567 "
        "ders Matematik I AKTS 6"
    )
    redacted = redactor.redact_text(text)
    assert VALID_TCKN not in redacted
    assert "202312345" not in redacted
    assert "ayse@example.com" not in redacted
    assert "05321234567" not in redacted
    assert "Ayse Yilmaz" not in redacted
    assert "Matematik I" in redacted
    assert "AKTS 6" in redacted


def test_labeled_name_does_not_swallow_next_line() -> None:
    redacted = PIIRedactor().redact_text("Full Name: Sample Student\nCENG 211 Data Structures")
    assert "Sample Student" not in redacted
    assert "CENG 211 Data Structures" in redacted


def test_sanitize_for_llm_keeps_only_course_fields() -> None:
    redactor = PIIRedactor()
    payload = {
        "first_name": "Ayse",
        "national_id": VALID_TCKN,
        "student_number": "202312345",
        "email": "ayse@example.com",
        "course_name": "Matematik I",
        "credits": 4,
        "akts": 6,
        "content": "Limit, turev, integral",
    }
    clean = redactor.sanitize_for_llm(payload)
    assert clean == {
        "course_name": "Matematik I",
        "credits": 4,
        "akts": 6,
        "content": "Limit, turev, integral",
    }
