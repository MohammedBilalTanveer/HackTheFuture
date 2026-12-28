# Architecture

## Runtime

```text
Browser (React state + sessionStorage for this tab only)
  │  GET /api/v1/providers · POST /api/v1/analyse · /recalculate · /compare · /compare/apply
  ▼
FastAPI
  middleware: request ID · body-size cap · security headers · CORS allowlist
  deps: per-IP rate limit (AI endpoints) · provider registry (one provider per call)
  ├── providers/   SDK calls only → shared CandidateExtraction schema
  └── services/    deterministic rules (no SDK imports)
```

No database and no server-side copy of request text. The browser holds the `WorkspaceState`
(original text, replies, findings, review decisions, N/A reasons, answered questions) and sends
it back for every recalculation. The server re-verifies everything it receives.

## Analysis pipeline (`services/pipeline.py`)

1. Validate input (1–3,000 chars, provider enum, no extra fields).
2. Call the user-selected provider once (one bounded retry on timeout/5xx/invalid output).
3. `ledger.build_findings` — locate each quote in the unchanged text (normalised match with an
   offset map), pick the correct occurrence for repeated phrases, check support, classify.
4. `ledger.rule_findings` — deterministic Unclear findings for vague style/timing words.
5. `derive()` — shared by analyse, recalculate and compare/apply:
   `integrity.verify` → `mark_conflicts` → `missing_findings` → readiness → questions →
   checklist → brief → coverage (`Not yet classified`) → vague flags.

## Backend layout (`backend/app/`)

| Path | Responsibility |
|---|---|
| `main.py` | App factory, middleware and router wiring |
| `core/config.py` | Settings from env; secrets as `SecretStr` |
| `core/errors.py` | `AppError`, safe JSON error envelope, status mapping |
| `core/middleware.py`, `core/rate_limit.py` | Request ID, body cap, headers; per-IP limiter |
| `domain/checklist.py` | Fixed, versioned checklist (`web-v1`), priorities |
| `domain/lexicon.py`, `domain/aliases.py` | Vague terms, negation/condition/removal cues; word aliases |
| `schemas/` | Candidate (model output), Finding/WorkspaceState, outputs, HTTP contracts |
| `providers/` | `gemini_adapter`, `openai_adapter`, `sample`, `registry`, shared `prompt` |
| `services/` | `text`, `evidence`, `classify`, `vague`, `ledger`, `integrity`, `coverage`, `readiness`, `questions`, `brief`, `scope_delta`, `scope_apply`, `extract`, `pipeline` |
| `api/routes/` | `health`, `analysis` (providers/analyse/recalculate), `compare` |

## Frontend layout (`frontend/src/`)

| Path | Responsibility |
|---|---|
| `lib/api.ts` | The only API client (timeouts, cancel, typed errors) |
| `lib/format.ts`, `lib/clipboard.ts`, `lib/session.ts` | Copy text, clipboard fallback, tab storage |
| `features/useWorkspace.ts` | Input, analysis, recalculation, undo, reset |
| `features/reviewActions.ts` | Pure state transitions for review actions |
| `features/useCompare.ts`, `useProviders.ts` | Scope Delta flow; provider status |
| `components/` | `layout`, `request`, `findings`, `readiness`, `output`, `compare`, `common` |
| `types/api.ts` | Typed mirror of backend contracts |

## Key decisions

- **Model proposes, rules decide.** Providers return candidates; statuses, Missing items,
  readiness and questions are deterministic and testable.
- **One provider per request, no fail-over** — client text is never sent to a second vendor
  without the user choosing it.
- **Stateless server.** Recalculation re-verifies offsets, item IDs and user-origin rules,
  so a tampered browser state cannot create Confirmed findings.
- **Sample texts served by the API** (`/providers`) so the frontend and fixtures never drift.
- File-size guideline: ~100–150 lines. Exceptions: `domain/lexicon.py` and `types/api.ts` are
  data/type listings that would lose cohesion if split.
