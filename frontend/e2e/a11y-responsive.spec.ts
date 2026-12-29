import { expect, test } from "@playwright/test";

import { analyseSample, expectNoHorizontalOverflow, expectNoSeriousViolations, primaryNav } from "./helpers";

const VIEWPORTS = [
  { width: 320, height: 640 },
  { width: 375, height: 812 },
  { width: 390, height: 844 },
  { width: 768, height: 1024 },
  { width: 1024, height: 768 },
  { width: 1280, height: 800 },
  { width: 1440, height: 900 },
  { width: 1680, height: 1050 },
  { width: 1920, height: 1080 },
];

for (const vp of VIEWPORTS) {
  test(`no horizontal overflow at ${vp.width}px across every view`, async ({ page }) => {
    await page.setViewportSize(vp);
    await page.goto("/");
    await expectNoHorizontalOverflow(page, `start @${vp.width}`);
    await analyseSample(page);
    await expectNoHorizontalOverflow(page, `workspace @${vp.width}`);
    for (const [name, tab] of [["Readiness", "readiness"], ["Compare reply", "compare"]] as const) {
      await page.getByRole("tab", { name }).click();
      await expectNoHorizontalOverflow(page, `${tab} tab @${vp.width}`);
    }
    for (const link of [/Decision Ripple/, /Version history/, /Client review/]) {
      await primaryNav(page).getByRole("link", { name: link }).click();
      await expect(page).toHaveTitle(/· BriefReady$/);
      await expectNoHorizontalOverflow(page, `${link} @${vp.width}`);
    }
    if (vp.width === 375) await expectNoSeriousViolations(page, "client review page on mobile");
  });
}

test("wide workspace: the review panel scrolls on its own and the page stays short", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await analyseSample(page);
  const panel = page.locator("#panel-findings");
  const m = await panel.evaluate((el) => ({ scroll: el.scrollHeight, client: el.clientHeight, oy: getComputedStyle(el).overflowY }));
  expect(m.oy).toBe("auto");
  expect(m.scroll).toBeGreaterThan(m.client); // the long findings list scrolls inside the panel…
  const pageHeight = await page.evaluate(() => document.documentElement.scrollHeight);
  expect(pageHeight).toBeLessThan(900 * 1.6); // …instead of stretching the page
  await expect(page.getByRole("tablist", { name: "Review sections" })).toBeVisible();
  await panel.evaluate((el) => el.scrollTo(0, el.scrollHeight));
  await page.getByRole("button", { name: "Back to top" }).click();
  await expect.poll(() => panel.evaluate((el) => el.scrollTop)).toBe(0);
  await expectNoSeriousViolations(page, "wide workspace with scroll panels");
});

test("wide Ripple table scrolls in its own panel with pinned headings", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await analyseSample(page);
  await primaryNav(page).getByRole("link", { name: /Decision Ripple/ }).click();
  await page.getByRole("button", { name: /Table/ }).click();
  const panel = page.getByRole("region", { name: "Dependency table" });
  const m = await panel.evaluate((el) => ({ scroll: el.scrollHeight, client: el.clientHeight }));
  expect(m.client).toBeLessThanOrEqual(640); // capped height…
  expect(m.scroll).toBeGreaterThan(m.client); // …with the long table scrolling inside it
  await panel.focus();
  await page.keyboard.press("End");
  await expect.poll(() => panel.evaluate((el) => el.scrollTop)).toBeGreaterThan(0);
  const pinned = await panel.evaluate((el) =>
    Math.abs(el.querySelector("thead tr")!.getBoundingClientRect().top - el.getBoundingClientRect().top) < 2);
  expect(pinned).toBe(true);
  await expectNoSeriousViolations(page, "ripple table panel");
});

test("mobile workspace and ripple pass axe", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await analyseSample(page);
  await expectNoSeriousViolations(page, "mobile workspace");
  await primaryNav(page).getByRole("link", { name: /Decision Ripple/ }).click();
  await expectNoSeriousViolations(page, "mobile ripple");
});

