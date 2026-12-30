# BriefReady

**Evidence-backed project decision intelligence and client collaboration.** Paste one vague
client request. BriefReady shows what the client actually agreed, what is unclear or missing,
how each open decision ripples into delivery, and which question to ask first. Your client
can then answer and approve changes through a secure review link. Nothing becomes a confirmed
requirement without a verified quote and your consent.

**Team:** Gryffindors · **Round:** HackTheFuture Round 2 — The Build

- **Live app: https://hack-the-future-alpha.vercel.app** (no login; the API on Render's free tier may take ~30–60 s to wake)
- API health: https://hackthefuture-ds6l.onrender.com/health/ready
- Repository: https://github.com/MohammedBilalTanveer/HackTheFuture (branch `main`)
- Round 2 report (PDF): [docs/BriefReady_Round2_Report.pdf](docs/BriefReady_Round2_Report.pdf)

![BriefReady analysis workspace after a live Gemini analysis: readiness summary, the unchanged request with every quote highlighted, and filterable findings with verified evidence; two statements the quotes do not support are held under Needs review instead of being confirmed](docs/images/workspace.jpg)

*Screenshots: a live Gemini analysis of the built-in bakery request, taken on 29 Dec 2026. AI output varies a little between runs; the rules that check it do not.*

## What it does

1. **Analyse** one request (up to 3,000 characters) with Gemini or OpenAI, whichever you
   choose. The model only proposes statements and exact quotes; deterministic rules decide
   Confirmed / Unclear / Missing / Exclusion / Needs review.
2. **Review** findings beside the unchanged original. Every quote is highlighted, and each
   finding can be accepted, edited or rejected. Readiness (a completeness measure, not AI
   confidence) recalculates instantly with no AI call.
3. **Decision Ripple:** a curated dependency map shows which open decisions block the
   estimate, milestones, testing or launch, and why. It comes as a 2D map, a table, and an
   optional 3D view.
4. **Ask the right questions:** up to six client questions ranked by impact, each with the
   reasons it ranks where it does. Rule-based risk signals flag unconfirmed deadlines,
   missing acceptance criteria and unclear responsibilities.
5. **Compare a client reply:** each proposed change is applied only if you accept it, and the
   whole set can be undone. Omission is never treated as removal.
6. **Collaborate:** share a read-only review link that expires and can be revoked. The client
   answers questions, approves or questions requirements, and adds details. Their words come
   back to you through the same consent-gated Compare step.
7. **Version history:** every analysis and accepted change is snapshotted. You can compare
   any two versions (decisions resolved, blockers cleared, scope added or removed) and
   restore safely. **Export** a project file and **import** it later; the server re-checks
   every finding's evidence on import.
8. **Measured accuracy:** a 38-case hand-labelled benchmark scores Gemini and OpenAI
   separately, counting false confirmations first ([docs/evaluation](docs/evaluation/README.md)).

![Decision Ripple 3D view of the same live analysis, with camera buttons: the open launch deadline blocks the milestone plan and launch readiness, and may delay resource allocation and test planning](docs/images/ripple-3d.jpg)

![BriefReady start screen: the headline and guarantees beside the request form, with the AI provider choice, the privacy notice and the Analyse request button](docs/images/start.jpg)

Full feature status: [docs/FEATURES.md](docs/FEATURES.md).

**Try it in 2 minutes:** Load sample request → Analyse request (or Run sample walkthrough when no
AI key is set) → Accept all verified →
open **Decision Ripple** → back to **Compare reply** → Use sample reply → Compare → accept one
change → Apply → see the Ripple update → Undo.

## Architecture

