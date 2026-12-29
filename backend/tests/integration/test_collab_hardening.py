"""Collaboration hardening: passcodes, stale replies, race-safe caps, shared AI limits,
scheduled retention and the additive migration. SQLite locally; CI also runs PostgreSQL."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text

from app.db.models import ClientResponse, Invitation, UsageCounter
from app.db.session import Database
from app.services import client_review
from app.services import collaboration as svc
from app.services.passcode import check_passcode, hash_passcode
from tests.integration.test_collaboration import auth, db_url, invite, share  # noqa: F401

Json = dict  # type: ignore[type-arg]


@pytest.fixture
def collab(make_client: Callable[..., TestClient], db_url: str) -> TestClient:  # noqa: F811
    return make_client(database_url=db_url)


def invite_with_passcode(client: TestClient, ws: str, owner: str, code: str) -> str:
    resp = client.post(
        f"/api/v1/workspaces/{ws}/invitations",
        json={"label": "Priya", "passcode": code},
        headers=auth(owner),
    )
    assert resp.status_code == 201 and resp.json()["invitation"]["has_passcode"] is True
    return str(resp.json()["token"])


def answer(version: int | None = None) -> Json:
    body: Json = {"kind": "additional", "body": "We also sell cakes."}
    if version is not None:
        body["version_number"] = version
    return body


# Passcodes


def test_passcode_hash_is_salted_and_checked_in_constant_time() -> None:
    a, b = hash_passcode("blue-cake-42"), hash_passcode("blue-cake-42")
    assert a != b and a.startswith("scrypt$") and "blue-cake-42" not in a
    assert check_passcode("blue-cake-42", a) and not check_passcode("blue-cake-41", a)
    assert not check_passcode("x", "plain-text") and not check_passcode("x", "md5$a$b")


def test_link_with_passcode_needs_the_passcode(collab: TestClient, db_url: str) -> None:  # noqa: F811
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
    db_url: str,  # noqa: F811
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


# Shared AI limits


def test_daily_ai_budget_survives_a_restart(
    make_client: Callable[..., TestClient],
    db_url: str,  # noqa: F811
) -> None:
    first = make_client(database_url=db_url, live_requests_per_day=2)
    for ip in ("1.1.1.1", "2.2.2.2"):
        resp = first.post(
            "/api/v1/analyse", json={"request_text": "a site"}, headers={"X-Forwarded-For": ip}
        )
        assert resp.status_code == 200
    restarted = make_client(database_url=db_url, live_requests_per_day=2)  # new process
    capped = restarted.post("/api/v1/analyse", json={"request_text": "a site"})
    assert capped.status_code == 503 and capped.json()["error"]["code"] == "daily_budget_reached"
    with Database(db_url).session() as s:
        keys = [k for k in s.scalars(select(UsageCounter.key))]
    assert keys and not any("1.1.1.1" in k for k in keys)  # addresses are never stored


def test_per_address_minute_limit_is_shared_between_instances(
    make_client: Callable[..., TestClient],
    db_url: str,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frozen = datetime(2027, 1, 5, 10, 30, 15)
    monkeypatch.setattr("app.core.durable_budget.utcnow", lambda: frozen)
    secret = "s" * 40  # instances share the signing secret in production
    a = make_client(database_url=db_url, workspace_signing_secret=secret)
    b = make_client(database_url=db_url, workspace_signing_secret=secret)
    for c in (a, b):  # in-memory limit stays generous; only the shared minute cap is low
        c.app.state.runtime.budget._ip_minute = 2  # type: ignore[attr-defined]
    assert a.post("/api/v1/analyse", json={"request_text": "a site"}).status_code == 200
    assert b.post("/api/v1/analyse", json={"request_text": "a site"}).status_code == 200
    third = a.post("/api/v1/analyse", json={"request_text": "a site"})
    assert third.status_code == 429


def test_budget_fails_closed_when_the_database_is_unavailable(
    make_client: Callable[..., TestClient],
    db_url: str,  # noqa: F811
) -> None:
    client = make_client(database_url=db_url)
    budget = client.app.state.runtime.budget  # type: ignore[attr-defined]

    def broken() -> None:
        raise RuntimeError("database down")

    budget._db.session = broken
    resp = client.post("/api/v1/analyse", json={"request_text": "a site"})
    assert resp.status_code == 503 and resp.json()["error"]["code"] == "budget_unavailable"
    sample = client.post("/api/v1/analyse", json={"request_text": "x", "provider": "sample"})
    assert sample.status_code == 400  # the sample route never touches the budget either way


# Migration


def test_migration_0002_keeps_existing_invitations(tmp_path: Path) -> None:
    from alembic import command
    from alembic.config import Config

    from app.db.session import MIGRATIONS

    dsn = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    engine = create_engine(dsn)
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    with engine.begin() as conn:
        config.attributes["connection"] = conn
        command.upgrade(config, "0001_collaboration")
        conn.execute(
            text(
                "INSERT INTO workspaces VALUES"
                " ('w1','h1','t','2026-01-01','2026-01-01','2099-01-01')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO invitations"
                " (id, workspace_id, token_hash, label, created_at, expires_at)"
                " VALUES ('i1','w1','h2','c','2026-01-01','2099-01-01')"
            )
        )
    Database(dsn).migrate()
    with Database(dsn).session() as s:
        inv = s.get(Invitation, "i1")
        assert inv is not None and inv.passcode_hash is None and inv.passcode_failures == 0


def test_unreachable_database_leaves_analysis_working(
    make_client: Callable[..., TestClient],
) -> None:
    # An expired free database must not take the whole API down.
    client = make_client(database_url="postgresql://u:p@127.0.0.1:1/nodb")
    ready = client.get("/health/ready").json()
    assert ready["collaboration"] is False
    assert client.post("/api/v1/analyse", json={"request_text": "a site"}).status_code == 200
    shared = client.post("/api/v1/workspaces", json={"state": {}})
    assert shared.status_code in (422, 503)
