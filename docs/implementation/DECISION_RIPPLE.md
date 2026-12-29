# Decision Ripple

Shows how an unresolved client decision can affect downstream work. Everything is
deterministic: no model call is involved, and nothing is invented.

## Data

`backend/app/domain/ripple_web_v1.py` (profile `web-v1`):

- **15 activities** in six categories: planning, design, build, content, quality, delivery.
  Examples: effort estimate, milestone plan, sitemap, feature development, test planning,
  launch readiness, client sign-off.
- **35 edges** from checklist item → activity. Each edge has a type (`blocks`, `may_delay`,
  `requires_clarification`, `potentially_affects`, `informational`), a severity
  (high/medium/low) and a one-sentence rationale written for this project type.
- A unit test checks the map: every source is a checklist item and every target an activity,
  there are no duplicate edges, every rationale is a full sentence, the graph is bipartite (so
  it cannot have cycles), and every checklist item has at least one mapped consequence.

## Engine (`backend/app/services/ripple.py`, scoring in `ripple_scoring.py`)

For each checklist item the engine takes the current readiness state. Explicit, Partial,
Missing, not applicable and Conflict are computed by the existing readiness rules, so the
Ripple can never disagree with readiness. The engine then:

1. Decides the resolution: `resolved`, `needs_client_input`, `awaiting_review` (a verified
   client finding that is not yet accepted), `conflict`, `missing` or `not_applicable`.
2. Turns edges from open decisions active, and leaves resolved decisions' edges inactive.
3. Scores impact (an ordering heuristic, not a probability), with each factor shown:
   open decision 1, blocks estimate +3, each active edge's severity (3/2/1), +1 per `blocks`
   edge, core scope +2, timeline +2, acceptance criteria +2, conflict +3.
   Levels: high ≥ 10, medium ≥ 5, low > 0.
4. Gives each activity a status: `blocked` if any active `blocks` edge reaches it, `at_risk`
   for other active edges, otherwise `clear`. It lists the items driving that status.
5. Links each decision to the generated question that would resolve it.

The same engine ranks client questions (`services/questions.py`) and produces risk signals
(`services/risks.py`): unresolved high-impact scope, conflicts, missing acceptance criteria,
unconfirmed deadline, unclear responsibilities, scope changes awaiting approval. Risk signals
are labelled "rule-based, not predictions" in the UI.

A Hypothesis property test generates random finding mixes. It checks that every open decision
scores above 0, that resolved decisions have no active edges, and that activity statuses match
the active edges.

## Recalculation

`ripple`, `risks` and `profile` are part of every `AnalysisResponse`. That covers
`/analyse`, `/recalculate`, `/compare/apply`, version reads and the collaboration endpoints.
So the Ripple updates after every accept, edit or reject, every N/A choice, every answered
question and every applied change set. Proposals that were not accepted never reach the
state, so they cannot affect it. Undo restores the earlier response exactly.

## Interface (`frontend/src/pages/RipplePage.tsx`, `components/ripple/`)

- A summary row, a before/after card for the last applied change set, and risk signals.
- Decision filters (all, blocking, high impact, needs client input, resolved) and an activity
  category filter.
- A decision list (buttons with `aria-pressed`) and a detail panel (`aria-live`) showing the
  impact factors, quoted evidence, downstream activities with edge type and rationale, and
  the linked question with "Open questions" / "Ask the client".
- **2D map**: SVG with `role="img"`, title and description, dash patterns per edge type (not
  colour alone), and clickable, focus-dimmed nodes.
- **Table**: every edge with decision, activity, effect, severity and reason. It is the
  default view under 640 px.
- **3D view** (`Ripple3D.tsx`, React Three Fiber, lazy-loaded):
  - decisions are physically shaded spheres sized by impact; activities are cubes grouped by
    category;
  - edges are curved tubes, thicker and red for `blocks`;
  - canvas-texture labels, soft hemisphere and directional lighting;
  - `frameloop="demand"`, so nothing renders while idle;
  - orbit, zoom and reset, plus buttons for zoom in, zoom out and reset view;
  - selecting a sphere selects the decision everywhere;
  - damping (inertia) is off, so the scene never keeps moving by itself, and reduced motion
    also slows rotation;
  - without WebGL it shows a message and the 2D map and table stay available.

The 3D view is never the only way to see something: the list, detail panel, 2D map and table
carry the same information.
