from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from intibak_api.config import Settings
from intibak_api.documents.files import FileRejectedError, validate_upload
from intibak_api.llm.base import ExternalModelDisabledError
from intibak_api.llm.factory import create_llm_provider
from intibak_api.main import create_app
from intibak_api.net.safe_url import UnsafeUrlError, assert_safe_outbound_url
from intibak_api.runtime import RuntimeGateError, assert_runtime_gates

from auth_helpers import bearer_for, client_for, create_user, make_local_app
from doc_helpers import make_pdf


def test_security_headers_are_set() -> None:
    client = TestClient(create_app(Settings(auth_mode="mock", llm_provider="mock")))
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "camera=()" in response.headers["Permissions-Policy"]
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


def test_staging_hides_docs_and_minimizes_health() -> None:
    client = TestClient(
        create_app(Settings(app_env="staging", auth_mode="mock", llm_provider="mock"))
    )
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
    assert client.get("/health").json() == {"status": "ok"}
    hsts = client.get("/health").headers["Strict-Transport-Security"]
    assert "preload" in hsts
    assert "includeSubDomains" in hsts


def test_unhandled_error_does_not_leak_details() -> None:
    app = create_app(Settings(auth_mode="mock", llm_provider="mock", otel_enabled=False))

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("secret-db-dsn postgres://user:pass@host/db")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/boom")
    assert response.status_code == 500
    assert response.json() == {"detail": "internal_error"}
    assert "secret-db-dsn" not in response.text
    assert "postgres://" not in response.text


def test_student_cannot_read_another_application(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    owner = create_user(app, "owner@ogr.bartin.edu.tr", "student")
    other = create_user(app, "other@ogr.bartin.edu.tr", "student")
    client = client_for(app)
    created = client.post(
        "/applications",
        json={"application_type": "muafiyet"},
        headers=bearer_for(app, owner, mfa_verified=False),
    )
    assert created.status_code == 201
    application_id = created.json()["id"]
    stolen = client.get(
        f"/applications/{application_id}",
        headers=bearer_for(app, other, mfa_verified=False),
    )
    assert stolen.status_code == 404


def test_student_cannot_escalate_role(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    client = client_for(app)
    response = client.put(
        f"/admin/users/{student}/role",
        json={"role": "system_admin"},
        headers=bearer_for(app, student, mfa_verified=False),
    )
    assert response.status_code in {401, 403}


def test_ssrf_blocks_metadata_and_unknown_hosts() -> None:
    with pytest.raises(UnsafeUrlError):
        assert_safe_outbound_url("http://169.254.169.254/latest/meta-data")
    with pytest.raises(UnsafeUrlError):
        assert_safe_outbound_url("file:///etc/passwd")
    with pytest.raises(UnsafeUrlError):
        assert_safe_outbound_url(
            "https://evil.example/steal",
            allowed_hosts=frozenset({"api.pwnedpasswords.com"}),
        )
    assert assert_safe_outbound_url(
        "https://api.pwnedpasswords.com/range/ABCDE",
        allowed_hosts=frozenset({"api.pwnedpasswords.com"}),
    ).startswith("https://")


def test_upload_rejects_executable_disguised_as_pdf() -> None:
    with pytest.raises(FileRejectedError):
        validate_upload(b"MZ\x90\x00 windows exe", "application/pdf", 1024)
    validate_upload(make_pdf(["MAT101"]), "application/pdf", 1024 * 1024)


def test_external_model_factory_stays_closed() -> None:
    with pytest.raises(ExternalModelDisabledError):
        create_llm_provider(Settings(llm_provider="openai"))
    with pytest.raises(ExternalModelDisabledError):
        create_llm_provider(
            Settings(
                llm_provider="openai",
                llm_external_enabled=True,
                llm_legal_approved=False,
            )
        )


def test_real_pilot_data_and_sentry_gates() -> None:
    with pytest.raises(RuntimeGateError):
        assert_runtime_gates(Settings(app_env="development", real_pilot_data=True))
    with pytest.raises(RuntimeGateError):
        assert_runtime_gates(Settings(sentry_dsn="https://sentry.example/1"))
    assert Settings().retention_days is None
    assert Settings().security_log_retention_days is None
    assert Settings().llm_external_enabled is False
