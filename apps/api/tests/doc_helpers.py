from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import cast
from uuid import UUID

import pymupdf
from fastapi import FastAPI
from intibak_api.models.entities import Application
from intibak_api.storage.base import ObjectNotFoundError, PresignedUpload
from sqlalchemy.orm import Session, sessionmaker

from auth_helpers import make_local_app


class MemoryStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.presigned: list[str] = []

    def put(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
        self.objects[key] = data

    def get(self, key: str) -> bytes:
        if key not in self.objects:
            raise ObjectNotFoundError(key)
        return self.objects[key]

    def delete(self, key: str) -> None:
        self.objects.pop(key, None)

    def exists(self, key: str) -> bool:
        return key in self.objects

    def presign_upload(
        self, key: str, *, content_type: str, max_bytes: int, ttl_seconds: int
    ) -> PresignedUpload:
        self.presigned.append(key)
        return PresignedUpload(
            url="https://files.intibak.test/intibak-private",
            fields={"key": key, "Content-Type": content_type, "policy": "test"},
            expires_at=datetime.now(UTC) + timedelta(seconds=ttl_seconds),
        )


def make_doc_app(tmp_path: Path, **overrides: object) -> tuple[FastAPI, MemoryStorage]:
    app = make_local_app(tmp_path, **overrides)
    storage = MemoryStorage()
    app.state.storage = storage
    return app, storage


def session_of(app: FastAPI) -> Session:
    return cast(sessionmaker[Session], app.state.session_factory)()


def create_application(app: FastAPI, user_id: UUID, status: str = "draft") -> UUID:
    with session_of(app) as db:
        application = Application(user_id=user_id, status=status)
        db.add(application)
        db.commit()
        return application.id


def make_pdf(lines: list[str], pages: int = 1) -> bytes:
    doc = pymupdf.open()
    for _ in range(pages):
        page = doc.new_page()
        y = 72.0
        for line in lines:
            page.insert_text((50, y), line, fontsize=10)
            y += 16
    data = doc.tobytes()
    doc.close()
    return data
