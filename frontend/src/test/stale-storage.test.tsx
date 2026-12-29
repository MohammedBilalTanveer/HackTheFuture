/** Data saved in this tab by an older version of the app must never break the page. */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { ErrorBoundary } from "../components/common/ErrorBoundary";
import { mockBackend } from "./helpers";

beforeEach(() => { window.history.replaceState(null, "", "/"); sessionStorage.clear(); });
afterEach(() => { vi.unstubAllGlobals(); sessionStorage.clear(); });

describe("stale saved data", () => {
  it("drops a draft whose shape it does not recognise and opens the start screen", async () => {
    mockBackend();
    sessionStorage.setItem("briefready.session.v1", JSON.stringify({
      input: "Old draft", result: { state: {}, original_text: "Old draft" }, previous: null, briefDraft: null,
    }));
    render(<App />);
    expect(await screen.findByRole("button", { name: "Load sample request" })).toBeInTheDocument();
  });

  it("ignores damaged history and owner-access entries", async () => {
    mockBackend();
    sessionStorage.setItem("briefready.history.v1", JSON.stringify([{ id: 1 }, "x", null]));
    sessionStorage.setItem("briefready.share.v1", JSON.stringify({ workspaceId: 7 }));
    render(<App />);
    expect(await screen.findByRole("button", { name: "Load sample request" })).toBeInTheDocument();
  });

  it("shows a message and a way out instead of a blank page when rendering fails", async () => {
    const reload = vi.fn();
    vi.stubGlobal("location", { ...window.location, reload });
    vi.spyOn(console, "error").mockImplementation(() => {});
    sessionStorage.setItem("briefready.session.v1", "{}");
    sessionStorage.setItem("briefready.invite.v1", "bri_clientKey");
    const Broken = () => { throw new Error("boom"); };
    render(<ErrorBoundary><Broken /></ErrorBoundary>);
    expect(screen.getByRole("alert")).toHaveTextContent("This page could not be shown");
    expect(screen.getByRole("heading", { level: 1, name: "This page could not be shown" })).toBeInTheDocument();
    await userEvent.setup().click(screen.getByRole("button", { name: "Start again" }));
    expect(sessionStorage.getItem("briefready.session.v1")).toBeNull();
    expect(sessionStorage.getItem("briefready.invite.v1")).toBe("bri_clientKey");
    expect(reload).toHaveBeenCalledOnce();
  });
});
