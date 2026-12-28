"""Dependency wiring. Tests override `get_provider_factory` to inject mocked adapters."""

from dataclasses import dataclass

from fastapi import Depends, Request

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import DailyBudget, RateLimiter, client_ip
from app.providers.base import ExtractionProvider, ProviderError
from app.providers.registry import ProviderFactory, build_provider
from app.providers.sample import SampleProvider, is_sample_text
from app.services.extract import ExtractionRunner


@dataclass
class Runtime:
    limiter: RateLimiter
    runner: ExtractionRunner
    budget: DailyBudget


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


def resolve_provider(
    requested: str | None,
    text: str,
    settings: Settings,
    factory: ProviderFactory,
    budget: DailyBudget | None = None,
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
        budget.consume()
    return adapter, "live"