```text
React 19 + TypeScript + Vite + Tailwind 4 (frontend/, Vercel)   three.js only in a lazy chunk
        │  HTTPS: provider name + text; Bearer capability tokens for sharing; never API keys
        ▼
FastAPI + Pydantic 2 (backend/, Render)
        ├── Gemini / OpenAI adapters (one provider per request, no fail-over)
        ├── evidence ledger · HMAC provenance · classification · coverage
        ├── readiness · Decision Ripple · impact-ranked questions · risk signals
        ├── consent-gated Scope Delta · version diff
        └── collaboration (optional): SQLAlchemy + Alembic → PostgreSQL (SQLite locally)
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
# optional client sharing: set DATABASE_URL=sqlite:///./briefready.db in .env (migrations run on start)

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
| `LIVE_REQUESTS_PER_DAY` | `300` | Deployment-wide cap on live AI requests per day (durable and shared when `DATABASE_URL` is set) |
| `WORKSPACE_SIGNING_SECRET` | — | HMAC key (32+ chars) that signs evidence provenance; set in production |
| `TRUSTED_PROXY_HOPS` | `0` | Reverse proxies in front (Render: 1) |
| `APP_ENV` | `development` | `production` refuses to start without `WORKSPACE_SIGNING_SECRET` |
| `DATABASE_URL` | — | Enables client collaboration (PostgreSQL in production, SQLite locally) |
| `WORKSPACE_RETENTION_DAYS` / `INVITE_MAX_DAYS` | `30` / `30` | Shared-workspace retention; longest invitation |
| `COLLAB_RATE_PER_MINUTE` / `_PER_DAY` | `60` / `2000` | Per-IP limits on collaboration endpoints |
| `RETENTION_INTERVAL_MINUTES` | `60` | How often expired shared workspaces are deleted (0 = off) |

The only frontend variable is `VITE_API_BASE_URL`. **Never** put API keys in frontend variables.
Model IDs are defaults from the build kit — verify access on your account before deploying.

## Quality checks (same commands as CI)

```bash
# backend/
ruff check . && ruff format --check . && mypy app evaluation && pytest
# frontend/
npm ci && npm run lint && npm run typecheck && npm test && npm run build
npm run test:e2e   # Playwright + axe against the real API (sample provider, no keys)
```

**Current results:** 263 backend, 61 frontend and 22 browser tests pass, and the 30
collaboration tests also pass on PostgreSQL. axe finds no serious or critical issues, and both
audits are clean. Tests never need real API keys.
See [docs/TESTING.md](docs/TESTING.md).
After a deploy, `python scripts/smoke_check.py --frontend <url> --api <url>` checks headers,
CORS, provenance and forged-fact refusal using only the free sample.

## Documentation

| File | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layers, folders, data flow, decisions |
| [docs/RULES.md](docs/RULES.md) | Evidence, classification, readiness, questions, scope delta |
| [docs/API.md](docs/API.md) | Endpoints, payloads, error codes |
| [docs/FEATURES.md](docs/FEATURES.md) | Every feature, its status and where it is tested |
| [docs/SECURITY.md](docs/SECURITY.md) | Threat model: secrets, integrity, collaboration, abuse, cost |
| [docs/TESTING.md](docs/TESTING.md) | Test layers, coverage map, results |
| [docs/ACCESSIBILITY.md](docs/ACCESSIBILITY.md) | WCAG 2.2 AA criteria tested and not yet verified |
| [docs/PERFORMANCE.md](docs/PERFORMANCE.md) | Measured bundle sizes and latencies |
| [docs/evaluation/](docs/evaluation/README.md) | AI accuracy benchmark: method, results, limits |
| [docs/DEMO.md](docs/DEMO.md) | 2–3 minute judge walkthrough, texts, fallbacks |
| [docs/USER_VALIDATION.md](docs/USER_VALIDATION.md) | User test protocol (sessions pending) |
| [docs/implementation/](docs/implementation/) | Decision Ripple, collaboration, export/import, database operations, profiles, languages, production checklist, audits |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Render + Vercel steps and smoke tests |
| [docs/SUBMISSION.md](docs/SUBMISSION.md) | Round 2 submission pack (source of the PDF report) |

## Known limitations

- Live Gemini and OpenAI analysis was verified on 29 Dec 2026 with the upgraded pipeline.
  Model output varies from run to run, but statuses always rest on verified quotes.
- The AI budget and per-IP AI limits are durable when a database is set; the other per-minute
  limits are per instance. Rules and word lists are English only: other-language text is sent
  to Needs review with a notice.
- The benchmark labels have not had an independent human review, and the rule-replay results
  are in-sample (see docs/evaluation). No user tests with freelancers have been run yet.
- Only the `web-v1` checklist profile (websites and small web apps) is supported. The
  profile framework exists, but no other project type is claimed.
- Collaboration needs `DATABASE_URL`. It is enabled on the deployed demo (Render's free
  PostgreSQL, which expires; sharing then switches off until a new database is set).
  Without the optional passcode, anyone holding a link can use it until it expires or is
  revoked; a passcode proves a shared secret, not identity.
- Accessibility is tested automatically in a real browser. A screen-reader audit by a user
  has not been done (see docs/ACCESSIBILITY.md).
- Free-tier hosting: the API sleeps when idle, so the first visit can take 30–60 s. The app shows
  a "server is waking up" screen and continues by itself instead of showing an error, and a
  scheduled workflow pings the API every 10 minutes to keep it awake (best effort; a paid
  instance is the complete fix). The page's HTML also carries a short summary for tools that do
  not run JavaScript.
