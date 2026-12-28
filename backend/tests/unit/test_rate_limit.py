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
