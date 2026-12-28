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

## Technology and implementation

- **Frontend:** React 19, TypeScript 6 (strict), Vite 8, Tailwind CSS 4, Vitest + Testing Library + axe-core.
- **Backend:** Python 3.12, FastAPI, Pydantic 2, pydantic-settings, Uvicorn; Ruff, mypy, pytest.
- **AI:** `google-genai` (JSON-schema structured output) and `openai` (Responses API
  `responses.parse`). Default models `gemini-3.5-flash-lite` / `gpt-6.2-sol`, configurable.
- **Design:** the model only proposes candidates and exact quotes; deterministic services decide
  status, Missing items, readiness and questions. Stateless server; no database. Findings carry
  an HMAC-signed evidence provenance token, so the browser-held workspace cannot forge facts.
- **Hosting plan:** Render (API) + Vercel (static frontend). CI: GitHub Actions, pinned actions.

## Changes from the Round 1 plan

1. **Two selectable providers** (Gemini and OpenAI) instead of Gemini only; the user chooses one
   per analysis and there is no automatic cross-provider fail-over.
2. **Database-free Round 2:** PostgreSQL saved versions remain a Round 3 item; the draft lives in
   the browser tab (sessionStorage).
3. **Workspace-first UI:** the app opens straight into the analysis tool — no dashboard or login.
4. **Labelled sample walkthrough** added so the app is usable even when no provider key is set.

## Three Round 3 improvements

| Improvement | Round 2 (done) | Round 3 (planned) |
|---|---|---|
| **Evidence Ledger** | IDs, exact quotes, offsets, verification, server-signed provenance, review state, repeated-phrase mapping, Not yet classified | Two-way highlighting, richer support checks, held-out evaluation set |
| **Decision Readiness Map** | Deterministic field/item states, score, reasons, estimate blockers, N/A, prioritised questions | Dependency map between decisions, per-project checklist variants |
| **Consent-Gated Scope Delta** | Reply comparison with 8 change labels, old/new evidence, per-change accept, server-recomputed apply, omission ≠ removal, undo | Full revised-request mode, saved version history in PostgreSQL |

## Testing summary

Backend 149 tests passed, including tampering tests for the Evidence Ledger and Scope Delta;
frontend 19 tests passed (incl. axe accessibility checks); Ruff, mypy, ESLint, tsc, the
production build and dependency audits pass. Details: [TESTING.md](TESTING.md).
Live smoke tests **passed** on 28 Dec 2026 with real keys: Gemini (`gemini-3.5-flash-lite`) and
OpenAI (`gpt-6.2-sol`) analyse, live Compare → apply → Undo, invalid-key safe error; the same
checks passed on the deployed site. The integrity hardening was verified locally in Chromium under
the production security headers.

## Known limitations

- LLM output varies between runs; the rules keep statuses tied to verified quotes, but which
  statements a model proposes can differ.
- English-only rule lists; heuristics are conservative and send uncertain cases to Needs review.
- In-memory rate limiting and daily budget (single instance); free-tier cold starts on Render.
- The checklist is tuned to website and small software project requests.
