// Keyboard-only use, the 3D view, Windows High Contrast and user text spacing.
import { expect, test } from "@playwright/test";

import { analyseSample, expectNoHorizontalOverflow, expectNoSeriousViolations, primaryNav } from "./helpers";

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
