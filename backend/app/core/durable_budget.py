"""Live-AI limits shared by every API instance, kept in the collaboration database.

Used when a database is configured; otherwise the in-memory `DailyBudget` applies (one
instance). Windows are fixed UTC days and minutes, so a restart never resets them. Any database
error refuses the request: the budget fails closed, it never allows a call it cannot count.
"""

import hashlib
import hmac
import logging
from datetime import datetime, timedelta

from app.core.errors import AppError
from app.db.session import Database, utcnow
from app.repositories import usage

log = logging.getLogger(__name__)

_UNAVAILABLE = "Live analysis is paused because usage cannot be counted. Try the sample."


class DurableBudget:
    def __init__(
        self, db: Database, per_day: int, ip_per_day: int, ip_per_minute: int, key: bytes
    ) -> None:
        self._db, self._key = db, key
        self._per_day, self._ip_day, self._ip_minute = per_day, ip_per_day, ip_per_minute

    def _ip_key(self, ip: str) -> str:
        # Keyed hash: counters can be matched per address without storing the address.
        return hmac.new(self._key, ip.encode(), hashlib.sha256).hexdigest()[:32]

    def consume(self, ip: str | None = None) -> None:
        now = utcnow()
        day = now.replace(hour=0, minute=0, second=0, microsecond=0)
        minute = now.replace(second=0, microsecond=0)
        checks: list[tuple[str, datetime, int, AppError]] = [
            ("ai:all:day", day, self._per_day, _budget_error()),
        ]
        if ip is not None:
            h = self._ip_key(ip)
            checks += [
                (f"ai:ip:{h}:min", minute, self._ip_minute, _rate_error()),
                (f"ai:ip:{h}:day", day, self._ip_day, _rate_error()),
            ]
        try:
            with self._db.session() as s:
                counts = [(usage.increment(s, k, w), limit, err) for k, w, limit, err in checks]
        except Exception:
            log.exception("usage counter unavailable; refusing live request")
            raise AppError(503, "budget_unavailable", _UNAVAILABLE) from None
        for count, limit, err in counts:
            if count > limit:
                raise err

    def purge(self) -> int:
        with self._db.session() as s:
            return usage.purge_before(s, utcnow() - timedelta(days=2))


def _budget_error() -> AppError:
    return AppError(
        503,
        "daily_budget_reached",
        "The live AI budget for today is used up. Try again tomorrow or use the sample "
        "walkthrough.",
    )


def _rate_error() -> AppError:
    return AppError(429, "rate_limited", "Too many live analyses from this address. Please wait.")
