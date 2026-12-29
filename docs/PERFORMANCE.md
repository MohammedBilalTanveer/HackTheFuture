# Performance

Every figure below was measured on 29 Dec 2026, on a Windows 11 laptop running Python 3.12
and Node 22. Production adds network latency and Render's free-tier cold start.

## Frontend bundle (`npm run build`, Vite 8)

| Chunk | Raw | Gzip | Loaded when |
|---|---|---|---|
| `index` (app shell, start screen, workspace) | 306.4 kB | **95.2 kB** | First visit |
| CSS | 64.8 kB | 11.4 kB | First visit |
| `RipplePage` | 16.4 kB | 5.1 kB | Decision Ripple opened |
| `SharePage` / `ReviewPage` / `HistoryPage` | 13.7 / 6.5 / 4.3 kB | 4.3 / 2.5 / 1.8 kB | That page opened |
| `Ripple3D` (three.js + React Three Fiber) | 949.6 kB | 249.3 kB | **Only when "3D view" is selected** |

The bundle before the upgrade was 263.9 kB raw, 82.1 kB gzip, in one chunk. The first screen
grew by 9.3 kB gzip (new design system, router, history and readiness views). The Ripple,
History, Sharing and Review pages are split out with `React.lazy`. three.js appears only in
the `Ripple3D` chunk: `WebGLRenderer` occurs in no other chunk.

**Budgets:**

- first-screen JS at most 100 kB gzip (currently 95.2 kB);
- 3D chunk lazy only, never on the first screen.

## Backend latency (`scripts/measure_backend.py`)

These are in-process measurements over 200 runs with the sample provider. They show
BriefReady's own processing time; network and AI provider time are not included.

| Endpoint | Median | p95 |
|---|---|---|
| `POST /analyse` (sample provider: evidence, classification, Ripple, risks) | 10.0 ms | 11.4 ms |
| `POST /recalculate` (after a review action; no AI call) | 4.7 ms | 5.7 ms |
| `POST /compare` (sample provider) | 5.3 ms | 6.5 ms |
| `POST /versions/diff` (re-derives both sides) | 6.9 ms | 7.9 ms |
| `GET /workspaces/{id}` (owner, SQLite) | 7.5 ms | 12.5 ms |
| `GET /review` (invited client, SQLite) | 10.4 ms | 13.2 ms |

Live analysis time is set by the provider, about 4–20 s (see TESTING.md). BriefReady adds
roughly 10 ms to that.

## Efficiency decisions

- **No AI calls** for review actions, readiness, Ripple, questions, risks, checklist, brief,
  version diff, collaboration reads or restores. They are all deterministic and re-derived
  in milliseconds.
- One provider call per analysis, with one bounded retry. Provider concurrency is capped
  (`LLM_MAX_CONCURRENCY`). There is no automatic fan-out to a second provider.
- Collaboration queries are always keyed by indexed columns:
  - `workspaces.owner_token_hash` (unique) and `workspaces.expires_at`
  - `invitations.token_hash` (unique)
  - `workspace_versions(workspace_id, number)` (unique)
  - `client_responses.workspace_id`
  - `audit_events.workspace_id`

  The owner view loads versions, invitations, responses and audit with one query each per
  workspace (four in total), not one per row. The audit list is capped at 50 rows.
- The 3D scene uses `frameloop="demand"`, so it does no work while idle. The pixel ratio is
  capped at 1.75. The scene has at most 12 decision and 15 activity nodes.
- History snapshots are capped at 15 per tab. Client responses are capped at 200 per workspace.

## Re-running

```bash
cd frontend && npm run build                       # chunk sizes
backend/.venv/Scripts/python scripts/measure_backend.py   # from the repo root
```
