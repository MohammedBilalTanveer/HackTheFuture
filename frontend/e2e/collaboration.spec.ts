import { expect, test } from "@playwright/test";

import { analyseSample, expectNoSeriousViolations, primaryNav } from "./helpers";

test("owner invites a client, the client answers, the owner revokes access", async ({ page, browser }) => {
  await analyseSample(page);
  await primaryNav(page).getByRole("link", { name: /Client review/ }).click();
  await page.getByLabel("Title the client will see").fill("Rosie's Bakes website");
  await page.getByRole("button", { name: /Create shared review/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Rosie's Bakes website" })).toBeVisible();
  await expectNoSeriousViolations(page, "owner collaboration page");

  await page.getByRole("button", { name: /Create link/ }).click();
  const dialog = page.getByRole("dialog", { name: "Invitation link created" });
  const link = (await dialog.locator("p.font-mono").innerText()).trim();
  expect(link).toMatch(/\/review#bri_[A-Za-z0-9_-]{40,}$/);
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();

  // The invited client uses a completely separate browser context (no owner session).
  const clientCtx = await browser.newContext();
  const client = await clientCtx.newPage();
  await client.goto(link);
  await expect(client.getByRole("heading", { level: 1, name: "Rosie's Bakes website" })).toBeVisible();
  expect(new URL(client.url()).hash).toBe("");
  await expectNoSeriousViolations(client, "client review page");
  await client.getByLabel(/Your answer to: .*live by/).fill("We launch on 10 February.");
  await client.getByRole("button", { name: /Send/ }).first().click();
  await expect(client.getByText("Sent: We launch on 10 February.")).toBeVisible();

  // The client token cannot be used against owner endpoints.
  const clientKey = link.split("#")[1]!;
  const api = "http://localhost:8765";
  const ownerAttempt = await client.request.get(`${api}/api/v1/workspaces/00000000-0000-0000-0000-000000000000`, {
    headers: { Authorization: `Bearer ${clientKey}` },
  });
  expect(ownerAttempt.status()).toBe(404);

  // The owner sees the answer and can route it into the consent-gated Compare flow.
  await page.getByRole("button", { name: /Refresh/ }).click();
  await expect(page.getByText("We launch on 10 February.")).toBeVisible();
  await page.getByRole("button", { name: /Bring into Compare/ }).click();
  await expect(page.getByLabel("Client reply")).toHaveValue("We launch on 10 February.");

  // Revocation takes effect immediately.
  await primaryNav(page).getByRole("link", { name: /Client review/ }).click();
  await page.getByRole("button", { name: "Revoke" }).click();
  await page.getByRole("dialog", { name: "Revoke this link?" }).getByRole("button", { name: "Revoke link" }).click();
  await expect(page.getByText("revoked", { exact: true })).toBeVisible();
  await client.reload();
  await expect(client.getByText("This review link has been withdrawn")).toBeVisible();
  await clientCtx.close();
});

test("a forged review link is refused", async ({ page }) => {
  await page.goto("/review#bri_forgedKeyThatDoesNotExist_0000000000000000000");
  await expect(page.getByText("This review link is not valid")).toBeVisible();
});

test("a passcode-protected link needs the passcode, sent separately", async ({ page, browser }) => {
  await analyseSample(page);
  await primaryNav(page).getByRole("link", { name: /Client review/ }).click();
  await page.getByRole("button", { name: /Create shared review/ }).click();
  await page.getByLabel("Passcode (optional)").fill("blue-cake-42");
  await page.getByRole("button", { name: /Create link/ }).click();
  const dialog = page.getByRole("dialog", { name: "Invitation link created" });
  await expect(dialog.getByText(/Send the passcode separately/)).toBeVisible();
  const link = (await dialog.locator("p.font-mono").innerText()).trim();
  expect(link).not.toContain("blue-cake-42");
  await page.keyboard.press("Escape");
  await expect(page.getByText("passcode", { exact: true })).toBeVisible();

  const clientCtx = await browser.newContext();
  const client = await clientCtx.newPage();
  await client.goto(link);
  await expect(client.getByRole("heading", { name: "Enter your passcode" })).toBeVisible();
  await expectNoSeriousViolations(client, "passcode prompt");
  await client.getByLabel("Passcode").fill("wrong-guess");
  await client.getByRole("button", { name: /Open review/ }).click();
  await expect(client.getByRole("alert")).toContainText("not correct");
  await client.getByLabel("Passcode").fill("blue-cake-42");
  await client.getByRole("button", { name: /Open review/ }).click();
  await expect(client.getByRole("heading", { level: 1 })).toBeVisible();
  await client.getByLabel(/Your answer to: .*live by/).fill("10 February.");
  await client.getByRole("button", { name: /Send/ }).first().click();
  await expect(client.getByText("Sent: 10 February.")).toBeVisible();
  await clientCtx.close();
});

test("export a project, then import it in a fresh browser with evidence re-verified", async ({ page, browser }) => {
  await analyseSample(page);
  await primaryNav(page).getByRole("link", { name: /Version history/ }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: /Export project/ }).click();
  const file = await (await download).path();

  const fresh = await (await browser.newContext()).newPage();
  await fresh.goto("/");
  const chooser = fresh.waitForEvent("filechooser");
  await fresh.getByRole("button", { name: /Import project/ }).click();
  await (await chooser).setFiles(file);
  const dialog = fresh.getByRole("dialog", { name: "Import this project?" });
  await expect(dialog.getByText(/evidence links are intact/)).toBeVisible();
  await dialog.getByRole("button", { name: "Import project" }).click();
  await expect(fresh.getByRole("heading", { name: "Analysis workspace" })).toBeVisible();
});
