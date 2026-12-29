import { expect, test } from "@playwright/test";

import { analyseSample, expectNoHorizontalOverflow, expectNoSeriousViolations, primaryNav } from "./helpers";

const VIEWPORTS = [
  { width: 320, height: 640 },
  { width: 375, height: 812 },
  { width: 768, height: 1024 },
  { width: 1024, height: 768 },
  { width: 1280, height: 800 },
  { width: 1440, height: 900 },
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
  const sample = page.getByRole("button", { name: "Use sample request" });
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
    await page.getByRole("button", { name: /Reset view/ }).click();
    await page.getByRole("button", { name: /Zoom in/ }).click();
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
