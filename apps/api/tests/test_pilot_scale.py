from pathlib import Path

from fastapi.testclient import TestClient
from intibak_api.config import Settings
from intibak_api.llm.mock import MockLLMProvider
from intibak_api.llm.resilient import ResilientLLMProvider

from auth_helpers import bearer_for, client_for, create_user, make_local_app


class BoomProvider:
    name = "boom"

    def complete(self, prompt: str) -> str:
        _ = prompt
        raise RuntimeError("llm_down")


def test_ready_probe_reports_database(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    response = client_for(app).get("/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"]["database"] == "ok"


def test_submit_returns_202_and_recommendation_after_queue(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    client = client_for(app)
    headers = bearer_for(app, student, mfa_verified=False)
    created = client.post("/applications", json={"application_type": "muafiyet"}, headers=headers)
    application_id = created.json()["id"]
    submitted = client.post(f"/applications/{application_id}/submit", json={}, headers=headers)
    assert submitted.status_code == 202
    assert submitted.json()["job_id"].startswith("process_recommend:")
    detail = client.get(f"/applications/{application_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["recommendation"]["kind"] == "oneri"
    assert detail.json()["recommendation"]["final_decision"] is None


def test_catalog_etag_and_cache_headers(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    client = client_for(app)
    headers = bearer_for(app, student, mfa_verified=False)
    first = client.get("/catalog", headers=headers)
    assert first.status_code == 200
    assert first.headers["etag"]
    assert "max-age=" in first.headers["cache-control"]
    second = client.get("/catalog", headers={**headers, "If-None-Match": first.headers["etag"]})
    assert second.status_code == 304


def test_submit_survives_queue_enqueue_failure(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")

    class BrokenQueue:
        async def enqueue_recommend(self, application_id: object) -> None:
            _ = application_id
            raise RuntimeError("redis_down")

        async def enqueue_document(self, document_id: object) -> None:
            _ = document_id

        async def enqueue_report(self, report_id: object) -> None:
            _ = report_id

        async def enqueue_rag_index(self) -> None:
            return None

        async def depth(self) -> int:
            return 0

    app.state.job_queue = BrokenQueue()
    client = client_for(app)
    headers = bearer_for(app, student, mfa_verified=False)
    created = client.post("/applications", json={"application_type": "muafiyet"}, headers=headers)
    application_id = created.json()["id"]
    submitted = client.post(f"/applications/{application_id}/submit", json={}, headers=headers)
    assert submitted.status_code == 202
    stored = client.get(f"/applications/{application_id}", headers=headers)
    assert stored.status_code == 200
    assert stored.json()["status"] in {"queued", "processing", "awaiting_commission"}
    assert stored.json()["id"] == application_id


def test_llm_falls_back_to_mock() -> None:
    provider = ResilientLLMProvider(
        BoomProvider(),
        Settings(llm_max_retries=1, llm_circuit_fail_max=1),
        fallback=MockLLMProvider(),
    )
    assert provider.complete("ders") == "MOCK_COMPLETION"
    assert provider.used_fallback is True


def test_staging_rate_limit(tmp_path: Path) -> None:
    app = make_local_app(
        tmp_path,
        app_env="staging",
        api_rate_limit_per_ip=2,
        api_rate_window_seconds=60,
        report_signing_key="test-report-key",
    )
    client = TestClient(app, base_url="https://testserver")
    assert client.get("/auth/config").status_code == 200
    assert client.get("/auth/config").status_code == 200
    blocked = client.get("/auth/config")
    assert blocked.status_code == 429
    assert blocked.json()["detail"] == "rate_limited"
