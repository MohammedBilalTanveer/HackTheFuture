# Comprehensive audit — baseline before the comprehensive upgrade

Audited on 29 Dec 2026 at `main` = `53a6365` (branch `main-m3xq32` = `53a6365` + one docs
commit). Environment: Linux container, Python 3.13, Node 22, 4 vCPU. This file records what
existed **before** the upgrade; later status lives in [FEATURES.md](../FEATURES.md).

## Baseline checks (run here, not copied from CI)

| Check | Result |
|---|---|
| `ruff check`, `ruff format --check`, `mypy app` | Pass (79 files formatted; 62 files, no issues) |
| `pytest` | **188 passed** |
| ESLint, `tsc` | Pass |
| Vitest | **40 passed** |
| Playwright + axe (Chromium) | **14 passed** |
| `pip-audit -r requirements.txt`, `npm audit` | 0 known vulnerabilities |
| GitHub Actions on `53a6365` | 4/4 jobs passed (run #19) |
| Production `/health/ready` (checked today) | `signing: configured`, `collaboration: true`, 2 providers |

Bundle (`npm run build`): index 306.4 kB / **95.2 kB gzip**; CSS **64.8 kB / 11.4 kB gzip**;
Ripple3D 949.6 kB / 249.3 kB gzip (lazy). Backend in-process latency, 200 runs, sample
provider: analyse 10.4 ms median / 11.3 ms p95; recalculate 5.9 / 7.6; compare 6.3 / 7.2;
versions/diff 3.4 / 4.4; owner read 8.2 / 9.2; client read 7.5 / 8.5.

## Feature-to-code map

| Feature | Backend | Frontend | Tests | Status |
|---|---|---|---|---|
| Extraction (Gemini/OpenAI, one per request) | `providers/*_adapter.py`, `prompt.py`, `schemas/candidates.py` | `RequestPanel`, `ProviderSelect` | `test_providers`, API | Complete |
| Evidence Ledger + HMAC provenance | `services/ledger.py`, `evidence.py`, `provenance.py`, `integrity.py` | `FindingCard`, `OriginalText` | `test_evidence`, `test_integrity` | Complete |
| Deterministic statuses | `services/classify.py`, `domain/lexicon.py`, `vague.py` | `StatusBadge`, filters | `test_classify` | Complete (English only) |
| Not yet classified | `services/coverage.py` | `UnclassifiedList` | `test_coverage` | Complete |
| Readiness, blockers | `services/readiness.py` | `ReadinessCard` | `test_readiness` | Complete |
| Brief, checklist, questions | `services/brief.py`, `questions.py` | `output/*Panel` | `test_questions_brief` | Complete |
| Decision Ripple + risks | `services/ripple.py`, `risks.py`, `domain/ripple_web_v1.py` | `RipplePage`, `RippleMap2D`, `Ripple3D` | `test_ripple`, E2E | Complete for `web-v1` |
| Scope Delta | `services/scope_delta.py`, `scope_apply.py` | `ComparePanel`, `ProposalCard` | `test_scope_delta`, E2E | Complete |
| Tab history | `services/versions.py` (diff) | `useHistory`, `HistoryPage` | frontend, E2E | Complete (sessionStorage, 15) |
| Collaboration | `services/collaboration.py`, `repositories/collab/`, `routes/workspaces.py`, `routes/workspace_versions.py`, `review.py`, Alembic `0001` | `SharePage`, `ReviewPage` | `test_collaboration` (SQLite + PostgreSQL in CI) | Complete when `DATABASE_URL` set |
| Rate limits, budget | `core/rate_limit.py` | — | `test_rate_limit` | Limited: in memory, one instance |
| Profiles | `domain/profiles.py` (`web-v1` only) | — | `test_intel_api` | Limited |
| Wake screen | `/health/live` | `WakeScreen`, `useServerWake` | `wake.test.tsx` | Complete |

## Classification of plan items

**Already complete (preserve):** everything in plan §1.2; wake screen; independent scroll
panels; review fixes from two earlier code reviews (see TESTING.md).

**Partially implemented**

- Profiles: registry exists, but the checklist, `FieldId`/`ItemId` types, prompt, readiness,
  questions and brief all import the single `web-v1` checklist directly. A second profile
  needs these made profile-aware, not just a new registry entry.
- Retention: expired workspaces are hidden immediately, but they are only physically purged
  at startup and when a new workspace is created. An idle server keeps them.
- Caps: version (100) and response (200) caps are check-then-insert, so they can race.
- Rate limit / AI budget: in-process memory; reset on restart; not shared across instances.

**Missing**

- AI evaluation benchmark (gold dataset, runner, metrics, reports).
- Named adversarial suite covering all 18 cases in plan §3.2 (some exist as unit tests).
- User-validation protocol (`docs/USER_VALIDATION.md`).
- Project export/import.
- Language detection and a safe path for non-English text.
- Optional client passcode for invitations.
- Scheduled retention cleanup.

**Defective**

- **Stale client version:** `POST /review/responses` attaches the response to the *latest*
  version at submit time, not the version the client was shown. If the owner publishes a new
  version while the client page is open, the answer is silently attached to a version the
  client never saw (plan §8.6).

**Documentation inconsistencies found**

1. `TESTING.md` section headings say 32 frontend and 13 browser tests (current: 40 and 14).
2. `ACCESSIBILITY.md` (1.4.4 row) says the workspace has no nested scroll areas; it has two
   independent panels from 1024 px.
3. `PERFORMANCE.md` budget line says 91.4 kB; the table and build say 95.2 kB. Its CSS row
   (50.4 / 9.3 kB) no longer matches the build (64.8 / 11.4 kB). It also says the figures were
   measured on a Windows laptop; they are re-measured here with the environment stated.
4. `INDEPENDENT_AUDIT.md` (plan §1.4 item 5) is not linked anywhere; nothing to fix.

**Requires external verification (cannot be done from this container)**

- Live Gemini / OpenAI benchmark runs: no provider keys here, and `api.openai.com` is not on
  this environment's network allowlist.
- Real-user validation with 3–5 freelancers.
- Screen-reader (NVDA / VoiceOver) and Windows forced-colours testing on real systems.
- Durable production database plan, backups and a restore test on the real database.
- Production deployment of this upgrade (needs the owner's permission).

## Outcome (end of the upgrade, 29 Dec 2026)

| Audit item | Outcome |
|---|---|
| Stale client version (defective) | Fixed: replies carry `version_number`; mismatch → 409 and the page reloads, keeping the text |
| Documentation inconsistencies 1–3 | Fixed; counts and measurements re-done in this container |
| AI benchmark | Built; live Gemini and OpenAI runs done through the deployed API (the owner approved the 76 calls) |
| Adversarial suite | 18 named cases in CI |
| Passcode, retention job, concurrency-safe caps, durable AI budget | Built and tested, SQLite and PostgreSQL 16 |
| Export/import | Built, with server re-verification |
| Language and profile handling | Warnings and Needs review; full rules **planned**, not claimed |
| Forced colours | A real defect was found (focus invisible on text fields) and fixed; emulated in Chromium |
| New defect found later | The API failed to start when its database was unreachable; fixed, with a test |
| Still external | User validation, screen-reader and real High Contrast testing, a durable database with a restore test, deployment |
