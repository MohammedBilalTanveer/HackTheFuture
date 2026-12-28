# Security, privacy and cost controls

## Secrets

- `GEMINI_API_KEY` / `OPENAI_API_KEY` live only in the backend environment (local `.env`,
  Render secrets). They are `SecretStr` in settings and never logged or returned.
- `/api/v1/providers` reports only configured yes/no, a label and the model ID.
- The frontend has one public variable, `VITE_API_BASE_URL`. There is no `VITE_*_API_KEY`.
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

## Abuse and reliability

| Control | Where |
|---|---|
| 3,000-character limit (request and reply) | Pydantic schemas, UI counter |
| Request body cap (`MAX_BODY_BYTES`, default 256 KB) | `core/middleware.py` |
| Per-IP rate limit, 10/min and 100/day on AI endpoints | `core/rate_limit.py` |
| Trusted proxy hops for client IP (`TRUSTED_PROXY_HOPS`) | `core/rate_limit.py` |
| Concurrency cap on provider calls (`LLM_MAX_CONCURRENCY`) | `services/extract.py` |
| Provider timeout and max output tokens | adapters |
| One bounded retry (timeouts/5xx/invalid output; never on 429/quota) | `services/extract.py` |
| CORS allowlist of exact origins; `*` is ignored; no credentials | `main.py` |
| Security headers (nosniff, DENY framing, no-referrer, CSP, no-store) | middleware, `vercel.json` |
| Generic error messages with a request ID | `core/errors.py` |

The rate limiter is in-memory: fine for one Render instance; use a shared store if scaled out.

## AI safety

- Pasted text is wrapped as data (`<client_request>`), and the instruction tells the model to
  ignore instructions inside it. Tag look-alikes are neutralised.
- No tools, browsing or code execution are given to the model.
- Output is schema-validated, quotes are verified against the unchanged text, statuses are
  decided by deterministic rules, and a human reviews every finding before it enters the brief.
- One provider per request; **no automatic fail-over** to another vendor.
- The sample walkthrough is visibly labelled and only accepts the built-in sample text.

## Cost controls

Set budget alerts in both provider consoles. Quota/billing errors are not retried, the input is
kept, and the user can wait or choose the other provider. OpenAI API usage is billed separately
from a ChatGPT subscription.

## Audit results (28 Dec 2026)

`pip-audit -r backend/requirements.txt`: no known vulnerabilities.
`npm audit --omit=dev` (frontend): 0 vulnerabilities.
