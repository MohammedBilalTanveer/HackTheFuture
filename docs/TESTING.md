# Testing

All automated tests are deterministic and need **no API keys or network**: provider SDK clients
are replaced with fakes, and the frontend talks to a mocked `fetch`.

## Commands (identical in CI — `.github/workflows/ci.yml`)

```bash
cd backend  && ruff check . && ruff format --check . && mypy app && pytest
cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build
cd frontend && npm run test:e2e      # Playwright: starts the real API (sample provider, SQLite) + a production build
```

CI jobs: `backend` (also re-runs the collaboration tests on **PostgreSQL 17**), `frontend`,
`e2e` (Playwright Chromium + axe) and `audit` (pip-audit, npm audit).

## Backend — 188 tests (`backend/tests/`)

| File | Tests | Covers |
|---|---|---|
| `unit/test_evidence.py` | 9 | Exact offsets, Unicode/whitespace normalisation, repeated-phrase occurrence choice, quote not found, unsupported quote, alias/stem support, dates/weekdays must match exactly, tampered offsets |
| `unit/test_integrity.py` | 34 | Forged/partial/mismatched evidence, unknown document, token bound to document text, remapped item, changed reason, missing/forged/replayed tokens, Unclear → Confirmed, user → client, duplicate ids, supported/unsupported edits, another deployment's key, signing-secret validation |
| `unit/test_classify.py` | 14 | Exclusions, negation, conditional wording, questions, deadlines, payment conflicts, vague terms, wrong field/item |
| `unit/test_readiness.py` | 10 | Counts, scores, unreviewed = Partial, user-origin Partial + blocker, N/A rules, exclusions, rejection reopens |
| `unit/test_questions_brief.py` | 8 | Max six, combined pairs, quote insertion, answered closes, confirmed-only brief, "To be confirmed" |
| `unit/test_coverage.py` | 6 | Not yet classified spans, dismiss, rule-based vague findings |
| `unit/test_scope_delta.py` | 24 | Omission ≠ removal, removal needs acceptance, conflicts, and every apply-time tampering case |
| `unit/test_ripple.py` | 9 | Curated map validity (bipartite, every item mapped, explained edges); missing deadline blocks milestones and launch; resolving clears downstream effects; awaiting review vs needs client input; conflicts raise impact; impact-ranked questions with reasons; rule-based risk signals; **Hypothesis property test** over random finding mixes |
| `unit/test_rate_limit.py` | 2 | Per-address windows; deployment-wide budget fails closed |
| `unit/test_providers.py` | 20 | Gemini/OpenAI parsing and every failure mode; retry once, never on 429 |
| `integration/test_api.py` | 22 | Contracts, validation, limits, CORS, headers, sample restrictions, forged facts, tampered apply |
| `integration/test_intel_api.py` | 8 | Ripple/risks/profile in every response; Ripple updates after accepting; only `web-v1` listed; unsupported profile → 422; version diff (resolved decisions, scope) and re-verification of both sides; health reports signing and collaboration; production refuses to start without a signing secret |
| `integration/test_collaboration.py` | 13 | Disabled without a database; tokens stored only as hashes; owner token must match the workspace (no cross-project access); client view is least-privilege; responses validated and scoped; revocation and expiry (401/410); invitations never outlive the workspace; versions/restore/diff never rewrite history; stored versions re-verified; owner resolution and cascade delete; expired workspaces hidden and purged; collaboration rate limit; CORS allows `Authorization` |

`test_collaboration.py` runs on SQLite by default, and on PostgreSQL when `TEST_DATABASE_URL`
is set (CI does both). Alembic migrations run in every case.

## Frontend — 40 unit/integration tests (`frontend/src/test/`)

| File | Covers |
|---|---|
| `App.test.tsx` | Start screen, counter, validation, provider error, findings, quote highlighting, accept-all → brief, reject, copy, keyboard tabs, compare → apply one → undo |
| `features.test.tsx` | Ripple: highest-impact decision explained, keyboard list selection, filters, table equivalence, WebGL fallback, recalculation without an AI call; question reasons and readiness explanation; history save/compare (server diff) and confirmed restore; sharing unavailable state, workspace creation with Bearer owner token, one-time invite link, "Bring into Compare"; client review reads the key from the fragment and removes it, sends answers with the invite token, requires a comment for change requests, explains withdrawn links |
| `units.test.ts` | Pure review actions, user-origin labelling, copy text |
| `a11y.test.tsx` | axe-core in jsdom (contrast is checked in the browser suite) |

Fixtures in `src/test/fixtures/` come from the real backend (`scripts/make_fixtures.py`).

## Browser end-to-end — 14 tests (`frontend/e2e/`, Playwright)

Real FastAPI backend (sample provider, empty API keys, throwaway SQLite) + production build.

