# Version history

## In the browser tab (always available)

`frontend/src/features/useHistory.ts` keeps up to 15 snapshots in `sessionStorage`. Each one
holds the workspace state plus a summary: readiness, findings, confirmed, open decisions,
blockers and open questions. Snapshots are recorded automatically on:

- the initial analysis;
- every accepted client-reply change set;
- before and after a restore;
- **Save version** (manual).

**Compare** sends two states to `POST /api/v1/versions/diff`. The server re-derives both
sides, so tampered snapshots are re-verified and demoted. It returns:

- findings added, removed or changed (status, review state or text);
- decisions resolved or reopened, with before/after readiness reasons and the downstream
  activities each one affects;
- blockers added or cleared;
- scope tasks added or removed;
- before/after summaries.

**Restore** asks for confirmation in a dialog, records "Before restore", recalculates the
chosen state on the server, and keeps the previous state for Undo. History is never
rewritten.

## On the server (shared workspaces)

With collaboration enabled, owners save versions to the server. Each version is an
immutable row with a number, label, author, timestamp, the state, and the
summary. `GET /workspaces/{id}/diff?base=&target=` compares two stored versions with the same
diff engine. Restore creates a new version, copied from the old one, labelled
"Restored from version N", and writes an audit event. Clients always see the newest version.

## Decision comparison

The Decision Ripple page uses the same summary to show **"Since the last applied change
set"**: decisions resolved, blockers removed and open decisions before vs after. The data comes
from the workspace's undo copy, so it covers exactly the last consent-gated change.
