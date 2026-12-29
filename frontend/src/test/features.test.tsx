/** Decision Ripple, decision intelligence, version history, focus after review and notices. */
import { screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { fixtures, mockBackend } from "./helpers";
import { analyseSample, nav } from "./flows";

beforeEach(() => window.history.replaceState(null, "", "/"));
afterEach(() => vi.unstubAllGlobals());

describe("decision ripple", () => {
  it("opens on the highest-impact open decision with explained downstream effects", async () => {
    mockBackend();
    const user = await analyseSample();
    await user.click(nav().getByRole("link", { name: /Decision Ripple/ }));
    expect(await screen.findByRole("heading", { level: 1, name: "Decision Ripple" })).toBeInTheDocument();
    expect(nav().getByRole("link", { name: /Decision Ripple/ })).toHaveAttribute("aria-current", "page");
    expect(screen.getByText(fixtures.analysis.ripple.summary.headline)).toBeInTheDocument();
    const detail = screen.getByRole("region", { name: "Launch date or deadline" });
    expect(within(detail).getByText(/Why it ranks high/)).toBeInTheDocument();
    expect(within(detail).getByText("Milestone plan")).toBeInTheDocument();
    expect(within(detail).getAllByText("Blocks").length).toBeGreaterThan(0);
  });

  it("selects decisions from the keyboard-accessible list and filters them", async () => {
    mockBackend();
    const user = await analyseSample();
    await user.click(nav().getByRole("link", { name: /Decision Ripple/ }));
    const list = await screen.findByRole("list", { name: "Decisions" });
    await user.click(within(list).getByRole("button", { name: /Completion criteria/ }));
    expect(within(list).getByRole("button", { name: /Completion criteria/ })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("heading", { level: 2, name: "Completion criteria" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Resolved" }));
    expect(screen.getByText("No decisions match this filter.")).toBeInTheDocument();
  });

  it("offers an equivalent table and a safe fallback when WebGL is unavailable", async () => {
    mockBackend();
    const user = await analyseSample();
    await user.click(nav().getByRole("link", { name: /Decision Ripple/ }));
    await user.click(await screen.findByRole("button", { name: /Table/ }));
    const table = screen.getByRole("table");
    expect(within(table).getAllByRole("row").length).toBe(fixtures.analysis.ripple.edges.length + 1);
    await user.click(screen.getByRole("button", { name: /3D view/ }));
    expect(screen.getByText(/needs WebGL, which this browser does not provide/)).toBeInTheDocument();
  });

  it("recalculates after review decisions (no AI call)", async () => {
    const { calls } = mockBackend();
    const user = await analyseSample();
    await user.click(screen.getByRole("button", { name: /Accept all verified/ }));
    await waitFor(() => expect(calls.at(-1)?.path).toBe("/api/v1/recalculate"));
    await user.click(nav().getByRole("link", { name: /Decision Ripple/ }));
    expect(await screen.findByText(fixtures.accepted.ripple.summary.headline)).toBeInTheDocument();
    expect(calls.filter((c) => c.path === "/api/v1/analyse")).toHaveLength(1);
  });
});

describe("decision intelligence in the workspace", () => {
  it("explains why each question is ranked and what readiness means", async () => {
    mockBackend();
    const user = await analyseSample();
    await user.click(screen.getByRole("tab", { name: /Questions/ }));
    const first = fixtures.analysis.questions[0]!;
    expect(screen.getByText(`impact score ${first.impact_score}`, { exact: false })).toBeInTheDocument();
    await user.click(screen.getByRole("tab", { name: "Readiness" }));
    expect(screen.getAllByText(/not AI\s+confidence/).length).toBeGreaterThan(0);
    expect(screen.getByRole("heading", { name: /Risk signals/ })).toBeInTheDocument();
  });
});

describe("version history", () => {
  it("records the first analysis, saves versions and compares two of them on the server", async () => {
    const { calls } = mockBackend();
    const user = await analyseSample();
    await user.click(nav().getByRole("link", { name: /Version history/ }));
    expect(await screen.findByText("Initial analysis")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Save current version/ }));
    await user.selectOptions(screen.getByRole("combobox", { name: "From" }), screen.getAllByRole("option", { name: /Initial analysis/ })[0]!);
    await user.selectOptions(screen.getByRole("combobox", { name: "To" }), screen.getAllByRole("option", { name: /Saved/ })[1]!);
    await user.click(screen.getByRole("button", { name: /^Compare$/ }));
    await waitFor(() => expect(calls.at(-1)?.path).toBe("/api/v1/versions/diff"));
    expect(await screen.findByText(/Decisions resolved \(6\)/)).toBeInTheDocument();
  });

  it("asks before restoring and keeps the current version undoable", async () => {
    const { calls } = mockBackend();
    const user = await analyseSample();
    await user.click(nav().getByRole("link", { name: /Version history/ }));
    await user.click(await screen.findByRole("button", { name: /Restore/ }));
    const dialog = screen.getByRole("dialog", { name: "Restore this version?" });
    await user.click(within(dialog).getByRole("button", { name: "Restore version" }));
    await waitFor(() => expect(calls.at(-1)?.path).toBe("/api/v1/recalculate"));
    expect(await screen.findByText("Before restore")).toBeInTheDocument();
  });
});
describe("keyboard focus after review actions", () => {
  it("keeps focus on the same finding card after Accept", async () => {
    mockBackend();
    const user = await analyseSample();
    const card = screen.getByText("Menu page", { selector: "p" }).closest("li")!;
    await user.click(within(card).getByRole("button", { name: /^Accept$/ }));
    await waitFor(() => expect(card.contains(document.activeElement)).toBe(true));
    expect(document.activeElement).not.toBe(document.body);
  });
});

describe("request notices", () => {
  it("says plainly what the rules could not check", async () => {
    const notice = { code: "language", title: "Part of this request is not in English", message: "Statements in that wording go to Needs review." };
    const { json } = mockBackend({ "/api/v1/analyse": () => json({ ...fixtures.analysis, notices: [notice] }) });
    await analyseSample();
    const list = screen.getByRole("list", { name: "What BriefReady could not check" });
    expect(within(list).getByText(/not in English/)).toBeInTheDocument();
  });
});
