"""Atomic shared counters (one upsert per hit; works on SQLite 3.35+ and PostgreSQL)."""

from datetime import datetime

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.db.models import UsageCounter


def increment(db: Session, key: str, window_start: datetime) -> int:
    """Add one hit and return the new count, in a single statement (no read-then-write race)."""
    insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    upsert = (
        insert(UsageCounter)
        .values(key=key, window_start=window_start, count=1)
        .on_conflict_do_update(
            index_elements=[UsageCounter.key, UsageCounter.window_start],
            set_={"count": UsageCounter.count + 1},
        )
        .returning(UsageCounter.count)
    )
    return int(db.execute(upsert).scalar_one())


def purge_before(db: Session, cutoff: datetime) -> int:
    result = db.execute(delete(UsageCounter).where(UsageCounter.window_start < cutoff))
    return int(getattr(result, "rowcount", 0) or 0)
