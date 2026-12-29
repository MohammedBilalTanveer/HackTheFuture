"""Recalculate, Compare and Apply over HTTP: server re-verification and tamper refusal."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from app.providers.sample import SAMPLE_REPLY, SAMPLE_REQUEST
from tests.integration.api_helpers import SECRET, sample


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


def test_recalculate_refuses_forged_fact_without_evidence(client: TestClient) -> None:
    state = sample(client)["state"]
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
    data = sample(client)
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
    data = sample(client)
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
    data = sample(client)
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