| Spec | Covers |
|---|---|
| `journey.spec.ts` | Sample → evidence highlight → accept → readiness → brief → checklist → questions → Ripple → compare → accept **one** change → Ripple recalculated (fewer open decisions, before/after card) → undo restores the exact previous state; version compare through the server |
| `collaboration.spec.ts` | Owner shares → one-time invite link → client in a **separate browser context** opens it (fragment removed), answers; invite token refused on owner endpoints; owner sees the answer and brings it into Compare; revocation → client sees "withdrawn"; forged link refused |
| `a11y-responsive.spec.ts` | No horizontal overflow on every view at 320, 375, 768, 1024, 1280 and 1440 px, with page titles; axe on mobile views; keyboard-only flow (skip link, arrow-key tabs, dialog Escape and focus return, visible focus); 3D view under reduced motion, with list selection and the 2D map |

Every journey runs axe (WCAG 2.0–2.2 A/AA, contrast included) and fails on any serious or
critical violation. See ACCESSIBILITY.md.

## Results

Automated checks re-run on 29 Dec 2026 after the upgrade (local Windows 11, Python 3.12,
Node 22, Edge/Chromium). CI uses Ubuntu, Python 3.12, Node 22, Chromium and PostgreSQL 17.

| Check | Result |
|---|---|
| Ruff lint + format, mypy (`app/`) | Passed |
| pytest | **188 passed** (149 before the upgrade) |
| ESLint, `tsc --noEmit` (includes e2e) | Passed |
| Vitest | **40 passed** (19 before) |
| Playwright + axe | **14 passed**, no serious/critical violations |
| Vite production build | Passed (sizes in PERFORMANCE.md) |
| `pip-audit -r requirements.txt`, `npm audit` | No known vulnerabilities |
| Live Gemini, upgraded pipeline (sample request) | **Passed**: 8.0 s, 12 findings, all 12 client quotes verified, Ripple and risks returned |
| Live OpenAI, upgraded pipeline (sample request) | **Passed**: 17.6 s, 14 findings, all 14 client quotes verified, Ripple and risks returned |

Review fixes (29 Dec 2026). An independent code review found the gaps below; each fix has a
test that fails without it:

| Gap | Fix | Test |
|---|---|---|
| The owner's private notes appeared in the brief shown to the invited client | Client brief re-rendered without the notes section | `test_owner_notes_never_reach_the_client` |
| A non-ASCII provenance token caused a 500 | Tokens compared as bytes; non-ASCII → invalid | `test_non_ascii_provenance_is_rejected_not_a_crash` |
| 500 responses had no security or CORS headers | Unexpected errors caught inside the request guard | `test_unexpected_error_keeps_security_and_cors_headers` |
| Chunked uploads were buffered whole before the size check | Bytes counted as they arrive; 413 at the cap | `test_chunked_body_limit_stops_reading_at_the_cap` |
| Unlimited saved versions per shared workspace | Cap of 100 (429 `version_limit`) | `test_saved_versions_are_capped` |
| Rate-limiter memory grew with every new address | Idle addresses swept; binary-search window counts | `test_idle_addresses_are_forgotten` |
| `/recalculate`, `/compare/apply`, `/versions/diff` had no rate limit | Per-IP compute limit | `test_recalculate_is_rate_limited` |
| Spoofable `X-Forwarded-For` fallback | Fall back to the connecting peer | `test_client_ip_never_trusts_the_left_most_forwarded_entry` |
| Client review page called a busy server (429/503/500) an invalid link | Only 401/404/410 mean a bad link; others offer Try again | Vitest `does not call a busy server an invalid link` |
| Keyboard focus dropped to the page after Accept | Focus returns to the same card | Vitest `keeps focus on the same finding card after Accept` |

Second review (29 Dec 2026), after the wake screen. All automated checks were clean (ruff,
mypy, pytest 188, ESLint, tsc, pip-audit and npm audit: 0 known vulnerabilities). A manual read
found three gaps, now fixed:

| Gap | Fix | Test |
|---|---|---|
| A slow AI analysis that timed out (server awake) had its "took too long" error replaced by "server is ready, press Analyse again" | Only a "could not connect" error is cleared after a wake | Vitest `clears a 'cannot reach' analysis error once the server is back` |
| "Server is ready" was announced after the app's "Press Analyse again", so screen readers heard only the first | Wake screen announces first, then notifies the views | same test (failed before the fix) |
| Every GET carried `Content-Type`, forcing a CORS preflight per wake ping and provider-list request | Header sent only with a body | Vitest `sends GET requests without Content-Type`; production build under the real CSP: 0 preflights |

The progress bar now animates `transform` instead of `width` (no layout work per frame); checked
in the production build under the site's CSP.

Server wake screen (29 Dec 2026). `src/test/wake.test.tsx` simulates a sleeping server (every
request refused until it "wakes"): the waking-up dialog appears instead of an error and closes
by itself once the server answers, with the provider list loaded; it minimises to a corner
button and reopens; "Try again" appears if the server never answers; nothing appears when the
server is already awake. Checked in Chromium at 1440 × 900 and 375 × 812 with a simulated
sleeping API: axe reports no violations, focus stays inside the dialog, Escape minimises it.

UI layout upgrade (29 Dec 2026, Linux container, Chromium 1243, local API with the sample
provider). Each width was rendered at 900 px height, with full-page screenshots checked by eye:

