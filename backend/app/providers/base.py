"""Provider protocol and normalized provider errors."""

from typing import Literal, Protocol

from app.schemas.candidates import CandidateExtraction

ProviderErrorCode = Literal[
    "provider_not_configured",
    "provider_unavailable",
    "provider_rate_limited",
    "provider_timeout",
    "invalid_model_output",
]

_MESSAGES: dict[str, str] = {
    "provider_not_configured": "The selected AI provider is not configured on the server.",
    "provider_unavailable": "The AI provider is unavailable right now. Your text is kept; "
    "please retry or choose another provider.",
    "provider_rate_limited": "The AI provider is rate-limited or out of quota. Your text is "
    "kept; wait a moment or choose another provider.",
    "provider_timeout": "The AI provider took too long to respond. Your text is kept; "
    "please retry.",
    "invalid_model_output": "The AI provider returned an unusable response. Please retry.",
}
# Errors worth exactly one bounded retry. Rate limits/quota are not retried (cost control).
RETRYABLE: frozenset[str] = frozenset(
    {"provider_unavailable", "provider_timeout", "invalid_model_output"}
)


class ProviderError(Exception):
    def __init__(self, code: ProviderErrorCode, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail  # internal category only; never contains client text

    @property
    def public_message(self) -> str:
        return _MESSAGES[self.code]

    @property
    def retryable(self) -> bool:
        return self.code in RETRYABLE


class ExtractionProvider(Protocol):
    name: str

    def extract_candidates(self, text: str) -> CandidateExtraction:
        """Return candidate statements with exact quotes. Must not decide final status."""
        ...
