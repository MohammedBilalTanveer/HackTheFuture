"""Post-deploy smoke check for the live frontend and API (standard library only).

    python scripts/smoke_check.py \
        --frontend https://hack-the-future-alpha.vercel.app \
        --api https://hackthefuture-ds6l.onrender.com

Uses only the free sample walkthrough, so it never spends provider credit. Wake a sleeping
free Render instance first (the first request can take 30-60 s). Exits 1 if any check fails.
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from typing import Any

KEY_PATTERNS = re.compile(r"AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9_-]{20,}")
API_HEADERS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "no-referrer",
    "cache-control": "no-store",
    "content-security-policy": "default-src 'none'; frame-ancestors 'none'",
    "strict-transport-security": "max-age=31536000; includeSubDomains",
}
Response = tuple[int, dict[str, str], bytes]
results: list[tuple[bool, str]] = []


def check(ok: bool, label: str) -> None:
    results.append((ok, label))
    print(("PASS " if ok else "FAIL ") + label)


def request(url: str, body: Any = None, headers: dict[str, str] | None = None) -> Response:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers or {})
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            return (
                resp.status,
                {k.lower(): v for k, v in resp.headers.items()},
                resp.read(),
            )
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()


def frontend_checks(frontend: str, api: str) -> None:
    status, headers, body = request(frontend + "/")
    check(status == 200, "frontend loads")
    csp = headers.get("content-security-policy", "")
    check("default-src 'self'" in csp, "frontend CSP present")
    check(
        f"connect-src 'self' {api}" in csp,
        "frontend CSP connects only to itself and the API",
    )
    check("frame-ancestors 'none'" in csp, "frontend CSP blocks framing")
    check(headers.get("x-content-type-options") == "nosniff", "frontend nosniff")
    check(headers.get("x-frame-options") == "DENY", "frontend X-Frame-Options DENY")
    check("max-age=" in headers.get("strict-transport-security", ""), "frontend HTTPS only (HSTS)")
    leaked = False
    for asset in re.findall(r'src="(/assets/[^"]+\.js)"', body.decode()):
        _, _, js = request(frontend + asset)
        leaked = leaked or bool(KEY_PATTERNS.search(js.decode(errors="ignore")))
    check(not leaked, "frontend bundle contains no API key patterns")


def api_checks(frontend: str, api: str) -> None:
    status, headers, body = request(api + "/health/ready")
    check(status == 200 and json.loads(body)["status"] == "ok", "API ready")
    for name, value in API_HEADERS.items():
        check(headers.get(name) == value, f"API header {name}")
    _, _, providers = request(api + "/api/v1/providers")
    sample_request = json.loads(providers)["sample_request"]
    check(not KEY_PATTERNS.search(providers.decode()), "providers response has no keys")
    allowed = request(api + "/api/v1/providers", headers={"Origin": frontend})[1]
    check(
        allowed.get("access-control-allow-origin") == frontend,
        "CORS allows the frontend",
    )
    evil = request(api + "/api/v1/providers", headers={"Origin": "https://evil.example"})[1]
    check("access-control-allow-origin" not in evil, "CORS refuses other origins")

    status, _, body = request(
        api + "/api/v1/analyse", {"request_text": sample_request, "provider": "sample"}
    )
    check(status == 200, "sample analysis works")
    state = json.loads(body)["state"]
    tokens = [f.get("provenance") or "" for f in state["findings"]]
    check(
        bool(tokens) and all(t.startswith("v1.") for t in tokens),
        "findings carry provenance",
    )

    for f in state["findings"]:
        f["review_state"] = "accepted"
    state["findings"].append(
        {
            "id": "smoke-forged",
            "field_id": "features",
            "item_id": "features.core",
            "text": "Smoke test forged fact",
            "status": "confirmed",
            "evidence_verified": True,
            "review_state": "accepted",
        }
    )
    status, _, body = request(api + "/api/v1/recalculate", {"state": state})
    out = json.loads(body)
    check(
        status == 200 and "Menu page" in out["brief"]["text"],
        "accepted facts reach the brief",
    )
    check("Smoke test forged fact" not in out["brief"]["text"], "forged fact is refused")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frontend", required=True)
    parser.add_argument("--api", required=True)
    args = parser.parse_args()
    frontend, api = args.frontend.rstrip("/"), args.api.rstrip("/")
    frontend_checks(frontend, api)
    api_checks(frontend, api)
    failed = [label for ok, label in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
