from pathlib import Path
from uuid import UUID

from intibak_api.models.entities import Application, Decision
from sqlalchemy import select

from auth_helpers import bearer_for, client_for, create_user, make_local_app


def test_synthetic_student_to_commission_flow_keeps_ai_as_suggestion(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    chair = create_user(app, "c@bartin.edu.tr", "commission_chair")
    client = client_for(app)
    student_headers = bearer_for(app, student, mfa_verified=False)
    chair_headers = bearer_for(app, chair)

    created = client.post(
        "/applications", json={"application_type": "muafiyet"}, headers=student_headers
    )
    assert created.status_code == 201
    application_id = created.json()["id"]
    assert created.json()["ai_disclaimer"].startswith("AI önerisi")

    attached = client.post(
        f"/applications/{application_id}/synthetic-case",
        json={"case_id": "synth-missing-tr"},
        headers=student_headers,
    )
    assert attached.status_code == 200
    assert attached.json()["missing_docs"] is True

    submitted = client.post(
        f"/applications/{application_id}/submit",
        json={"idempotency_key": "once-1"},
        headers=student_headers,
    )
    assert submitted.status_code == 202
    assert submitted.json()["job_id"]
    body = client.get(f"/applications/{application_id}", headers=student_headers).json()
    assert body["status"] == "awaiting_commission"
    assert body["missing_docs"] is True
    assert body["recommendation"]["kind"] == "oneri"
    assert body["recommendation"]["final_decision"] is None
    dispositions = {item["disposition"] for item in body["recommendation"]["items"]}
    assert "komisyona_birak" in dispositions

    again = client.post(
        f"/applications/{application_id}/submit",
        json={"idempotency_key": "once-1"},
        headers=student_headers,
    )
    assert again.status_code == 202

    factory = app.state.session_factory
    with factory() as db:
        decisions = db.scalars(select(Decision)).all()
        assert decisions == []
        stored = db.get(Application, UUID(application_id))
        assert stored is not None
        assert stored.recommendation_payload is not None

    pending = client.get("/commission/applications", headers=chair_headers)
    assert pending.status_code == 200
    assert any(row["id"] == application_id for row in pending.json())

    detail = client.get(f"/commission/applications/{application_id}", headers=chair_headers)
    assert detail.status_code == 200
    assert detail.json()["recommendation"]["commission_status"] == "komisyon karari bekleniyor"

    denied = client.post(
        f"/commission/applications/{application_id}/exceptions",
        json={"kind": "ects_cap", "rationale": "kisa"},
        headers=chair_headers,
    )
    assert denied.status_code == 422

    exception = client.post(
        f"/commission/applications/{application_id}/exceptions",
        json={"kind": "ects_cap", "rationale": "YK yuzde 50 istisnasi gerekceli."},
        headers=chair_headers,
    )
    assert exception.status_code == 200
    assert exception.json()["ai_suggested"] is False

    decision = client.post(
        f"/commission/applications/{application_id}/decisions",
        json={
            "target_code": "BARU-BIL101",
            "source_codes": ["CS101"],
            "outcome": "onay",
            "rationale": "Eksik evrak elle kontrol edildi, komisyon onayladi.",
        },
        headers=chair_headers,
    )
    assert decision.status_code == 200
    assert decision.json()["ai_suggested"] is False

    reviewing = client.get(f"/applications/{application_id}", headers=student_headers).json()
    assert reviewing["status"] == "in_review"
    assert reviewing["commission_status"] == "komisyon inceliyor"
    assert reviewing["recommendation"]["commission_status"] == "komisyon inceliyor"
    assert "komisyon karari bekleniyor" not in reviewing["recommendation"]["summary"]
    assert reviewing["recommendation"]["final_decision"] is None

    finalized = client.post(
        f"/commission/applications/{application_id}/finalize", headers=chair_headers
    )
    assert finalized.status_code == 200
    assert finalized.json()["status"] == "decided"
    assert finalized.json()["commission_status"] == "komisyon islemi kaydedildi"
    assert finalized.json()["recommendation"]["commission_status"] == "komisyon islemi kaydedildi"
    assert "komisyon karari bekleniyor" not in finalized.json()["recommendation"]["summary"]
    assert "komisyon islemi kaydedildi" in finalized.json()["recommendation"]["summary"]

    stored = client.get(f"/applications/{application_id}", headers=student_headers).json()
    assert stored["recommendation"]["commission_status"] == "komisyon islemi kaydedildi"
    assert "komisyon karari bekleniyor" not in stored["recommendation"]["summary"]
    with factory() as db:
        payload = db.get(Application, UUID(application_id))
        assert payload is not None and payload.recommendation_payload is not None
        assert payload.recommendation_payload["commission_status"] == "komisyon karari bekleniyor"

    notes = client.get("/notifications", headers=student_headers)
    assert notes.status_code == 200
    assert notes.json()


def test_optional_consent_is_not_required_and_graduate_type_is_closed(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    client = client_for(app)
    headers = bearer_for(app, student, mfa_verified=False)

    notice = client.get("/kvkk")
    assert notice.status_code == 200
    assert notice.json()["status"] == "taslak"
    assert (
        "açık rıza değildir" in notice.json()["body"].casefold()
        or "acik riza" in notice.json()["body"].casefold()
        or "açık rıza değildir" in notice.json()["body"]
    )

    consents = client.get("/consents", headers=headers)
    assert consents.json()["required_for_application"] is False

    created = client.post("/applications", json={"application_type": "dgs"}, headers=headers)
    assert created.status_code == 201
    submitted = client.post(
        f"/applications/{created.json()['id']}/submit", json={}, headers=headers
    )
    assert submitted.status_code == 202

    blocked = client.post("/applications", json={"application_type": "lisansustu"}, headers=headers)
    assert blocked.status_code == 422


def test_ambiguous_and_rule_58_stay_with_commission(tmp_path: Path) -> None:
    app = make_local_app(tmp_path)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    client = client_for(app)
    headers = bearer_for(app, student, mfa_verified=False)
    for case_id in ("synth-ambiguous", "synth-rule-58"):
        created = client.post(
            "/applications", json={"application_type": "muafiyet"}, headers=headers
        )
        application_id = created.json()["id"]
        client.post(
            f"/applications/{application_id}/synthetic-case",
            json={"case_id": case_id},
            headers=headers,
        )
        submitted = client.post(f"/applications/{application_id}/submit", json={}, headers=headers)
        assert submitted.status_code == 202
        detail = client.get(f"/applications/{application_id}", headers=headers).json()
        items = detail["recommendation"]["items"]
        assert items
        assert all(item["disposition"] == "komisyona_birak" for item in items)
        assert detail["recommendation"]["final_decision"] is None