test("keyboard only: skip link, tabs, dialogs and focus return", async ({ page }) => {
  await page.goto("/");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  await page.keyboard.press("Enter");
  const sample = page.getByRole("button", { name: "Load sample request" });
  await expect(sample).toBeEnabled(); // enabled once the provider list has loaded
  await sample.focus();
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Run sample walkthrough" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Analysis workspace" })).toBeVisible();

  const findings = page.getByRole("tab", { name: /Findings/ });
  await findings.focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByRole("tab", { name: "Brief" })).toBeFocused();
  await page.keyboard.press("End");
  await expect(page.getByRole("tab", { name: "Compare reply" })).toHaveAttribute("aria-selected", "true");

  // Dialog: opens from the keyboard, Escape closes it, focus returns to the opener.
  await primaryNav(page).getByRole("link", { name: /Version history/ }).focus();
  await page.keyboard.press("Enter");
  const restore = page.getByRole("button", { name: /Restore/ }).first();
  await restore.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog", { name: "Restore this version?" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(restore).toBeFocused();

  // Every interactive element shows a visible focus indicator.
  const outline = await restore.evaluate((el) => getComputedStyle(el).outlineStyle);
  expect(outline).not.toBe("none");
});

test("3D view renders with WebGL, honours reduced motion and keeps the 2D alternative", async ({ browser }) => {
  const ctx = await browser.newContext({ reducedMotion: "reduce", viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  await analyseSample(page);
  await primaryNav(page).getByRole("link", { name: /Decision Ripple/ }).click();
  await page.getByRole("button", { name: /3D view/ }).click();
  const webgl = await page.evaluate(() => Boolean(document.createElement("canvas").getContext("webgl2") ?? document.createElement("canvas").getContext("webgl")));
  if (webgl) {
    await expect(page.locator("canvas")).toBeVisible();
    await expect(page.getByRole("img", { name: /3D dependency view/ })).toBeVisible();
    // Every camera move has a button: no function needs dragging (WCAG 2.5.7).
    const camera = page.getByRole("group", { name: "3D camera" });
    for (const name of [/Rotate left/, /Rotate right/, /Zoom in/, /Zoom out/, /Reset view/]) {
      await camera.getByRole("button", { name }).click();
    }
    // A lost graphics context falls back to a message, not a blank box.
    await page.locator("canvas").evaluate((c: HTMLCanvasElement) => {
      (c.getContext("webgl2") ?? c.getContext("webgl"))?.getExtension("WEBGL_lose_context")?.loseContext();
    });
    await expect(page.getByText(/released its graphics memory/)).toBeVisible();
    await page.getByRole("button", { name: "Try the 3D view again" }).click();
    await expect(page.locator("canvas")).toBeVisible();
  } else {
    await expect(page.getByText(/needs WebGL/)).toBeVisible();
  }
  // Selection is shared: choosing a decision from the list updates the detail panel in 3D mode too.
  await page.getByRole("list", { name: "Decisions" }).getByRole("button", { name: /Completion criteria/ }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Completion criteria" })).toBeVisible();
  await page.getByRole("button", { name: /2D map/ }).click();
  await expect(page.getByRole("img", { name: "Decision Ripple map" })).toBeVisible();
  await ctx.close();
});

test("Windows High Contrast (forced colours): controls and focus stay visible", async ({ browser }) => {
  const ctx = await browser.newContext({ forcedColors: "active", viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  await analyseSample(page);
  await expectNoSeriousViolations(page, "workspace in forced colours");
  // Text fields used a box-shadow ring, which forced colours removes; the outline must remain.
  const start = await ctx.newPage(); // a new tab: no saved workspace, so the form shows
  await start.goto("/");
  await start.getByRole("textbox", { name: "Client request" }).focus();
  const outline = await start.getByRole("textbox", { name: "Client request" }).evaluate((el) => {
    const s = getComputedStyle(el);
    return { style: s.outlineStyle, width: parseFloat(s.outlineWidth) };
  });
  expect(outline.style).not.toBe("none");
  expect(outline.width).toBeGreaterThan(0);
  const border = await start.getByRole("button", { name: "Load sample request" }).evaluate((el) => getComputedStyle(el).borderStyle);
  expect(border).not.toBe("none");
  await ctx.close();
});

test("user text spacing (WCAG 1.4.12) loses no content or function", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await analyseSample(page);
  await page.addStyleTag({
    content: `* { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important; }
      p { margin-bottom: 2em !important; }`,
  });
  await expectNoHorizontalOverflow(page, "workspace with text spacing");
  // Nothing that should be readable is cut off by a fixed-height box.
  const clipped = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>("button, a, h1, h2, h3, label, [role=tab]")]
      .filter((el) => el.offsetParent !== null && el.clientWidth > 1 // skip screen-reader-only text
        && getComputedStyle(el).overflow === "hidden" && el.scrollHeight > el.clientHeight + 1)
      .map((el) => el.textContent?.trim().slice(0, 40)),
  );
  expect(clipped).toEqual([]);
  await page.getByRole("tab", { name: "Readiness" }).click();
  await expect(page.getByRole("tabpanel")).toBeVisible();
});
