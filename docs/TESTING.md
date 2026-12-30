# Testing

All automated tests are deterministic and need **no API keys or network**: provider SDK clients
are replaced with fakes, and the frontend talks to a mocked `fetch`. Paid provider runs are
separate and manual (the AI benchmark, `docs/evaluation/README.md`).

## Commands (identical in CI — `.github/workflows/ci.yml`)

```bash
cd backend  && ruff check . && ruff format --check . && mypy app evaluation && pytest
cd backend  && TEST_DATABASE_URL=postgresql://… pytest tests/integration/collab
cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build
cd frontend && npm run test:e2e      # Playwright: real API (sample provider, SQLite) + production build
python scripts/measure_backend.py                 # server-side latency (PERFORMANCE.md)
```

CI jobs: `backend` (also runs the collaboration and hardening tests on **PostgreSQL 17**),
`frontend`, `e2e` (Playwright Chromium + axe) and `audit` (pip-audit, npm audit).

## Backend — 263 tests (`backend/tests/`)

| File | Tests | Covers |
|---|---|---|
| `unit/test_evidence.py` | 9 | Exact offsets, Unicode/whitespace, repeated phrases, unsupported quotes, dates must match |
| `unit/test_integrity.py`, `test_integrity_edits.py` | 35 | Forged, replayed or remapped evidence; token bound to document; Unclear → Confirmed and user → client tampering; signing-secret validation |
| `unit/test_classify.py`, `test_classify_wording.py` | 21 | Exclusions, negation idioms ("not decided yet", "without your help"), conditionals, questions, deadlines, payment and one-page conflicts, vague terms |
| `unit/test_request_check.py` | 12 | Mobile-app and online-shop warnings, non-English and mixed-language detection |
| `unit/test_readiness.py`, `test_questions_brief.py`, `test_coverage.py` | 24 | Readiness rules, max six questions, confirmed-only brief, Not yet classified |
| `unit/test_scope_delta.py`, `test_scope_apply_guards.py` | 24 | Omission ≠ removal, conflicts, every apply-time tampering case |
| `unit/test_ripple.py` | 9 | Curated map validity, blocking and clearing, impact ranking, risk signals, Hypothesis property test |
| `unit/test_rate_limit.py`, `test_providers.py` | 24 | Rate windows, budget fails closed; provider parsing and failure modes |
| `integration/test_api.py`, `test_api_review.py`, `test_api_hardening.py`, `test_intel_api.py` | 34 | Contracts, validation, limits, CORS, headers, Ripple in responses, version diff, health |
| `integration/collab/test_access.py`, `test_lifecycle.py` | 16 | Hashed tokens, owner/client separation, least-privilege client view, revoke/expiry, immutable versions, cascade delete, retention job |
| `integration/collab/test_passcodes_and_caps.py`, `test_shared_limits.py` | 14 | Passcode hashing, lockout after 10 failures (**24 parallel wrong guesses: exactly 10 checked**), stale-version replies (409), invitation cap, **16 concurrent replies against a cap of 5**, AI budget survives restart and is shared, fails closed, migration 0002 on existing data, unreachable database leaves analysis working |
| `integration/test_projects.py` | 5 | Import re-verifies evidence; forged tokens demoted; bad format rejected |
| `evaluation/test_dataset.py`, `test_metrics.py` | 13 | Benchmark labels valid (exact quotes, every category); metric arithmetic |
| `evaluation/test_adversarial.py`, `test_adversarial_injection.py` | 20 | The plan's 18 named attacks (prompt injection, invented budget/date, negation, status and provenance tampering, …) through the production pipeline |
| `evaluation/test_rules_oracle.py` | 1 | Gate: zero false confirmations, planted claims or invented numbers on the 38-case benchmark |

The collaboration files run on SQLite by default and on PostgreSQL when `TEST_DATABASE_URL` is
set. On PostgreSQL 16 locally, removing the workspace row lock lets 7 of 5 replies in, so the
concurrency test does catch the race.

## Frontend — 58 unit/integration tests (`frontend/src/test/`)

