"""Per-IP limits and the deployment-wide daily budget (fake clock, no sleeping)."""

import pytest

from app.core.errors import AppError
from app.core.rate_limit import DailyBudget, RateLimiter


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_per_minute_and_per_day_windows() -> None:
    clock = Clock()
    limiter = RateLimiter(per_minute=2, per_day=3, clock=clock)
    limiter.check("a")
    limiter.check("a")
    with pytest.raises(AppError) as exc:
        limiter.check("a")
    assert exc.value.status == 429
    limiter.check("b")  # other addresses are independent
    clock.now = 61
    limiter.check("a")
    clock.now = 120
    with pytest.raises(AppError):
        limiter.check("a")  # third today
    clock.now = 86_500
    limiter.check("a")


def test_daily_budget_fails_closed_and_recovers() -> None:
    clock = Clock()
    budget = DailyBudget(per_day=2, clock=clock)
    budget.consume()
    budget.consume()
    with pytest.raises(AppError) as exc:
        budget.consume()
    assert exc.value.status == 503 and exc.value.code == "daily_budget_reached"
    clock.now = 86_401
    budget.consume()


def test_idle_addresses_are_forgotten() -> None:
    clock = Clock()
    limiter = RateLimiter(per_minute=5, per_day=50, clock=clock)
    for i in range(1023):
        limiter.check(f"10.0.{i // 256}.{i % 256}")
    assert limiter.tracked() == 1023
    clock.now = 86_401  # a day later every one of them is stale
    limiter.check("new")  # 1024th call triggers the sweep
    assert limiter.tracked() == 1


class _Req:
    def __init__(self, peer: str, xff: str | None) -> None:
        self.client = type("C", (), {"host": peer})()
        self.headers = {"x-forwarded-for": xff} if xff is not None else {}


def test_client_ip_never_trusts_the_left_most_forwarded_entry() -> None:
    from app.core.rate_limit import client_ip

    assert client_ip(_Req("10.0.0.1", "1.1.1.1, 2.2.2.2"), 1) == "2.2.2.2"  # type: ignore[arg-type]
    # Fewer entries than trusted proxies: fall back to the peer, not the spoofable first entry.
    assert client_ip(_Req("10.0.0.1", "6.6.6.6"), 2) == "10.0.0.1"  # type: ignore[arg-type]
    assert client_ip(_Req("10.0.0.1", None), 1) == "10.0.0.1"  # type: ignore[arg-type]
