import { expect, test } from "@playwright/test";

import { analyseSample, expectNoSeriousViolations, primaryNav } from "./helpers";

test("core journey: evidence → review → brief → compare → ripple → undo", async ({ page }) => {
  await page.goto("/");
  await expectNoSeriousViolations(page, "start screen");
  await analyseSample(page);
  await expectNoSeriousViolations(page, "workspace");

  // Evidence: selecting a quote highlights the exact phrase in the unchanged original.
  const quote = page.getByRole("button", { name: /a menu page/ });
  await quote.click();
  await expect(quote).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("mark.outline-2")).toHaveText("a menu page");

  // Review: accept all verified findings → readiness and blockers recalculate.
  await page.getByRole("button", { name: /Accept all verified/ }).click();
  await expect(page.getByRole("button", { name: /Decision readiness 50%/ })).toBeVisible();

  await page.getByRole("tab", { name: "Brief" }).click();
  await expect(page.getByLabel("Draft brief")).toHaveValue(/Menu page/);
  await page.getByRole("tab", { name: /Checklist/ }).click();
  await expect(page.getByRole("heading", { name: /^Tasks/ })).toBeVisible();
  await page.getByRole("tab", { name: /Questions/ }).click();
  await expect(page.getByText(/Why this is #1/)).toBeVisible();

  // Decision Ripple before the client reply.
  await primaryNav(page).getByRole("link", { name: /Decision Ripple/ }).click();
  await expect(page).toHaveTitle("Decision Ripple · BriefReady");
  const openBefore = await page.getByText("Open decisions", { exact: true }).locator("xpath=preceding-sibling::p").innerText();
  await expectNoSeriousViolations(page, "decision ripple");

  // Compare a reply and accept exactly one change.
  await primaryNav(page).getByRole("link", { name: /Workspace/ }).click();
  await page.getByRole("tab", { name: "Compare reply" }).click();
  await page.getByRole("button", { name: "Use sample reply" }).click();
  await page.getByRole("button", { name: "Compare reply" }).click();
  await expect(page.getByRole("heading", { name: /Proposed changes/ })).toBeVisible();
  await expectNoSeriousViolations(page, "compare proposals");
  const deadline = page.getByRole("listitem")
    .filter({ hasText: "Launch date or deadline" })
    .filter({ has: page.getByRole("radio", { name: "Apply update" }) })
    .last();
  await deadline.getByRole("radio", { name: "Apply update" }).check();
  await page.getByRole("button", { name: "Apply 1 accepted change" }).click();
  await expect(page.getByRole("button", { name: "Undo last change set" })).toBeVisible();

  // The Ripple recalculated from the accepted change only.
  await primaryNav(page).getByRole("link", { name: /Decision Ripple/ }).click();
  await expect(page.getByRole("heading", { name: "Since the last applied change set" })).toBeVisible();
  const openAfter = await page.getByText("Open decisions", { exact: true }).locator("xpath=preceding-sibling::p").innerText();
  expect(Number(openAfter)).toBeLessThan(Number(openBefore));

  // Undo restores the previous state exactly.
  await primaryNav(page).getByRole("link", { name: /Workspace/ }).click();
  await page.getByRole("button", { name: "Undo applied changes" }).click();
  await primaryNav(page).getByRole("link", { name: /Decision Ripple/ }).click();
  await expect(page.getByText("Open decisions", { exact: true }).locator("xpath=preceding-sibling::p")).toHaveText(openBefore);
});

test("version history compares two versions through the server", async ({ page }) => {
  await analyseSample(page);
  await page.getByRole("button", { name: /Accept all verified/ }).click();
  await expect(page.getByRole("button", { name: /Decision readiness 50%/ })).toBeVisible();
  await page.getByRole("button", { name: "Save version" }).click();
  await primaryNav(page).getByRole("link", { name: /Version history/ }).click();
  await page.getByRole("combobox", { name: "From" }).selectOption({ label: (await page.getByRole("option", { name: /Initial analysis/ }).first().innerText()) });
  await page.getByRole("combobox", { name: "To" }).selectOption({ index: 1 });
  await page.getByRole("button", { name: /^Compare$/ }).click();
  await expect(page.getByRole("heading", { name: /Decisions resolved/ })).toBeVisible();
  await expectNoSeriousViolations(page, "version history");
});
