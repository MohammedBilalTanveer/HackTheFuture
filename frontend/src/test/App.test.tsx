import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { fixtures, mockBackend } from "./helpers";

afterEach(() => vi.unstubAllGlobals());

async function analyseSample() {
  const user = userEvent.setup();
  render(<App />);
  await user.click(await screen.findByRole("button", { name: "Load sample request" }));
  await user.click(screen.getByRole("button", { name: "Run sample walkthrough" }));
  await screen.findByText(/Sample walkthrough — not a live AI analysis/);
  return user;
}

describe("request input", () => {
  it("says it is connecting, not 'no provider', while the server wakes up", async () => {
    mockBackend();
    render(<App />);
    expect(screen.getByText(/Connecting to the BriefReady server/)).toBeInTheDocument();
    expect(screen.queryByText(/No live AI provider/)).not.toBeInTheDocument();
    expect(await screen.findByText(/No live AI provider/)).toBeInTheDocument();
    expect(screen.queryByText(/Connecting to the BriefReady server/)).not.toBeInTheDocument();
  });

  it("opens directly on the workspace with counter and validation", async () => {
    mockBackend();
    const user = userEvent.setup();
    render(<App />);
    const box = screen.getByLabelText("Client request");
    expect(screen.getByText("0 / 3,000 characters")).toBeInTheDocument();
    await user.type(box, "Need a site");
    expect(screen.getByText("11 / 3,000 characters")).toBeInTheDocument();
    // No live provider configured and not the sample text → cannot analyse.
    expect(await screen.findByRole("button", { name: "Analyse request" })).toBeDisabled();
  });

  it("blocks input over 3,000 characters", async () => {
    mockBackend();
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: "Load sample request" }));
    const box = screen.getByLabelText("Client request");
    await user.click(box);
    await user.paste("x".repeat(3000));
    expect(screen.getByText(/please shorten the request/)).toBeInTheDocument();
    expect(box).toHaveAttribute("aria-invalid", "true");
  });

  it("preserves the input and shows a retry when the provider fails", async () => {
    const { json } = mockBackend({
      "/api/v1/analyse": () => json({ error: { code: "provider_timeout",
        message: "The AI provider took too long to respond.", request_id: "abc" } }, 503),
    });
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: "Load sample request" }));
    await user.click(screen.getByRole("button", { name: "Run sample walkthrough" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("took too long");
    expect(screen.getByLabelText("Client request")).toHaveValue(fixtures.providers.sample_request);
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });
});

describe("review workflow", () => {
  it("shows the unchanged original, grouped findings and sample label", async () => {
    mockBackend();
    await analyseSample();
    expect(screen.getByRole("heading", { name: /Original request/ })).toBeInTheDocument();
    for (const group of ["Confirmed", "Unclear", "Missing", "Exclusion"]) {
      expect(screen.getByRole("heading", { name: new RegExp(`^${group}`) })).toBeInTheDocument();
    }
    expect(screen.getByRole("heading", { name: /Not yet classified/ })).toBeInTheDocument();
  });

  it("highlights the source phrase when a quote is selected", async () => {
    mockBackend();
    const user = await analyseSample();
    const quote = screen.getByRole("button", { name: /a menu page/ });
    await user.click(quote);
    expect(quote).toHaveAttribute("aria-pressed", "true");
    const marks = document.querySelectorAll("mark.outline-2");
    expect([...marks].map((m) => m.textContent).join("")).toBe("a menu page");
  });

  it("recalculates after accept-all and builds the brief", async () => {
    const { calls } = mockBackend();
    const user = await analyseSample();
    await user.click(screen.getByRole("button", { name: /Accept all verified/ }));
    await waitFor(() => expect(calls.some((c) => c.path === "/api/v1/recalculate")).toBe(true));
    const sent = calls.find((c) => c.path === "/api/v1/recalculate")!.body as {
      state: { findings: { status: string; review_state: string }[] };
    };
    expect(sent.state.findings.filter((f) => f.status === "confirmed").every((f) => f.review_state === "accepted")).toBe(true);
    await user.click(screen.getByRole("tab", { name: "Brief" }));
    expect((screen.getByLabelText("Draft brief") as HTMLTextAreaElement).value).toContain("Menu page");
  });

  it("rejects a finding through the API", async () => {
    const { calls } = mockBackend();
    const user = await analyseSample();
    const card = screen.getByText("Menu page").closest("li")!;
    await user.click(within(card).getByRole("button", { name: "Reject" }));
    await waitFor(() => expect(calls.at(-1)?.path).toBe("/api/v1/recalculate"));
    const body = calls.at(-1)!.body as { state: { findings: { text: string; review_state: string }[] } };
    expect(body.state.findings.find((f) => f.text === "Menu page")?.review_state).toBe("rejected");
  });

  it("copies the questions", async () => {
    mockBackend();
    const user = await analyseSample();
    const write = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText: write }, configurable: true });
    await user.click(screen.getByRole("tab", { name: /Questions/ }));
    await user.click(screen.getByRole("button", { name: "Copy questions" }));
    expect(write).toHaveBeenCalledWith(expect.stringMatching(/^1\. /));
    expect(await screen.findByText("Copied")).toBeInTheDocument();
  });

  it("supports keyboard navigation between tabs", async () => {
    mockBackend();
    const user = await analyseSample();
    screen.getByRole("tab", { name: /Findings/ }).focus();
    await user.keyboard("{ArrowRight}");
    expect(screen.getByRole("tab", { name: "Brief" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("tab", { name: "Brief" })).toHaveFocus();
  });
});

describe("compare reply", () => {
  it("applies only the proposals the user accepted", async () => {
    const { calls } = mockBackend();
    const user = await analyseSample();
    await user.click(screen.getByRole("tab", { name: "Compare reply" }));
    await user.click(screen.getByRole("button", { name: "Use sample reply" }));
    await user.click(screen.getByRole("button", { name: "Compare reply" }));
    await screen.findByRole("heading", { name: /Proposed changes/ });
    expect(screen.getByText("Explicit removal")).toBeInTheDocument();
    await user.click(screen.getByRole("radio", { name: "Remove the earlier item" }));
    await user.click(screen.getByRole("button", { name: "Apply 1 accepted change" }));
    await waitFor(() => expect(calls.at(-1)?.path).toBe("/api/v1/compare/apply"));
    const body = calls.at(-1)!.body as { accepted_ids: string[] };
    const removal = fixtures.compare.proposals.find((p) => p.label === "explicit_removal")!;
    expect(body.accepted_ids).toEqual([removal.id]);
    expect(await screen.findByRole("button", { name: "Undo last change set" })).toBeInTheDocument();
  });
});
