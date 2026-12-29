# Database operations

The database is needed only for client collaboration and, when present, the shared live-AI
limits. Analysis, review, Decision Ripple, history and export/import work without it.

## What is stored

| Table | Contents | Never stored |
|---|---|---|
| `workspaces` | id, title, owner-token hash, expiry | the owner token |
| `workspace_versions` | re-verified workspace state (request text, findings), summary | provider keys, raw model output |
| `invitations` | label, token hash, expiry, revocation, optional passcode hash, failed tries | invitation tokens, passcodes |
| `client_responses` | the client's answers and decisions | — |
| `audit_events` | who did what, when: ids and counts only | request text, quotes, answers, tokens |
| `usage_counters` | live-AI request counts per UTC day/minute | IP addresses (keyed hashes only) |

## Production database

**Current state (checked 29 Dec 2026):** the live API uses a Render free PostgreSQL database.
`/health/ready` reports `"collaboration": true`.

**It is not suitable for lasting data:** Render's free databases expire, and they have no
automatic backups. When it expires, `/health/ready` reports `"collaboration": false` and
sharing switches off; analysis keeps working.

To keep shared reviews, move to a paid managed PostgreSQL. Render Basic or any provider with
daily backups and point-in-time recovery works:

1. Create the database in the same region as the API.
2. Set `DATABASE_URL` on the API service to its internal connection string.
3. Deploy. Migrations run at startup (`0001_collaboration`, `0002_hardening`); both are
   additive and safe on an existing database.
4. Check `/health/ready` shows `"collaboration": true`.

## Connections and migrations

- SQLAlchemy pool with `pool_pre_ping`, so dropped connections are replaced automatically.
- Migrations run once at startup, inside one transaction. With more than one instance, run
  `alembic upgrade head` as a release step instead, so two instances never migrate at once.
- `0002_hardening` adds columns with defaults and a new table. It has been tested against a
  database that already had invitations (`test_migration_0002_keeps_existing_invitations`).

## Retention and deletion

- Shared workspaces expire **30 days** after creation (`WORKSPACE_RETENTION_DAYS`). Expired
  workspaces are invisible at once: every query filters on expiry.
- An **in-app job** deletes them at startup and then hourly
  (`RETENTION_INTERVAL_MINUTES`, 0 turns it off). It deletes 100 workspaces per transaction,
  rechecks the expiry inside the delete, and is idempotent. Versions, invitations, responses
  and audit events go with their workspace (`ON DELETE CASCADE`). Logs carry counts only.
- The same pass deletes usage counters older than two days.
- On a free instance that sleeps, the job runs whenever the server wakes up. For a fixed
  schedule, add a Render cron job running `python -m app.services.retention`.
- The owner can delete a workspace at any time; that is immediate and cascades the same way.
- Tests: `test_expired_workspaces_are_hidden_and_purged` covers deletion, an active workspace
  being kept, cascaded audit rows, and a second pass deleting nothing.

## Backups and recovery

With a paid managed database:

- Turn on daily backups and point-in-time recovery, and keep backups at least as long as the
  30-day retention.
- **Restore test, once before relying on it, then quarterly:** restore the latest backup to a
  new database, point a staging API at it, and check that an owner link opens, its versions
  load and its findings re-verify. Record the date and result here.
- After a restore, expired workspaces in the backup are deleted again by the next retention
  pass, so a restore does not bring deleted data back for long.
- Backups contain client request text. Store them encrypted, in the same region, with access
  limited to the people who run the service.

**Restore test status: not done** (the current free database has no backups).

## Signing key rotation

`WORKSPACE_SIGNING_SECRET` signs evidence provenance and keys the address hashes in
`usage_counters`.

- To rotate, generate a new value in Render → Environment (**Generate**) and redeploy.
- After rotation, findings in stored versions, open browser tabs and exported project files
  still load, but their evidence can no longer be verified: client findings go to Needs review
  until re-analysed. Rotate only when the secret may have leaked, and tell users.
- Never put the secret in the repository, the frontend or a chat.

## Monitoring

Available now:

- `/health/live` (process up) and `/health/ready` (signing configured, providers configured,
  collaboration on). An uptime monitor such as UptimeRobot, polling `/health/ready` every 5
  minutes, also keeps the free instance awake during a demo.
- Structured request logs with request id, path, status and duration, and never bodies.
- `retention pass failed` and `usage counter unavailable` log lines name the failure without
  client content.

Not set up yet: alerting on those log lines, and a dashboard. Both need a log drain
(Render → Logs → Log streams).

## Failure behaviour

| Failure | What users see |
|---|---|
| Database unreachable at startup | API starts with collaboration off |
| Database down while running | Sharing requests fail with a safe error; **live AI requests are refused** (`budget_unavailable`) because usage cannot be counted; the sample walkthrough still works |
| Database expired (free tier) | As above until a new `DATABASE_URL` is set |
