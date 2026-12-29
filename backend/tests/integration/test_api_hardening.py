"""HTTP hardening: security headers, live budget, body limits, error headers, rate limits."""

from collections.abc import Callable, Iterator

from fastapi.testclient import TestClient

from app.providers.sample import SAMPLE_REQUEST
from tests.integration.api_helpers import sample


def test_api_security_headers(client: TestClient) -> None:
    resp = client.post("/api/v1/recalculate", json={"state": sample(client)["state"]})
    h = resp.headers
    assert h["cache-control"] == "no-store"
    assert h["content-security-policy"] == "default-src 'none'; frame-ancestors 'none'"
    assert h["x-frame-options"] == "DENY" and h["referrer-policy"] == "no-referrer"
    assert h["strict-transport-security"] == "max-age=31536000; includeSubDomains"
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
    assert sample(client)["mode"] == "sample"  # the sample walkthrough costs nothing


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
