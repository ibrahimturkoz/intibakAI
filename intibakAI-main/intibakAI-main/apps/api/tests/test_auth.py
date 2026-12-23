import pytest
from fastapi.testclient import TestClient
from intibak_api.auth.base import AuthNotConfiguredError
from intibak_api.auth.factory import create_auth_provider
from intibak_api.auth.mock import MockAuthProvider
from intibak_api.auth.sso import SSOAuthProvider
from intibak_api.config import Settings
from intibak_api.main import create_app


def test_factory_selects_mock_and_sso() -> None:
    assert isinstance(create_auth_provider(Settings(auth_mode="mock")), MockAuthProvider)
    assert isinstance(create_auth_provider(Settings(auth_mode="sso")), SSOAuthProvider)


def test_mock_login_student_and_chair() -> None:
    provider = MockAuthProvider()
    student = provider.login("student")
    chair = provider.login("commission_chair")
    assert student.principal.role == "student"
    assert chair.principal.role == "commission_chair"
    resolved_student = provider.get_principal(student.access_token)
    resolved_chair = provider.get_principal(chair.access_token)
    assert resolved_student is not None
    assert resolved_chair is not None
    assert resolved_student.role == "student"
    assert resolved_chair.role == "commission_chair"


def test_sso_provider_is_stub() -> None:
    provider = SSOAuthProvider()
    with pytest.raises(AuthNotConfiguredError):
        provider.login("student")
    with pytest.raises(AuthNotConfiguredError):
        provider.get_principal("token")


def test_mock_login_http_and_me() -> None:
    client = TestClient(create_app(Settings(auth_mode="mock", llm_provider="mock")))
    login = client.post("/auth/mock/login", json={"role": "commission_chair"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "commission_chair"


def test_sso_mode_hides_mock_login() -> None:
    client = TestClient(create_app(Settings(auth_mode="sso", llm_provider="mock")))
    response = client.post("/auth/mock/login", json={"role": "student"})
    assert response.status_code == 404
