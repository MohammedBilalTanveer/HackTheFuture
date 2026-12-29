"""Analysis API contract: health, providers, validation, failures and the sample."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from app.providers.base import ProviderError
from app.providers.sample import SAMPLE_REQUEST
from tests.conftest import FAKE_GEMINI_KEY, FakeProvider
from tests.integration.api_helpers import EXTRACTION, TEXT


def test_health_and_ready(client: TestClient) -> None:
    assert client.get("/health/live").json() == {"status": "ok"}
    ready = client.get("/health/ready")
    assert ready.status_code == 200 and ready.json()["providers_configured"] == 1


def test_providers_never_expose_keys(client: TestClient) -> None:
    resp = client.get("/api/v1/providers")
    body = resp.text
    assert FAKE_GEMINI_KEY not in body
    data = resp.json()
    assert data["default"] == "gemini"
    assert [p["configured"] for p in data["providers"]] == [True, False]


def test_analyse_returns_full_contract(client: TestClient, provider_box: dict) -> None:
    provider_box["gemini"] = FakeProvider("gemini", [EXTRACTION])
    resp = client.post("/api/v1/analyse", json={"request_text": TEXT})
    assert resp.status_code == 200
    data = resp.json()
    for key in (
        "request_id",
        "original_text",
        "findings",
        "not_yet_classified",
        "checklist",
        "brief",
        "questions",
        "readiness",
        "estimate_blockers",
    ):
        assert key in data
    assert data["original_text"] == TEXT and data["mode"] == "live"
    statuses = {f["item_id"]: f["status"] for f in data["findings"]}
    assert statuses["features.pages"] == "confirmed"
    assert statuses["features.later"] == "unclear"
    assert statuses["design.constraints"] == "exclusion"
    assert statuses["acceptance.criteria"] == "missing"
    assert len(data["questions"]) <= 6
    assert FAKE_GEMINI_KEY not in resp.text


def test_original_text_preserved_exactly(client: TestClient) -> None:
    text = "  Need a site.\r\n\tTabs and  spaces stay.  "
    resp = client.post("/api/v1/analyse", json={"request_text": text})
    assert resp.json()["original_text"] == text


def test_input_validation(client: TestClient) -> None:
    empty = client.post("/api/v1/analyse", json={"request_text": "   "})
    assert empty.status_code == 400 and empty.json()["error"]["code"] == "empty_input"
    long = client.post("/api/v1/analyse", json={"request_text": "x" * 3001})
    assert long.status_code == 413
    bad = client.post("/api/v1/analyse", json={"request_text": "hi", "provider": "claude"})
    assert bad.status_code == 422
    extra = client.post("/api/v1/analyse", json={"request_text": "hi", "api_key": "x"})
    assert extra.status_code == 422


def test_unconfigured_provider_is_reported(client: TestClient) -> None:
    resp = client.post("/api/v1/analyse", json={"request_text": "hi", "provider": "openai"})
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "provider_not_configured"


def test_provider_failure_is_safe_and_not_failed_over(
    client: TestClient, provider_box: dict
) -> None:
    provider_box["gemini"] = FakeProvider("gemini", [ProviderError("provider_timeout")])
    resp = client.post("/api/v1/analyse", json={"request_text": "secret client text"})
    assert resp.status_code == 503
    body = resp.json()["error"]
    assert body["code"] == "provider_timeout" and "request_id" in body
    assert "secret client text" not in resp.text
    assert "openai" not in provider_box  # never silently sent to another vendor


def test_body_limit(make_client: Callable[..., TestClient]) -> None:
    client = make_client(max_body_bytes=4096)
    resp = client.post(
        "/api/v1/recalculate",
        content=b"{" + b" " * 5000 + b"}",
        headers={"content-type": "application/json"},
    )
    assert resp.status_code == 413


def test_rate_limit(make_client: Callable[..., TestClient]) -> None:
    client = make_client(rate_limit_per_minute=2)
    for _ in range(2):
        assert client.post("/api/v1/analyse", json={"request_text": "a site"}).status_code == 200
    resp = client.post("/api/v1/analyse", json={"request_text": "a site"})
    assert resp.status_code == 429 and resp.json()["error"]["code"] == "rate_limited"


def test_cors_allowlist(client: TestClient) -> None:
    ok = client.options(
        "/api/v1/analyse",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    bad = client.options(
        "/api/v1/analyse",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in bad.headers


def test_security_headers(client: TestClient) -> None:
    resp = client.get("/health/live")
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-request-id"]


def test_sample_walkthrough_is_labelled_and_restricted(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    )
    assert resp.status_code == 200 and resp.json()["mode"] == "sample"
    other = client.post(
        "/api/v1/analyse", json={"request_text": "My own text", "provider": "sample"}
    )
    assert other.status_code == 400 and other.json()["error"]["code"] == "sample_only"
