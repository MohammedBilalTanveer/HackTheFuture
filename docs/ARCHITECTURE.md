# Architecture

## Runtime

```text
Browser (React state + sessionStorage for this tab; routes /, /ripple, /history, /share, /review)
  │  analyse · recalculate · compare · compare/apply · versions/diff · profiles · projects/import
  │  workspaces/* (owner Bearer token) · review/* (invite Bearer token)
  ▼
FastAPI
  middleware: request ID · body-size cap · security headers · CORS allowlist
  deps: per-IP rate limit + daily live budget (AI; durable in the database when present) · collaboration limit · provider registry
  background: hourly retention pass (expired shared workspaces, old usage counters)
  ├── providers/     SDK calls only → shared CandidateExtraction schema
  ├── services/      deterministic rules (no SDK imports): evidence → readiness → ripple → questions → risks
  ├── repositories/  workspace-scoped SQL (collaboration only)
  └── db/            SQLAlchemy models + Alembic migrations (enabled only when DATABASE_URL is set)
```

The core workflow is stateless. The browser holds the `WorkspaceState` (original text,
replies, findings, review decisions, N/A reasons, answered questions, profile id) and sends it
back for every recalculation, and the server re-verifies everything it receives. Persistence
is used only for client collaboration, and only after the owner chooses to share.

## Analysis pipeline (`services/pipeline.py`)

1. Validate input (1–3,000 chars, provider enum, no extra fields).
2. Call the user-selected provider once (one bounded retry on timeout/5xx/invalid output).
3. `ledger.build_findings` — locate each quote in the unchanged text (normalised match with an
   offset map), pick the correct occurrence for repeated phrases, check support, classify.
   Each finding is sealed with an HMAC provenance token (`provenance.seal`).
4. `ledger.rule_findings` — deterministic Unclear findings for vague style/timing words.
5. `derive()` — shared by analyse, recalculate and compare/apply:
   `integrity.verify` (token + exact span, else Needs review) → `mark_conflicts` →
   `missing_findings` → readiness → **ripple** (curated dependency map, impact scores) →
   **impact-ranked questions** → **risk signals** → checklist → brief → coverage
   (`Not yet classified`) → vague flags → **notices** (`request_check`: mobile app, online shop,
   non-English text that the rules cannot check).

Classification order matters for safety: unknown/unsupported quotes, then exclusions, then
**instruction cues** (embedded prompts), **non-English clauses** and **deadline quotes without a
time** go to Needs review before any rule can confirm them.

## Backend layout (`backend/app/`)

| Path | Responsibility |
|---|---|
| `main.py` | App factory, middleware and router wiring |
| `core/config.py` | Settings from env; secrets as `SecretStr` |
| `core/errors.py` | `AppError`, safe JSON error envelope, status mapping |
| `core/middleware.py`, `core/rate_limit.py`, `core/durable_budget.py` | Request ID, body cap, headers; per-IP limiter; in-memory or database-backed AI budget (fails closed) |
| `domain/checklist.py`, `domain/question_templates.py` | Fixed, versioned checklist (`web-v1`); team-written question templates and priority order |
| `domain/profiles.py`, `domain/ripple_web_v1.py` | Profile registry (only `web-v1` supported); curated activities and dependency edges |
| `domain/lexicon.py`, `domain/vague_terms.py`, `domain/aliases.py` | Negation/condition/removal cues; vague terms by field; word aliases |
| `schemas/` | Candidate (model output), Finding/WorkspaceState, outputs, HTTP contracts |
| `providers/` | `gemini_adapter`, `openai_adapter`, `sample`, `registry`, shared `prompt` |
| `services/` | `text`, `evidence`, `classify`, `vague`, `ledger`, `provenance`, `integrity` (re-verification), `conflicts`, `coverage`, `readiness`, `ripple` + `ripple_scoring`, `questions`, `risks`, `brief`, `scope_delta`, `scope_apply`, `versions` (summary + diff), `collaboration` (tokens, authorisation, versions), `collab_views` (read models), `client_review` (client projection, replies), `passcode` (scrypt), `retention`, `request_check`, `extract`, `pipeline` |
| `db/`, `repositories/collab/` (workspaces, invitations), `repositories/usage.py` | Models, session, migrations (`0001`, `0002`); every query scoped by workspace; atomic usage-counter upsert |
| `api/routes/` | `health`, `analysis`, `compare`, `intel` (profiles, version diff), `projects` (import), `workspaces` and `workspace_versions` (owner), `review` (invited client) |
| `backend/evaluation/` | Benchmark: gold dataset, sources (oracle, provider, API, replay), `matching` (finding ↔ gold by quote position), metrics, summary, reports (not imported by the app) |

