# Accessibility (target: WCAG 2.2 AA)

BriefReady targets WCAG 2.2 AA. This page lists what has been verified and how. It does **not**
claim conformance: no audit by an assistive-technology user has been done.

## How it is tested

| Layer | Tool | Where |
|---|---|---|
| Real browser, axe rules `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa` (colour contrast included) | Playwright + `@axe-core/playwright`, Chromium | `frontend/e2e/*.spec.ts` |
| jsdom, axe (contrast cannot be computed there) | Vitest + axe-core | `frontend/src/test/a11y.test.tsx` |
| Keyboard-only journey, focus return, visible focus | Playwright | `e2e/a11y-modes.spec.ts` |
| Reflow at 320 / 375 / 390 / 768 / 1024 / 1280 / 1440 / 1680 / 1920 px | Playwright (`scrollWidth ≤ clientWidth` on every view) | `e2e/a11y-responsive.spec.ts` |
| Reduced motion with the 3D view; 3D camera by buttons only; WebGL context loss | Playwright `reducedMotion: "reduce"` | `e2e/a11y-modes.spec.ts` |
| Forced colours (Windows High Contrast emulation) | Playwright `forcedColors: "active"`, axe, focus outline check | `e2e/a11y-modes.spec.ts` |
| User text spacing (WCAG 1.4.12 values) | Playwright: injected stylesheet, overflow and clipping check | `e2e/a11y-modes.spec.ts` |

**Result (29 Dec 2026, Chromium, 22 browser tests):** no serious or critical axe violations on
any of these screens:

- start screen;
- workspace (desktop and 375 px);
- compare proposals;
- Decision Ripple (desktop and 375 px);
- version history;
- owner collaboration page;
- client review page (desktop and 375 px), including the passcode prompt;
- the workspace in forced colours.

No rules are disabled. In CI the same checks run in the `e2e` job.

## Criteria and evidence

