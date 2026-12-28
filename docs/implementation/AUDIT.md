# Phase 0 — Repository audit and baseline (29 Dec 2026)

Baseline commit `24d0025` on `main` (local checkout fast-forwarded from `00c72e0`).

## Measured baseline

| Check | Result |
|---|---|
| Backend: ruff, ruff format, mypy (45 files) | Clean |
| Backend: pytest | **149 passed** |
| Frontend: eslint, tsc | Clean |
| Frontend: vitest | **19 passed** (incl. jsdom axe) |
| Production build | JS 263.85 kB (82.11 kB gzip) · CSS 29.28 kB (6.35 kB gzip) |
| Production `/health/ready` | `{"status":"ok","providers_configured":2}` |

Production after the upgrade and Render settings (29 Dec 2026): `/health/ready` reports
`"signing":"configured"` and `"collaboration":true` (see [DEPLOYMENT.md](../DEPLOYMENT.md)).

## Workflow map

`POST /analyse` → provider candidates → `ledger.build_findings` (exact-span evidence, support
check, classification) → `provenance.seal` (HMAC) → `pipeline.derive` (verify → conflicts →
Missing → readiness → questions → checklist → brief). Every review action sends the
browser-held `WorkspaceState` to `POST /recalculate` (no AI call). `POST /compare` proposes Scope
Delta changes; `POST /compare/apply` recomputes proposals server-side and applies only accepted
ids. Undo is one level, held in the browser.

## Security controls verified in code

HMAC provenance over immutable evidence (`services/provenance.py`), exact span re-verification
and user-origin demotion (`services/integrity.py`), server-side Scope Delta recomputation
(`services/scope_apply.py`), per-IP rate limits + deployment-wide daily live budget
(`core/rate_limit.py`), body cap and security headers (`core/middleware.py`), exact-origin CORS,
Vercel CSP, provider keys only in backend settings.

## Technical debt and gaps found

| # | Finding | Severity | Phase |
|---|---|---|---|
| 1 | Missing `WORKSPACE_SIGNING_SECRET` silently falls back to a per-process key in production | P1 | 1 |
| 2 | Left analysis column is `sticky` but often taller than the viewport → hidden content, awkward scroll | P1 (UX) | 2 |
| 3 | Question ranking is a fixed field order; ignores downstream impact | P2 | 7 |
| 4 | Checklist is hard-wired to `web-v1`; no profile boundary | P2 | 1/7 |
| 5 | No persistence: no collaboration, durable history or multi-level undo | Gap | 6/7 |
| 6 | Rate limits/budget are in-memory (single instance only) | P2 (documented) | 8 |
| 7 | Accessibility tested only in jsdom; no browser E2E | Gap | 3 |
| 8 | No dependency/impact model linking open decisions to delivery work | Gap | 4 |
| 9 | Visual design: flat hierarchy, no design tokens/primitives, long uniform finding cards | UX | 2 |

## Assumptions recorded

- The four reference screenshots were not attached; the plan's screenshot review
  (`01-ui-and-accessibility.md`) and the live app were used instead.
- Collaboration persistence is enabled only when `DATABASE_URL` is configured; Render's free disk
  is ephemeral, so no silent SQLite fallback is used in production.
- Owner and client access use bearer capability tokens in the `Authorization` header (not
  cookies): the frontend (vercel.app) and API (onrender.com) are cross-site, where third-party
  cookies are unreliable; header tokens are also not CSRF-able.
- Only the `web-v1` profile is claimed as supported.

## Implementation checklist

- [ ] P1 Foundations: production secret fail-fast, profile registry, dependency map, schemas
- [ ] P2 Design system + redesigned input page and one-scroll analysis workspace
- [ ] P3 Accessibility: keyboard/focus/semantics + Playwright + axe in a real browser
- [ ] P4 Decision Ripple engine, dashboard, 2D graph and table
- [ ] P5 Optional lazy-loaded 3D Ripple with WebGL/reduced-motion fallback
- [ ] P6 Collaboration: DB + migrations, capability tokens, invitations, client review, audit
- [ ] P7 Version history + diff, impact-ranked questions, risk indicators
- [ ] P8 Performance measurements, bundle budgets, audits
- [ ] P9 Full validation, docs, deployment notes, final report
