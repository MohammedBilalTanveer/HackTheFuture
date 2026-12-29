/** The invited client's review page: link key, passcode, stale briefs, locked and withdrawn links. */
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import type { ClientView } from "../types/collab";
import { mockBackend } from "./helpers";

beforeEach(() => window.history.replaceState(null, "", "/"));
afterEach(() => vi.unstubAllGlobals());

const clientView: ClientView = {
  title: "Bakery site", version: 2, updated_at: "2026-12-29T10:00:00", invitation_expires_at: "2027-01-05T10:00:00",
  brief_text: "PROJECT BRIEF", questions: [{ id: "q-1", text: "What date should the site be live by?" }],
  requirements: [{ id: "f-1", item_label: "Pages or screens", field_label: "Features", text: "Menu page", status: "confirmed", quote: "a menu page" }],
  still_to_decide: ["Completion criteria"], deliverables: ["Menu page"], constraints: [], responses: [],
};

describe("client review page (invited client)", () => {
  it("reads the key from the link fragment, removes it from the URL and sends answers with it", async () => {
    window.history.replaceState(null, "", "/review#bri_clientKeyForTests_0123456789");
    const { calls, json } = mockBackend({
      "/api/v1/review": () => json(clientView),
      "/api/v1/review/responses": () => json({ id: "r9" }, 201),
    });
    const user = userEvent.setup();
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: "Bakery site" })).toBeInTheDocument();
    expect(window.location.hash).toBe("");
    expect(screen.queryByRole("button", { name: /New analysis/ })).not.toBeInTheDocument();
    await user.type(screen.getByLabelText(/Your answer to: What date/), "10 February");
    await user.click(screen.getAllByRole("button", { name: /Send/ })[0]!);
    await waitFor(() => expect(calls.some((c) => c.path === "/api/v1/review/responses")).toBe(true));
    const sent = calls.find((c) => c.path === "/api/v1/review/responses")!;
    expect(sent.auth).toBe("Bearer bri_clientKeyForTests_0123456789");
    expect(sent.body).toEqual({ kind: "answer", target_id: "q-1", decision: null, body: "10 February", version_number: 2 });
  });

  it("asks for the passcode, then sends it in a header (never in the URL)", async () => {
    window.history.replaceState(null, "", "/review#bri_clientKeyForTests_0123456789");
    const err = (code: string) => ({ error: { code, message: code, request_id: "x" } });
    const { calls, json } = mockBackend({
      "/api/v1/review": (c) => c.passcode === "blue-cake-42" ? json(clientView)
        : json(err(c.passcode ? "passcode_incorrect" : "passcode_required"), 401),
      "/api/v1/review/responses": () => json({ id: "r9" }, 201),
    });
    const user = userEvent.setup();
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: "Enter your passcode" })).toBeInTheDocument();
    await user.type(screen.getByLabelText("Passcode"), "wrong-one");
    await user.click(screen.getByRole("button", { name: /Open review/ }));
    expect(await screen.findByRole("alert")).toHaveTextContent("not correct");
    expect(screen.getByLabelText("Passcode")).toHaveAttribute("aria-invalid", "true");
    await user.clear(screen.getByLabelText("Passcode"));
    await user.type(screen.getByLabelText("Passcode"), "blue-cake-42");
    await user.click(screen.getByRole("button", { name: /Open review/ }));
    expect(await screen.findByRole("heading", { level: 1, name: "Bakery site" })).toBeInTheDocument();
    await user.type(screen.getByLabelText(/Your answer to: What date/), "10 February");
    await user.click(screen.getAllByRole("button", { name: /Send/ })[0]!);
    await waitFor(() => expect(calls.some((c) => c.path === "/api/v1/review/responses")).toBe(true));
    expect(calls.find((c) => c.path === "/api/v1/review/responses")!.passcode).toBe("blue-cake-42");
    expect(calls.every((c) => !c.path.includes("blue-cake"))).toBe(true);
  });

  it("explains a newer brief and keeps the typed answer", async () => {
    window.history.replaceState(null, "", "/review#bri_clientKeyForTests_0123456789");
    let version = 2;
    const { json } = mockBackend({
      "/api/v1/review": () => json({ ...clientView, version }),
      "/api/v1/review/responses": () => {
        version = 3;
        return json({ error: { code: "stale_version", message: "updated", request_id: "x" } }, 409);
      },
    });
    const user = userEvent.setup();
    render(<App />);
    await user.type(await screen.findByLabelText(/Your answer to: What date/), "10 February");
    await user.click(screen.getAllByRole("button", { name: /Send/ })[0]!);
    expect(await screen.findByRole("alert")).toHaveTextContent("updated the brief");
    expect(await screen.findByText(/Version 3/)).toBeInTheDocument();
    expect(screen.getByLabelText(/Your answer to: What date/)).toHaveValue("10 February");
  });

  it("explains a locked link", async () => {
    window.history.replaceState(null, "", "/review#bri_clientKeyForTests_0123456789");
    const { json } = mockBackend({
      "/api/v1/review": () => json({ error: { code: "passcode_locked", message: "locked", request_id: "x" } }, 423),
    });
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: /locked after too many wrong passcodes/ })).toBeInTheDocument();
  });

  it("requires an explanation when requesting a change", async () => {
    window.history.replaceState(null, "", "/review#bri_clientKeyForTests_0123456789");
    mockBackend({ "/api/v1/review": () => new Response(JSON.stringify(clientView), { status: 200 }) });
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText("Menu page", { selector: "p" });
    await user.click(screen.getByRole("radio", { name: "Request a change" }));
    const sends = screen.getAllByRole("button", { name: /Send/ });
    expect(sends[1]).toBeDisabled();
  });

  it("explains a withdrawn link", async () => {
    window.history.replaceState(null, "", "/review#bri_clientKeyForTests_0123456789");
    const { json } = mockBackend({
      "/api/v1/review": () => json({ error: { code: "invitation_revoked", message: "withdrawn", request_id: "x" } }, 410),
    });
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: "This review link has been withdrawn" })).toBeInTheDocument();
  });

  it("does not call a busy server an invalid link", async () => {
    window.history.replaceState(null, "", "/review#bri_clientKeyForTests_0123456789");
    const { json } = mockBackend({
      "/api/v1/review": () => json({ error: { code: "rate_limited", message: "Too many requests.", request_id: "x" } }, 429),
    });
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: "The review could not be opened just now" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
    expect(screen.queryByText("This review link is not valid")).not.toBeInTheDocument();
  });
});
