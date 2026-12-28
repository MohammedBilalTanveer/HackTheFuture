# BriefReady

**Evidence-linked project brief review.** Paste one client request and BriefReady separates what
the client actually said from what still needs their answer: Confirmed / Unclear / Missing
findings with source phrases, vague-word flags, a confirmed-only draft brief, a deliverables
checklist, up to six prioritised client questions, and a consent-gated client-reply comparison.

**Team:** Gryffindors · **Round:** HackTheFuture Round 2 — The Build

- **Live app: https://hack-the-future-alpha.vercel.app** (no login; API on Render's free tier may take ~30–60 s to wake)
- API health: https://hackthefuture-ds6l.onrender.com/health/ready
- Repository: https://github.com/MohammedBilalTanveer/HackTheFuture (branch `main`)
- Round 2 report (PDF): [docs/BriefReady_Round2_Report.pdf](docs/BriefReady_Round2_Report.pdf)

![BriefReady workspace: original request with highlighted evidence beside the draft brief](docs/images/workspace.jpg)

## What it does

1. **Paste** one request (max 3,000 characters). The original wording is kept unchanged.
2. **Analyse** with the AI provider you choose — Gemini or OpenAI. The model returns candidate
   statements and exact quotes only; deterministic Python rules decide every status.
3. **Review** findings beside the original text. Selecting a finding highlights its verified
   phrase. Accept, edit or reject findings; assign or dismiss text no finding covers.
4. **Readiness** (brief completeness) and ready-to-estimate blockers recalculate after every action.
5. **Copy** the confirmed-only brief, the checklist and the questions — separately.
6. **Compare a client reply**: proposed changes (added, modified, exclusion, removal, omitted,
   conflict, ambiguous) are applied only when you accept them. Omission is never removal.

No accounts, no database, no server-side storage. The draft lives in your browser tab only.

## Architecture

```text
React + TypeScript + Vite + Tailwind  (frontend/, Vercel)
        │  HTTPS — provider name + text only, never keys
        ▼
FastAPI + Pydantic  (backend/, Render)
        ├── Gemini adapter (google-genai)  ── GEMINI_API_KEY
        ├── OpenAI adapter (openai, Responses API) ── OPENAI_API_KEY
        ├── evidence ledger · classification · coverage
        ├── readiness · questions · brief/checklist
        └── consent-gated scope delta
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · rules: [docs/RULES.md](docs/RULES.md) ·
API: [docs/API.md](docs/API.md)

## Local setup

Prerequisites: **Python 3.12** and **Node.js 22** (tested with 3.12.5 and 22.13.0).

```bash
# Backend (from backend/)
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1   macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # Windows: copy .env.example .env — then add your key(s)
uvicorn app.main:app --reload # http://localhost:8000  (docs at /docs)

# Frontend (from frontend/, second terminal)
npm ci
cp .env.example .env.local    # optional; defaults to http://localhost:8000
npm run dev                   # http://localhost:5173
```

Without any API key the app still runs: the **labelled sample walkthrough** uses team-written
candidates for the built-in sample text and is clearly marked as not an AI result.

## Environment variables (backend only)

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | — | Enables Gemini (server-side secret) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Gemini model ID |
| `OPENAI_API_KEY` | — | Enables OpenAI API (billed separately from ChatGPT) |
| `OPENAI_MODEL` | `gpt-6.2-sol` | OpenAI model ID |
| `DEFAULT_LLM_PROVIDER` | `gemini` | Preferred default if configured |
| `CORS_ORIGINS` | localhost:5173 | Comma-separated exact origins |
| `LLM_TIMEOUT_SECONDS` / `LLM_MAX_RETRIES` | `20` / `1` | Provider timeout, bounded retry |
| `RATE_LIMIT_PER_MINUTE` / `_PER_DAY` | `10` / `100` | Per-IP limits on AI endpoints |
| `LIVE_REQUESTS_PER_DAY` | `300` | Deployment-wide cap on live AI requests per rolling 24 h |
| `WORKSPACE_SIGNING_SECRET` | — | HMAC key (32+ chars) that signs evidence provenance; set in production |
| `TRUSTED_PROXY_HOPS` | `0` | Reverse proxies in front (Render: 1) |

The only frontend variable is `VITE_API_BASE_URL`. **Never** put API keys in frontend variables.
Model IDs are defaults from the build kit — verify access on your account before deploying.

## Quality checks (same commands as CI)

```bash
# backend/
ruff check . && ruff format --check . && mypy app && pytest
# frontend/
npm ci && npm run lint && npm run typecheck && npm test && npm run build
```

Tests never need real API keys: providers are mocked. See [docs/TESTING.md](docs/TESTING.md).
After a deploy, `python scripts/smoke_check.py --frontend <url> --api <url>` checks headers,
CORS, provenance and forged-fact refusal using only the free sample.

## Documentation

| File | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layers, folders, data flow, decisions |
| [docs/RULES.md](docs/RULES.md) | Evidence, classification, readiness, questions, scope delta |
| [docs/API.md](docs/API.md) | Endpoints, payloads, error codes |
| [docs/SECURITY.md](docs/SECURITY.md) | Secrets, privacy, abuse and cost controls |
| [docs/TESTING.md](docs/TESTING.md) | Test layers, coverage map, results |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Render + Vercel steps and smoke tests |
| [docs/SUBMISSION.md](docs/SUBMISSION.md) | Round 2 submission pack (source of the PDF report) |

## Known limitations

- Live Gemini and OpenAI calls verified locally and in production (28 Dec 2026); tests use mocks.
  Model output varies run to run; statuses always rest on verified quotes.
- Rate limits and the daily budget are in-memory (single instance; reset on restart).
  English-only rules and word lists.
- The 12-item checklist is tuned to website and small software project requests; other
  project types have not been tested.
- Free-tier hosting: the API sleeps when idle, so the first request can be slow.
