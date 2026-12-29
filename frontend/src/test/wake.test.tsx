import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { WAKE } from "../lib/serverWake";
import { mockBackend } from "./helpers";

const saved = { ...WAKE };
beforeEach(() => Object.assign(WAKE, { showAfterMs: 30, retryMs: 20, readyHoldMs: 20, giveUpMs: 150_000 }));
afterEach(() => { Object.assign(WAKE, saved); vi.unstubAllGlobals(); });

/** A backend that refuses connections (like a sleeping Render instance) until `wake()`. */
function sleepingBackend() {
  let awake = false;
  const { calls } = mockBackend();
  const real = globalThis.fetch;
  vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
    if (!awake) throw new TypeError("Failed to fetch");
    return real(url, init);
  }));
  return { calls, wake: () => { awake = true; } };
}

describe("sleeping free-tier server", () => {
  it("shows a waking-up screen instead of an error, then continues by itself", async () => {
    const server = sleepingBackend();
    render(<App />);
    const dialog = await screen.findByRole("dialog", { name: "Please wait — the server is waking up" });
    expect(dialog).toHaveTextContent("usually takes 30–60 seconds");
    expect(screen.getByText("Waking the server").closest("li")).toHaveAttribute("aria-current", "step");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument(); // no error banner

    act(() => server.wake());
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    // Providers loaded once awake: the start screen is usable without a refresh.
    expect(await screen.findByText(/No live AI provider/)).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("The server is ready.");
  });

  it("can be minimised to a corner button and reopened", async () => {
    sleepingBackend();
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: /Browse while it wakes up/ }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Server waking up/ }));
    expect(screen.getByRole("dialog", { name: /waking up/ })).toBeInTheDocument();
  });

  it("offers Try again if the server never answers", async () => {
    WAKE.giveUpMs = 60;
    const server = sleepingBackend();
    const user = userEvent.setup();
    render(<App />);
    expect(await screen.findByRole("dialog", { name: "The server is still not answering" })).toBeInTheDocument();
    server.wake();
    await user.click(screen.getByRole("button", { name: "Try again" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  });

  it("clears a 'cannot reach' analysis error once the server is back, without re-running it", async () => {
    const { calls } = mockBackend();
    const real = globalThis.fetch;
    let down = false;
    vi.stubGlobal("fetch", vi.fn(async (url: string, init?: RequestInit) => {
      if (down) throw new TypeError("Failed to fetch");
      return real(url, init);
    }));
    const user = userEvent.setup();
    render(<App />);
    await user.click(await screen.findByRole("button", { name: "Load sample request" }));
    down = true; // the server falls asleep before Analyse
    await user.click(screen.getByRole("button", { name: "Run sample walkthrough" }));
    expect(await screen.findByRole("dialog", { name: /waking up/ })).toBeInTheDocument();
    down = false;
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Press Analyse again");
    expect(calls.filter((c) => c.path === "/api/v1/analyse")).toHaveLength(0); // never re-sent by itself
  });

  it("sends GET requests without Content-Type (no CORS preflight)", async () => {
    const { calls } = mockBackend();
    render(<App />);
    await screen.findByText(/No live AI provider/);
    const get = calls.find((c) => c.path === "/api/v1/providers");
    expect(get?.contentType).toBeNull();
  });

  it("shows nothing when the server is already awake", async () => {
    mockBackend();
    render(<App />);
    expect(await screen.findByText(/No live AI provider/)).toBeInTheDocument();
    await new Promise((r) => setTimeout(r, 60));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});
