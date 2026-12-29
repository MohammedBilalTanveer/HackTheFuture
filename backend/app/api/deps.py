"""Dependency wiring. Tests override `get_provider_factory` to inject mocked adapters."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import Budget, RateLimiter, client_ip
from app.db.session import Database
from app.providers.base import ExtractionProvider, ProviderError
from app.providers.registry import ProviderFactory, build_provider
from app.providers.sample import SampleProvider, is_sample_text
from app.services.extract import ExtractionRunner


@dataclass
class Runtime:
    limiter: RateLimiter
    runner: ExtractionRunner
    budget: Budget
    collab_limiter: RateLimiter
    compute_limiter: RateLimiter
    db: Database | None = None


def get_runtime(request: Request) -> Runtime:
    runtime: Runtime = request.app.state.runtime
    return runtime


def get_provider_factory() -> ProviderFactory:
    return build_provider


def enforce_rate_limit(
    request: Request,
    settings: Settings = Depends(get_settings),
    runtime: Runtime = Depends(get_runtime),
) -> None:
    runtime.limiter.check(client_ip(request, settings.trusted_proxy_hops))


def enforce_collab_limit(
    request: Request,
    settings: Settings = Depends(get_settings),
    runtime: Runtime = Depends(get_runtime),
) -> None:
    """Separate per-IP budget for collaboration endpoints (no AI cost, but public)."""
    runtime.collab_limiter.check(client_ip(request, settings.trusted_proxy_hops))


def enforce_compute_limit(
    request: Request,
    settings: Settings = Depends(get_settings),
    runtime: Runtime = Depends(get_runtime),
) -> None:
    """Per-IP cap for recalculate, apply and version diff (CPU-bound, no AI call)."""
    runtime.compute_limiter.check(client_ip(request, settings.trusted_proxy_hops))


def get_db(runtime: Runtime = Depends(get_runtime)) -> Database:
    if runtime.db is None:
        raise AppError(
            503,
            "collaboration_unavailable",
            "Client sharing is not configured on this server. Everything else still works.",
        )
    return runtime.db


def bearer_token(request: Request) -> str | None:
    """Capability token from `Authorization: Bearer …` (never from cookies or the URL)."""
    scheme, _, value = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer":
        return None
    return value.strip() or None


Token = Annotated[str | None, Depends(bearer_token)]
Db = Annotated[Database, Depends(get_db)]


def resolve_provider(
    requested: str | None,
    text: str,
    settings: Settings,
    factory: ProviderFactory,
    budget: Budget | None = None,
    ip: str | None = None,
) -> tuple[ExtractionProvider, str]:
    """Return (adapter, mode). Exactly one provider; never a silent fallback to another.

    A live request also spends one unit of the deployment-wide daily budget.
    """
    if requested == "sample":
        if not is_sample_text(text):
            raise AppError(
                400,
                "sample_only",
                "The sample walkthrough only works with the built-in sample text.",
            )
        return SampleProvider(), "sample"
    name = requested or settings.resolved_default()
    if name is None:
        raise ProviderError("provider_not_configured", "none configured")
    if name not in ("gemini", "openai"):
        raise AppError(422, "invalid_request", "Unsupported provider.")
    adapter = factory(name, settings)  # type: ignore[arg-type]
    if budget is not None:
        budget.consume(ip)
    return adapter, "live"
