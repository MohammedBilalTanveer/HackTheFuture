import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { afterEach, expect, it, vi } from "vitest";

import App from "../App";
import { mockBackend } from "./helpers";

afterEach(() => vi.unstubAllGlobals());

async function seriousViolations() {
  const results = await axe.run(document.body, {
    // jsdom cannot compute layout colours reliably; contrast is reviewed manually.
    rules: { "color-contrast": { enabled: false } },
  });
  return results.violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map((v) => `${v.id}: ${v.nodes.length}`);
}

it("input screen has no serious accessibility violations", async () => {
  mockBackend();
  render(<App />);
  await screen.findByRole("button", { name: "Load sample request" });
  expect(await seriousViolations()).toEqual([]);
});

it("results workspace has no serious accessibility violations", async () => {
  mockBackend();
  const user = userEvent.setup();
  render(<App />);
  await user.click(await screen.findByRole("button", { name: "Load sample request" }));
  await user.click(screen.getByRole("button", { name: "Run sample walkthrough" }));
  await screen.findByText(/Sample walkthrough — not a live AI analysis/);
  expect(await seriousViolations()).toEqual([]);
});