| File | Covers |
|---|---|
| `App.test.tsx` | Start screen, validation, provider error, findings, highlights, accept-all → brief, keyboard tabs, compare → apply one → undo |
| `features.test.tsx` | Ripple (keyboard, filters, table, WebGL fallback), questions, history, focus after Accept, "could not check" notices |
| `collab-owner.test.tsx`, `review-page.test.tsx` | Sharing, invite passcode, owner-link box kept out of form history and spell-check, Compare from client words; client review (fragment key, passcode prompt, stale-version reload, locked and withdrawn links) |
| `project.test.tsx` | Project file build/parse, size and format limits, import preview, server re-verification, damaged history skipped |
| `wake.test.tsx` | Sleeping server: waking-up dialog, minimise, never-wakes, awake server shows nothing |
| `units.test.ts`, `a11y.test.tsx` | Pure review actions; axe in jsdom |
| `stale-storage.test.tsx` | Old or damaged saved drafts, history and owner access are dropped, not rendered; the error boundary shows a message and keeps a client's review key |

## Browser end-to-end — 22 tests (`frontend/e2e/`, Playwright + axe)

| Spec | Covers |
|---|---|
| `journey.spec.ts` | Sample → evidence → accept → readiness → brief → checklist → questions → Ripple → compare → accept one change → Ripple recalculated → undo; server version compare |
| `collaboration.spec.ts` | Share → invite → client in a separate browser answers → owner endpoints refused → Compare → revoke; forged link; **passcode-protected link**; **export, then import in a fresh browser** |
| `a11y-responsive.spec.ts` | No overflow at 320, 375, 390, 768, 1024, 1280, 1440, 1680, 1920 px; workspace and Ripple table scroll in their own panels (pinned headings); axe on mobile |
| `a11y-modes.spec.ts` | Keyboard-only flow; 3D view by buttons only (rotate, zoom, reset) and WebGL context loss; **forced colours** (focus outline survives); **user text spacing** (WCAG 1.4.12) |

Every journey runs axe (WCAG 2.0–2.2 A/AA) and fails on any serious or critical violation.

## File-size refactor and review (29 Dec 2026)

Every source, style, test and script file is now at most 150 lines (largest: 150; 175 files in
`frontend/src` and `backend/app`). Splits follow responsibilities; behaviour is unchanged:
the same 259 backend, 54 frontend and 22 browser tests pass, the benchmark report numbers and
the PDF text are identical, and the built CSS is byte-identical.

## Seventh review: repeated until a round found nothing (29 Dec 2026)

Each round reviewed everything first, then fixed every finding in one pass, then ran all checks
once. Tools added this time (run from a scratch folder, not project dependencies): bandit,
vulture, ruff complexity (C901 > 10) and extra rule sets, knip, eslint-plugin-jsx-a11y (strict),
Lighthouse 12, and a scan of the whole git history for API keys and database passwords.

| Round | Found | Fixed |
|---|---|---|
| 1 | Benchmark `score_case` complexity 20; 11 exports used only in their own file | Split into `evaluation/matching.py` and focused helpers; all 9 benchmark reports identical except their timestamp. Exports made private (knip clean) |
| 2 | Lighthouse: no `robots.txt` (best practices 96, SEO 90); 50 kB of the 97 kB first-screen JS unused there; no API preconnect | `public/robots.txt`; workspace lazy-loaded and prefetched when analysis starts (98.1 → 86.6 kB); preconnect injected at build time |
| 3 | No cache rule for content-hashed `/assets/`; `apply_changes` mixes deciding and applying | Immutable caching in `vercel.json`; `_retirements` extracted |
| 4 | Nothing new | — |

Kept on purpose (reviewed each round): `classify` and `_classify` are flat ordered rule lists;
the middleware's catch-all logs only the error type; the rate-limit `ip` argument is part of a
shared interface; four list-append loops; jsx-a11y flags the focusable scroll panel (needed for
keyboard scrolling) and the clickable highlights (each finding card has a keyboard button,
`aria-pressed`, that does the same). Secret scan: nothing found. Dependency audits: 0.

Final checks: 263 backend (30 also on PostgreSQL 16), 58 frontend, 22 browser tests with axe;
axe sweep of every page and tab clean; no file over 150 lines.

Keep-warm and static summary (30 Dec 2026, `a7068eb`): `index.html` now carries a short product
summary and link-preview tags inside `#root`, replaced by React on load, so tools that do not run
JavaScript (link previews, AI and text-only readers) see content instead of an empty page. New
`static-page.test.ts` (3 tests) checks the heading, summary, source link, preview tags and that
the page uses no inline style or script (the CSP blocks both). In a browser: with JavaScript off
the summary renders; with it on, the app replaces it; axe on the summary (app script blocked):
no violations. Results: Vitest **61 passed**, Playwright + axe **22 passed**, lint, types and
build pass. A scheduled workflow (`keep-warm.yml`) pings `/health/live` every 10 minutes.

