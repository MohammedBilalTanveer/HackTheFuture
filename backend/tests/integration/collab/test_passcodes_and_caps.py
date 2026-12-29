"""Collaboration hardening: passcodes, stale replies and race-safe caps."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.models import ClientResponse, Invitation
from app.db.session import Database
from app.services import client_review
from app.services import collaboration as svc
from app.services.passcode import check_passcode, hash_passcode
from tests.integration.collab.helpers import answer, auth, invite, invite_with_passcode, share

# Passcodes


def test_passcode_hash_is_salted_and_checked_in_constant_time() -> None:
    a, b = hash_passcode("blue-cake-42"), hash_passcode("blue-cake-42")
    assert a != b and a.startswith("scrypt$") and "blue-cake-42" not in a
    assert check_passcode("blue-cake-42", a) and not check_passcode("blue-cake-41", a)
    assert not check_passcode("x", "plain-text") and not check_passcode("x", "md5$a$b")


def test_link_with_passcode_needs_the_passcode(collab: TestClient, db_url: str) -> None:
    ws, owner = share(collab)
    token = invite_with_passcode(collab, ws, owner, "blue-cake-42")
    missing = collab.get("/api/v1/review", headers=auth(token))
    assert missing.status_code == 401 and missing.json()["error"]["code"] == "passcode_required"
    wrong = collab.get("/api/v1/review", headers={**auth(token), "X-Review-Passcode": "nope-nope"})
    assert wrong.json()["error"]["code"] == "passcode_incorrect"
    good = {**auth(token), "X-Review-Passcode": "blue-cake-42"}
    assert collab.get("/api/v1/review", headers=good).status_code == 200
    assert collab.post("/api/v1/review/responses", json=answer(), headers=good).status_code == 201
    with Database(db_url).session() as s:
        inv = s.scalar(select(Invitation))
        assert inv is not None and inv.passcode_failures == 1  # the failure was kept
        assert inv.passcode_hash and "blue-cake-42" not in inv.passcode_hash


def test_too_many_wrong_passcodes_lock_the_link(collab: TestClient) -> None:
    ws, owner = share(collab)
    token = invite_with_passcode(collab, ws, owner, "blue-cake-42")
    bad = {**auth(token), "X-Review-Passcode": "wrong-guess"}
    for _ in range(svc.MAX_PASSCODE_FAILURES):
        assert collab.get("/api/v1/review", headers=bad).status_code == 401
    right = {**auth(token), "X-Review-Passcode": "blue-cake-42"}
    locked = collab.get("/api/v1/review", headers=right)
    assert locked.status_code == 423 and locked.json()["error"]["code"] == "passcode_locked"
    owner_view = collab.get(f"/api/v1/workspaces/{ws}", headers=auth(owner)).json()
    assert owner_view["invitations"][0]["status"] == "locked"


def test_short_passcode_is_rejected(collab: TestClient) -> None:
    ws, owner = share(collab)
    resp = collab.post(
        f"/api/v1/workspaces/{ws}/invitations", json={"passcode": "123"}, headers=auth(owner)
    )
    assert resp.status_code == 422


def test_link_without_passcode_still_works(collab: TestClient) -> None:
    ws, owner = share(collab)
    _, token = invite(collab, ws, owner)
    assert collab.get("/api/v1/review", headers=auth(token)).status_code == 200


# Stale versions and caps


def test_reply_to_an_older_brief_is_refused(collab: TestClient) -> None:
    ws, owner = share(collab)
    _, token = invite(collab, ws, owner)
    seen = collab.get("/api/v1/review", headers=auth(token)).json()["version"]
    state = collab.get(f"/api/v1/workspaces/{ws}/versions/1", headers=auth(owner)).json()["state"]
    saved = collab.post(
        f"/api/v1/workspaces/{ws}/versions",
        json={"state": state, "label": "v2"},
        headers=auth(owner),
    )
    assert saved.status_code == 201
    stale = collab.post("/api/v1/review/responses", json=answer(seen), headers=auth(token))
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "stale_version"
    fresh = collab.post("/api/v1/review/responses", json=answer(seen + 1), headers=auth(token))
    assert fresh.status_code == 201 and fresh.json()["version_number"] == seen + 1


def test_invitation_cap(collab: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(svc, "MAX_INVITATIONS", 2)
    ws, owner = share(collab)
    invite(collab, ws, owner)
    invite(collab, ws, owner)
    resp = collab.post(f"/api/v1/workspaces/{ws}/invitations", json={}, headers=auth(owner))
    assert resp.status_code == 429 and resp.json()["error"]["code"] == "invitation_limit"


def test_concurrent_replies_never_exceed_the_cap(
    collab: TestClient,
    db_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(client_review, "MAX_RESPONSES", 5)
    ws, owner = share(collab)
    _, token = invite(collab, ws, owner)

    def submit(_: int) -> int:
        return collab.post(
            "/api/v1/review/responses", json=answer(), headers=auth(token)
        ).status_code

    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(submit, range(16)))
    assert codes.count(201) == 5
    assert set(codes) == {201, 429}
    with Database(db_url).session() as s:
        assert s.scalar(select(func.count()).select_from(ClientResponse)) == 5


def test_parallel_wrong_passcodes_are_all_counted(collab: TestClient, db_url: str) -> None:
    """Guesses sent at the same moment must not slip past the lockout by racing the counter."""
    ws, owner = share(collab)
    token = invite_with_passcode(collab, ws, owner, "blue-cake-42")
    bad = {**auth(token), "X-Review-Passcode": "wrong-guess"}

    def guess(_: int) -> int:
        return collab.get("/api/v1/review", headers=bad).status_code

    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(guess, range(24)))
    assert codes.count(401) == svc.MAX_PASSCODE_FAILURES  # exactly ten guesses were checked
    assert set(codes) == {401, 423}
    with Database(db_url).session() as s:
        inv = s.scalar(select(Invitation))
        assert inv is not None and inv.passcode_failures == svc.MAX_PASSCODE_FAILURES
