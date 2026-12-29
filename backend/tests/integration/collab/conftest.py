"""Collaboration fixtures: a fresh SQLite file per test, or PostgreSQL via TEST_DATABASE_URL."""

import os
from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text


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
