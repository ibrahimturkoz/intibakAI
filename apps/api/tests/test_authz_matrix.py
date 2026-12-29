"""Every role x every protected endpoint. New routes must be added to ROUTE_POLICY."""

from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute, iter_route_contexts
from intibak_api.auth.base import ALL_ROLES, Role
from intibak_api.authz.rbac import ROLE_PERMISSIONS, Permission, has_permission

from auth_helpers import bearer_for, client_for, create_user, make_local_app

EVERYONE: frozenset[Role] = frozenset(ALL_ROLES)
DOCUMENT_READERS: frozenset[Role] = frozenset({"student", "commission_member", "commission_chair"})

PUBLIC_ROUTES = {
    ("GET", "/health"),
    ("GET", "/ready"),
    ("GET", "/metrics"),
    ("GET", "/public/reports/{report_id}"),
    ("POST", "/public/reports/{report_id}/verify"),
    ("GET", "/auth/config"),
    ("GET", "/kvkk"),
    ("POST", "/auth/register"),
    ("POST", "/auth/verify-email"),
    ("POST", "/auth/login"),
    ("POST", "/auth/mfa/totp/setup"),
    ("POST", "/auth/mfa/totp/verify"),
    ("POST", "/auth/refresh"),
    ("POST", "/auth/password/forgot"),
    ("POST", "/auth/password/reset"),
    ("POST", "/auth/mock/login"),
    ("POST", "/auth/mock/logout"),
}

