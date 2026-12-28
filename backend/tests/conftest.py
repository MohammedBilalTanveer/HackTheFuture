"""Shared fixtures. No test needs real API keys or network access."""

from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_provider_factory
from app.core.config import Settings, get_settings
from app.main import create_app
from app.providers.base import ProviderError
from app.schemas.candidates import Candidate, CandidateExtraction

FAKE_GEMINI_KEY = "test-gemini-key-should-never-leak"


def cand(
    item: str,
    text: str,
    quote: str,
    polarity: str = "included",
    modality: str = "asserted",
    vague: tuple[str, ...] = (),
) -> Candidate:
    return Candidate.model_validate(
        {
            "field_id": item.split(".")[0],
            "item_id": item,
            "text": text,
            "source_quote": quote,
            "reason": "test",
            "vague_terms": list(vague),
            "polarity": polarity,
            "modality": modality,
        }
    )


class FakeProvider:
    """Mock adapter: returns queued results or raises queued ProviderErrors."""

    def __init__(self, name: str, results: list[CandidateExtraction | ProviderError]) -> None:
        self.name = name
        self.results = results
        self.calls: list[str] = []

    def extract_candidates(self, text: str) -> CandidateExtraction:
        self.calls.append(text)
        result = self.results.pop(0) if len(self.results) > 1 else self.results[0]
        if isinstance(result, ProviderError):
            raise result
        return result


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "gemini_api_key": FAKE_GEMINI_KEY,
        "openai_api_key": None,
        "rate_limit_per_minute": 1000,
        "rate_limit_per_day": 10000,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)  # type: ignore[call-arg]


@pytest.fixture
def provider_box() -> dict[str, FakeProvider]:
    return {"gemini": FakeProvider("gemini", [CandidateExtraction(candidates=[])])}


@pytest.fixture
def make_client(
    provider_box: dict[str, FakeProvider],
) -> Iterator[Callable[..., TestClient]]:
    def factory(**overrides: object) -> TestClient:
        settings = make_settings(**overrides)
        app = create_app(settings)
        app.dependency_overrides[get_settings] = lambda: settings

        def fake_factory(name: str, s: Settings) -> FakeProvider:
            if not s.key_for(name):  # type: ignore[arg-type]
                raise ProviderError("provider_not_configured", name)
            return provider_box.setdefault(
                name, FakeProvider(name, [CandidateExtraction(candidates=[])])
            )

        app.dependency_overrides[get_provider_factory] = lambda: fake_factory
        return TestClient(app)

    yield factory


@pytest.fixture
def client(make_client: Callable[..., TestClient]) -> TestClient:
    return make_client()
