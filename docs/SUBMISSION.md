# Round 2 submission pack — BriefReady (Team Gryffindors)

| Item | Value |
|---|---|
| Project link | https://hack-the-future-alpha.vercel.app |
| Source repository | https://github.com/MohammedBilalTanveer/HackTheFuture (branch `main`) |
| Deadline | 31 Dec 2026, 10:00 IST — submitted once by the team leader |

## Problem and users

Freelancers and small teams receive vague project requests by chat or email: pages, features,
content ownership, dates, constraints and acceptance criteria are often missing. BriefReady
takes one pasted request and produces an editable draft brief that separates what the client
stated from what still needs their answer — without inventing facts.

## Completed features (mapped to the official requirements)

| Requirement | Status in Round 2 |
|---|---|
| Accept one request and show the original unchanged | Done — 3,000-char limit, live counter, byte-exact original beside the review |
| Extract deliverables, features, constraints, dates, responsibilities | Done — Gemini or OpenAI adapter → shared schema → fixed 12-item checklist |
| Label Confirmed / Unclear / Missing | Done — plus supporting Exclusion, Needs review, Not yet classified |
| Source phrases for Confirmed and Unclear | Done — verified offsets; selecting a finding highlights it |
| Flag vague wording | Done — lexicon scan + field-relevant downgrading |
| Identify unsettled decisions | Done — Missing items, readiness map, estimate blockers |
| Brief from confirmed info only, "To be confirmed" otherwise | Done — only accepted, verified client statements |
| Deliverables checklist and prioritised questions | Done — tasks/constraints/pending; max six template questions |
| Edit and copy brief, checklist, questions | Done — editable brief, three copy buttons with feedback |
| No login, judge-usable without walkthrough | Done — opens directly on the workspace; labelled sample walkthrough |

Extra Round 2 slices: accept/edit/reject/assign/dismiss, N/A with reason, mark answered,
deterministic readiness score, consent-gated client-reply comparison with undo.

## Product upgrade (29 Dec 2026)

BriefReady is now an evidence-backed **project decision intelligence and client collaboration**
platform. Each item is implemented end to end and tested; see [FEATURES.md](FEATURES.md).

