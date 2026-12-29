# Performance

Figures were re-measured on 29 Dec 2026 in a Linux container (4 vCPU, Python 3.13, Node 22),
the same day as the earlier Windows 11 laptop figures. Production adds network latency and
Render's free-tier cold start.

## Frontend bundle (`npm run build`, Vite 8)

| Chunk | Raw | Gzip | Loaded when |
|---|---|---|---|
| `index` (app shell, start screen) | 271.3 kB | **86.6 kB** | First visit |
| CSS | 67.1 kB | 11.9 kB | First visit |
| `ResultsView` (analysis workspace) | 42.3 kB | 12.2 kB | Fetched when an analysis starts (during the AI call), or when a saved or imported project opens |
| `RipplePage` | 17.3 kB | 5.3 kB | Decision Ripple opened |
| `SharePage` / `ReviewPage` / `HistoryPage` / `DiffView` | 14.6 / 8.1 / 4.5 / 4.5 kB | 4.6 / 3.0 / 1.8 / 1.4 kB | That page opened |
| `Ripple3D` (three.js + React Three Fiber) | 950.0 kB | 249.4 kB | **Only when "3D view" is selected** |

At `53a6365` the first screen was 95.2 kB gzip. This upgrade added 2.1 kB for the "What
BriefReady could not check" notices, project export/import and the passcode prompt. The 3D
chunk grew by 0.1 kB (rotate buttons, context-loss handling).

**Budgets:**

- first-screen JS at most 100 kB gzip (currently 86.6 kB: the workspace was split out on
  29 Dec 2026, which took the first screen from 98.1 kB to 86.6 kB);
- 3D chunk lazy only, never on the first screen.

## Backend latency (`scripts/measure_backend.py`)

These are in-process measurements, 60 runs after 5 warm-up runs, with the sample provider and
SQLite. They show BriefReady's own processing time, without network or AI provider time. Both
columns were measured with the same script in the same container, the baseline on a clean
checkout of `53a6365`:

| Endpoint | `53a6365` median | Now median | Now p95 |
|---|---|---|---|
| `POST /analyse` (evidence, classification, Ripple, risks, notices) | 13.0–13.3 ms | 13.7–14.0 ms | 18.0 ms |
| `POST /recalculate` (after a review action; no AI call) | 8.6 ms | 8.8–9.4 ms | 10.7 ms |
| `POST /compare` (sample provider) | 8.4–8.5 ms | 8.6–9.1 ms | 12.2 ms |
| `POST /versions/diff` (re-derives both sides) | 10.7–10.8 ms | 11.2–11.7 ms | 15.5 ms |
| `POST /projects/import` (re-verifies a backup) | — | 8.8–9.1 ms | 11.2 ms |
| `GET /workspaces/{id}` (owner) | 10.6–11.0 ms | 10.8–11.1 ms | 13.7 ms |
| `GET /review` (invited client) | 10.1 ms | 10.0–10.2 ms | 11.8 ms |

Ranges are two runs each. The new rule checks (instruction cues, non-English text, request
notices) cost well under 1 ms per analysis, which is within run-to-run noise.

**Live AI latency**, from the 38-case benchmark through the deployed API on 29 Dec 2026 (end
to end, including network and Render):

- Gemini: median 2.6 s, p95 7.6 s;
- OpenAI: median 7.1 s, p95 8.9 s, with 1 timeout in 38.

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
  workspace (five in total), not one per row. The audit list is capped at 50 rows. The version
  list skips the stored briefs; only the current version's brief is read (a test enforces it).
- The 3D scene uses `frameloop="demand"`, so it does no work while idle. The pixel ratio is
  capped at 1.75. The scene has at most 12 decision and 15 activity nodes.
- History snapshots are capped at 15 per tab. Per shared workspace: 200 client responses, 100
  versions and 20 invitations, enforced under a row lock so concurrent requests cannot pass
  the cap.
- Usage counters for the AI budget are one upsert per request (`INSERT … ON CONFLICT DO UPDATE
  … RETURNING`); old counters are deleted by the hourly retention pass.
- The 3D view is not lazily re-created on every visit: it mounts only when selected, and a lost
  WebGL context shows a retry button instead of re-rendering in a loop.

## Re-running

```bash
cd frontend && npm run build                     # chunk sizes
python scripts/measure_backend.py                # server-side latency, from the repo root
```

**Lighthouse 12** (production build served locally, start screen, 29 Dec 2026):

| Preset | Performance | Accessibility | Best practices | SEO | LCP | TBT | CLS |
|---|---|---|---|---|---|---|---|
| Desktop | 100 | 100 | 100 | 100 | 0.4 s | 0 ms | 0 |
| Mobile (simulated slow 4G, 4× CPU) | 99 | 100 | 100 | 100 | 1.8 s | 50 ms | 0 |

Before this pass: best practices 96, SEO 90 (no `robots.txt`: Vercel's catch-all rewrite served
the HTML page). Now `public/robots.txt` exists, the page preconnects to the API origin (set at
build time from `VITE_API_BASE_URL`), and built assets under `/assets/` are sent with
`Cache-Control: public, max-age=31536000, immutable` (file names carry a content hash). The live
Vercel headers were not checked from here.

**Not measured:** real-device runs on a low-powered phone, and the 3D view's frame rate. The 3D
view stays optional, and the 2D map and table are full alternatives.
