"""In-memory per-IP rate limiter and deployment-wide daily budget for AI-backed endpoints.

Limitations (documented): state lives in one process and resets on restart. With several
instances, use a shared store (e.g. Redis) instead; rotating IPs weaken the per-IP limit, which
is why the deployment-wide budget exists. Round 2 runs a single Render instance.
"""

import threading
import time
from bisect import bisect_right
from collections import deque
from collections.abc import Callable
from typing import Protocol

from fastapi import Request

from app.core.errors import AppError


def client_ip(request: Request, trusted_hops: int) -> str:
    """Client IP honouring exactly `trusted_hops` reverse proxies (right-most entries)."""
    peer = request.client.host if request.client else "unknown"
    if trusted_hops <= 0:
        return peer
    forwarded = [
        p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()
    ]
    if len(forwarded) >= trusted_hops:
        return forwarded[-trusted_hops]
    # Fewer entries than trusted proxies: the header is incomplete or forged. Never key on the
    # client-controlled left-most entry; fall back to the connecting peer.
    return peer


class RateLimiter:
    def __init__(
        self,
        per_minute: int,
        per_day: int,
        clock: Callable[[], float] = time.monotonic,
        message: str = "Too many analyses from this address. Please wait and retry.",
    ) -> None:
        self._message = message
        self._limits = ((60.0, per_minute), (86_400.0, per_day))
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()
        self._clock = clock
        self._calls = 0

    def check(self, key: str) -> None:
        now = self._clock()
        with self._lock:
            self._calls += 1
            if self._calls % 1024 == 0:
                self._sweep(now)
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] > 86_400.0:
                hits.popleft()
            for window, limit in self._limits:
                # Timestamps are appended in order, so the window count is a binary search.
                if len(hits) - bisect_right(hits, now - window) >= limit:
                    raise AppError(429, "rate_limited", self._message)
            hits.append(now)

    def _sweep(self, now: float) -> None:
        """Forget addresses with no hit in the last day, so memory stays bounded."""
        for key in [k for k, h in self._hits.items() if not h or now - h[-1] > 86_400.0]:
            del self._hits[key]

    def tracked(self) -> int:
        return len(self._hits)


class DailyBudget:
    """Deployment-wide cap on live provider requests in any rolling 24 hours. Fails closed."""

    def __init__(self, per_day: int, clock: Callable[[], float] = time.monotonic) -> None:
        self._limit = per_day
        self._hits: deque[float] = deque()
        self._lock = threading.Lock()
        self._clock = clock

    def consume(self, ip: str | None = None) -> None:
        """`ip` is accepted for the shared Budget shape; this cap is deployment-wide."""
        now = self._clock()
        with self._lock:
            while self._hits and now - self._hits[0] > 86_400.0:
                self._hits.popleft()
            if len(self._hits) >= self._limit:
                raise AppError(
                    503,
                    "daily_budget_reached",
                    "The live AI budget for today is used up. Try again tomorrow or use the "
                    "sample walkthrough.",
                )
            self._hits.append(now)


class Budget(Protocol):
    """Spends one live provider request; raises AppError when a limit is reached."""

    def consume(self, ip: str | None = None) -> None: ...