## Sixth review (29 Dec 2026)

Done end to end before any change: all automated checks; every API route's rate limit and input
limits; provider timeouts, output limits and retries; database connection settings; a worst-case
recalculation (200 findings, 124 KB body: 14 ms median, normal 8 ms); and an axe sweep (all
impacts, best-practice rules included) of the start screen, all six workspace tabs, Decision
Ripple (map and table), History, Client review and an invalid review link, at 1440 and 390 px.

- **Accessibility:** pages that show only a message (invalid, withdrawn or locked review link,
  passcode prompt, "could not be opened", the error page, "Start with a client request") had no
  `h1` (axe `page-has-heading-one`). `EmptyState` now takes `page`, which makes its title the h1.
  Five frontend assertions check it; they failed before the fix. The sweep is now clean;
- **Security:** the interactive API docs and the full OpenAPI schema were public on the
  production API. They are now served only outside production; a backend test checks both, and
  failed before the fix.

Nothing else found. Main bundle 98.1 kB compressed (unchanged); 22 browser tests with axe pass.

## Fifth review (29 Dec 2026)

All checks clean again. Reading the code found:

- **Code quality / reliability (crash):** saved drafts, history and owner access were read back
  from `sessionStorage` with an unchecked cast. A draft saved by an older version of the app (each
  redeploy can change the shape) crashed the page: `Cannot read properties of undefined`, and with
  no error boundary that meant a **blank screen**. Saved data is now shape-checked
  (`lib/guards.ts`) and anything unrecognised is dropped; an error boundary
  (`components/common/ErrorBoundary.tsx`) shows "This page could not be shown" with a
  "Start again" button that clears the owner's saved draft data (not a client's review key) and
  reloads. The stale-draft test failed before the fix;
- **Security / operations:** `TRUSTED_PROXY_HOPS` exists only in `render.yaml`, and the Render
  service was created by hand. If it is unset, every visitor may share one rate-limit allowance.
  The API now logs a warning at startup in production when it is 0. Not verified on Render from
  here; see the production checklist.

Main bundle 97.6 → 98.1 kB compressed; 22 browser tests with axe pass.

## Fourth review (29 Dec 2026)

All checks clean again; reading the code found two gaps, both fixed with a test that failed
before the fix:

- **Security (passcode lockout race):** wrong passcodes were counted read-then-write, so
  guesses sent at the same moment read the same count. In a test, **24 parallel wrong guesses
  were all checked** against a limit of 10. Each attempt is now reserved in one atomic
  `UPDATE … WHERE passcode_failures < 10` before the passcode is checked (refunded if correct):
  exactly 10 are checked and the rest get 423, on SQLite and PostgreSQL 16;
- **Security (owner link field):** the box for pasting an owner link (which holds the owner
  key) now sets `autocomplete="off"` and `spellcheck="false"`, like the passcode field, so the
  key is not kept in form history or sent to a browser's cloud spell-checker.

Accessibility re-check: every form field has a label; build size unchanged; 22 browser tests
with axe pass.

## Third review (29 Dec 2026)

Re-ran every check (all clean, no file over 150 lines), then read the code for what the tools
miss. Fixed:

- **Security:** the API and the site now send `Strict-Transport-Security` (HTTPS only for a
  year); a test checks the API header and `scripts/smoke_check.py` checks both;
- **Efficiency:** the owner page loaded the full stored brief of every version (up to 100) to
  show their summaries; it now reads only the current one. Measured locally (SQLite, sample
  brief, 100 versions): 13.0 → 12.6 ms, so the gain is the up to 99 briefs no longer read per
  view, not speed on a small database. A new test fails if the version list loads stored briefs;
- **Code quality:** the last `type: ignore` in `scripts/smoke_check.py` replaced by a typed
  result; import order fixed in three scripts.

No new accessibility issues: listeners and timers are cleaned up, icons are labelled or hidden,
no clickable non-buttons, no positive `tabIndex`.

## Results (29 Dec 2026, Linux container: Python 3.13, Node 22, Chromium, PostgreSQL 16)

