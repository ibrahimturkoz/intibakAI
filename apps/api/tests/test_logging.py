import json
import logging

from intibak_api.logging import JsonLogFormatter, configure_logging, correlation_id_var, mask_pii


def test_mask_pii_redacts_email_and_fields() -> None:
    masked = mask_pii({"email": "student@example.edu", "note": "mail student@example.edu"})
    assert masked["email"] == "[REDACTED]"
    assert "student@example.edu" not in str(masked["note"])


def test_json_formatter_includes_correlation_and_masks_pii() -> None:
    configure_logging()
    token = correlation_id_var.set("corr-123")
    try:
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="contact student@example.edu",
            args=(),
            exc_info=None,
        )
        payload = json.loads(JsonLogFormatter().format(record))
    finally:
        correlation_id_var.reset(token)
    assert payload["correlation_id"] == "corr-123"
    assert "student@example.edu" not in payload["message"]
    assert payload["level"] == "INFO"
