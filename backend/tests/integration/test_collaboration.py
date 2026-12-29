"""Client collaboration: capability tokens, isolation, roles, expiry, revocation and audit."""

import os
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text

from app.db.models import AuditEvent, Invitation, Workspace
from app.db.session import Database, utcnow
from app.providers.sample import SAMPLE_REQUEST
from app.schemas.findings import Finding
from app.services import retention
from app.services.collaboration import token_hash

Json = dict  # type: ignore[type-arg]


@pytest.fixture
def db_url(tmp_path: Path) -> str:
    """SQLite by default; CI also runs this file against PostgreSQL (fresh schema per test)."""
    pg = os.environ.get("TEST_DATABASE_URL")
    if not pg:
        return f"sqlite:///{(tmp_path / 'collab.db').as_posix()}"
    dsn = pg.replace("postgresql://", "postgresql+psycopg://", 1)
    with create_engine(dsn).begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    return dsn


@pytest.fixture
def collab(make_client: Callable[..., TestClient], db_url: str) -> TestClient:
    return make_client(database_url=db_url)


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def sample_state(client: TestClient) -> Json:
    resp = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    )
    return resp.json()["state"]  # type: ignore[no-any-return]


def share(client: TestClient) -> tuple[str, str]:
    resp = client.post(
        "/api/v1/workspaces", json={"state": sample_state(client), "title": "Bakery site"}
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["owner_token"].startswith("bro_") and body["version"] == 1
    return body["workspace_id"], body["owner_token"]


def invite(client: TestClient, ws: str, owner: str, days: int = 7) -> tuple[str, str]:
    resp = client.post(
        f"/api/v1/workspaces/{ws}/invitations",
        json={"label": "Priya", "expires_in_days": days},
        headers=auth(owner),
    )
    assert resp.status_code == 201
    body = resp.json()
    return body["invitation"]["id"], body["token"]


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


def test_revocation_and_expiry(collab: TestClient, db_url: str) -> None:
    ws, owner = share(collab)
    inv_id, token = invite(collab, ws, owner)
    revoke = collab.post(
        f"/api/v1/workspaces/{ws}/invitations/{inv_id}/revoke", headers=auth(owner)
    )
    assert revoke.status_code == 200
    resp = collab.get("/api/v1/review", headers=auth(token))
    assert resp.status_code == 410 and resp.json()["error"]["code"] == "invitation_revoked"
    _, token2 = invite(collab, ws, owner)
    with Database(db_url).session() as s:
        inv = s.scalar(select(Invitation).where(Invitation.token_hash == token_hash(token2)))
        assert inv is not None
        inv.expires_at = utcnow() - timedelta(seconds=1)
    resp = collab.get("/api/v1/review", headers=auth(token2))
    assert resp.status_code == 410 and resp.json()["error"]["code"] == "invitation_expired"
    assert collab.get("/api/v1/review", headers=auth("bri_forged")).status_code == 401
    assert collab.get("/api/v1/review").status_code == 401


def test_invitation_never_outlives_workspace(collab: TestClient) -> None:
    ws, owner = share(collab)
    collab.post(f"/api/v1/workspaces/{ws}/invitations", json={}, headers=auth(owner))
    data = collab.get(f"/api/v1/workspaces/{ws}", headers=auth(owner)).json()
    assert all(i["expires_at"] <= data["expires_at"] for i in data["invitations"])
    too_long = collab.post(
        f"/api/v1/workspaces/{ws}/invitations",
        json={"expires_in_days": 400},
        headers=auth(owner),
    )
    assert too_long.status_code == 422


def test_versions_restore_and_diff_never_rewrite_history(collab: TestClient) -> None:
    ws, owner = share(collab)
    state = collab.get(f"/api/v1/workspaces/{ws}", headers=auth(owner)).json()["result"]["state"]
    for f in state["findings"]:
        if f["status"] == "confirmed" and f["evidence_verified"]:
            f["review_state"] = "accepted"
    saved = collab.post(
        f"/api/v1/workspaces/{ws}/versions",
        json={"state": state, "label": "Accepted facts"},
        headers=auth(owner),
    )
    assert saved.json()["number"] == 2
    d = collab.get(f"/api/v1/workspaces/{ws}/diff?base=1&target=2", headers=auth(owner)).json()
    assert d["decisions_resolved"] and d["after"]["readiness"] > d["before"]["readiness"]
    restored = collab.post(f"/api/v1/workspaces/{ws}/versions/1/restore", headers=auth(owner))
    assert restored.json()["number"] == 3 and "Restored from version 1" in restored.json()["label"]
    data = collab.get(f"/api/v1/workspaces/{ws}", headers=auth(owner)).json()
    assert [v["number"] for v in data["versions"]] == [3, 2, 1]
    actions = [e["action"] for e in data["audit"]]
    assert {"workspace_created", "version_saved", "version_restored"} <= set(actions)


def test_saved_versions_are_reverified(collab: TestClient) -> None:
    ws, owner = share(collab)
    state = collab.get(f"/api/v1/workspaces/{ws}", headers=auth(owner)).json()["result"]["state"]
    target = next(f for f in state["findings"] if f["status"] == "confirmed")
    target["text"] = "Free hosting forever"
    target["source_quote"] = "Free hosting forever"
    collab.post(f"/api/v1/workspaces/{ws}/versions", json={"state": state}, headers=auth(owner))
    _, token = invite(collab, ws, owner)
    view = collab.get("/api/v1/review", headers=auth(token)).text
    assert "Free hosting forever" not in view


def test_owner_resolution_and_deletion_cascade(collab: TestClient, db_url: str) -> None:
    ws, owner = share(collab)
    _, token = invite(collab, ws, owner)
    rid = collab.post(
        "/api/v1/review/responses",
        json={"kind": "additional", "body": "We also sell gift cards."},
        headers=auth(token),
    ).json()["id"]
    resolved = collab.post(
        f"/api/v1/workspaces/{ws}/responses/{rid}/resolve",
        json={"status": "accepted"},
        headers=auth(owner),
    )
    assert resolved.json()["owner_status"] == "accepted"
    assert collab.post(f"/api/v1/workspaces/{ws}/delete", headers=auth(owner)).status_code == 200
    with Database(db_url).session() as s:
        assert s.scalar(select(Workspace)) is None
        assert s.scalar(select(Invitation)) is None and s.scalar(select(AuditEvent)) is None
    assert collab.get("/api/v1/review", headers=auth(token)).status_code == 401


def test_expired_workspaces_are_hidden_and_purged(collab: TestClient, db_url: str) -> None:
    ws, owner = share(collab)
    with Database(db_url).session() as s:
        row = s.get(Workspace, ws)
        assert row is not None
        row.expires_at = utcnow() - timedelta(seconds=1)
    assert collab.get(f"/api/v1/workspaces/{ws}", headers=auth(owner)).status_code == 404
    active, _ = share(collab)
    assert retention.run_once(Database(db_url)) == (1, 0)  # the scheduled pass
    assert retention.run_once(Database(db_url)) == (0, 0)  # idempotent
    with Database(db_url).session() as s:
        assert s.get(Workspace, ws) is None
        assert s.get(Workspace, active) is not None  # an active workspace is never touched
        assert s.scalar(select(func.count()).select_from(AuditEvent)) == 1  # cascaded


def test_collaboration_rate_limit(make_client: Callable[..., TestClient], db_url: str) -> None:
    client = make_client(database_url=db_url, collab_rate_per_minute=2)
    for _ in range(2):
        client.get("/api/v1/review")
    resp = client.get("/api/v1/review")
    assert resp.status_code == 429 and "sharing" in resp.json()["error"]["message"]


def test_cors_allows_authorization_header(collab: TestClient) -> None:
    resp = collab.options(
        "/api/v1/review",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert "authorization" in resp.headers.get("access-control-allow-headers", "").lower()


def test_saved_versions_are_capped(collab: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import collaboration

    monkeypatch.setattr(collaboration, "MAX_VERSIONS", 2)
    ws, owner = share(collab)  # version 1
    state = sample_state(collab)
    url = f"/api/v1/workspaces/{ws}/versions"
    assert collab.post(url, json={"state": state}, headers=auth(owner)).status_code == 201
    resp = collab.post(url, json={"state": state}, headers=auth(owner))
    assert resp.status_code == 429 and resp.json()["error"]["code"] == "version_limit"
