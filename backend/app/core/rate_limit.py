"""In-memory per-IP rate limiter and deployment-wide daily budget for AI-backed endpoints.

Limitations (documented): state lives in one process and resets on restart. With several
instances, use a shared store (e.g. Redis) instead; rotating IPs weaken the per-IP limit, which
is why the deployment-wide budget exists. Round 2 runs a single Render instance.
"""

import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable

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
    return forwarded[0] if forwarded else peer


class RateLimiter:
    def __init__(
        self, per_minute: int, per_day: int, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self._limits = ((60.0, per_minute), (86_400.0, per_day))
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._clock = clock

    def check(self, key: str) -> None:
        now = self._clock()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] > 86_400.0:
                hits.popleft()
            for window, limit in self._limits:
                if sum(1 for t in hits if now - t <= window) >= limit:
                    raise AppError(
                        429,
                        "rate_limited",
                        "Too many analyses from this address. Please wait and retry.",
                    )
            hits.append(now)


class DailyBudget:
    """Deployment-wide cap on live provider requests in any rolling 24 hours. Fails closed."""

    def __init__(self, per_day: int, clock: Callable[[], float] = time.monotonic) -> None:
        self._limit = per_day
        self._hits: deque[float] = deque()
        self._lock = threading.Lock()
        self._clock = clock

    def consume(self) -> None:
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
