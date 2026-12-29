"""Integration fixtures, helpers and the sample analysis call used across API tests."""

from fastapi.testclient import TestClient

from app.providers.sample import SAMPLE_REQUEST
from app.schemas.candidates import CandidateExtraction
from tests.conftest import cand

TEXT = "I need a menu page. Maybe a blog. No payment gateway."


EXTRACTION = CandidateExtraction(
    candidates=[
        cand("features.pages", "Menu page", "a menu page"),
        cand("features.later", "Blog, maybe", "Maybe a blog", modality="conditional"),
        cand("design.constraints", "No payment gateway", "No payment gateway", "excluded"),
    ]
)


SECRET = "integration-signing-secret-" + "s" * 24


def sample(client: TestClient) -> dict:  # type: ignore[type-arg]
    resp = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    )
    assert resp.status_code == 200
    return resp.json()  # type: ignore[no-any-return]
