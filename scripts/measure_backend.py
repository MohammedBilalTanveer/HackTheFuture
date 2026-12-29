"""Server-side latency of the deterministic endpoints (no AI call, no network).

    python scripts/measure_backend.py [--runs 60]     # from the repo root, backend deps installed

Runs the real app in-process (FastAPI TestClient, SQLite in a temp folder, sample provider)
and prints median and p95 per endpoint. Live AI latency is provider time and is measured by
the evaluation benchmark instead (evaluation/reports/api-*.md).
"""

import argparse
import statistics
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app
from app.providers.sample import SAMPLE_REPLY, SAMPLE_REQUEST


def timed(fn: Callable[[], object], runs: int) -> tuple[float, float]:
    for _ in range(5):  # warm-up
        fn()
    ms = []
    for _ in range(runs):
        t = time.perf_counter()
        fn()
        ms.append((time.perf_counter() - t) * 1000)
    ms.sort()
    return statistics.median(ms), ms[int(0.95 * (len(ms) - 1))]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=60)
    runs = ap.parse_args().runs
    with tempfile.TemporaryDirectory() as tmp:
        s = Settings(  # type: ignore[call-arg]
            _env_file=None,
            rate_limit_per_minute=100_000,
            rate_limit_per_day=1_000_000,
            compute_rate_per_minute=100_000,
            compute_rate_per_day=1_000_000,
            collab_rate_per_minute=100_000,
            collab_rate_per_day=1_000_000,
            database_url=f"sqlite:///{tmp}/latency.db",
            retention_interval_minutes=0,
        )
        app = create_app(s)
        app.dependency_overrides[get_settings] = lambda: s
        c = TestClient(app)
        sample = {"request_text": SAMPLE_REQUEST, "provider": "sample"}
        state = c.post("/api/v1/analyse", json=sample).json()["state"]
        ws = c.post("/api/v1/workspaces", json={"state": state, "title": "t"}).json()
        owner = {"Authorization": f"Bearer {ws['owner_token']}"}
        inv = c.post(f"/api/v1/workspaces/{ws['workspace_id']}/invitations", json={}, headers=owner)
        client = {"Authorization": f"Bearer {inv.json()['token']}"}
        backup = {"format": "briefready.project", "format_version": 1, "state": state}
        cases: list[tuple[str, Callable[[], object]]] = [
            ("POST /analyse (sample provider)", lambda: c.post("/api/v1/analyse", json=sample)),
            ("POST /recalculate", lambda: c.post("/api/v1/recalculate", json={"state": state})),
            (
                "POST /compare (sample provider)",
                lambda: c.post(
                    "/api/v1/compare",
                    json={"state": state, "reply_text": SAMPLE_REPLY, "provider": "sample"},
                ),
            ),
            (
                "POST /versions/diff",
                lambda: c.post("/api/v1/versions/diff", json={"before": state, "after": state}),
            ),
            ("POST /projects/import", lambda: c.post("/api/v1/projects/import", json=backup)),
            (
                "GET /workspaces/{id} (owner)",
                lambda: c.get(f"/api/v1/workspaces/{ws['workspace_id']}", headers=owner),
            ),
            ("GET /review (invited client)", lambda: c.get("/api/v1/review", headers=client)),
        ]
        for name, fn in cases:
            med, p95 = timed(fn, runs)
            print(f"{name:<34} median {med:7.2f} ms   p95 {p95:7.2f} ms")


if __name__ == "__main__":
    main()
