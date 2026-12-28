# Client collaboration

## Model

Capability links, no accounts. This is the smallest design that gives persistence, isolation,
expiry, revocation and an audit trail without collecting personal data.

| Role | Credential | Can |
|---|---|---|
| Owner | `bro_` + 256-bit random token, in the private owner link `/share#owner=<id>.<token>` | Read the full workspace; save, restore or compare versions; create and revoke invitations; resolve responses; delete |
| Invited client | `bri_` + 256-bit random token, in `/review#<token>` | Read the least-privilege client view; submit answers, comments, scope decisions and details |

- Tokens come from `secrets.token_urlsafe(32)`. Only SHA-256 hashes are stored; the plaintext
  is shown once.
- Tokens travel in `Authorization: Bearer`, never in a query string. In links they sit in the
  URL fragment, which browsers do not send to servers. The app reads the fragment and removes
  it from the address bar.
- Owner lookups need the workspace id and the token hash together. Every owner failure (no
  such id, wrong token, expired) returns the same 404, so nothing can be enumerated.
- Client lookups return 401 for an invalid link, and 410 for a revoked or expired one.
- Every repository query is scoped by workspace id, and invitations resolve to exactly one
  workspace, so one project can never reach another's records. Tests cover this.

## What the client sees (`services/collaboration.client_view`)

The workspace title and version, the confirmed-only brief text, open questions, client-origin
requirements with their quotes, still-to-decide items and deliverables. It never shows user
notes (user-origin findings), Needs review findings, provenance tokens, provider or model
names, or owner responses.

## Responses and consent

The client submits one of four response kinds:

- **answer**: to a question that exists in the current version;
- **comment**: on a requirement;
- **scope_decision** on a requirement: Looks right (`accept`), Request a change or Needs
  discussion. The last two need an explanation;
- **additional**: general extra details, with no target.

The target id is validated against the current version. The body is at most 1,000
characters, and a workspace holds at most 200 responses.

Client states: awaiting response → clarification provided / change proposed / accepted /
needs discussion. The owner then resolves each response as accepted, rejected or
needs discussion.

**Accepting a response never edits findings.** The client's words go into Compare as a new
reply. The usual Scope Delta flow then applies: the server recomputes proposals, the owner
accepts each change, and undo is available. The original request and earlier replies stay
unchanged and traceable.

## Persistence

- SQLAlchemy 2 models (`app/db/models.py`): `workspaces`, `workspace_versions` (unique
  workspace + number), `invitations` (unique token hash), `client_responses` and
  `audit_events`. Foreign keys use `ON DELETE CASCADE`, and lookups are indexed.
- Alembic migration `0001_collaboration`, applied at startup by `Database.migrate()`. It is
  idempotent and runs on SQLite locally and on PostgreSQL in CI and production.
- Versions are append-only. Restore copies an old version forward as a new version. Every
  read re-derives the stored state, so provenance and evidence are checked again.
- Audit events (`workspace_created`, `version_saved`, `version_restored`,
  `invitation_created`, `invitation_revoked`, `review_opened`, `response_submitted`,
  `response_resolved`)
  store identifiers and counts only, never request text.
- **Retention:** workspaces expire after `WORKSPACE_RETENTION_DAYS` (default 30). Expired
  rows are hidden at once, and purged at startup and on each new share. The owner can delete
  a workspace immediately; the cascade removes its versions, invitations, responses and audit
  events. An invitation can never outlive its workspace.

## Configuration

| Variable | Default | Notes |
|---|---|---|
| `DATABASE_URL` | unset | Unset → collaboration endpoints return 503 `collaboration_unavailable` and the UI explains it. There is no in-memory fallback. `postgres://` URLs are mapped to psycopg 3. |
| `WORKSPACE_RETENTION_DAYS` | 30 | 1–365 |
| `INVITE_DEFAULT_DAYS` / `INVITE_MAX_DAYS` | 7 / 30 | The UI offers 1–30 days |
| `COLLAB_RATE_PER_MINUTE` / `_PER_DAY` | 60 / 2000 | Per IP, on all collaboration endpoints |

## Residual risks

- Anyone who holds a link has its rights until it expires or is revoked. Links can be
  forwarded. Mitigations: short default expiry, revocation, a "last opened" time per link,
  and an audit log.
- There is no identity proof for the client, so a response proves only that the link was used.
- The rate limiter is in-memory, per instance.
