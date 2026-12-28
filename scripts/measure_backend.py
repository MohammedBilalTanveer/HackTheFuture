"""Measure in-process latency of the deterministic endpoints (sample provider, no network, no keys).

Usage (from the repo root): backend/.venv/Scripts/python scripts/measure_backend.py
Prints median and p95 milliseconds per endpoint over N runs on this machine. These are local
measurements of BriefReady's own code; real deployments add network and provider latency.
"""

from __future__ import annotations

import contextlib
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
os.environ["RATE_LIMIT_PER_MINUTE"] = "100000"
os.environ["RATE_LIMIT_PER_DAY"] = "100000"
os.environ["COLLAB_RATE_PER_MINUTE"] = "100000"
os.environ["COLLAB_RATE_PER_DAY"] = "100000"
db = Path(tempfile.gettempdir()) / f"briefready-measure-{os.getpid()}.db"
os.environ["DATABASE_URL"] = f"sqlite:///{db.as_posix()}"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402
from app.providers.sample import SAMPLE_REPLY, SAMPLE_REQUEST  # noqa: E402

RUNS = 200


def timed(label: str, fn) -> None:  # type: ignore[no-untyped-def]
    samples = []
    for _ in range(RUNS):
        start = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - start) * 1000)
    samples.sort()
    p95 = samples[int(len(samples) * 0.95) - 1]
    print(f"{label:<34} median {statistics.median(samples):6.2f} ms   p95 {p95:6.2f} ms")


def main() -> None:
    with TestClient(create_app()) as client:
        analysis = client.post(
            "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
        ).json()
        state = analysis["state"]
        accepted = [f["id"] for f in state["findings"] if f["status"] in ("confirmed", "exclusion")]
        reviewed = {
            **state,
            "findings": [
                {**f, "review_state": "accepted" if f["id"] in accepted else f["review_state"]}
                for f in state["findings"]
            ],
        }

        timed(
            "POST /analyse (sample provider)",
            lambda: client.post(
                "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
            ),
        )
        timed(
            "POST /recalculate (review edit)",
            lambda: client.post("/api/v1/recalculate", json={"state": reviewed}),
        )
        timed(
            "POST /compare (sample provider)",
            lambda: client.post(
                "/api/v1/compare",
                json={"state": reviewed, "reply_text": SAMPLE_REPLY, "provider": "sample"},
            ),
        )
        timed(
            "POST /versions/diff",
            lambda: client.post("/api/v1/versions/diff", json={"before": state, "after": reviewed}),
        )

        created = client.post(
            "/api/v1/workspaces", json={"title": "Measure", "state": reviewed}
        ).json()
        owner = {"Authorization": f"Bearer {created['owner_token']}"}
        wid = created["workspace_id"]
        timed(
            "GET /workspaces/{id} (owner)",
            lambda: client.get(f"/api/v1/workspaces/{wid}", headers=owner),
        )
        invite = client.post(
            f"/api/v1/workspaces/{wid}/invitations",
            json={"label": "c", "expires_in_days": 7},
            headers=owner,
        ).json()
        guest = {"Authorization": f"Bearer {invite['token']}"}
        timed("GET /review (invited client)", lambda: client.get("/api/v1/review", headers=guest))
    with contextlib.suppress(OSError):  # Windows may still hold the SQLite file
        db.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