| Check | Result |
|---|---|
| Horizontal page overflow at 375, 390, 430, 640 (= 1280 px at 200 % zoom), 768, 1024, 1280, 1440, 1680, 1920 px, start screen and workspace | **None** (0 px at every width) |
| Nested vertical scroll areas (start screen, workspace, Ripple, History, Client review) | **None** |
| Header, main and footer left edges | **Identical at every width** (16 / 24 / 32 / 48 px gutters; centred 1472 px cap from 1568 px) |
| Analyse button above a 900 px fold | From 1024 px up (bottom edge 757 px at 1024, 642 px at 1680) |
| axe (WCAG 2.0–2.2 A/AA tags) at 390, 1680 and 1920 px, start screen and workspace | **No violations** |
| Lint, `tsc`, Vitest, production build, Playwright + axe | **All passed** |

Production after the upgrade deploy (29 Dec 2026):

| Check | Result |
|---|---|
| `scripts/smoke_check.py` (headers, CSP, CORS, no keys, provenance, forged fact refused) | **Passed**: 20/20 |
| Live Gemini analysis in the redesigned UI on the deployed site | **Passed** |
| Decision Ripple 3D view under the production CSP | **Passed**: canvas renders, no console errors |
| GitHub Actions on `main` (backend, frontend, e2e, audit) | **All four jobs passed** |
| `/health/ready` after adding the signing secret, `APP_ENV` and `DATABASE_URL` | **Passed**: `signing` configured, `collaboration` true, 2 providers |
| Live client sharing on the deployed API (sample provider, no AI calls) | **Passed**: share, review link, client answer, owner view and activity log, client blocked from owner endpoints, revoke, delete |
| GitHub Actions on `main` at `d825b0e` (scroll panels + review fixes) | **All four jobs passed** |
| Live API runs the review fixes: non-ASCII provenance token | **Passed**: 200 (500 before the fix), security headers present |
| Live API: owner's private note in a shared workspace | **Passed**: visible to the owner, absent from the client view |
| GitHub Actions on `main` at `1e1553e` (server wake screen) | **All four jobs passed** |
| Live API: wake-screen ping from the site's origin (`/health/live`, CORS GET and preflight) | **Passed**: 200, origin allowed |
| GitHub Actions on `main` at `53a6365` (second-review fixes) | **All four jobs passed** |
| `/health/ready` after that deploy | **Passed**: signing configured, collaboration true, 2 providers |

Earlier manual checks (28 Dec 2026, before the upgrade; local servers, not CI):

| Check | Result |
|---|---|
| Chromium under the exact `vercel.json` headers (API origin swapped for localhost), 1280 px and 375 px: sample analyse → accept all → brief → compare → apply one change → undo | **Passed** — no CSP violations, no horizontal overflow; a fetch to another origin is blocked |
| `scripts/smoke_check.py` against the local servers | **Passed** — 20/20 |

Earlier live and production runs (28 Dec 2026, before the hardening; repeat after deploying it):

| Check | Result |
|---|---|
| Live Gemini smoke test (`gemini-3.5-flash-lite`) | **Passed** — sample + a new request; all quotes verified, ~4–15 s |
| Live OpenAI smoke test (`gpt-6.2-sol`) | **Passed** — analyse + live Compare reply → apply → Undo, ~20 s |
| Invalid key | **Passed** — safe 503 `provider_unavailable`, input kept, no key in body or logs |
| Production smoke test (Vercel + Render) | **Passed** — fresh browser, no login; live Gemini analyse, OpenAI Compare → apply → Undo; copy over HTTPS; 375 px no overflow; 3,001 chars → 413; 11th request/min → 429; CORS allows only the Vercel origin; JS bundle has no keys; security headers present |

## Manual live smoke test (repeat after deploying)

1. Set `GEMINI_API_KEY` and/or `OPENAI_API_KEY` in `backend/.env` (a repo-root `.env` also
   works); start both servers.
2. Paste the sample request, choose each configured provider, click **Analyse request**.
3. Check: findings have verified quotes, statuses look sensible, no key appears in the browser
   Network tab, and an invalid key yields a safe error with the input preserved.
4. After a deploy, run `python scripts/smoke_check.py --frontend <url> --api <url>` (free
   sample only) and check the browser console shows no CSP errors.

Live runs found four rule gaps, now fixed with regression tests: one sentence split into two
deadlines was flagged as a conflict; "I'm" (curly apostrophe) escaped the stopword list; generic
words (build, style, look, content/text, pickup) failed support; and a model-inferred date
("before 1 March" quoted as "before that") was Confirmed. Numbers in a finding must now appear in
its quote, otherwise it goes to Needs review. Model output varies run to run; statuses do not
depend on it beyond the quoted words.
The production run also found a Compare gap: a model paraphrase ("Exclude the blog entirely" for
"drop the blog idea completely") failed support, so the removal was mis-mapped. Removal verbs now
share an alias and "any more" counts as removal wording; regression tests cover both.
