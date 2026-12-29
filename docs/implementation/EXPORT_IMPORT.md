# Project export and import

Status: **complete** (browser export, server-verified import, preview before replace).

A project file lets a user keep a copy of their work outside the browser tab, or move it to
another browser. It is not a trust carrier: the server re-checks everything in it.

## Where

- **Export project:** History page. Downloads `briefready-project-YYYY-MM-DD.json`.
- **Import project:** History page, and under the request form on the home page ("Have a saved
  project file?").

## Format (version 1)

```json
{
  "format": "briefready.project",
  "format_version": 1,
  "exported_at": "2026-12-29T10:00:00.000Z",
  "current": { "label": "Current workspace", "state": { "...": "WorkspaceState" } },
  "history": [
    { "label": "Initial analysis", "at": "2026-12-29T09:00:00.000Z", "state": { "...": "WorkspaceState" } }
  ]
}
```

- `state` is the same `WorkspaceState` the API already accepts: original text, replies,
  findings (with quotes, offsets and provenance tokens), review decisions, profile and mode.
- `history` holds up to 15 browser versions, newest first.
- Limits: the file must be under 3 MB; each state must fit the API's 256 KB request limit.

## Import, step by step

1. The browser checks the envelope only: JSON, `format`, `format_version`, a current state, at
   most 15 history entries. Anything else is refused with a plain message, and nothing is sent.
2. Each state is sent separately to `POST /api/v1/projects/import`. The server:
   - validates it against the strict schema (unknown fields, statuses or items are refused);
   - re-runs the full derivation: every quote must match its document at its offsets, and
     every provenance token must verify with this server's signing key;
   - reports `claimed_verified`, `verified`, the `demoted` finding ids and how many findings
     are `no_longer_confirmed`.
3. The browser shows a preview. Nothing changes until the user confirms.
4. On confirm, the file's history joins the tab history (labelled "Imported: …"), the current
   state becomes the workspace, and the previous workspace stays in history and in Undo.

A finding whose quote, offsets, text or token was edited loses its verified evidence and goes
to Needs review. An unsupported edit to the finding text becomes the user's own note and never
enters the confirmed sections of the brief.

## Compatibility policy

- `format_version` changes only when an older app could misread the file. Adding an optional
  field does not change it.
- The app reads only versions it knows and says which version a file uses otherwise.
- Files from **another deployment**, or exported before the signing secret was **rotated**,
  import, but their evidence cannot be verified: all client findings go to Needs review. This
  is intentional; the server cannot tell an old token from a forged one.
- A history entry the server refuses (malformed) is left out and counted in the preview.

## Tests

- `backend/tests/integration/test_projects.py`: untouched round trip; edited quote and token;
  edited original text; unknown format, version and fields; malformed state.
- `frontend/src/test/project.test.tsx`: format checks, the preview, the warning for
  unverifiable evidence, and a non-project file being refused without a server call.
