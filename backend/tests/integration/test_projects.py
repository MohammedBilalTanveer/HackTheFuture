"""Project import: a backup round-trips; anything edited in the file loses its evidence."""

import copy

from fastapi.testclient import TestClient

from app.providers.sample import SAMPLE_REQUEST

Json = dict  # type: ignore[type-arg]


def exported(client: TestClient) -> Json:
    state = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    ).json()["state"]
    return {"format": "briefready.project", "format_version": 1, "state": state}


def imported(client: TestClient, body: Json) -> Json:
    resp = client.post("/api/v1/projects/import", json=body)
    assert resp.status_code == 200, resp.text
    return resp.json()  # type: ignore[no-any-return]


def test_untouched_backup_keeps_all_verified_evidence(client: TestClient) -> None:
    body = exported(client)
    out = imported(client, body)
    i = out["integrity"]
    assert i["demoted"] == [] and i["no_longer_confirmed"] == 0
    assert i["verified"] == i["claimed_verified"] > 0
    assert out["result"]["brief"]["text"]


def test_edited_quote_or_token_is_demoted(client: TestClient) -> None:
    body = exported(client)
    tampered = copy.deepcopy(body)
    confirmed = [f for f in tampered["state"]["findings"] if f["status"] == "confirmed"]
    confirmed[0]["text"] = "Online payment gateway with subscriptions"
    confirmed[1]["provenance"] = "0" * 64
    out = imported(client, tampered)
    assert set(out["integrity"]["demoted"]) >= {confirmed[1]["id"]}
    assert out["integrity"]["no_longer_confirmed"] >= 2
    statuses = {f["id"]: f["status"] for f in out["result"]["findings"]}
    assert statuses[confirmed[0]["id"]] != "confirmed"
    assert statuses[confirmed[1]["id"]] != "confirmed"
    # An unsupported edit survives only as the user's own note, never as client scope.
    confirmed_part = out["result"]["brief"]["text"].split("Notes added by you")[0]
    assert "subscriptions" not in confirmed_part


def test_edited_original_text_breaks_every_quote_binding(client: TestClient) -> None:
    body = exported(client)
    body["state"]["original_text"] = body["state"]["original_text"].replace("bakery", "garage")
    out = imported(client, body)
    assert out["integrity"]["verified"] < out["integrity"]["claimed_verified"]


def test_unknown_format_or_version_is_rejected(client: TestClient) -> None:
    body = exported(client)
    for bad in (
        {**body, "format": "other.app"},
        {**body, "format_version": 2},
        {**body, "extra": True},
    ):
        assert client.post("/api/v1/projects/import", json=bad).status_code == 422


def test_malformed_state_is_rejected(client: TestClient) -> None:
    body = exported(client)
    body["state"]["findings"][0]["status"] = "approved_by_ai"
    assert client.post("/api/v1/projects/import", json=body).status_code == 422
    body = exported(client)
    del body["state"]["original_text"]
    resp = client.post("/api/v1/projects/import", json=body)
    assert resp.status_code == 400 and resp.json()["error"]["code"] == "empty_input"
