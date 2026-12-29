# Features and status

Status key: **Complete** = implemented end to end, with automated tests. **Limited** = works,
with the stated limit. **Planned** = designed, not built. **Pending** = needs people outside the
team. Nothing below is a placeholder.

| Feature | Status | Where to see it | Tests |
|---|---|---|---|
| Evidence-backed extraction (Gemini or OpenAI, one per request) | Complete | Workspace → Findings | backend unit + API, frontend, E2E |
| Confirmed / Unclear / Missing / Exclusion / Needs review classification | Complete | Findings filters and badges | `test_classify`, `test_integrity` |
| Exact-quote highlighting in the unchanged original | Complete | Left column of the workspace | frontend + E2E |
| Not yet classified coverage (assign or dismiss) | Complete | Findings → Not yet classified | `test_coverage`, frontend |
| Decision readiness (completeness, not confidence) with field breakdown | Complete | Summary row, Readiness tab | `test_readiness`, frontend |
| Confirmed-only brief, deliverables checklist | Complete | Brief, Checklist tabs | `test_questions_brief`, E2E |
| **Impact-ranked client questions** (max 6) with reasons | Complete | Questions tab → "Why this is #N" | `test_ripple`, frontend |
| Consent-gated Scope Delta (compare → accept per change → apply → undo) | Complete | Compare reply tab | `test_scope_delta`, frontend, E2E |
| **Decision Ripple** engine (curated, deterministic) | Complete | Decision Ripple page | `test_ripple` (incl. property test), API, E2E |
| Ripple 2D map, decision list and dependency table | Complete | Ripple → 2D map / Table | frontend, E2E (axe) |
| **3D Decision Ripple** (optional, lazy-loaded) | Complete | Ripple → 3D view | E2E (WebGL + reduced motion), frontend fallback |
| Before/after decision comparison | Complete | Ripple → "Since the last applied change set"; History compare | API + E2E |
| **Risk intelligence** (rule-based signals) | Complete | Ripple page, Readiness tab | `test_ripple`, frontend |
| **Version history** in the tab: snapshots, compare, restore | Complete | Version history page | frontend, E2E |
| **Client collaboration**: shared review, invitations, answers, comments, approvals | Complete when `DATABASE_URL` is set | Client review page, `/review#…` link | `test_collaboration` (SQLite + PostgreSQL), frontend, E2E |
| Server-side versions, restore, audit log (shared workspaces) | Complete when `DATABASE_URL` is set | Client review → Shared versions, Activity log | `test_collaboration` |
| **Project backup**: export a project with its history; import re-verifies every finding on the server | Complete | Version history → Export / Import project | `test_projects`, `project.test.tsx`, E2E (fresh browser) |
| **Passcode-protected review links** (optional), lockout after 10 tries, stale-reply guard | Complete when `DATABASE_URL` is set | Client review → Passcode (optional) | `test_collab_hardening`, frontend, E2E |
| Durable, shared AI budget and per-IP AI limits; scheduled retention job | Complete when `DATABASE_URL` is set (otherwise in-memory) | `/health/ready`, `DATABASE_OPERATIONS.md` | `test_collab_hardening`, `test_collaboration` |
| **"What BriefReady could not check" notices**: mobile app, online shop, non-English text | Complete | Workspace, above the summary | `test_request_check`, frontend |
| Prompt-injection and planted-assumption protection (instruction cues → Needs review) | Complete | Findings | `test_adversarial` (18 cases), benchmark |
| **AI accuracy benchmark** (38 hand-labelled cases, Gemini and OpenAI separately) | Complete; labels pending independent review | `docs/evaluation/README.md` | `tests/evaluation/` in CI |
| Checklist profile framework | Limited | `GET /api/v1/profiles` | Only `web-v1` (websites and small web apps) is supported |
| `mobile-v1`, `ecommerce-v1` profiles | Planned (draft scopes in `implementation/PROJECT_PROFILES.md`) | Notice explains the limit | — |
| Hindi, Kannada, mixed-language rules | Planned (`implementation/LANGUAGES.md`); such text goes to Needs review | Notice explains the limit | `test_request_check` |
| User validation with 3–5 freelancers | Pending (protocol ready: `USER_VALIDATION.md`) | — | — |

## Decision Ripple (summary)

Every open checklist decision is linked to downstream delivery activities by a curated map
(`backend/app/domain/ripple_web_v1.py`: 15 activities, 35 explained edges). The page shows the
impact summary, blockers, risk signals, the selected decision's factors, evidence, downstream
activities and the client question that would resolve it. It recalculates on every review
action, and after an accepted Scope Delta change. Unaccepted proposals never affect it.
Details: [implementation/DECISION_RIPPLE.md](implementation/DECISION_RIPPLE.md).

## Client collaboration (summary)

The owner shares a snapshot to the server, and gets a private owner link. They can then
create expiring, revocable invitation links. The invited client sees only the brief, the
requirements with their quotes, open questions and still-to-decide items. They answer
questions, mark requirements as "Looks right", "Request a change" or "Needs discussion",
comment, and add details. The owner accepts, rejects or discusses each response. Accepting
records intent only. To change the brief, the owner brings the client's words into Compare,
where the normal consent-gated Scope Delta applies.
Details: [implementation/CLIENT_COLLABORATION.md](implementation/CLIENT_COLLABORATION.md).

## Version history (summary)

Every analysis, accepted change set, restore and manual save is recorded in the tab, up to 15
snapshots. Compare re-derives both versions on the server and lists the changes: findings
changed, decisions resolved or reopened (with before/after reasons and affected activities),
blockers, and scope. Restore asks first and records the current state, so it can be undone.
Shared workspaces keep append-only server versions.
Details: [implementation/VERSION_HISTORY.md](implementation/VERSION_HISTORY.md).

## What is deliberately not included

- No generic AI chat, and no AI-generated dependencies, risks or rankings: all are rules.
- No accounts or email. Collaboration uses capability links (see SECURITY.md for trade-offs).
- No claim of support for project types other than websites and small web apps, or for
  languages other than English.
- No email or SMS identity checks for clients (see SECURITY.md for why).
