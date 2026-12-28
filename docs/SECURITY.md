# Security, privacy and cost controls

## Secrets

- `GEMINI_API_KEY` / `OPENAI_API_KEY` live only in the backend environment (local `.env`,
  Render secrets). They are `SecretStr` in settings and never logged or returned.
- `/api/v1/providers` reports only configured yes/no, a label and the model ID.
- The frontend has one public variable, `VITE_API_BASE_URL`. There is no `VITE_*_API_KEY`.
- `WORKSPACE_SIGNING_SECRET` (backend only, 32+ characters) signs evidence provenance. It is
  `SecretStr`, never logged or returned; Render generates it from `render.yaml`.
- `.env` files are git-ignored; only `.env.example` with empty values is committed.
- Request schemas forbid extra fields, so a browser cannot send a key, model name, base URL or
  prompt override.

## Data handling

- The UI tells users, before analysis, that text goes to the provider they select and asks them
  to remove confidential or personal details.
- No database and no server-side history. Draft state is kept in `sessionStorage` for the
  current tab; **New analysis** clears it.
- Logs contain request ID, method, path, status, duration and error category only — never
  request text, quotes, prompts or provider bodies.
- OpenAI calls set `store=False`. Provider retention/training terms must still be reviewed
  before real client text is used; BriefReady makes no zero-retention claim.

## Workspace integrity (browser-held state is untrusted)

| Threat | Control | Where |
|---|---|---|
| Forged "confirmed" finding with no quote/offsets | Client evidence is all-or-nothing: quote + both offsets must match that exact document | `services/integrity.py` |
| Changed status, source, document, item mapping, quote, offsets, reason or evidence flag | Per-finding HMAC provenance token; any mismatch → Needs review | `services/provenance.py` |
| Token replayed onto another finding or document | Token binds the finding id and a SHA-256 digest of the document text | `services/provenance.py` |
| Edited text claiming more than the client said | Text is signed separately; changed text must be supported by the signed quote (numbers, months, weekdays exact) or it becomes the user's note | `services/integrity.py`, `services/evidence.py` |
| User note promoted to client fact | User-origin findings are at most Unclear and never facts or boundaries | `services/integrity.py`, `services/brief.py` |
| Duplicate ids double-counting a fact | Duplicates dropped on recalculation | `services/integrity.py` |
| Tampered Scope Delta proposal (label, targets, alternatives, new finding) | Server recomputes proposals from verified reply findings and applies its own copy; mismatch → 409 | `services/scope_apply.py` |

Review state, notes, N/A choices, answered questions and dismissed spans stay unsigned: they are
the user's own decisions. The token proves the server created the finding from that text; it
does not prove a client said it, because the user pastes the text.

## Abuse and reliability

| Control | Where |
|---|---|
| 3,000-character limit (request and reply) | Pydantic schemas, UI counter |
| Request body cap (`MAX_BODY_BYTES`, default 256 KB) | `core/middleware.py` |
| Per-IP rate limit, 10/min and 100/day on AI endpoints | `core/rate_limit.py` |
| Deployment-wide cap on live AI requests, 300 per rolling 24 h; fails closed with 503 (`LIVE_REQUESTS_PER_DAY`) | `core/rate_limit.py` |
| Trusted proxy hops for client IP (`TRUSTED_PROXY_HOPS`) | `core/rate_limit.py` |
| Concurrency cap on provider calls (`LLM_MAX_CONCURRENCY`) | `services/extract.py` |
| Provider timeout and max output tokens | adapters |
| One bounded retry (timeouts/5xx/invalid output; never on 429/quota) | `services/extract.py` |
| CORS allowlist of exact origins; `*` is ignored; no credentials | `main.py` |
| API headers: `default-src 'none'; frame-ancestors 'none'` CSP, `Cache-Control: no-store` (responses hold client text), nosniff, DENY framing, no-referrer, Permissions-Policy | `core/middleware.py` |
| Frontend headers: CSP (`self` only for scripts, styles, fonts, images (+ `data:`); `connect-src` = self + the Render API; no objects, base, forms or framing), COOP, nosniff, DENY framing, no-referrer, Permissions-Policy. Static assets keep Vercel's normal caching | `frontend/vercel.json` |
| Generic error messages with a request ID | `core/errors.py` |

The rate limiter and daily budget are in-memory: fine for one Render instance, but they reset
on restart, and several instances would each keep their own counts (use a shared store if
scaled out). Rotating client IPs weakens the per-IP limit; the deployment-wide budget is the
backstop. One live request can make up to two provider calls (one bounded retry).

## AI safety

- Pasted text is wrapped as data (`<client_request>`), and the instruction tells the model to
  ignore instructions inside it. Tag look-alikes are neutralised.
- No tools, browsing or code execution are given to the model.
- Output is schema-validated, quotes are verified against the unchanged text, statuses are
  decided by deterministic rules, and a human reviews every finding before it enters the brief.
- One provider per request; **no automatic fail-over** to another vendor.
- The sample walkthrough is visibly labelled and only accepts the built-in sample text.

## Cost controls

`LIVE_REQUESTS_PER_DAY` is the app's own hard ceiling on live requests. Also set budget alerts
in both provider consoles; alerts notify but do not stop spending unless the provider enforces
a limit. Quota/billing errors are not retried, the input is kept, and the user can wait or
choose the other provider. OpenAI API usage is billed separately from a ChatGPT subscription.

## Audit results

Re-run 28 Dec 2026 after the integrity hardening (first run also 28 Dec 2026):
`pip-audit -r backend/requirements.txt`: no known vulnerabilities.
`npm audit --omit=dev` (frontend): 0 vulnerabilities.
Both now also run in CI (`audit` job) on every push to `main`.
