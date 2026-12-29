"""Provider test helpers: mocked Gemini and OpenAI clients and error-code extraction."""

from types import SimpleNamespace
from typing import Any

import httpx2
import pytest

from app.providers.base import ProviderError
from app.providers.gemini_adapter import GeminiProvider
from app.providers.openai_adapter import OpenAIProvider
from app.schemas.candidates import CandidateExtraction
from tests.conftest import cand

GOOD = CandidateExtraction(candidates=[cand("features.pages", "Menu page", "a menu page")])


REQ = httpx2.Request("POST", "https://example.invalid")


def gemini_with(result: Any) -> GeminiProvider:
    def generate_content(**_: Any) -> Any:
        if isinstance(result, BaseException):
            raise result
        return result

    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    return GeminiProvider("k", "m", 5, 1000, client_factory=lambda *_: client)


def openai_with(result: Any) -> OpenAIProvider:
    def parse(**_: Any) -> Any:
        if isinstance(result, BaseException):
            raise result
        return result

    client = SimpleNamespace(responses=SimpleNamespace(parse=parse))
    return OpenAIProvider("k", "m", 5, 1000, client_factory=lambda *_: client)


def code_of(provider: Any) -> str:
    with pytest.raises(ProviderError) as exc:
        provider.extract_candidates("text")
    return exc.value.code


def status(code: int) -> httpx2.Response:
    return httpx2.Response(code, request=REQ)
