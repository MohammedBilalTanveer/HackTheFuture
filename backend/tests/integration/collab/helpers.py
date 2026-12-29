"""Collaboration test helpers: share the sample workspace, invite a client, build replies."""

from fastapi.testclient import TestClient

from app.providers.sample import SAMPLE_REQUEST

Json = dict  # type: ignore[type-arg]


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def sample_state(client: TestClient) -> Json:
    resp = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    )
    return resp.json()["state"]  # type: ignore[no-any-return]


def share(client: TestClient) -> tuple[str, str]:
    resp = client.post(
        "/api/v1/workspaces", json={"state": sample_state(client), "title": "Bakery site"}
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["owner_token"].startswith("bro_") and body["version"] == 1
    return body["workspace_id"], body["owner_token"]


def invite(client: TestClient, ws: str, owner: str, days: int = 7) -> tuple[str, str]:
    resp = client.post(
        f"/api/v1/workspaces/{ws}/invitations",
        json={"label": "Priya", "expires_in_days": days},
        headers=auth(owner),
    )
    assert resp.status_code == 201
    body = resp.json()
    return body["invitation"]["id"], body["token"]


Json = dict  # type: ignore[type-arg]


def invite_with_passcode(client: TestClient, ws: str, owner: str, code: str) -> str:
    resp = client.post(
        f"/api/v1/workspaces/{ws}/invitations",
        json={"label": "Priya", "passcode": code},
        headers=auth(owner),
    )
    assert resp.status_code == 201 and resp.json()["invitation"]["has_passcode"] is True
    return str(resp.json()["token"])


def answer(version: int | None = None) -> Json:
    body: Json = {"kind": "additional", "body": "We also sell cakes."}
    if version is not None:
        body["version_number"] = version
    return body