ROUTE_POLICY: dict[tuple[str, str], tuple[frozenset[Role], dict[str, Any] | None]] = {
    ("GET", "/auth/me"): (EVERYONE, None),
    ("GET", "/catalog"): (EVERYONE, None),
    ("GET", "/rules"): (EVERYONE, None),
    ("GET", "/applications/{application_id}/events"): (DOCUMENT_READERS, None),
    ("GET", "/auth/sessions"): (EVERYONE, None),
    ("DELETE", "/auth/sessions/{session_id}"): (EVERYONE, None),
    ("POST", "/auth/logout"): (EVERYONE, None),
    ("GET", "/admin/auth-events"): (frozenset({"faculty_admin", "system_admin"}), None),
    ("PUT", "/admin/users/{user_id}/role"): (frozenset({"system_admin"}), {"role": "student"}),
    ("POST", "/applications/{application_id}/documents/upload-url"): (
        frozenset({"student"}),
        {"content_type": "application/pdf", "size_bytes": 10},
    ),
    ("GET", "/documents/{document_id}"): (DOCUMENT_READERS, None),
    ("POST", "/documents/{document_id}/complete"): (frozenset({"student"}), None),
    ("GET", "/documents/{document_id}/extraction"): (DOCUMENT_READERS, None),
    ("GET", "/documents/{document_id}/events"): (DOCUMENT_READERS, None),
    ("POST", "/rag/search"): (
        frozenset({"commission_member", "commission_chair"}),
        {
            "query": "donguler",
            "application_id": "00000000-0000-0000-0000-000000000001",
        },
    ),
    ("POST", "/documents/{document_id}/local-upload"): (frozenset({"student"}), None),
    ("GET", "/synthetic/cases"): (frozenset({"student"}), None),
    ("POST", "/applications"): (frozenset({"student"}), {"application_type": "muafiyet"}),
    ("GET", "/applications"): (frozenset({"student"}), None),
    ("GET", "/applications/{application_id}"): (DOCUMENT_READERS, None),
    ("PATCH", "/applications/{application_id}"): (
        frozenset({"student"}),
        {"application_type": "dgs"},
    ),
    ("POST", "/applications/{application_id}/synthetic-case"): (
        frozenset({"student"}),
        {"case_id": "synth-muafiyet-ok"},
    ),
    ("POST", "/applications/{application_id}/submit"): (frozenset({"student"}), {}),
    ("POST", "/applications/{application_id}/undo"): (frozenset({"student"}), None),
    ("GET", "/applications/{application_id}/documents"): (DOCUMENT_READERS, None),
    ("GET", "/commission/applications"): (
        frozenset({"commission_member", "commission_chair"}),
        None,
    ),
    ("GET", "/commission/applications/{application_id}"): (
        frozenset({"commission_member", "commission_chair"}),
        None,
    ),
    ("POST", "/commission/applications/{application_id}/decisions"): (
        frozenset({"commission_member", "commission_chair"}),
        {
            "target_code": "BARU-MAT101",
            "source_codes": ["MAT101"],
            "outcome": "onay",
            "rationale": "Icerik uyumu yeterli goruldu.",
        },
    ),
    ("POST", "/commission/applications/{application_id}/exceptions"): (
        frozenset({"commission_member", "commission_chair"}),
        {"kind": "ects_cap", "rationale": "YK istisna gerekcesi kayda gecer."},
    ),
    ("POST", "/commission/applications/{application_id}/undo"): (
        frozenset({"commission_member", "commission_chair"}),
        None,
    ),
    ("POST", "/commission/applications/{application_id}/finalize"): (
        frozenset({"commission_chair"}),
        None,
    ),
    ("GET", "/kvkk/status"): (EVERYONE, None),
    ("POST", "/kvkk/acknowledge"): (EVERYONE, None),
    ("GET", "/consents"): (EVERYONE, None),
    ("PUT", "/consents"): (EVERYONE, {"purpose": "pilot_metrics", "granted": False}),
    ("GET", "/notifications"): (EVERYONE, None),
    ("POST", "/notifications/{notification_id}/read"): (EVERYONE, None),
    ("POST", "/feedback"): (EVERYONE, {"message": "Pilot geri bildirim", "page": "/help"}),
    ("GET", "/admin/users"): (frozenset({"system_admin"}), None),
    ("GET", "/admin/rules"): (frozenset({"faculty_admin", "system_admin"}), None),
    ("GET", "/admin/audit-logs"): (frozenset({"faculty_admin", "system_admin"}), None),
    ("GET", "/admin/health"): (frozenset({"faculty_admin", "system_admin"}), None),
    ("GET", "/admin/costs"): (frozenset({"faculty_admin", "system_admin"}), None),
    ("POST", "/admin/rag/reindex"): (frozenset({"faculty_admin", "system_admin"}), None),
    ("POST", "/commission/applications/{application_id}/reports"): (
        frozenset({"commission_member", "commission_chair"}),
        None,
    ),
    ("GET", "/applications/{application_id}/reports"): (
        frozenset({"student", "commission_member", "commission_chair", "faculty_admin"}),
        None,
    ),
    ("GET", "/reports/{report_id}"): (
        frozenset({"student", "commission_member", "commission_chair", "faculty_admin"}),
        None,
    ),
    ("GET", "/reports/{report_id}/pdf"): (
        frozenset({"student", "commission_member", "commission_chair", "faculty_admin"}),
        None,
    ),
    ("GET", "/reports/{report_id}/xlsx"): (
        frozenset({"student", "commission_member", "commission_chair", "faculty_admin"}),
        None,
    ),
}


@pytest.fixture(scope="module")
def matrix_app(tmp_path_factory: pytest.TempPathFactory) -> tuple[FastAPI, dict[Role, UUID]]:
    app = make_local_app(tmp_path_factory.mktemp("matrix"))
    users = {role: create_user(app, f"{role}@bartin.edu.tr", role) for role in ALL_ROLES}
    return app, users


def _routes(app: FastAPI) -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    # Included routers are nested in app.routes, so walk the flattened contexts.
    for context in iter_route_contexts(app.routes):
        if isinstance(context.original_route, APIRoute) and context.path:
            found.update((method, context.path) for method in context.methods or ())
    return found


def _url(path: str) -> str:
    for name in (
        "{session_id}",
        "{user_id}",
        "{application_id}",
        "{document_id}",
        "{notification_id}",
        "{report_id}",
    ):
        path = path.replace(name, str(uuid4()))
    return path


def test_every_protected_route_has_a_policy(matrix_app: tuple[FastAPI, dict[Role, UUID]]) -> None:
    app, _ = matrix_app
    routes = _routes(app)
    unclassified = routes - PUBLIC_ROUTES - set(ROUTE_POLICY)
    assert unclassified == set()
    stale = set(ROUTE_POLICY) - routes
    assert stale == set()
    assert PUBLIC_ROUTES.isdisjoint(ROUTE_POLICY)


