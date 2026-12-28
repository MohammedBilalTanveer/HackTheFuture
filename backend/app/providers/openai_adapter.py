"""OpenAI adapter (official openai SDK, Responses API structured outputs)."""

from collections.abc import Callable
from typing import Any

import openai
from pydantic import ValidationError

from app.providers.base import ProviderError
from app.providers.prompt import SYSTEM_INSTRUCTION, user_message
from app.schemas.candidates import CandidateExtraction


def _default_client(api_key: str, timeout_seconds: float) -> Any:
    # SDK retries disabled: the pipeline owns the single bounded retry.
    return openai.OpenAI(api_key=api_key, timeout=timeout_seconds, max_retries=0)


class OpenAIProvider:
    name = "openai"

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout_seconds: float,
        max_output_tokens: int,
        client_factory: Callable[[str, float], Any] = _default_client,
    ) -> None:
        self._client = client_factory(api_key, timeout_seconds)
        self._model = model
        self._max_tokens = max_output_tokens

    def extract_candidates(self, text: str) -> CandidateExtraction:
        try:
            response = self._client.responses.parse(
                model=self._model,
                instructions=SYSTEM_INSTRUCTION,
                input=user_message(text),
                text_format=CandidateExtraction,
                max_output_tokens=self._max_tokens,
                store=False,
            )
        except openai.RateLimitError:
            raise ProviderError("provider_rate_limited", "openai 429") from None
        except openai.APITimeoutError:
            raise ProviderError("provider_timeout", "openai timeout") from None
        except (openai.LengthFinishReasonError, openai.ContentFilterFinishReasonError):
            raise ProviderError("invalid_model_output", "openai incomplete") from None
        except openai.APIStatusError as exc:
            raise ProviderError("provider_unavailable", f"openai {exc.status_code}") from None
        except openai.APIConnectionError:
            raise ProviderError("provider_unavailable", "openai connection") from None
        except ValidationError:
            raise ProviderError("invalid_model_output", "openai schema mismatch") from None
        return _parse(response)


def _parse(response: Any) -> CandidateExtraction:
    if getattr(response, "status", None) == "incomplete":
        raise ProviderError("invalid_model_output", "openai incomplete")
    for item in getattr(response, "output", None) or []:
        for part in getattr(item, "content", None) or []:
            if getattr(part, "type", None) == "refusal":
                raise ProviderError("invalid_model_output", "openai refusal")
    parsed = getattr(response, "output_parsed", None)
    if isinstance(parsed, CandidateExtraction):
        return parsed
    raw = getattr(response, "output_text", None)
    if not raw:
        raise ProviderError("invalid_model_output", "openai empty output")
    try:
        return CandidateExtraction.model_validate_json(raw)
    except ValidationError:
        raise ProviderError("invalid_model_output", "openai schema mismatch") from None
