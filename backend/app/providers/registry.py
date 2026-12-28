"""Provider registry: builds the one adapter the user selected. No cross-provider fallback."""

from collections.abc import Callable

from app.core.config import ProviderName, Settings
from app.providers.base import ExtractionProvider, ProviderError
from app.providers.gemini_adapter import GeminiProvider
from app.providers.openai_adapter import OpenAIProvider
from app.schemas.api import ProviderInfo

LABELS: dict[ProviderName, str] = {"gemini": "Gemini (Google)", "openai": "OpenAI"}

ProviderFactory = Callable[[ProviderName, Settings], ExtractionProvider]


def build_provider(name: ProviderName, settings: Settings) -> ExtractionProvider:
    key = settings.key_for(name)
    if not key:
        raise ProviderError("provider_not_configured", name)
    cls = GeminiProvider if name == "gemini" else OpenAIProvider
    return cls(
        api_key=key,
        model=settings.model_for(name),
        timeout_seconds=settings.llm_timeout_seconds,
        max_output_tokens=settings.llm_max_output_tokens,
    )


def provider_infos(settings: Settings) -> list[ProviderInfo]:
    configured = set(settings.configured_providers())
    names: list[ProviderName] = ["gemini", "openai"]
    return [
        ProviderInfo(
            name=n,
            label=LABELS[n],
            configured=n in configured,
            model=settings.model_for(n) if n in configured else None,
        )
        for n in names
    ]
