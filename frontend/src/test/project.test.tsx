import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { buildProjectFile, FORMAT_VERSION, parseProjectFile, PROJECT_FORMAT, ProjectFileError } from "../lib/projectFile";
import { fixtures, mockBackend } from "./helpers";

beforeEach(() => {
  window.history.replaceState(null, "", "/");
  sessionStorage.clear();
});
afterEach(() => vi.unstubAllGlobals());

const state = fixtures.analysis.state;
const file = (data: unknown, name = "project.json") => new File([JSON.stringify(data)], name, { type: "application/json" });
const valid = () => ({ format: PROJECT_FORMAT, format_version: FORMAT_VERSION, exported_at: "2026-12-29T10:00:00Z",
  current: { label: "Current workspace", state }, history: [{ label: "Initial analysis", at: "2026-12-29T09:00:00Z", state }] });

describe("project file format", () => {
  it("round-trips an export", () => {
    const out = buildProjectFile(fixtures.analysis, [], new Date("2026-12-29T10:00:00Z"));
    expect(parseProjectFile(JSON.stringify(out)).current.state).toEqual(state);
  });

  it.each([
    ["not json", "{", "not valid JSON"],
    ["another app", JSON.stringify({ format: "other" }), "not a BriefReady project"],
    ["a newer version", JSON.stringify({ ...valid(), format_version: 2 }), "format version 2"],
    ["no workspace", JSON.stringify({ ...valid(), current: {} }), "no current workspace"],
    ["damaged history", JSON.stringify({ ...valid(), history: [{ label: 1 }] }), "damaged"],
    ["too much history", JSON.stringify({ ...valid(), history: Array(16).fill(valid().history[0]) }), "at most 15"],
  ])("rejects %s", (_name, text, message) => {
    expect(() => parseProjectFile(text)).toThrow(ProjectFileError);
    expect(() => parseProjectFile(text)).toThrow(message);
  });
});

describe("importing a project", () => {
  const integrity = (demoted: string[] = []) => ({
    findings: 10, claimed_verified: 8, verified: 8 - demoted.length, demoted, no_longer_confirmed: demoted.length,
  });

  it("re-verifies every state on the server, previews, then opens the workspace", async () => {
    const { calls, json } = mockBackend({
      "/api/v1/projects/import": () => json({ result: fixtures.analysis, integrity: integrity() }),
    });
    const user = userEvent.setup();
    const { container } = render(<App />);
    await screen.findByRole("button", { name: /Import project/ });
    const input = container.querySelector<HTMLInputElement>('input[type="file"]')!;
    await user.upload(input, file(valid()));
    const dialog = await screen.findByRole("dialog", { name: "Import this project?" });
    expect(within(dialog).getByText(/evidence links are intact/)).toBeInTheDocument();
    expect(calls.filter((c) => c.path === "/api/v1/projects/import")).toHaveLength(2); // current + 1 history
    expect(calls.find((c) => c.path === "/api/v1/projects/import")!.body).toMatchObject({ format: PROJECT_FORMAT, format_version: 1 });
    await user.click(within(dialog).getByRole("button", { name: "Import project" }));
    expect(await screen.findByRole("heading", { name: "Analysis workspace" })).toBeInTheDocument();
    const saved = JSON.parse(sessionStorage.getItem("briefready.history.v1") ?? "[]") as { label: string }[];
    expect(saved.map((s) => s.label)).toEqual(["Imported project", "Imported: Initial analysis"]);
  });

  it("warns when evidence could not be verified", async () => {
    const { json } = mockBackend({
      "/api/v1/projects/import": () => json({ result: fixtures.analysis, integrity: integrity(["f1", "f2"]) }),
    });
    const user = userEvent.setup();
    const { container } = render(<App />);
    await screen.findByRole("button", { name: /Import project/ });
    await user.upload(container.querySelector<HTMLInputElement>('input[type="file"]')!, file({ ...valid(), history: [] }));
    const dialog = await screen.findByRole("dialog", { name: "Import this project?" });
    expect(within(dialog).getByText(/2 findings could not be verified/)).toBeInTheDocument();
  });

  it("explains a file that is not a project, without calling the server", async () => {
    const { calls } = mockBackend();
    const user = userEvent.setup();
    const { container } = render(<App />);
    await screen.findByRole("button", { name: /Import project/ });
    await user.upload(container.querySelector<HTMLInputElement>('input[type="file"]')!, file({ hello: 1 }));
    expect(await screen.findByRole("alert")).toHaveTextContent("not a BriefReady project");
    await waitFor(() => expect(calls.some((c) => c.path === "/api/v1/projects/import")).toBe(false));
  });
});
