"""Collaboration hardening: shared AI limits, scheduled retention, the additive migration and
database outages. SQLite locally; CI also runs PostgreSQL."""

from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text

from app.db.models import Invitation, UsageCounter
from app.db.session import Database

# Shared AI limits


def test_daily_ai_budget_survives_a_restart(
    make_client: Callable[..., TestClient],
    db_url: str,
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
    db_url: str,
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
    db_url: str,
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
