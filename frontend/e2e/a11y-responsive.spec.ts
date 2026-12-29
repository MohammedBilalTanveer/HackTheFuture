// Reflow at nine widths, the independent scroll panels and axe on mobile.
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
