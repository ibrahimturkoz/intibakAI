import base64
import json
from pathlib import Path
from typing import Any

import pytest
from intibak_api.config import Settings
from intibak_api.storage.base import ObjectNotFoundError
from intibak_api.storage.factory import create_storage
from intibak_api.storage.local import LocalFileStorage
from intibak_api.storage.s3 import S3Storage, lifecycle_config


def _s3_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "storage_backend": "s3",
        "s3_endpoint": "http://minio:9000",
        "s3_public_endpoint": "https://files.intibak.test",
        "s3_access_key": "test-access",
        "s3_secret_key": "test-secret-key-value",
        "s3_bucket": "intibak-private",
    }
    values.update(overrides)
    return Settings(**values)


def _policy(fields: dict[str, str]) -> dict[str, Any]:
    return json.loads(base64.b64decode(fields["policy"]))


def test_presigned_post_is_scoped_to_key_type_and_size() -> None:
    storage = S3Storage(_s3_settings())
    upload = storage.presign_upload(
        "incoming/abc", content_type="application/pdf", max_bytes=1024, ttl_seconds=300
    )
    assert upload.url == "https://files.intibak.test/intibak-private"
    assert upload.fields["key"] == "incoming/abc"
    assert "x-amz-signature" in upload.fields
    conditions = _policy(upload.fields)["conditions"]
    assert ["eq", "$key", "incoming/abc"] in conditions
    assert ["eq", "$Content-Type", "application/pdf"] in conditions
    assert ["content-length-range", 1, 1024] in conditions


def test_presigned_post_expires_quickly() -> None:
    storage = S3Storage(_s3_settings())
    upload = storage.presign_upload(
        "incoming/abc", content_type="image/png", max_bytes=10, ttl_seconds=120
    )
    expiration = _policy(upload.fields)["expiration"]
    assert expiration.startswith(upload.expires_at.strftime("%Y-%m-%dT%H:%M"))


def test_lifecycle_expires_every_prefix() -> None:
    config = lifecycle_config(_s3_settings(incoming_object_ttl_days=2))
    by_prefix = {rule.rule_filter.prefix: rule.expiration.days for rule in config.rules}
    assert by_prefix == {"incoming/": 2, "quarantine/": 30, "clean/": 365}


def test_local_storage_is_refused_in_production(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not allowed in production"):
        create_storage(Settings(app_env="production", storage_path=str(tmp_path)))


def test_local_storage_round_trip(tmp_path: Path) -> None:
    storage = LocalFileStorage(tmp_path)
    storage.put("clean/x", b"data")
    assert storage.get("clean/x") == b"data"
    storage.delete("clean/x")
    with pytest.raises(ObjectNotFoundError):
        storage.get("clean/x")
