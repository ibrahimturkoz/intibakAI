"""SHA-256, server HMAC signature and QR payload. Institutional e-sign stays a closed gate."""

from __future__ import annotations

import hashlib
import hmac
import io
from uuid import UUID

import segno

from intibak_api.config import Settings

DEV_SIGNING_KEY = b"dev-only-report-signing-key-not-for-production"


def signing_key(settings: Settings) -> bytes:
    if settings.report_signing_key:
        return settings.report_signing_key.encode("utf-8")
    if settings.app_env == "production":
        raise ValueError("REPORT_SIGNING_KEY is required in production")
    return DEV_SIGNING_KEY


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sign_report(settings: Settings, report_id: UUID, digest: str, version: int) -> str:
    message = f"{report_id}:{digest}:{version}".encode()
    return hmac.new(signing_key(settings), message, hashlib.sha256).hexdigest()


def signature_matches(
    settings: Settings, report_id: UUID, digest: str, version: int, signature: str
) -> bool:
    expected = sign_report(settings, report_id, digest, version)
    return hmac.compare_digest(expected, signature)


def verify_url(settings: Settings, report_id: UUID) -> str:
    return f"{settings.web_base_url.rstrip('/')}/dogrula/{report_id}"


def qr_png(settings: Settings, report_id: UUID) -> bytes:
    qr = segno.make(verify_url(settings, report_id), error="m")
    buffer = io.BytesIO()
    qr.save(buffer, kind="png", scale=4, border=2)
    return buffer.getvalue()
