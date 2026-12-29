from datetime import UTC, datetime, timedelta
from pathlib import Path

from intibak_api.storage.base import INCOMING_PREFIX, ObjectNotFoundError, PresignedUpload


class LocalFileStorage:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def presign_upload(
        self,
        key: str,
        *,
        content_type: str,
        max_bytes: int,
        ttl_seconds: int,
    ) -> PresignedUpload:
        document_id = key.removeprefix(INCOMING_PREFIX)
        return PresignedUpload(
            url=f"/documents/{document_id}/local-upload",
            fields={"key": key, "Content-Type": content_type, "max_bytes": str(max_bytes)},
            expires_at=datetime.now(UTC) + timedelta(seconds=ttl_seconds),
        )

    def put(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
        path = self._resolve(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def get(self, key: str) -> bytes:
        path = self._resolve(key)
        if not path.exists():
            raise ObjectNotFoundError(key)
        return path.read_bytes()

    def delete(self, key: str) -> None:
        path = self._resolve(key)
        if path.exists():
            path.unlink()

    def exists(self, key: str) -> bool:
        return self._resolve(key).exists()

    def _resolve(self, key: str) -> Path:
        if not key or key.startswith(("/", "\\")) or ".." in Path(key).parts:
            raise ValueError("Invalid storage key")
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Invalid storage key")
        return path
