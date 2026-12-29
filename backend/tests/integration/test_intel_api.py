"""Profiles, Ripple in the analysis contract, version diff and production secret rules."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app
from app.providers.sample import SAMPLE_REQUEST


def _sample(client: TestClient) -> dict:  # type: ignore[type-arg]
    resp = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    )
    assert resp.status_code == 200
    return resp.json()  # type: ignore[no-any-return]


def test_analysis_includes_ripple_risks_and_profile(client: TestClient) -> None:
    out = _sample(client)
    assert out["profile"]["id"] == "web-v1"
    assert out["state"]["profile_id"] == "web-v1"
    ripple = out["ripple"]
    assert ripple["version"] == "ripple-web-v1"
    assert ripple["summary"]["open_decisions"] > 0
    assert all(e["rationale"] for e in ripple["edges"])
    # Every open question's items point back at it from the Ripple decision.
    for q in out["questions"]:
        assert q["reasons"] and q["impact_score"] > 0
        for item in q["item_ids"]:
            d = next(d for d in ripple["decisions"] if d["item_id"] == item)
            assert d["question_id"] is not None
    assert {r["id"] for r in out["risks"]} >= {"missing-acceptance"}


def test_ripple_updates_after_accepting_findings(client: TestClient) -> None:
    out = _sample(client)
    before = out["ripple"]["summary"]
    state = out["state"]
    for f in state["findings"]:
        if f["status"] in ("confirmed", "exclusion") and f["evidence_verified"]:
            f["review_state"] = "accepted"
    after = client.post("/api/v1/recalculate", json={"state": state}).json()["ripple"]
    assert after["summary"]["open_decisions"] < before["open_decisions"]


def test_profiles_lists_only_supported(client: TestClient) -> None:
    profiles = client.get("/api/v1/profiles").json()
    assert [p["id"] for p in profiles] == ["web-v1"]


def test_unsupported_profile_is_rejected(client: TestClient) -> None:
    state = _sample(client)["state"]
    state["profile_id"] = "mobile-v1"
    resp = client.post("/api/v1/recalculate", json={"state": state})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "invalid_request"


def test_version_diff_reports_resolved_decisions_and_scope(client: TestClient) -> None:
    out = _sample(client)
    before = out["state"]
    after = {**before, "findings": [dict(f) for f in before["findings"]]}
    for f in after["findings"]:
        if f["status"] in ("confirmed", "exclusion") and f["evidence_verified"]:
            f["review_state"] = "accepted"
    d = client.post("/api/v1/versions/diff", json={"before": before, "after": after}).json()
    assert d["after"]["readiness"] > d["before"]["readiness"]
    assert d["decisions_resolved"], "accepting confirmed facts resolves decisions"
    first = d["decisions_resolved"][0]
    assert first["before"] == "awaiting_review" and first["after"] == "resolved"
    assert first["activities"]
    assert d["findings_added"] == [] and d["findings_removed"] == []


def test_version_diff_reverifies_both_sides(client: TestClient) -> None:
    before = _sample(client)["state"]
    forged = {**before, "findings": [dict(f) for f in before["findings"]]}
    forged["findings"][0]["source_quote"] = "Free hosting forever"
    d = client.post("/api/v1/versions/diff", json={"before": before, "after": forged}).json()
    changed = {f["id"]: f for f in d["findings_changed"]}
    assert changed[forged["findings"][0]["id"]]["status"] == "needs_review"


def test_health_reports_signing_and_collaboration(client: TestClient) -> None:
    ready = client.get("/health/ready").json()
    assert ready["signing"] in ("configured", "ephemeral")
    assert ready["collaboration"] is False


def test_production_requires_signing_secret() -> None:
    with pytest.raises(RuntimeError, match="WORKSPACE_SIGNING_SECRET"):
        create_app(Settings(_env_file=None, app_env="production"))  # type: ignore[call-arg]
    settings = Settings(_env_file=None, app_env="production", workspace_signing_secret="x" * 40)  # type: ignore[call-arg]
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    assert TestClient(app).get("/health/ready").json()["signing"] == "configured"


def test_production_warns_when_proxy_hops_are_not_set(caplog: pytest.LogCaptureFixture) -> None:
    base = {"_env_file": None, "workspace_signing_secret": "x" * 40}
    with caplog.at_level("WARNING"):
        create_app(Settings(**base, app_env="production"))  # type: ignore[arg-type]
    assert "TRUSTED_PROXY_HOPS=0" in caplog.text
    caplog.clear()
    with caplog.at_level("WARNING"):
        create_app(Settings(**base, app_env="production", trusted_proxy_hops=1))  # type: ignore[arg-type]
        create_app(Settings(**base, app_env="development"))  # type: ignore[arg-type]
    assert "TRUSTED_PROXY_HOPS" not in caplog.text


def test_api_docs_and_schema_are_not_served_in_production() -> None:
    base = {"_env_file": None, "workspace_signing_secret": "x" * 40, "trusted_proxy_hops": 1}
    prod = TestClient(create_app(Settings(**base, app_env="production")))  # type: ignore[arg-type]
    assert prod.get("/docs").status_code == 404
    assert prod.get("/openapi.json").status_code == 404
    assert prod.get("/health/live").status_code == 200
    dev = TestClient(create_app(Settings(**base, app_env="development")))  # type: ignore[arg-type]
    assert dev.get("/docs").status_code == 200
    assert dev.get("/openapi.json").status_code == 200