def test_no_route_is_hidden_from_the_matrix(
    matrix_app: tuple[FastAPI, dict[Role, UUID]],
) -> None:
    app, _ = matrix_app
    hidden = [
        context.path
        for context in iter_route_contexts(app.routes)
        if isinstance(context.original_route, APIRoute) and not context.include_in_schema
    ]
    assert hidden == []
    documented = {
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    }
    assert documented == _routes(app)


@pytest.mark.parametrize("role", [role for role in ALL_ROLES if role != "student"])
def test_staff_roles_need_mfa_on_every_allowed_route(
    matrix_app: tuple[FastAPI, dict[Role, UUID]], role: Role
) -> None:
    app, users = matrix_app
    headers = bearer_for(app, users[role], mfa_verified=False)
    client = client_for(app)
    for (method, path), (allowed, body) in ROUTE_POLICY.items():
        if role in allowed:
            status = client.request(method, _url(path), json=body, headers=headers).status_code
            assert status == 401, f"{role} without MFA got {status} on {method} {path}"


def test_student_cannot_reach_another_students_resources(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    owner = bearer_for(app, create_user(app, "a@ogr.bartin.edu.tr", "student"))
    other = bearer_for(app, create_user(app, "b@ogr.bartin.edu.tr", "student"))
    client = client_for(app)
    application_id = client.post("/applications", json={}, headers=owner).json()["id"]
    for (method, path), (allowed, body) in ROUTE_POLICY.items():
        if "student" in allowed and "{application_id}" in path:
            url = path.replace("{application_id}", application_id)
            status = client.request(method, url, json=body, headers=other).status_code
            assert status == 404, f"stranger got {status} on {method} {path}"
    assert client.get("/applications", headers=other).json() == []


@pytest.mark.parametrize("key", sorted(ROUTE_POLICY))
def test_anonymous_gets_401(
    matrix_app: tuple[FastAPI, dict[Role, UUID]], key: tuple[str, str]
) -> None:
    app, _ = matrix_app
    method, path = key
    body = ROUTE_POLICY[key][1]
    client = client_for(app)
    assert client.request(method, _url(path), json=body).status_code == 401
    bogus = {"Authorization": "Bearer not-a-real-token"}
    assert client.request(method, _url(path), json=body, headers=bogus).status_code == 401


@pytest.mark.parametrize("role", ALL_ROLES)
@pytest.mark.parametrize("key", sorted(ROUTE_POLICY))
def test_role_matrix(
    matrix_app: tuple[FastAPI, dict[Role, UUID]], key: tuple[str, str], role: Role
) -> None:
    app, users = matrix_app
    method, path = key
    allowed, body = ROUTE_POLICY[key]
    headers = bearer_for(app, users[role])
    status = client_for(app).request(method, _url(path), json=body, headers=headers).status_code
    if role in allowed:
        assert status not in (401, 403), f"{role} denied on {method} {path}"
    else:
        assert status == 403, f"{role} got {status} on {method} {path}"


def test_permission_table_is_least_privilege() -> None:
    assert set(ROLE_PERMISSIONS) == set(ALL_ROLES)
    assert not has_permission("student", Permission.APPLICATION_REVIEW)
    assert not has_permission("commission_member", Permission.DECISION_APPROVE)
    assert has_permission("commission_chair", Permission.DECISION_APPROVE)
    assert not has_permission("faculty_admin", Permission.USER_ROLE_ASSIGN)
    assert [r for r in ALL_ROLES if has_permission(r, Permission.USER_ROLE_ASSIGN)] == [
        "system_admin"
    ]


def test_role_change_is_audited(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    users = {role: create_user(app, f"{role}@bartin.edu.tr", role) for role in ALL_ROLES}
    headers = bearer_for(app, users["system_admin"])
    client = client_for(app)
    target = users["student"]
    response = client.put(
        f"/admin/users/{target}/role", json={"role": "commission_member"}, headers=headers
    )
    assert response.status_code == 200
    events = client.get("/admin/auth-events", headers=headers).json()
    assert any(e["action"] == "authz.role_changed" for e in events)
    student_headers = bearer_for(app, target, mfa_verified=False)
    assert client.get("/auth/me", headers=student_headers).status_code == 401