| WCAG 2.2 criterion | How it is met | Verified by |
|---|---|---|
| 1.1.1 Non-text content | Icons are `aria-hidden` next to text. The 2D map is `role="img"` with a title and a description. The 3D canvas has an accessible name, and the list, table and detail panel carry the same data | axe, manual review |
| 1.3.1 Info and relationships | Every page has one `h1`, including pages that show only a message (invalid or locked review link, passcode prompt, error page, "Start with a client request"); headings in order, landmarks (`banner`, `nav "Primary"`, `main`, `contentinfo`), lists, `fieldset`/`legend` for radio groups, `<table>` with headers | axe, tests query by role |
| 1.4.1 Use of colour | Each status has an icon and a text label. Edge types use dash patterns as well as colour. Highlights have a legend | manual review |
| 1.4.3 / 1.4.11 Contrast | Text is `ink-600` or darker on white or lavender; focus ring is `brand-600` | axe in a real browser |
| 1.4.10 Reflow | No horizontal overflow at 320 CSS px (1280 px at 400% zoom) on any view | Playwright, 9 viewports |
| 1.4.12 Text spacing | With line height 1.5, letter spacing 0.12 em, word spacing 0.16 em and paragraph spacing 2 em, no overflow and no clipped buttons, links, headings, labels or tabs; tabs still work | Playwright `user text spacing` |
| 2.5.7 Dragging movements | The 3D camera has Rotate left/right, Zoom in/out and Reset buttons; dragging is optional. The 2D map, table and list need no dragging | Playwright clicks every camera button |
| 1.4.4 Resize text | Relative units. Below 1024 px the workspace scrolls with the page; from 1024 px the original request and the review panel are fixed-height panels that scroll on their own (both keyboard-focusable), and text grows inside them | covered by the 320 px reflow test |
| 2.1.1 / 2.1.2 Keyboard, no trap | Every action is a native button, link or input. Tabs follow the ARIA pattern (arrows, Home, End). Native `<dialog>` closes on Escape | Playwright keyboard test, Vitest |
| 2.4.1 Bypass blocks | "Skip to content" link | Playwright |
| 2.4.2 Page titled | Each route sets `document.title` | Playwright |
| 2.4.3 Focus order, 2.4.11 Focus not obscured | DOM order follows the visual order. The header is short, and sticky regions never cover focused controls. After Accept, Edit or Restore, focus returns to the same finding card (its buttons are `aria-disabled` during the update rather than `disabled`, which would drop focus); after Reject, focus moves to the findings panel. Only the selected tab sets `aria-controls` | manual review; Vitest `keeps focus on the same finding card after Accept` |
| 2.1.1 Keyboard (scroll panels) | From 1024 px the original request, the review panel and the Decision Ripple table scroll on their own; both are focusable so the arrow keys scroll them | Playwright `wide workspace: the review panel scrolls on its own`, `wide Ripple table scrolls in its own panel` (axe included) |
| 4.1.3 Status messages, 2.2.1 Timing (server wake screen) | The waking-up screen is a native modal dialog (focus kept inside, Escape minimises it to a corner button). Start, ready and give-up are announced in the live region; the elapsed timer is not announced each second. Nothing times out on the user: it waits, then offers Try again. Animations stop with reduced motion | Vitest `wake.test.tsx`; axe in Chromium on the open dialog |
| 2.4.7 Focus visible | A global `:focus-visible` 2 px ring. Text fields, tabs and the provider menu draw a soft ring with `box-shadow` and keep a transparent outline (`outline-hidden`), which forced colours turns visible; before this fix they used `outline: none`, so focus vanished in High Contrast | Playwright forced-colours test (fails on the old style) |
| 2.5.3 Label in name | Shortened navigation labels at tablet width keep the full label as the accessible name | Playwright (accessible names match) |
| 2.5.8 Target size (minimum) | Buttons and chips are at least 24 × 24 px | manual review |
| 3.3.1 / 3.3.2 Error identification, labels | Every input has a visible `<label>`. The over-limit message is linked with `aria-describedby`. Submit is disabled with a reason | Vitest |
| 4.1.2 Name, role, value | Toggles use `aria-pressed`; tabs use `aria-selected` and `aria-controls`; meters use `role="meter"` with values | axe, Vitest |
| 4.1.3 Status messages | One polite live region announces analysis, recalculation, copy and save results. The Ripple detail panel is `aria-live` | Vitest |

## Motion and 3D

- `prefers-reduced-motion` turns off every transition and smooth scroll.
- The 3D view renders only on demand and has no inertia, so it never moves by itself.
- Without WebGL, the 3D view shows a message. If the graphics context is lost while open
  (common on low-memory phones), a status message offers "Try the 3D view again". The 2D map,
  table and list always work, and they are the default on small screens.

## Not yet verified

- Screen-reader walkthroughs with NVDA, JAWS or VoiceOver. Only automated checks and
  accessibility-tree review so far; the script for a tester is below.
- Switch access on a real device (the 3D view no longer needs dragging, but no switch user has
  tried it).
- Windows High Contrast on a real Windows machine (Chromium's emulation only).
- Firefox and Safari (the browser suite runs Chromium only).

### Screen-reader test script (for NVDA on Windows or VoiceOver on macOS/iOS)

Record pass, problem or not tested for each step, and the reader and browser versions:

1. Start screen: headings list (H) reads "BriefReady" then the form; the request box has its label.
2. Load sample request → Analyse: "Analysis complete" is announced once.
3. Findings: each card reads status, title, checklist item, quote, then the Accept/Edit/Reject
   buttons; after Accept, focus stays on the card and the new state is announced.
4. Tabs: arrow keys move between Findings, Brief, Checklist, Questions, Readiness, Compare.
5. Readiness: the meter reads its value and label.
6. Decision Ripple: list view reads each decision and its impact; Table view reads headers.
7. Version history: Save, Compare, Restore dialog (focus inside, Escape returns focus).
8. Client review page: passcode prompt label and error; answer fields; "Sent" confirmation.
9. Waking-up screen (server asleep): the dialog is announced; "ready" is announced once.
