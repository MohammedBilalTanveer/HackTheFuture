"""Client collaboration: revocation, expiry, versions, deletion, retention and limits."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.models import AuditEvent, Invitation, Workspace
from app.db.session import Database, utcnow
from app.services import retention
from app.services.collaboration import token_hash
from tests.integration.collab.helpers import auth, invite, sample_state, share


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