| Upgrade | What it does |
|---|---|
| Redesigned UI | Light design system with restrained gradients; one shared page grid for header, content and footer (up to 1472 px wide); two-column start screen with the form above the fold; one natural page scroll; summary row; findings filters and search; expandable readiness explanation |
| Decision Ripple | A curated, deterministic map (15 activities, 35 explained edges) shows which open decisions block or may delay delivery. Includes a 2D map, a table and an optional lazy-loaded 3D view with a WebGL fallback |
| Impact-ranked questions | At most six; each shows its impact score and the reasons behind it |
| Risk intelligence | Rule-based signals (not predictions): high-impact scope, conflicts, acceptance criteria, deadline, responsibilities, pending approvals |
| Version history | Snapshots, server-side diffs (decisions resolved, blockers, scope) and confirmed restore; history is never rewritten |
| Client collaboration | Hashed, expiring, revocable capability links; least-privilege client view; answers, comments and scope decisions return through consent-gated Compare; audit log; 30-day retention; PostgreSQL with Alembic migrations |
| Accessibility | Playwright + axe in a real browser (WCAG 2.0–2.2 A/AA, contrast included), keyboard-only flow, reflow at 320–1440 px, reduced motion |
| Workspace scroll panels | From 1024 px the original request and the review panel each scroll on their own, so long findings lists never stretch the page; the tab bar and filters stay pinned; styled scrollbar, fade edges and Back to top. Phones keep one page scroll |
| Independent code review | Security, efficiency and accessibility gaps found and fixed, each with a regression test: private owner notes kept out of the client view, malformed-token crash, headers on 500s, streamed body limit, version cap, bounded rate limiter, keyboard focus kept after review actions (details in [TESTING.md](TESTING.md)) |
| Server wake screen | The free server sleeps when idle; instead of an error, visitors see a "server is waking up" card (timer, steps, progress) that continues by itself once the server answers, can be minimised to a corner button, and offers Try again if the server never answers. A scheduled workflow pings the API every 10 minutes to keep it awake (best effort), and the page's HTML carries a short product summary for link previews and tools that do not run JavaScript |
| Start screen and Ripple table polish | Hero aligned with the request form; the AI provider choice above a full-width privacy strip with a "Privacy details" disclosure; clearer copy; a styled page scrollbar; the Decision Ripple table scrolls in its own panel with pinned headings from 1024 px |
| File-size refactor and review | Every code, style, test and script file is now 150 lines or fewer, split by responsibility with no behaviour change (same tests, identical benchmark numbers and CSS); review fixes: ids URL-encoded in request paths, the last backend `type: ignore` removed, duplicated helpers and a duplicated test fixture removed |
| Third review | HTTPS-only header (HSTS) on the API and the site; the owner page no longer reads every saved version's full brief (only the current one); remaining script type-ignore removed |
| Fourth review | Passcode lockout made race-safe: 24 parallel wrong guesses were all checked before (limit 10), now exactly 10 are; the owner-link box no longer goes into browser form history or spell-check |
| Fifth review | A draft saved by an older app version crashed the page (blank screen): saved data is now shape-checked, and an error boundary shows a message with "Start again" instead of a blank page; the API warns at startup if `TRUSTED_PROXY_HOPS` is unset in production |
| Sixth review | Reviewed end to end before changing anything: every route's limits, input sizes, provider timeouts, database settings, worst-case recalculation (200 findings: 14 ms) and an axe sweep of every page and tab at 1440 and 390 px. Fixed: pages showing only a message had no main heading; the API docs and schema were public in production |
| Seventh review (repeated until clean) | Four rounds, each reviewing everything before changing anything, with new tools (bandit, vulture, knip, jsx-a11y, ruff complexity, Lighthouse, a git-history secret scan). Fixed: first screen 98.1 → 86.6 kB (workspace lazy-loaded and prefetched), `robots.txt`, API preconnect, immutable caching for built assets, two over-complex functions split (benchmark scores unchanged), 11 needless exports. Round 4 found nothing new; Lighthouse 100/100/100/100 on desktop |

## Comprehensive upgrade (29 Dec 2026, deployed as `3671fa1`)

| Area | Status | Evidence |
|---|---|---|
| **AI accuracy benchmark** | Done: 38 hand-labelled requests (201 requirements, 30+ categories, 4 prompt-injection cases); Gemini and OpenAI run separately through the deployed API; false confirmations counted first | [evaluation/README.md](evaluation/README.md) |
| Live results | Gemini 2 false confirmations, OpenAI 3, both from three rule gaps now fixed (replay with current rules: 0 for both, in-sample). Precision 0.995–1.0; recall 0.85 (Gemini), 0.93 (OpenAI); planted claims confirmed: 0 | reports in `backend/evaluation/reports/` |
| Adversarial protection | 18 named attacks run through the production pipeline on every push; embedded instructions go to Needs review | `tests/evaluation/test_adversarial.py` |
| Collaboration hardening | Optional passcode per link (scrypt, lockout); concurrency-safe caps (tested with 16 threads on PostgreSQL); stale-reply guard; durable shared AI budget that fails closed; hourly retention job; API stays up if the database is unreachable | `tests/integration/collab/` |
| Project backup | Export with history; import re-verifies every finding on the server | `test_projects.py`, E2E |
| Honest limits in the product | "What BriefReady could not check" notices for mobile apps, online shops and non-English text | `test_request_check.py` |
| Accessibility | Focus kept visible in forced colours (bug found and fixed); 3D camera fully usable by buttons; text-spacing and 9-width reflow tests | [ACCESSIBILITY.md](ACCESSIBILITY.md) |
| User validation | **Pending**: protocol and templates ready, no sessions run | [USER_VALIDATION.md](USER_VALIDATION.md) |
| Mobile and e-commerce profiles; Hindi and Kannada | **Planned**: draft scopes; the product warns instead of guessing | `implementation/PROJECT_PROFILES.md`, `LANGUAGES.md` |
| Durable production database, backups | **Pending** a paid database; procedures written | `implementation/DATABASE_OPERATIONS.md` |

