import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

/** WCAG 2.0/2.1/2.2 A and AA rules, colour contrast included (a real browser computes it). */
export async function expectNoSeriousViolations(page: Page, context: string) {
  // Measure settled colours, not a frame in the middle of a hover/active colour transition.
  await page.evaluate(() => Promise.all(document.getAnimations().map((a) => a.finished.catch(() => undefined))));
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  const serious = results.violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map((v) => `${v.id} (${v.nodes.length}): ${v.nodes.slice(0, 2).map((n) => n.target.join(" ")).join(" | ")}`);
  expect(serious, `axe violations on ${context}`).toEqual([]);
}

export async function expectNoHorizontalOverflow(page: Page, context: string) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow, `horizontal overflow on ${context}`).toBeLessThanOrEqual(0);
}

/** Run the labelled sample walkthrough (deterministic; no API keys involved). */
export async function analyseSample(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "Load sample request" }).click();
  await page.getByRole("button", { name: "Run sample walkthrough" }).click();
  await expect(page.getByRole("heading", { name: "Analysis workspace" })).toBeVisible();
}

export const primaryNav = (page: Page) => page.getByRole("navigation", { name: "Primary" });
