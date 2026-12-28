# UI design system

A light SaaS look with restrained gradients. Tokens live in `frontend/src/index.css`
(Tailwind 4 `@theme`). Primitives live in `frontend/src/design-system/`.

## Tokens

| Token | Use |
|---|---|
| `ink-950 … ink-500` (deep navy to cool grey) | Text and selected navigation. Body text is `ink-700` or darker; secondary text is `ink-600` |
| `lavender-50 … 300`, `brand-600/700` (indigo) | Surfaces, hover, focus ring, primary accents |
| `canvas` | Page background (soft white) |
| Status colours (emerald, amber, violet, rose, slate) | Always paired with an icon and a text label |
| `shadow-soft`, `shadow-lift` | The only two elevations |

Gradients appear in only five places:

- the start-screen hero background (violet → sky, very low alpha);
- the 2 px accent bar under the header;
- the primary button (indigo → blue → sky);
- selected cards (a gradient border);
- the headline accent text.

Everything else is flat white or very light lavender. There is no dark theme, neon, glow
or heavy glass.

## Component classes

`.card`, `.card-selected`, `.surface-muted`, `.btn-primary`, `.btn-secondary`, `.btn-ghost`,
`.btn-danger`, `.input`, `.chip` (with `aria-pressed` styling), `.pill`, `.eyebrow`,
`.section-title`, `.kbd`.

## Primitives

- `Icon`: one stroke icon set, `aria-hidden` by default.
- `ProgressRing`: a readiness ring with a label.
- `Meter`: `role="meter"` with min, max and value.
- `Dialog`: native `<dialog>` with `showModal`. Escape closes it, focus returns to the
  opener, and it is labelled by its title.
- `EmptyState`, `Stat`, `PageHeader`, `Pill`.
- `Toast`: visual only. The single `aria-live` region lives in the app shell, so nothing is
  announced twice.

## Layout rules

- **One document scrollbar.** The workspace has no nested scroll containers.
- The original request column is sticky only when it fits the viewport (`useFitsViewport`).
  Otherwise it scrolls with the page.
- Workspace order: page header → summary row (readiness ring, findings to review, open
  decisions, estimate blockers) → original request | tabs (Findings, Brief, Checklist,
  Questions, Readiness, Compare reply).
- Decision Ripple, Version history and Client review are separate routes in the primary
  navigation. That navigation appears only once a workspace exists, which keeps the start
  screen simple.
- Below 640 px, columns stack, navigation labels wrap, and the Ripple opens on the Table view.
- Motion: only short colour and opacity transitions, all off under `prefers-reduced-motion`.
- Forced colours (Windows High Contrast) keep borders and focus rings visible.
