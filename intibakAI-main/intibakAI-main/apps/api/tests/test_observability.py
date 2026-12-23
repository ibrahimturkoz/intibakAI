from fastapi.testclient import TestClient
from intibak_api.config import Settings
from intibak_api.main import create_app


def test_correlation_id_header_is_echoed() -> None:
    client = TestClient(create_app(Settings(auth_mode="mock", llm_provider="mock")))
    response = client.get("/health", headers={"X-Correlation-ID": "abc-1"})
    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "abc-1"


def test_metrics_endpoint_exposes_prometheus() -> None:
    client = TestClient(create_app(Settings(auth_mode="mock", llm_provider="mock")))
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "intibak_http_requests_total" in response.text
