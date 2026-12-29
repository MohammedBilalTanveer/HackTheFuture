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
- By default nothing is stored on the server. Draft state and version history live in
  `sessionStorage` for the current tab; **New analysis** clears it.
- **Only when the owner chooses to share** (and `DATABASE_URL` is configured) is the workspace
  stored on the server: request text, replies, findings and client responses, for at most
  `WORKSPACE_RETENTION_DAYS` (30). The share page says this before anything is stored, and
  the owner can delete everything immediately. No names, emails or accounts are collected.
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

## Client collaboration

| Threat | Control | Where / test |
|---|---|---|
| Guessing a workspace or invitation | 256-bit random tokens (`secrets.token_urlsafe(32)`); workspace ids are UUID4 and useless without the owner token | `services/collaboration.py` |
| Database leak exposes working links | Only SHA-256 hashes of tokens are stored; plaintext shown once | `test_tokens_are_stored_only_as_hashes` |
| Token leaks via logs, referrers or history | Tokens travel in `Authorization: Bearer`; links carry them in the URL fragment (never sent to servers), which the app strips from the address bar; `Referrer-Policy: no-referrer`; logs hold method/path/status only | `useShare.ts`, `ReviewPage.tsx`, E2E |
| Cross-project access | Every query is scoped by workspace id; owner lookup needs id **and** token hash; an invite resolves to one workspace | `test_owner_access_requires_the_matching_token`, E2E (invite token refused on owner API) |
| Enumeration | Every owner failure returns the same 404 | `owner_workspace` |
| Client exceeding their role | Separate token prefixes and dependencies; client endpoints are read-only plus responses; the client view omits user notes (the client brief is re-rendered without the owner's notes section), Needs review findings, provenance and provider details | `test_client_review_is_least_privilege`, `test_owner_notes_never_reach_the_client` |
| Client silently changing the brief | Responses never edit findings. Owner acceptance only records intent; changes go through server-recomputed, consent-gated Scope Delta | `test_owner_resolution_and_deletion_cascade`, E2E |
| Stale or forwarded links | Expiry (1–30 days, capped by workspace expiry), instant revocation (410), last-opened time, audit log | `test_revocation_and_expiry`, `test_invitation_never_outlives_workspace` |
| Tampered stored state | Every stored version is re-derived on read, so provenance and spans are re-checked | `test_saved_versions_are_reverified` |
| History rewriting | Versions are append-only; restore copies forward; audit events are insert-only | `test_versions_restore_and_diff_never_rewrite_history` |
| Spam and storage abuse | Per-IP collaboration limit (60/min, 2000/day); response body ≤ 1,000 chars; ≤ 200 responses and ≤ 100 saved versions per workspace (429 `version_limit`); 256 KB body cap | `test_collaboration_rate_limit`, `test_saved_versions_are_capped` |
| Data kept too long | 30-day retention, purge at startup and on share; owner delete cascades | `test_expired_workspaces_are_hidden_and_purged` |
| Silent ephemeral storage | Without `DATABASE_URL` the endpoints return 503 `collaboration_unavailable`; there is no in-memory fallback | `test_disabled_without_database` |
| Production started without a signing key | `APP_ENV=production` refuses to start without `WORKSPACE_SIGNING_SECRET` | `test_production_requires_signing_secret` |

Residual risks: anyone holding a link has its rights until it expires or is revoked; there is
no client identity proof; the collaboration rate limiter is per instance. The response cap is
checked before insert without a row lock, so parallel posts can overshoot 200 by a few (bounded by
the rate limit). Render's free
PostgreSQL expires after a fixed period, so production collaboration needs a paid or
external database for long-term use.

## Abuse and reliability

| Control | Where |
|---|---|
| 3,000-character limit (request and reply) | Pydantic schemas, UI counter |
| Request body cap (`MAX_BODY_BYTES`, default 256 KB). Checked on `Content-Length` and also counted as bytes arrive, so a chunked upload is stopped at the cap instead of being buffered whole | `core/middleware.py` (`BodyLimit`) |
| Per-IP rate limit, 10/min and 100/day on AI endpoints | `core/rate_limit.py` |
| Per-IP limit on the AI-free but CPU-bound endpoints (`/recalculate`, `/compare/apply`, `/versions/diff`): 120/min, 5000/day (`COMPUTE_RATE_PER_MINUTE`, `COMPUTE_RATE_PER_DAY`) | `api/deps.py` |
| Limiter memory is bounded: addresses idle for a day are swept; window counts use binary search | `core/rate_limit.py` |
| Deployment-wide cap on live AI requests, 300 per rolling 24 h; fails closed with 503 (`LIVE_REQUESTS_PER_DAY`) | `core/rate_limit.py` |
| Trusted proxy hops for client IP (`TRUSTED_PROXY_HOPS`). If `X-Forwarded-For` has fewer entries than trusted hops, the connecting peer is used, never the client-controlled left-most entry | `core/rate_limit.py` |
| Concurrency cap on provider calls (`LLM_MAX_CONCURRENCY`) | `services/extract.py` |
| Provider timeout and max output tokens | adapters |
| One bounded retry (timeouts/5xx/invalid output; never on 429/quota) | `services/extract.py` |
| CORS allowlist of exact origins; `*` is ignored; no cookies (`Authorization` header allowed for collaboration only) | `main.py` |
| API headers: `default-src 'none'; frame-ancestors 'none'` CSP, `Cache-Control: no-store` (responses hold client text), nosniff, DENY framing, no-referrer, Permissions-Policy | `core/middleware.py` |
| Frontend headers: CSP (`self` only for scripts, styles, fonts, images (+ `data:`); `connect-src` = self + the Render API; no objects, base, forms or framing), COOP, nosniff, DENY framing, no-referrer, Permissions-Policy. Static assets keep Vercel's normal caching | `frontend/vercel.json` |
| Generic error messages with a request ID. Unexpected errors are caught inside the request guard, so a 500 still carries the security headers, CORS headers and the log line | `core/errors.py`, `core/middleware.py` |
| Provenance tokens are compared as bytes, so a malformed (non-ASCII) token is rejected as invalid instead of crashing the request | `services/provenance.py` |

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

Re-run 29 Dec 2026 after the upgrade (SQLAlchemy, Alembic, psycopg, three.js, React Three Fiber
added). Earlier runs on 28 Dec 2026 were also clean:
`pip-audit -r backend/requirements.txt`: no known vulnerabilities.
`npm audit` (frontend, all dependencies including dev): 0 vulnerabilities.
Both now also run in CI (`audit` job) on every push to `main`.