## Technology and implementation

- **Frontend:** React 19, TypeScript 6 (strict), Vite 8, Tailwind CSS 4, Vitest + Testing Library + axe-core.
- **Backend:** Python 3.12, FastAPI, Pydantic 2, pydantic-settings, Uvicorn; Ruff, mypy, pytest.
- **AI:** `google-genai` (JSON-schema structured output) and `openai` (Responses API
  `responses.parse`). Default models `gemini-3.5-flash-lite` / `gpt-6.2-sol`, configurable.
- **Design:** the model only proposes candidates and exact quotes; deterministic services decide
  status, Missing items, readiness, the Decision Ripple, question ranking and risk signals.
  The core workflow is stateless; findings carry an HMAC-signed evidence provenance token, so
  the browser-held workspace cannot forge facts. A database (PostgreSQL) is used only for
  optional client collaboration.
- **Hosting:** Render (API, with Render PostgreSQL for client sharing) + Vercel (static
  frontend). CI: GitHub Actions, pinned actions.

## Changes from the Round 1 plan

1. **Two selectable providers** (Gemini and OpenAI) instead of Gemini only; the user chooses one
   per analysis and there is no automatic cross-provider fail-over.
2. **Persistence only where it is needed:** the draft and its version history live in the
   browser tab. PostgreSQL (with Alembic migrations) stores a workspace only when the owner
   shares it with the client.
3. **Workspace-first UI:** the app opens straight into the analysis tool — no dashboard or login.
4. **Labelled sample walkthrough** added so the app is usable even when no provider key is set.

## Three Round 3 improvements

| Improvement | Round 2 (done) | Round 3 (planned) |
|---|---|---|
| **Evidence Ledger** | IDs, exact quotes, offsets, verification, server-signed provenance, review state, repeated-phrase mapping, Not yet classified, **38-case accuracy benchmark** | Held-out evaluation set labelled by someone else, Hindi/Kannada rules |
| **Decision Readiness Map** | Deterministic field/item states, score, reasons, estimate blockers, N/A, impact-ranked questions, **Decision Ripple dependency map**, risk signals, profile framework, warnings for unsupported project types | Additional tested checklist profiles (mobile app, e-commerce) |
| **Consent-Gated Scope Delta** | Reply comparison with 8 change labels, old/new evidence, per-change accept, server-recomputed apply, omission ≠ removal, undo, **client collaboration, saved versions, passcode links, project backup** | Full revised-request mode, user-tested collaboration flow |

## Testing summary

After the comprehensive upgrade (29 Dec 2026):

- backend: **263 tests passed**, including tampering, adversarial, concurrency, benchmark-gate
  and Ripple property tests; the 30 collaboration tests also pass on PostgreSQL 16;
- frontend: **61 tests passed** (58 at the seventh review, plus 3 for the static page summary);
- browser end-to-end: **22 Playwright tests passed**, with axe reporting no serious or
  critical issues, including forced colours;
- Ruff, mypy, ESLint, tsc, the production build, pip-audit and npm audit all pass.

All four GitHub Actions jobs passed on `main` at `3671fa1`. At `53a6365`, the previous deploy:
188, 40 and 14 tests.

Live Gemini (8.0 s) and OpenAI (17.6 s) analyses also passed on the upgraded pipeline, with
every client quote verified.

Production (29 Dec 2026):

- the deployed site passed `scripts/smoke_check.py` (20/20: security headers, CSP, CORS, no keys
  in the bundle, provenance, forged fact refused), and all four GitHub Actions jobs passed;
- `/health/ready` reports the signing secret configured, collaboration enabled and both
  providers set up;
