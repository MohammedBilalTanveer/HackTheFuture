"""Regenerate frontend test fixtures from the real backend contract (sample provider, no keys).

Usage (from the repo root):  backend/.venv/Scripts/python scripts/make_fixtures.py
"""

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.environ.update(GEMINI_API_KEY="", OPENAI_API_KEY="", DATABASE_URL="")

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.providers.sample import SAMPLE_REPLY, SAMPLE_REQUEST  # noqa: E402

OUT = ROOT / "frontend" / "src" / "test" / "fixtures"


def main() -> None:
    client = TestClient(create_app(Settings(_env_file=None)))  # type: ignore[call-arg]
    analysis = client.post(
        "/api/v1/analyse", json={"request_text": SAMPLE_REQUEST, "provider": "sample"}
    ).json()
    state = json.loads(json.dumps(analysis["state"]))
    for f in state["findings"]:
        verified = f["evidence_verified"] and f["source_type"] == "client"
        if verified and f["status"] in ("confirmed", "exclusion"):
            f["review_state"] = "accepted"
    accepted = client.post("/api/v1/recalculate", json={"state": state}).json()
    compare = client.post(
        "/api/v1/compare",
        json={"state": analysis["state"], "reply_text": SAMPLE_REPLY, "provider": "sample"},
    ).json()
    diff = client.post(
        "/api/v1/versions/diff", json={"before": analysis["state"], "after": accepted["state"]}
    ).json()
    outputs = (("analysis", analysis), ("accepted", accepted), ("compare", compare), ("diff", diff))
    for name, data in outputs:
        text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        (OUT / f"{name}.json").write_bytes(text.encode("utf-8"))
        print(f"wrote {name}.json")


if __name__ == "__main__":
    main()
