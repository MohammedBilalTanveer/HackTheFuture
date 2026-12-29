from collections.abc import Callable, Iterator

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


SECRET = "integration-signing-secret-" + "s" * 24


def _sample(client: TestClient) -> dict:  # type: ignore[type-arg]
    resp = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    )
    assert resp.status_code == 200
    return resp.json()  # type: ignore[no-any-return]


def test_recalculate_refuses_forged_fact_without_evidence(client: TestClient) -> None:
    state = _sample(client)["state"]
    state["findings"].append(
        {
            "id": "forged-1",
            "field_id": "features",
            "item_id": "features.core",
            "text": "Free hosting forever",
            "status": "confirmed",
            "source_type": "client",
            "evidence_verified": True,
            "review_state": "accepted",
        }
    )
    out = client.post("/api/v1/recalculate", json={"state": state}).json()
    forged = next(f for f in out["findings"] if f["id"] == "forged-1")
    assert forged["status"] == "needs_review" and not forged["evidence_verified"]
    assert "Free hosting forever" not in out["brief"]["text"]


def test_recalculate_refuses_status_and_source_tampering(client: TestClient) -> None:
    data = _sample(client)
    state = data["state"]
    unclear = next(f for f in state["findings"] if f["status"] == "unclear")
    unclear.update(status="confirmed", review_state="accepted")
    out = client.post("/api/v1/recalculate", json={"state": state}).json()
    again = next(f for f in out["findings"] if f["id"] == unclear["id"])
    assert again["status"] == "needs_review"
    assert unclear["text"] not in out["brief"]["text"]


def test_provenance_is_opaque_and_secret_never_leaks(
    make_client: Callable[..., TestClient],
) -> None:
    client = make_client(workspace_signing_secret=SECRET)
    data = _sample(client)
    tokens = [f["provenance"] for f in data["state"]["findings"]]
    assert tokens and all(t.startswith("v1.") for t in tokens)
    accepted = data["state"]
    for f in accepted["findings"]:
        f["review_state"] = "accepted"
    out = client.post("/api/v1/recalculate", json={"state": accepted})
    assert "Menu page" in out.json()["brief"]["text"]
    for resp in (out, client.get("/api/v1/providers"), client.get("/health/ready")):
        assert SECRET not in resp.text


def test_apply_refuses_tampered_proposal(client: TestClient) -> None:
    data = _sample(client)
    cmp = client.post(
        "/api/v1/compare",
        json={"state": data["state"], "reply_text": SAMPLE_REPLY, "provider": "sample"},
    ).json()
    mod = next(p for p in cmp["proposals"] if p["label"] == "modified")
    other = next(
        f["id"] for f in data["state"]["findings"] if f["id"] not in mod["old_finding_ids"]
    )
    forged = [
        dict(p, label="explicit_removal", old_finding_ids=[other]) if p is mod else p
        for p in cmp["proposals"]
    ]
    body = {"state": data["state"], "reply": cmp["reply"], "proposals": forged}
    resp = client.post("/api/v1/compare/apply", json={**body, "accepted_ids": [mod["id"]]})
    assert resp.status_code == 409 and resp.json()["error"]["code"] == "stale_proposal"
    dup = client.post(
        "/api/v1/compare/apply",
        json={**body, "proposals": cmp["proposals"], "accepted_ids": [mod["id"], mod["id"]]},
    )
    assert dup.status_code == 422 and dup.json()["error"]["code"] == "invalid_change"


def test_api_security_headers(client: TestClient) -> None:
    resp = client.post("/api/v1/recalculate", json={"state": _sample(client)["state"]})
    h = resp.headers
    assert h["cache-control"] == "no-store"
    assert h["content-security-policy"] == "default-src 'none'; frame-ancestors 'none'"
    assert h["x-frame-options"] == "DENY" and h["referrer-policy"] == "no-referrer"
    assert h["x-content-type-options"] == "nosniff"
    assert "camera=()" in h["permissions-policy"]


def test_daily_budget_caps_live_calls_across_addresses(
    make_client: Callable[..., TestClient],
) -> None:
    client = make_client(live_requests_per_day=2)
    for ip in ("1.1.1.1", "2.2.2.2"):
        ok = client.post(
            "/api/v1/analyse", json={"request_text": "a site"}, headers={"X-Forwarded-For": ip}
        )
        assert ok.status_code == 200
    capped = client.post("/api/v1/analyse", json={"request_text": "a site"})
    assert capped.status_code == 503
    assert capped.json()["error"]["code"] == "daily_budget_reached"
    assert _sample(client)["mode"] == "sample"  # the sample walkthrough costs nothing


def test_chunked_body_limit_stops_reading_at_the_cap(
    make_client: Callable[..., TestClient],
) -> None:
    client = make_client(max_body_bytes=4096)

    def chunks() -> Iterator[bytes]:  # no Content-Length → chunked transfer
        yield b"{"
        for _ in range(100):
            yield b" " * 1000
        yield b"}"

    resp = client.post(
        "/api/v1/recalculate", content=chunks(), headers={"content-type": "application/json"}
    )
    assert resp.status_code == 413
    assert resp.json()["error"]["code"] == "body_too_large"
    assert resp.headers["x-content-type-options"] == "nosniff" and resp.headers["x-request-id"]


def test_small_chunked_body_still_reaches_the_route(make_client: Callable[..., TestClient]) -> None:
    client = make_client(max_body_bytes=4096)
    resp = client.post(
        "/api/v1/analyse",
        content=iter([b'{"request_text": ', b'"a site"}']),
        headers={"content-type": "application/json"},
    )
    assert resp.status_code == 200


def test_unexpected_error_keeps_security_and_cors_headers(
    make_client: Callable[..., TestClient],
) -> None:
    client = make_client(cors_origins="http://localhost:5173")

    @client.app.get("/boom")  # type: ignore[attr-defined, untyped-decorator]
    def boom() -> None:
        raise RuntimeError("boom")

    resp = client.get("/boom", headers={"Origin": "http://localhost:5173"})
    assert resp.status_code == 500
    assert resp.json()["error"]["code"] == "internal_error"
    assert resp.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert resp.headers["content-security-policy"].startswith("default-src 'none'")


def test_recalculate_is_rate_limited(make_client: Callable[..., TestClient]) -> None:
    client = make_client(compute_rate_per_minute=2)
    state = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    ).json()["state"]
    for _ in range(2):
        assert client.post("/api/v1/recalculate", json={"state": state}).status_code == 200
    resp = client.post("/api/v1/recalculate", json={"state": state})
    assert resp.status_code == 429 and resp.json()["error"]["code"] == "rate_limited"