- client sharing was tested end to end on the live API: share, review link, client answer,
  owner view and activity log, revoke, delete;
- after the `d825b0e` deploy (independent scroll panels in the workspace and
  fixes from an independent code review), all four GitHub Actions jobs passed again, and the
  live API was checked for two of the fixes: private owner notes no longer reach the client,
  and a malformed token no longer causes a server error;
- `1e1553e` deploy: a "server is waking up" screen replaces the error a visitor
  used to see while the free server wakes; all four GitHub Actions jobs passed and the live API
  answers its ping from the site;
- `53a6365` deploy: fixes from a second review (a slow-AI timeout keeps its error,
  screen-reader announcement order, no extra CORS preflight on GET requests); all four GitHub
  Actions jobs passed and the live API health check is unchanged;
- `3671fa1` deploy (the comprehensive upgrade): all four GitHub Actions jobs passed; the
  database connected and migrated; 13 checks of the new features on the live API passed
  (notices, verified import, passcode links, stale-reply guard, CORS);
- `8231a90` deploy: start-screen polish (hero aligned with the form, provider
  choice above a full-width privacy strip, new copy), a styled page scrollbar, and the Decision
  Ripple table in its own scroll panel; all four GitHub Actions jobs passed and the live API
  health check is unchanged;
- `87654f1` deploy: the file-size refactor (every file at most 150 lines) and
  review fixes; all four GitHub Actions jobs passed, the health check is unchanged and a live
  sharing check with the sample provider passed;
- `4e744eb` deploy: the third review (HTTPS-only header, owner page reads only
  the current brief); all four GitHub Actions jobs passed, the live API sends the new header
  and the live sharing check passed;
- `25bfdb4` deploy: the fourth review; all four GitHub Actions jobs passed and,
  on the live API, 14 parallel wrong passcode guesses gave exactly 10 checks and 4 lockouts;
- live Gemini analysis on the deployed API (two runs, used for the README screenshots): both
  succeeded, and statements their quotes do not support stayed under Needs review;
- `b48ab8e` deploy: the fifth review; all four GitHub Actions jobs passed and the live health
  check is ok;
- `e804f7a` deploy: the sixth review; all four GitHub Actions jobs passed, and the live API no
  longer serves its docs page or schema (404);
- `4178e41` deploy: the seventh review; all four GitHub Actions jobs passed and the live health
  check is ok;
- `808691b` deploy: `.gitignore` only, so the formal Round 2 submission package
  (technical report, pitch deck, product showcase, form answers) stays local in
  `submission-private/` and out of the repository; GitHub Actions passed and the live health
  check is ok;
- latest deploy (commit `48d912b`): a 10-minute keep-warm ping for the free API and a static
  page summary for tools that do not run JavaScript; all four GitHub Actions jobs passed, the
  keep-warm workflow run by hand got HTTP 200 in 1.2 s, and the live health check is ok.

Details: [TESTING.md](TESTING.md), [ACCESSIBILITY.md](ACCESSIBILITY.md),
[PERFORMANCE.md](PERFORMANCE.md), [DEPLOYMENT.md](DEPLOYMENT.md).

## Known limitations

- LLM output varies between runs; the rules keep statuses tied to verified quotes, but which
  statements a model proposes can differ.
- English-only rule lists; heuristics are conservative and send uncertain cases to Needs review.
- Benchmark labels await an independent human review; rule-replay results are in-sample.
- No user tests with freelancers yet (protocol ready).
- Free-tier cold starts on Render: the app shows a waking-up screen and continues by itself, and a 10-minute keep-warm ping reduces them, but GitHub may delay scheduled runs; only a paid instance removes them.
- Only the `web-v1` checklist profile (websites and small web apps) is supported.
- Collaboration needs `DATABASE_URL`; links prove possession, plus an optional passcode, not
  identity. The deployed demo uses Render's free PostgreSQL, which expires and has no backups.
- No screen-reader audit by a user yet; accessibility checks are automated in a real browser.
