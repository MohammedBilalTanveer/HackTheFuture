"""Gemini adapter (official google-genai SDK) with JSON structured output."""

from collections.abc import Callable
from typing import Any

import httpx2
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.providers.base import ProviderError
from app.providers.prompt import SYSTEM_INSTRUCTION, user_message
from app.schemas.candidates import CandidateExtraction


def _default_client(api_key: str, timeout_ms: int) -> Any:
    return genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=timeout_ms))


class GeminiProvider:
    name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout_seconds: float,
        max_output_tokens: int,
        client_factory: Callable[[str, int], Any] = _default_client,
    ) -> None:
        self._client = client_factory(api_key, int(timeout_seconds * 1000))
        self._model = model
        self._max_tokens = max_output_tokens

    def extract_candidates(self, text: str) -> CandidateExtraction:
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            # Full JSON Schema path; the result is validated again with Pydantic below.
            response_json_schema=CandidateExtraction.model_json_schema(),
            temperature=0,
            max_output_tokens=self._max_tokens,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        try:
            response = self._client.models.generate_content(
                model=self._model, contents=user_message(text), config=config
            )
        except errors.APIError as exc:
            raise _map_api_error(exc) from None
        except (httpx2.TimeoutException, TimeoutError):
            raise ProviderError("provider_timeout", "gemini timeout") from None
        except httpx2.HTTPError:
            raise ProviderError("provider_unavailable", "gemini network error") from None
        return _parse(response)


def _map_api_error(exc: errors.APIError) -> ProviderError:
    code = getattr(exc, "code", None)
    if code == 429:
        return ProviderError("provider_rate_limited", "gemini 429")
    if code in (408, 504):
        return ProviderError("provider_timeout", f"gemini {code}")
    return ProviderError("provider_unavailable", f"gemini {code}")


def _parse(response: Any) -> CandidateExtraction:
    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, CandidateExtraction):
        return parsed
    feedback = getattr(response, "prompt_feedback", None)
    if feedback is not None and getattr(feedback, "block_reason", None):
        raise ProviderError("invalid_model_output", "gemini blocked")
    raw = getattr(response, "text", None)
    if not raw:
        raise ProviderError("invalid_model_output", "gemini empty or incomplete output")
    try:
        return CandidateExtraction.model_validate_json(raw)
    except ValidationError:
        raise ProviderError("invalid_model_output", "gemini schema mismatch") from None