## Frontend layout (`frontend/src/`)

| Path | Responsibility |
|---|---|
| `lib/api.ts`, `lib/http.ts` | The only API client (endpoints; ids encoded in paths) and its fetch wrapper (timeouts, cancel, typed errors) |
| `lib/format.ts`, `lib/clipboard.ts`, `lib/session.ts`, `lib/guards.ts` | Copy text, clipboard fallback, tab storage; shape checks for saved data and files |
| `lib/router.ts` | Tiny history-API router (`useRoute`, `navigate`, fragment reading) |
| `lib/projectFile.ts`, `features/useProjectImport.ts` | Versioned project file (build, parse, limits); server re-verification on import |
| `features/useWorkspace.ts` | Input, analysis, recalculation, undo, restore, reset |
| `features/reviewActions.ts` | Pure state transitions for review actions |
| `features/useCompare.ts`, `useProviders.ts` | Scope Delta flow; provider status |
| `features/useHistory.ts`, `useShare.ts`, `useProjectActions.ts`, `useClientReview.ts` | Tab version history; owner collaboration state; save/restore/import; the invited client's data |
| `design-system/` | Icon, ProgressRing/Meter, Dialog, EmptyState, Stat, Toast, PageHeader |
| `pages/` | `StartPage`, `RipplePage`, `HistoryPage`, `SharePage`, `ReviewPage` (all but Start lazy-loaded; `lazyPages.ts` also lazy-loads the analysis workspace and prefetches it when an analysis starts) |
| `components/` | `common` includes the app-wide `ErrorBoundary`; `layout` (shell, workspace, summary), `request`, `findings`, `readiness`, `output`, `compare`, `ripple` (2D map, table, lazy 3D split into layout, nodes and controls), `history`, `share`, `common` |
| `index.css`, `styles/` | Tokens and base; component styles in cascade order (surfaces, scroll, controls) and accessibility modes |
| `types/api.ts`, `outputs.ts`, `intel.ts`, `collab.ts` | Typed mirror of backend contracts |

## Key decisions

- **Model proposes, rules decide.** Providers return candidates; statuses, Missing items,
  readiness and questions are deterministic and testable.
- **One provider per request, no fail-over** — client text is never sent to a second vendor
  without the user choosing it.
- **Stateless server, signed provenance.** The workspace lives in the browser, so each
  server-created finding carries an HMAC token over its immutable evidence
  (`services/provenance.py`). Recalculation checks the token and the exact span, re-checks
  edits against the signed quote and user-origin rules, so a tampered browser state cannot
  create Confirmed findings. Review state stays unsigned so the user can change it freely.
- **Scope Delta apply recomputes.** The server re-derives proposals from verified reply
  findings and applies its own copy; the browser's proposal list is only a selection.
- **Dependencies are curated, not generated.** The Ripple, question ranking and risk signals
  come from a reviewed map and fixed weights, so the same state always gives the same answer.
- **Collaboration = capability links + small persistence.** Accounts and email would add
  personal data and cost; hashed, expiring, revocable tokens with an audit log are the
  smallest design that is still safe. See implementation/CLIENT_COLLABORATION.md.
- **Sample texts served by the API** (`/providers`) so the frontend and fixtures never drift.
- File size: every source, style, test and script file is at most 150 lines (checked on
  29 Dec 2026; the largest is 150). Modules were split by responsibility, not cut mid-function.
