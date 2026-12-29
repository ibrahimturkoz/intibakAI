from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from intibak_api.llm.pii_redactor import PII_FIELD_KEYS, PIIRedactor

correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="-")

_REDACTOR = PIIRedactor()
_SECRET_KEYS = frozenset({"authorization", "password", "token", "secret"})
_SKIP_RECORD_KEYS = frozenset(
    {
        "args",
        "asctime",
        "color_message",
        "created",
        "exc_info",
        "exc_text",
        "filename",
        "funcName",
        "levelname",
        "levelno",
        "lineno",
        "module",
        "msecs",
        "message",
        "msg",
        "name",
        "pathname",
        "process",
        "processName",
        "relativeCreated",
        "stack_info",
        "thread",
        "threadName",
        "taskName",
    }
)


def mask_pii(value: Any) -> Any:
    if isinstance(value, str):
        return _REDACTOR.redact_text(value)
    if isinstance(value, dict):
        masked: dict[str, Any] = {}
        for key, item in value.items():
            normalized = str(key).strip().lower()
            if normalized in PII_FIELD_KEYS or normalized in _SECRET_KEYS:
                masked[str(key)] = "[REDACTED]"
            else:
                masked[str(key)] = mask_pii(item)
        return masked
    if isinstance(value, list):
        return [mask_pii(item) for item in value]
    return value


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": mask_pii(record.getMessage()),
            "correlation_id": correlation_id_var.get(),
        }
        extras = {
            key: mask_pii(value)
            for key, value in record.__dict__.items()
            if key not in _SKIP_RECORD_KEYS and not key.startswith("_")
        }
        payload.update(extras)
        if record.exc_info:
            payload["exception"] = mask_pii(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())