| Check | Result |
|---|---|
| Ruff lint + format, mypy (`app`, `evaluation`) | Passed |
| pytest | **263 passed** (188 at `53a6365`) |
| Collaboration + hardening on PostgreSQL 16 | **30 passed**, three runs in a row (after the fourth review) |
| ESLint, `tsc --noEmit` | Passed |
| Vitest | **61 passed** (58 at the seventh review; 40 at `53a6365`) |
| Playwright + axe | **22 passed** (14 at `53a6365`), no serious/critical violations |
| Vite production build | Passed (sizes in PERFORMANCE.md) |
| `pip-audit -r requirements.txt`, `npm audit` | No known vulnerabilities |
| Live AI benchmark, 38 cases per provider through the deployed API | Gemini 38/38, OpenAI 37/38 (one timeout); results in `docs/evaluation/README.md` |

GitHub Actions ran the same checks on `main` at `3671fa1`: all four jobs passed.

## Production

Checks on the deployed site and API (29 Dec 2026):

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

| GitHub Actions on `main` at `3671fa1` (comprehensive upgrade) | **All four jobs passed** (PostgreSQL hardening tests included) |
| `/health/ready` after that deploy | **Passed**: database connected and migrated, signing configured, 2 providers |
| New features on the live API (sample provider, no AI calls) | **Passed 13/13**: notices; import verifies and demotes a forged token; passcode required, wrong one refused, right one opens, failure audited; stale reply 409; current reply accepted; CORS allows the passcode header; workspace deleted |
| GitHub Actions on `main` at `8231a90` (start screen, page scrollbar, Ripple table panel) | **All four jobs passed** (22 browser tests) |
| GitHub Actions on `main` at `87654f1` (file-size refactor) | **All four jobs passed** (collaboration tests from `tests/integration/collab` on PostgreSQL) |
| Live sharing after that deploy (sample provider) | **Passed 5/5**: owner view, save version, version diff, client view, delete |
| GitHub Actions on `main` at `4e744eb` (third review) | **All four jobs passed** |
| Live API after that deploy | **Passed**: HSTS header present (new in this build), health ok, sharing check 5/5 (sample only) |
| GitHub Actions on `main` at `25bfdb4` (fourth review) | **All four jobs passed** |
| Live passcode lockout after that deploy (sample provider) | **Passed**: 14 parallel wrong guesses → exactly 10 checked (401), 4 locked (423); workspace deleted |
| Live Gemini analysis on the deployed API (README screenshots, 2 runs) | **Passed**: labelled live, 13 and 14 findings, unsupported statements held under Needs review; OpenAI not re-run |
| GitHub Actions on `main` at `b48ab8e` (fifth review) | **All four jobs passed**; live health check ok |
| GitHub Actions on `main` at `e804f7a` (sixth review) | **All four jobs passed** |
| Live API `/docs` and `/openapi.json` after `e804f7a` | **404** (was 200); health check ok |
| GitHub Actions on `main` at `4178e41` (seventh review) | **All four jobs passed**; live health check ok |
| `/health/ready` after that deploy | **Passed**: unchanged (frontend-only deploy) |
| GitHub Actions on `main` at `808691b` (`.gitignore` only) | **Passed**; Vercel deployed; live health check ok |
| GitHub Actions on `main` at `48d912b` (keep-warm, static summary) | **All four jobs passed** (run 52782768773); Vercel deployed |
| Keep API warm, run by hand after that deploy | **Passed**: `/health/live` HTTP 200 in 1.2 s; health check ok |

Not yet done on the deployed site: the browser and live-AI items in
`docs/implementation/PRODUCTION_CHECKLIST.md`.

Earlier rounds: `docs/implementation/TEST_HISTORY.md`.

## Manual live smoke test (repeat after deploying)

1. Set `GEMINI_API_KEY` and/or `OPENAI_API_KEY` in `backend/.env` (a repo-root `.env` also
   works); start both servers.
2. Paste the sample request, choose each configured provider, click **Analyse request**.
3. Check: findings have verified quotes, statuses look sensible, no key appears in the browser
   Network tab, and an invalid key yields a safe error with the input preserved.
4. After a deploy, run `python scripts/smoke_check.py --frontend <url> --api <url>` (free
   sample only) and check the browser console shows no CSP errors.
