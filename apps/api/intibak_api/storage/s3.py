import io
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

from minio import Minio
from minio.commonconfig import ENABLED, Filter
from minio.datatypes import PostPolicy
from minio.error import S3Error
from minio.lifecycleconfig import Expiration, LifecycleConfig, Rule
from minio.sse import SseS3
from minio.sseconfig import Rule as SseRule
from minio.sseconfig import SSEConfig

from intibak_api.config import Settings
from intibak_api.storage.base import (
    CLEAN_PREFIX,
    INCOMING_PREFIX,
    QUARANTINE_PREFIX,
    ObjectNotFoundError,
    PresignedUpload,
)

_MISSING_CODES = {"NoSuchKey", "NoSuchObject", "NoSuchBucket"}


def _client(endpoint: str, settings: Settings) -> Minio:
    parts = urlsplit(endpoint)
    if not parts.netloc:
        raise ValueError("S3 endpoint must be a URL such as https://storage.example")
    return Minio(
        parts.netloc,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        secure=parts.scheme == "https",
        region=settings.s3_region,
    )


class S3Storage:
    """Private S3-compatible bucket (MinIO). Objects are never served directly."""

    def __init__(self, settings: Settings) -> None:
        self.bucket = settings.s3_bucket
        self._sse = SseS3() if settings.s3_sse_enabled else None
        self._client = _client(settings.s3_endpoint, settings)
        public = settings.s3_public_endpoint or settings.s3_endpoint
        self._public_url = public.rstrip("/")
        self._signer = _client(public, settings)

    def put(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
        self._client.put_object(
            self.bucket,
            key,
            io.BytesIO(data),
            len(data),
            content_type=content_type,
            sse=self._sse,
        )

    def get(self, key: str) -> bytes:
        try:
            response = self._client.get_object(self.bucket, key)
        except S3Error as exc:
            if exc.code in _MISSING_CODES:
                raise ObjectNotFoundError(key) from exc
            raise
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    def delete(self, key: str) -> None:
        self._client.remove_object(self.bucket, key)

    def exists(self, key: str) -> bool:
        try:
            self._client.stat_object(self.bucket, key)
        except S3Error as exc:
            if exc.code in _MISSING_CODES:
                return False
            raise
        return True

    def presign_upload(
        self,
        key: str,
        *,
        content_type: str,
        max_bytes: int,
        ttl_seconds: int,
    ) -> PresignedUpload:
        expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)
        policy = PostPolicy(self.bucket, expires_at)
        policy.add_equals_condition("key", key)
        policy.add_equals_condition("Content-Type", content_type)
        policy.add_content_length_range_condition(1, max_bytes)
        fields = self._signer.presigned_post_policy(policy)
        fields["key"] = key
        fields["Content-Type"] = content_type
        return PresignedUpload(
            url=f"{self._public_url}/{self.bucket}",
            fields=fields,
            expires_at=expires_at,
        )

    def ensure_bucket(self, settings: Settings) -> None:
        """Create the private bucket with default encryption and lifecycle rules."""
        if not self._client.bucket_exists(self.bucket):
            self._client.make_bucket(self.bucket, location=settings.s3_region)
        try:
            self._client.delete_bucket_policy(self.bucket)
        except S3Error as exc:
            if exc.code != "NoSuchBucketPolicy":
                raise
        if settings.s3_sse_enabled:
            self._client.set_bucket_encryption(self.bucket, SSEConfig(SseRule.new_sse_s3_rule()))
        self._client.set_bucket_lifecycle(self.bucket, lifecycle_config(settings))


def lifecycle_config(settings: Settings) -> LifecycleConfig:
    rules = [
        (INCOMING_PREFIX, settings.incoming_object_ttl_days),
        (QUARANTINE_PREFIX, settings.quarantine_object_ttl_days),
        (CLEAN_PREFIX, settings.clean_object_max_age_days),
    ]
    return LifecycleConfig(
        [
            Rule(
                ENABLED,
                rule_filter=Filter(prefix=prefix),
                rule_id=f"expire-{prefix.rstrip('/')}",
                expiration=Expiration(days=days),
            )
            for prefix, days in rules
        ]
    )
