from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

INCOMING_PREFIX = "incoming/"
QUARANTINE_PREFIX = "quarantine/"
CLEAN_PREFIX = "clean/"
SYSTEM_COPY_PREFIX = "system-copies/"


class ObjectNotFoundError(KeyError):
    """Raised when a storage key does not exist."""


class PresignNotSupportedError(RuntimeError):
    """Raised when the storage backend cannot issue direct-upload URLs."""


@dataclass(frozen=True)
class PresignedUpload:
    url: str
    fields: dict[str, str]
    expires_at: datetime


class ObjectStorage(Protocol):
    def put(
        self, key: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> None: ...

    def get(self, key: str) -> bytes: ...

    def delete(self, key: str) -> None: ...

    def exists(self, key: str) -> bool: ...


@runtime_checkable
class UploadPresigner(Protocol):
    def presign_upload(
        self,
        key: str,
        *,
        content_type: str,
        max_bytes: int,
        ttl_seconds: int,
    ) -> PresignedUpload:
        """Short-lived browser POST limited to one key, one type and a size range."""
