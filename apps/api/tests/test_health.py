from fastapi.testclient import TestClient
from intibak_api.config import Settings
from intibak_api.main import create_app


def test_health() -> None:
    client = TestClient(create_app(Settings(auth_mode="mock", llm_provider="mock")))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
