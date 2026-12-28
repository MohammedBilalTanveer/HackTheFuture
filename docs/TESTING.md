# Testing

All automated tests are deterministic and need **no API keys or network**: provider SDK clients
are replaced with fakes, and the frontend talks to a mocked `fetch`.

## Commands (identical in CI — `.github/workflows/ci.yml`)

```bash
cd backend  && ruff check . && ruff format --check . && mypy app && pytest
cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build
```

## Backend — 89 tests (`backend/tests/`)

| File | Covers |
|---|---|
| `unit/test_evidence.py` | Exact offsets, Unicode/whitespace normalisation, repeated-phrase occurrence choice, quote not found, unsupported quote, alias/stem support, tampered offsets |
| `unit/test_classify.py` | No payment gateway → Exclusion; coordinated negation; maybe / if budget allows; "Could you…?"; "no later than"; payment on pickup vs no online payment; card payment conflict; modern website; conflicting deadlines; conflict clearing; vague-term field relevance; wrong field/item |
| `unit/test_readiness.py` | Fixed counts, 0/50/100 scores, unreviewed = Partial, accepted Unclear stays open, user-origin Partial + blocker, N/A only where allowed, exclusion settles, design never blocks, rejection reopens |
| `unit/test_questions_brief.py` | Max six, priority order, combined pairs, Missing before Unclear, quote insertion, answered closes and next moves up, confirmed-only brief, "To be confirmed", task/constraint/pending separation |
| `unit/test_coverage.py` | Not yet classified spans, greetings ignored, dismiss, rule-based vague findings |
| `unit/test_scope_delta.py` | Examples A–D, omitted kept (zero false removals), removal needs acceptance, conflict shows both quotes, modified supersedes only after acceptance, unverified reply quotes, forged removal/evidence refused |
| `unit/test_providers.py` | Gemini/OpenAI parse, empty/blocked/refusal/incomplete/malformed output, 429, 5xx, timeout, connection errors, registry not configured, default resolution, retry once / never on 429 |
| `integration/test_api.py` | Health, providers without secrets, full response contract, byte-exact original text, 400/413/422 validation, provider-not-configured, safe 503 without fail-over, body limit, rate limit, CORS allowlist, security headers, sample restrictions, recalculation, tampered evidence, compare/apply, 404 envelope |

## Frontend — 18 tests (`frontend/src/test/`)

| File | Covers |
|---|---|
| `App.test.tsx` | Opens on the workspace, live counter, over-limit validation, provider error keeps input + Retry, grouped findings + sample label, quote selection highlights the exact phrase, accept-all → recalculate → brief, reject sends state, copy questions with feedback, keyboard tab navigation, compare → accept one → apply sends only that ID + Undo |
| `units.test.ts` | Pure review actions, user-origin labelling, N/A/answered toggles, checklist/questions copy text |
| `a11y.test.tsx` | axe-core: no serious/critical violations on input and results screens (contrast reviewed manually; jsdom cannot compute it) |

Fixtures in `src/test/fixtures/` were generated from the real backend pipeline on the sample.

## Results (28 Dec 2026, local, Windows 11, Python 3.12.5, Node 22.13.0)

| Check | Result |
|---|---|
| Ruff lint + format | Passed |
| mypy (`app/`) | Passed (43 files) |
| pytest | **89 passed** |
| ESLint, `tsc --noEmit` | Passed |
| Vitest | **18 passed** |
| Vite production build | Passed |
| Manual browser run (sample walkthrough: analyse → accept → brief → compare → apply → undo; 375 px mobile, no horizontal overflow; no console errors) | Passed |
| GitHub Actions | Runs on push to `main` — see the Actions tab for the latest status |
| Live Gemini / OpenAI smoke test | **Not run** — no API keys available at build time |

## Manual live smoke test (release step, needs keys)

1. Set `GEMINI_API_KEY` (and/or `OPENAI_API_KEY`) in `backend/.env`; start both servers.
2. Paste the sample request, choose each configured provider, click **Analyse request**.
3. Check: findings have verified quotes, statuses look sensible, no key appears in the browser
   Network tab, and an invalid key yields a safe error with the input preserved.
