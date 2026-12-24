import json
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI
from intibak_api.models.entities import Document, Extraction

from auth_helpers import bearer_for, client_for, create_user
from doc_helpers import create_application, make_doc_app, session_of


def _document(app: FastAPI, application_id: UUID, **values: object) -> UUID:
    with session_of(app) as db:
        document = Document(application_id=application_id, **values)
        db.add(document)
        db.commit()
        return document.id


def _events(body: str) -> list[tuple[str, dict[str, object]]]:
    events = []
    for block in body.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)
        if "event" in lines:
            events.append((lines["event"], json.loads(lines["data"])))
    return events


def test_events_stream_progress_until_done(tmp_path: Path) -> None:
    app, _ = make_doc_app(tmp_path, sse_poll_interval_seconds=0.05)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    document_id = _document(
        app,
        create_application(app, student),
        status="processed",
        scan_status="clean",
        progress=100,
        readability_score=0.91,
    )
    with client_for(app).stream(
        "GET", f"/documents/{document_id}/events", headers=bearer_for(app, student)
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        assert response.headers["cache-control"] == "no-cache"
        body = response.read().decode()
    events = _events(body)
    assert [name for name, _ in events] == ["progress", "done"]
    assert events[-1][1]["readability_level"] == "good"
    assert events[-1][1]["progress"] == 100


def test_events_time_out_so_client_reconnects(tmp_path: Path) -> None:
    app, _ = make_doc_app(tmp_path, sse_poll_interval_seconds=0.05, sse_max_duration_seconds=1)
    student = create_user(app, "s@ogr.bartin.edu.tr", "student")
    document_id = _document(app, create_application(app, student), status="queued", progress=5)
    with client_for(app).stream(
        "GET", f"/documents/{document_id}/events", headers=bearer_for(app, student)
    ) as response:
        body = response.read().decode()
    assert [name for name, _ in _events(body)] == ["progress", "timeout"]


def test_events_and_extraction_are_owner_or_reviewer_only(tmp_path: Path) -> None:
    app, _ = make_doc_app(tmp_path)
    owner = create_user(app, "a@ogr.bartin.edu.tr", "student")
    other = create_user(app, "b@ogr.bartin.edu.tr", "student")
    chair = create_user(app, "c@bartin.edu.tr", "commission_chair")
    document_id = _document(app, create_application(app, owner), status="processed")
    client = client_for(app)

    assert (
        client.get(f"/documents/{document_id}/events", headers=bearer_for(app, other)).status_code
        == 404
    )
    no_extraction = client.get(
        f"/documents/{document_id}/extraction", headers=bearer_for(app, owner)
    )
    assert no_extraction.status_code == 404

    with session_of(app) as db:
        db.add(
            Extraction(
                document_id=document_id,
                payload={"source": "llm", "courses": [{"course_code": "MAT101"}]},
                confidence=0.6,
                needs_review=True,
            )
        )
        db.commit()
    for user in (owner, chair):
        response = client.get(f"/documents/{document_id}/extraction", headers=bearer_for(app, user))
        assert response.status_code == 200
        assert response.json()["needs_review"] is True
        assert response.json()["confidence"] == 0.6
    stranger = client.get(f"/documents/{document_id}/extraction", headers=bearer_for(app, other))
    assert stranger.status_code == 404
