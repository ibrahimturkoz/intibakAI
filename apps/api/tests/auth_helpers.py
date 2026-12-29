from datetime import UTC, datetime
from pathlib import Path
from typing import cast
from uuid import UUID

from cryptography.fernet import Fernet
from fastapi import FastAPI
from fastapi.testclient import TestClient
from intibak_api.auth.passwords import hash_password
from intibak_api.auth.service import AuthService, ClientInfo
from intibak_api.config import Settings
from intibak_api.db import init_db
from intibak_api.main import create_app
from intibak_api.models.auth import Credential
from intibak_api.models.entities import Role, User
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

TEST_PASSWORD = "Correct-Horse-Battery-42"
CLIENT = ClientInfo(ip="testclient", user_agent="testclient")


def make_local_app(tmp_path: Path, **overrides: object) -> FastAPI:
    values: dict[str, object] = {
        "auth_mode": "local",
        "llm_provider": "mock",
        "database_url": f"sqlite:///{(tmp_path / 'auth.db').as_posix()}",
        "field_encryption_key": Fernet.generate_key().decode("utf-8"),
        "hibp_enabled": False,
        "otel_enabled": False,
        "cors_origins": "https://testserver",
    }
    values.update(overrides)
    app = create_app(Settings(**values))  # type: ignore[arg-type]
    init_db(app.state.session_factory.kw["bind"])
    return app


def client_for(app: FastAPI) -> TestClient:
    return TestClient(app, base_url="https://testserver")


def service_of(app: FastAPI) -> AuthService:
    return cast(AuthService, app.state.auth_service)


def create_user(
    app: FastAPI,
    email: str,
    role: str,
    *,
    verified: bool = True,
    password: str = TEST_PASSWORD,
) -> UUID:
    factory = cast(sessionmaker[Session], app.state.session_factory)
    with factory() as db:
        role_row = db.scalar(select(Role).where(Role.name == role))
        if role_row is None:
            role_row = Role(name=role)
            db.add(role_row)
        user = User(role=role_row, auth_subject=f"local:{email}", email=email)
        db.add(user)
        db.flush()
        credential = Credential(user_id=user.id, password_hash=hash_password(password))
        if verified:
            credential.email_verified_at = datetime.now(UTC)
        db.add(credential)
        db.commit()
        return user.id


def bearer_for(app: FastAPI, user_id: UUID, *, mfa_verified: bool = True) -> dict[str, str]:
    issued = service_of(app).issue_session(user_id, CLIENT, mfa_verified=mfa_verified)
    return {"Authorization": f"Bearer {issued.access_token}"}


def submit_and_detail(
    client: TestClient,
    application_id: str,
    headers: dict[str, str],
    body: dict[str, str] | None = None,
) -> dict[str, object]:
    submitted = client.post(
        f"/applications/{application_id}/submit",
        json=body or {},
        headers=headers,
    )
    assert submitted.status_code == 202
    payload = submitted.json()
    assert payload["job_id"]
    assert payload["status"] == "queued"
    detail = client.get(f"/applications/{application_id}", headers=headers)
    assert detail.status_code == 200
    return detail.json()
