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
  bottom edge: 740 px at 1024, 702 px at 1440 and 1680).
- The hero column has no top padding, so its first line (the eyebrow) starts at the same
  height as the form card (111 px from the top at every width from 1024 px).
- Below 1024 px the order is: pitch → form → guarantees, so the form comes before the
  supporting points.
- Form order: request box → character count and Clear → **Choose AI provider** → privacy
  strip → Analyse → Import project footer. The provider choice and the privacy notice are
  never side by side, because their heights differ. The provider row is a label beside a
  40 px, 18 rem select when the form (a CSS container) is at least 28 rem wide (`@md`), and
  stacked below that. The privacy strip is full width: the essential sentence is always
  visible, and "Privacy details" (a native `<details>`) holds the extra advice.
- "How it works": four columns from 1280 px, two from 640 px, one on phones. Each card is a
  compact row (icon, step, title, one or two lines).

### Workspace

- **Independent scroll panels from 1024 px.** The original request and the review panel sit
  in a grid whose height is the viewport minus the header (`max(34rem, 100dvh − 6.5rem)`).
  Each column scrolls on its own, so a long findings list never stretches the page (measured
  page height at 1440 × 900: 1,260 px, down from 3,008 px). The tab bar stays fixed at the top
  of the review panel, and in Findings the search and status filters stay pinned while the
  list scrolls.
- `ScrollArea` (`design-system/ScrollArea.tsx`) gives each panel: a thin indigo scrollbar
  (`#7177d1`, 4 : 1 on white) with a reserved gutter, fade edges that appear only when there is
  more content above or below, a Back to top button once you are most of a screen down, and a
  reset to the top when the tab changes. Scroll does not chain to the page at the ends.
- Both scroll panels are keyboard focusable (the tab panel and the original request), so the
  arrow keys scroll them. Selecting a highlight in the original text scrolls its finding card
  into view inside the review panel.
- Summary tiles open their tab and bring the two panels fully into view.
- **Below 1024 px there is one page scrollbar**: the columns stack and grow with the page, and
  none of the scroll UI appears.
- **Decision Ripple table from 1024 px:** the Table view sits in the same `ScrollArea`, capped at
  `clamp(22rem, 100dvh − 16rem, 40rem)` (640 px on a 900 px screen), so 35 relationships no
  longer stretch the page. The column headings are sticky and the top fade starts below them.
  The 2D map and 3D view keep their natural height. Below 1024 px the table grows with the page.
- **Page scrollbar:** styled to match the panels: a 14 px indigo gradient thumb (darker on hover
  and drag) on a pale lavender track. Chromium and Safari use `::-webkit-scrollbar`; Firefox gets
  `scrollbar-color` (guarded with `@supports`, because setting it in Chromium would turn the
  custom pseudo-elements off).
- **Server wake screen** (`WakeScreen`, `useServerWake`): a centred white card over a blurred
  page with the clock icon and soft rings, a progress bar paced on a typical 50 s wake (never
  shown as a promise), elapsed time and three steps (Waking the server → Loading AI providers →
  Ready). "Browse while it wakes up" shrinks it to a pill in the bottom-right corner.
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
