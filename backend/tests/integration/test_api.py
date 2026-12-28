from collections.abc import Callable

from fastapi.testclient import TestClient

from app.providers.base import ProviderError
from app.providers.sample import SAMPLE_REPLY, SAMPLE_REQUEST
from app.schemas.candidates import CandidateExtraction
from tests.conftest import FAKE_GEMINI_KEY, FakeProvider, cand

TEXT = "I need a menu page. Maybe a blog. No payment gateway."
EXTRACTION = CandidateExtraction(
    candidates=[
        cand("features.pages", "Menu page", "a menu page"),
        cand("features.later", "Blog, maybe", "Maybe a blog", modality="conditional"),
        cand("design.constraints", "No payment gateway", "No payment gateway", "excluded"),
    ]
)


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


def test_recalculate_after_review_actions(client: TestClient) -> None:
    data = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    ).json()
    before = data["readiness"]["score"]
    state = data["state"]
    for f in state["findings"]:
        f["review_state"] = "accepted"
    after = client.post("/api/v1/recalculate", json={"state": state}).json()
    assert after["readiness"]["score"] > before
    assert "Menu page" in after["brief"]["text"]


def test_recalculate_reverifies_tampered_evidence(client: TestClient) -> None:
    data = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    ).json()
    state = data["state"]
    state["findings"][3]["source_quote"] = "a free logo design"
    out = client.post("/api/v1/recalculate", json={"state": state}).json()
    tampered = next(f for f in out["findings"] if f["id"] == state["findings"][3]["id"])
    assert tampered["status"] == "needs_review" and not tampered["evidence_verified"]


def test_compare_and_apply_flow(client: TestClient) -> None:
    data = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    ).json()
    cmp = client.post(
        "/api/v1/compare",
        json={"state": data["state"], "reply_text": SAMPLE_REPLY, "provider": "sample"},
    ).json()
    labels = {p["label"] for p in cmp["proposals"]}
    assert {"modified", "explicit_removal", "omitted"} <= labels
    none = client.post(
        "/api/v1/compare/apply",
        json={
            "state": data["state"],
            "reply": cmp["reply"],
            "proposals": cmp["proposals"],
            "accepted_ids": [],
        },
    ).json()
    assert [f["review_state"] for f in none["state"]["findings"]] == [
        f["review_state"] for f in data["state"]["findings"]
    ]
    removal = next(p for p in cmp["proposals"] if p["label"] == "explicit_removal")
    applied = client.post(
        "/api/v1/compare/apply",
        json={
            "state": data["state"],
            "reply": cmp["reply"],
            "proposals": cmp["proposals"],
            "accepted_ids": [removal["id"]],
        },
    ).json()
    gallery = next(f for f in applied["state"]["findings"] if f["text"] == "Gallery of cakes")
    assert gallery["review_state"] == "rejected"


def test_unknown_route_uses_error_envelope(client: TestClient) -> None:
    resp = client.get("/nope")
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "not_found"
