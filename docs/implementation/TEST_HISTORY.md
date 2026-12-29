# Test history

Earlier test rounds, kept for the record. Current results are in `docs/TESTING.md`.

## 29 Dec 2026 reviews and UI checks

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

## Before the upgrade (28 Dec 2026)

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

Live runs found four rule gaps, now fixed with regression tests: one sentence split into two
deadlines was flagged as a conflict; "I'm" (curly apostrophe) escaped the stopword list; generic
words (build, style, look, content/text, pickup) failed support; and a model-inferred date
("before 1 March" quoted as "before that") was Confirmed. Numbers in a finding must now appear in
its quote, otherwise it goes to Needs review. Model output varies run to run; statuses do not
depend on it beyond the quoted words.
The production run also found a Compare gap: a model paraphrase ("Exclude the blog entirely" for
"drop the blog idea completely") failed support, so the removal was mis-mapped. Removal verbs now
share an alias and "any more" counts as removal wording; regression tests cover both.
