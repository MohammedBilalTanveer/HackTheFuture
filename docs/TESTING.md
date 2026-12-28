# Testing

All automated tests are deterministic and need **no API keys or network**: provider SDK clients
are replaced with fakes, and the frontend talks to a mocked `fetch`.

## Commands (identical in CI — `.github/workflows/ci.yml`)

```bash
cd backend  && ruff check . && ruff format --check . && mypy app && pytest
cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build
```

## Backend — 149 tests (`backend/tests/`)

| File | Tests | Covers |
|---|---|---|
| `unit/test_evidence.py` | 9 | Exact offsets, Unicode/whitespace normalisation, repeated-phrase occurrence choice, quote not found, unsupported quote, alias/stem support, dates/weekdays must match exactly, tampered offsets |
| `unit/test_integrity.py` | 34 | Forged finding with `evidence_verified` but no span; quote without offsets, offsets without quote, one offset, reversed/out-of-range/mismatched offsets; unknown document; quote moved to another document; token bound to document text; remapped field/item; changed reason; missing/forged/old-version/replayed tokens; Unclear → Confirmed; fake conflict restore; user → client; user-origin "confirmed"; user span re-verified; duplicate ids; supported/unsupported edits; text changed without the edit flag; reject/restore; state round trip; another deployment's key; signing-secret validation |
| `unit/test_classify.py` | 14 | No payment gateway → Exclusion; coordinated negation; maybe / if budget allows; "Could you…?"; "no later than"; payment on pickup vs no online payment; card payment conflict; modern website; conflicting deadlines; conflict clearing; vague-term field relevance; wrong field/item |
| `unit/test_readiness.py` | 10 | Fixed counts, 0/50/100 scores, unreviewed = Partial, accepted Unclear stays open, user-origin Partial + blocker, N/A only where allowed, exclusion settles, design never blocks, rejection reopens |
| `unit/test_questions_brief.py` | 8 | Max six, priority order, combined pairs, Missing before Unclear, quote insertion, answered closes and next moves up, confirmed-only brief, "To be confirmed", task/constraint/pending separation |
| `unit/test_coverage.py` | 6 | Not yet classified spans, greetings ignored, dismiss, rule-based vague findings |
| `unit/test_scope_delta.py` | 24 | Examples A–D, omitted kept (zero false removals), removal needs acceptance, conflict shows both quotes, modified supersedes only after acceptance, unverified reply quotes; at apply: label/targets/item/alternatives/actionable tampering, removal redirected to another requirement, token from another reply, new finding changed after compare, unknown/duplicate accepted ids, choice outside alternatives, only the intended target changes, reply must be new, applied findings survive recalculation |
| `unit/test_rate_limit.py` | 2 | Per-minute/per-day windows per address; deployment-wide daily budget fails closed and recovers |
| `unit/test_providers.py` | 20 | Gemini/OpenAI parse, empty/blocked/refusal/incomplete/malformed output, 429, 5xx, timeout, connection errors, registry not configured, default resolution, retry once / never on 429 |
| `integration/test_api.py` | 22 | Health, providers without secrets, full response contract, byte-exact original text, 400/413/422 validation, provider-not-configured, safe 503 without fail-over, body limit, rate limit, daily budget across addresses, CORS allowlist, all API security headers, sample restrictions, recalculation, tampered evidence, forged fact and status tampering refused, opaque tokens with no secret leakage, tampered/duplicate apply refused, compare/apply, 404 envelope |

The four API exploit tests (forged fact, status tampering, provenance, tampered apply) were run
against the previous `main` (`00c72e0`) and failed there, confirming they cover real gaps.

## Frontend — 19 tests (`frontend/src/test/`)

| File | Covers |
|---|---|
| `App.test.tsx` | Opens on the workspace, live counter, over-limit validation, provider error keeps input + Retry, grouped findings + sample label, quote selection highlights the exact phrase, accept-all → recalculate → brief, reject sends state, copy questions with feedback, keyboard tab navigation, compare → accept one → apply sends only that ID + Undo |
| `units.test.ts` | Pure review actions, user-origin labelling, N/A/answered toggles, checklist/questions copy text |
| `a11y.test.tsx` | axe-core: no serious/critical violations on input and results screens (contrast reviewed manually; jsdom cannot compute it) |

Fixtures in `src/test/fixtures/` were generated from the real backend pipeline on the sample.

## Results

Automated checks, re-run 28 Dec 2026 after the integrity hardening (local, Linux,
Python 3.13.18, Node 22.24.0; CI uses Python 3.12 and Node 22):

| Check | Result |
|---|---|
| Ruff lint + format | Passed |
| mypy (`app/`) | Passed (45 source files) |
| pytest | **149 passed** |
| ESLint, `tsc --noEmit` | Passed |
| Vitest | **19 passed** |
| Vite production build | Passed |
| `pip-audit`, `npm audit --omit=dev` | No known vulnerabilities |
| GitHub Actions | Runs on push to `main` (backend, frontend, audit jobs) — see the Actions tab |

Manual checks after the hardening (local servers, not CI):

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
