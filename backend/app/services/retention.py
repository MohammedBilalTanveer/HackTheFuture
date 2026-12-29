"""Scheduled deletion of expired shared workspaces and old usage counters.

Runs once at startup, then every `interval_s` while the API is up. It can also run on its own
(`python -m app.services.retention`) from a cron job. Each pass is idempotent: it deletes only
rows whose expiry is already in the past (UTC), in small batches, so an active workspace is
never touched and a failure part-way leaves nothing half-deleted. Logs carry counts only.
"""

import asyncio
import logging
from datetime import timedelta

from sqlalchemy import delete, select

from app.db.models import UsageCounter, Workspace
from app.db.session import Database, utcnow

log = logging.getLogger(__name__)
BATCH = 100


def purge_expired(db: Database, batch: int = BATCH) -> int:
    """Delete expired workspaces batch by batch; versions, invitations, responses and audit
    events go with them (ON DELETE CASCADE). Returns the number of workspaces deleted."""
    total = 0
    while True:
        with db.session() as s:
            ids = list(
                s.scalars(
                    select(Workspace.id)
                    .where(Workspace.expires_at <= utcnow())
                    .order_by(Workspace.expires_at)
                    .limit(batch)
                )
            )
            if not ids:
                return total
            s.execute(
                delete(Workspace).where(Workspace.id.in_(ids), Workspace.expires_at <= utcnow())
            )
        total += len(ids)


def purge_usage(db: Database) -> int:
    with db.session() as s:
        result = s.execute(
            delete(UsageCounter).where(UsageCounter.window_start < utcnow() - timedelta(days=2))
        )
        return int(getattr(result, "rowcount", 0) or 0)


def run_once(db: Database) -> tuple[int, int]:
    try:
        counts = purge_expired(db), purge_usage(db)
    except Exception:
        log.exception("retention pass failed; will retry on the next pass")
        return 0, 0
    if any(counts):
        log.info("retention pass deleted %d workspaces, %d usage counters", *counts)
    return counts


async def run_periodically(db: Database, interval_s: float) -> None:
    while True:
        await asyncio.to_thread(run_once, db)
        await asyncio.sleep(interval_s)


if __name__ == "__main__":  # pragma: no cover - cron entry point
    from app.core.config import get_settings

    logging.basicConfig(level=logging.INFO)
    dsn = get_settings().database_dsn()
    if dsn is None:
        raise SystemExit("DATABASE_URL is not set")
    database = Database(dsn)
    database.migrate()
    workspaces, counters = run_once(database)
    print(f"deleted {workspaces} expired workspaces and {counters} usage counters")
