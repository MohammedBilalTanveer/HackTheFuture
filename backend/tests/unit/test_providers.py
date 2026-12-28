"""Mocked Gemini/OpenAI adapters: parse, refusal, incomplete, malformed, timeout, rate limit."""

import asyncio
from types import SimpleNamespace
from typing import Any

import httpx2
import openai
import pytest
from google.genai import errors as gerrors

from app.core.config import Settings
from app.providers.base import ProviderError
from app.providers.gemini_adapter import GeminiProvider
from app.providers.openai_adapter import OpenAIProvider
from app.providers.registry import build_provider, provider_infos
from app.schemas.candidates import CandidateExtraction
from app.services.extract import ExtractionRunner
from tests.conftest import FakeProvider, cand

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


def test_gemini_parses_json_text() -> None:
    resp = SimpleNamespace(parsed=None, prompt_feedback=None, text=GOOD.model_dump_json())
    assert gemini_with(resp).extract_candidates("x") == GOOD


@pytest.mark.parametrize(
    ("result", "code"),
    [
        (SimpleNamespace(parsed=None, prompt_feedback=None, text=""), "invalid_model_output"),
        (SimpleNamespace(parsed=None, prompt_feedback=None, text="{bad"), "invalid_model_output"),
        (
            SimpleNamespace(
                parsed=None, prompt_feedback=SimpleNamespace(block_reason="SAFETY"), text=None
            ),
            "invalid_model_output",
        ),
        (gerrors.APIError(429, {"error": {"message": "quota"}}), "provider_rate_limited"),
        (gerrors.APIError(503, {"error": {"message": "down"}}), "provider_unavailable"),
        (httpx2.ReadTimeout("slow", request=REQ), "provider_timeout"),
    ],
)
def test_gemini_errors_are_normalized(result: Any, code: str) -> None:
    assert code_of(gemini_with(result)) == code


def test_openai_parses_structured_output() -> None:
    resp = SimpleNamespace(status="completed", output=[], output_parsed=GOOD, output_text="")
    assert openai_with(resp).extract_candidates("x") == GOOD


def _status(code: int) -> httpx2.Response:
    return httpx2.Response(code, request=REQ)


@pytest.mark.parametrize(
    ("result", "code"),
    [
        (
            SimpleNamespace(status="incomplete", output=[], output_parsed=None),
            "invalid_model_output",
        ),
        (
            SimpleNamespace(
                status="completed",
                output_parsed=None,
                output_text="",
                output=[SimpleNamespace(content=[SimpleNamespace(type="refusal")])],
            ),
            "invalid_model_output",
        ),
        (
            SimpleNamespace(
                status="completed", output=[], output_parsed=None, output_text="not json"
            ),
            "invalid_model_output",
        ),
        (
            openai.RateLimitError("slow down", response=_status(429), body=None),
            "provider_rate_limited",
        ),
        (openai.APITimeoutError(request=REQ), "provider_timeout"),
        (openai.APIConnectionError(request=REQ), "provider_unavailable"),
        (
            openai.InternalServerError("boom", response=_status(500), body=None),
            "provider_unavailable",
        ),
    ],
)
def test_openai_errors_are_normalized(result: Any, code: str) -> None:
    assert code_of(openai_with(result)) == code


def test_registry_refuses_unconfigured_provider() -> None:
    settings = Settings(_env_file=None, gemini_api_key=None, openai_api_key=None)  # type: ignore[call-arg]
    with pytest.raises(ProviderError) as exc:
        build_provider("openai", settings)
    assert exc.value.code == "provider_not_configured"
    assert all(not p.configured and p.model is None for p in provider_infos(settings))


def test_default_provider_falls_back_only_to_a_configured_one() -> None:
    settings = Settings(
        _env_file=None,
        gemini_api_key=None,
        openai_api_key="sk-test",  # type: ignore[call-arg]
        default_llm_provider="gemini",
    )
    assert settings.resolved_default() == "openai"


def test_runner_retries_once_on_timeout_then_succeeds() -> None:
    fake = FakeProvider("gemini", [ProviderError("provider_timeout"), GOOD])
    result = asyncio.run(ExtractionRunner(2, 1).run(fake, "t", "rid"))
    assert result == GOOD and len(fake.calls) == 2


def test_runner_does_not_retry_rate_limits() -> None:
    fake = FakeProvider("gemini", [ProviderError("provider_rate_limited"), GOOD])
    with pytest.raises(ProviderError):
        asyncio.run(ExtractionRunner(2, 1).run(fake, "t", "rid"))
    assert len(fake.calls) == 1


def test_runner_gives_up_after_one_retry() -> None:
    fake = FakeProvider("gemini", [ProviderError("invalid_model_output")])
    with pytest.raises(ProviderError):
        asyncio.run(ExtractionRunner(2, 1).run(fake, "t", "rid"))
    assert len(fake.calls) == 2
