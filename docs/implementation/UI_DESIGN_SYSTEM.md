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
| `radius-card` (14 px), `radius-control` (10 px) | Cards and panels; buttons and inputs |

Gradients appear in only five places:

- the start-screen hero background (violet → sky, very low alpha);
- the 2 px accent bar under the header, and the 4 px bar on top of the request card;
- the primary button (indigo → blue → sky);
- selected cards (a gradient border);
- the headline accent text.

Everything else is flat white or very light lavender. There is no dark theme, neon, glow
or heavy glass.

## Component classes

`.page-container`, `.card`, `.card-selected`, `.surface-muted`, `.icon-tile`, `.btn-primary`,
`.btn-secondary`, `.btn-accept`, `.btn-ghost`, `.btn-quiet-danger`, `.btn-danger`, `.input`,
`.chip` (with `aria-pressed` styling), `.pill`, `.eyebrow`, `.section-title`, `.kbd`.

Button roles: `.btn-primary` for the one main action on a screen (Analyse, Accept all
verified, Compare); `.btn-accept` (tinted, with a check icon) for accepting a single finding;
`.btn-secondary` for neutral actions (Edit, Save version); `.btn-quiet-danger` for Reject,
which turns rose only on hover so it never competes with Accept; `.btn-danger` for
irreversible actions such as deleting a shared workspace. Buttons are at least 36 px high.
Disabled buttons are dimmed and desaturated, and the request form also explains in text
why Analyse is unavailable, so the state is never shown by colour alone.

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

### Shared page grid

Header, main content and footer all use `.page-container`, so their left and right edges
line up at every width:

| Viewport | Gutter each side | Content width |
|---|---:|---|
| below 768 px | 16 px | full width minus gutters |
| 768–1023 px | 24 px | full width minus gutters |
| 1024–1439 px | 32 px | full width minus gutters |
| 1440 px and above | 48 px | capped at 92 rem (1472 px) |

Measured: 1440 px → 1344 px of content; 1680 px → 1472 px; 1920 px → 1472 px, centred.
Text blocks keep their own limits (`max-w-prose`, `60ch`, `18ch` for the headline), so a
wide container never means wide lines.

### Start screen

- 1024 px and up: two columns (5 : 7). The left column holds the eyebrow, the headline
  (`clamp()` sized, gradient on the closing phrase only), the description and four
  guarantees, each of which the code enforces. The right column holds the request form.
  The Analyse button sits above the fold at 900 px height from 1024 px up (measured
  bottom edge: 757 px at 1024, 660 px at 1440, 642 px at 1680).
- Below 1024 px the order is: pitch → form → guarantees, so the form comes before the
  supporting points.
- The request form is a CSS container. The provider select and the privacy notice sit side
  by side only when the form itself is at least 36 rem wide (`@xl`); otherwise they stack.
- "How it works": four columns from 1280 px, two from 640 px, one on phones. Each card is a
  compact row (icon, step, title, one or two lines).

### Workspace

- **One document scrollbar.** The workspace has no nested scroll containers.
- The original request column is sticky only when it fits the viewport (`useFitsViewport`).
  Otherwise it scrolls with the page.
- Workspace order: page header → summary row (readiness ring, findings to review, open
  decisions, estimate blockers) → original request | tabs (Findings, Brief, Checklist,
  Questions, Readiness, Compare reply).
- Decision Ripple, Version history and Client review are separate routes in the primary
  navigation. That navigation appears only once a workspace exists, which keeps the start
  screen simple.
- The findings toolbar (search beside the status filters) goes onto one row when the review
  panel is at least 48 rem wide. Each finding card puts the reason and its actions on one
  row when there is room.
- Below 1024 px the primary navigation is a row of four equal tabs, each showing an icon
  and a short label (Workspace, Ripple, History, Share); the full name is still the link's
  accessible name.
- Below 640 px: columns stack; the summary becomes two columns (readiness full width); the
  workspace tabs become a 3 × 2 segmented grid; the Ripple opens on the Table view.
- Motion: only short colour and opacity transitions, all off under `prefers-reduced-motion`.
- Forced colours (Windows High Contrast) keep borders and focus rings visible.
