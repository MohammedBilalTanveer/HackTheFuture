"""Client collaboration: capability tokens, owner/client isolation and least privilege."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import InvalidRequestError

from app.db.models import AuditEvent, Invitation, Workspace
from app.db.session import Database
from app.repositories import collab as repo
from app.schemas.findings import Finding
from app.services.collaboration import token_hash
from tests.integration.collab.helpers import auth, invite, sample_state, share


def test_disabled_without_database(client: TestClient) -> None:
    resp = client.post("/api/v1/workspaces", json={"state": sample_state(client)})
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "collaboration_unavailable"


def test_tokens_are_stored_only_as_hashes(collab: TestClient, db_url: str) -> None:
    ws, owner = share(collab)
    _, token = invite(collab, ws, owner)
    with Database(db_url).session() as s:
        row = s.scalar(select(Workspace))
        inv = s.scalar(select(Invitation))
        assert row is not None and inv is not None
        assert row.owner_token_hash == token_hash(owner) and owner not in row.owner_token_hash
        assert inv.token_hash == token_hash(token)
        events = list(s.scalars(select(AuditEvent)))
    dump = " ".join(e.detail_json for e in events)
    assert owner not in dump and token not in dump and "bakery" not in dump.lower()


def test_owner_access_requires_the_matching_token(collab: TestClient) -> None:
    ws, owner = share(collab)
    other_ws, other_owner = share(collab)
    assert collab.get(f"/api/v1/workspaces/{ws}", headers=auth(owner)).status_code == 200
    for headers in ({}, auth("bro_wrong"), auth(other_owner), {"Authorization": owner}):
        resp = collab.get(f"/api/v1/workspaces/{ws}", headers=headers)
        assert resp.status_code == 404, headers  # indistinguishable from "does not exist"
    _, client_token = invite(collab, ws, owner)
    # An invitation token can never act as an owner token, even for its own workspace.
    assert collab.get(f"/api/v1/workspaces/{ws}", headers=auth(client_token)).status_code == 404
    assert collab.get(f"/api/v1/workspaces/{other_ws}", headers=auth(owner)).status_code == 404


def test_client_review_is_least_privilege(collab: TestClient) -> None:
    ws, owner = share(collab)
    _, token = invite(collab, ws, owner)
    view = collab.get("/api/v1/review", headers=auth(token))
    assert view.status_code == 200
    body = view.json()
    assert body["title"] == "Bakery site" and body["version"] == 1
    assert body["questions"] and body["requirements"] and body["brief_text"]
    flat = view.text
    for secret_field in ("provenance", "provider", "owner_token", "state_json", "needs_review"):
        assert secret_field not in flat
    # Owner-only endpoints refuse the client token.
    for method, path in (
        ("post", f"/api/v1/workspaces/{ws}/invitations"),
        ("post", f"/api/v1/workspaces/{ws}/delete"),
        ("get", f"/api/v1/workspaces/{ws}/versions/1"),
    ):
        assert getattr(collab, method)(path, headers=auth(token)).status_code in (404, 422)


def test_owner_notes_never_reach_the_client(collab: TestClient) -> None:
    state = sample_state(collab)
    note = Finding(
        id="user-note-1",
        field_id="features",
        item_id="features.core",
        text="INTERNAL: pad the estimate by 30%",
        status="unclear",
        source_type="user",
    )
    state["findings"].append(note.model_dump(mode="json"))
    resp = collab.post("/api/v1/workspaces", json={"state": state, "title": "Bakery site"})
    assert resp.status_code == 201
    ws, owner = resp.json()["workspace_id"], resp.json()["owner_token"]
    # The owner still sees the note in their own brief...
    owner_view = collab.get(f"/api/v1/workspaces/{ws}", headers=auth(owner)).json()
    assert "pad the estimate" in owner_view["result"]["brief"]["text"]
    # ...but nothing of it reaches the invited client.
    _, token = invite(collab, ws, owner)
    view = collab.get("/api/v1/review", headers=auth(token))
    assert view.status_code == 200
    assert "pad the estimate" not in view.text and "Notes added by you" not in view.text


def test_client_responses_are_validated_and_scoped(collab: TestClient) -> None:
    ws, owner = share(collab)
    _, token = invite(collab, ws, owner)
    view = collab.get("/api/v1/review", headers=auth(token)).json()
    q = view["questions"][0]["id"]
    req = view["requirements"][0]["id"]
    ok = collab.post(
        "/api/v1/review/responses",
        json={"kind": "answer", "target_id": q, "body": "Launch on 1 March."},
        headers=auth(token),
    )
    assert ok.status_code == 201 and ok.json()["status"] == "clarification_provided"
    change = collab.post(
        "/api/v1/review/responses",
        json={
            "kind": "scope_decision",
            "target_id": req,
            "decision": "request_change",
            "body": "Pickup only, no delivery.",
        },
        headers=auth(token),
    )
    assert change.json()["status"] == "change_proposed"
    bad = [
        {"kind": "answer", "target_id": "not-a-question", "body": "x"},
        {"kind": "scope_decision", "target_id": req, "decision": "request_change", "body": ""},
        {"kind": "comment", "target_id": req, "body": "x", "decision": "accept"},
        {"kind": "additional", "body": "x" * 1001},
        {"kind": "answer", "target_id": q, "body": "x", "status": "accepted"},
    ]
    for payload in bad:
        resp = collab.post("/api/v1/review/responses", json=payload, headers=auth(token))
        assert resp.status_code in (400, 422), payload
    owner_view = collab.get(f"/api/v1/workspaces/{ws}", headers=auth(owner)).json()
    assert len(owner_view["responses"]) == 2
    # Responses never alter the stored brief or create a new version.
    assert owner_view["current_version"] == 1


def test_owner_view_reads_only_the_current_full_state(collab: TestClient, db_url: str) -> None:
    ws, owner = share(collab)
    state = sample_state(collab)
    for label in ("second", "third"):
        saved = collab.post(
            f"/api/v1/workspaces/{ws}/versions",
            json={"state": state, "label": label},
            headers=auth(owner),
        )
        assert saved.status_code == 201
    view = collab.get(f"/api/v1/workspaces/{ws}", headers=auth(owner)).json()
    assert view["current_version"] == 3 and [v["number"] for v in view["versions"]] == [3, 2, 1]
    assert view["result"]["findings"]
    with Database(db_url).session() as s:
        headers = repo.list_versions(s, ws)
        with pytest.raises(InvalidRequestError):  # the version list never loads stored states
            _ = headers[0].state_json
