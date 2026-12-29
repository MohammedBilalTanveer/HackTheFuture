import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import type { ClientView, OwnerWorkspace } from "../types/collab";
import { fixtures, mockBackend } from "./helpers";

beforeEach(() => window.history.replaceState(null, "", "/"));
afterEach(() => vi.unstubAllGlobals());

async function analyseSample() {
  const user = userEvent.setup();
  render(<App />);
  await user.click(await screen.findByRole("button", { name: "Load sample request" }));
  await user.click(screen.getByRole("button", { name: "Run sample walkthrough" }));
  await screen.findByRole("heading", { name: "Analysis workspace" });
  return user;
}

const nav = () => within(screen.getByRole("navigation", { name: "Primary" }));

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

function ownerWorkspace(): OwnerWorkspace {
  return {
    workspace_id: "3f1c2a8e-8b7d-4a35-9f3e-2b1d6c0a9e11", title: "Bakery site", created_at: "2026-12-29T10:00:00",
    expires_at: "2027-01-28T10:00:00", current_version: 1, result: fixtures.analysis,
    versions: [{ number: 1, label: "Shared from workspace", author: "owner", created_at: "2026-12-29T10:00:00",
      summary: { readiness: 41.7, findings: 14, confirmed: 8, open_decisions: 11, blockers: 8, open_questions: 5 } }],
    invitations: [],
    responses: [{ id: "r1", invitation_id: "i1", version_number: 1, kind: "answer", target_id: fixtures.analysis.questions[0]!.id,
      decision: null, body: "Launch on 10 February.", status: "clarification_provided", owner_status: null,
      created_at: "2026-12-29T11:00:00", resolved_at: null }],
    audit: [{ at: "2026-12-29T10:00:00", actor: "owner", action: "workspace_created", detail: { version: 1 } }],
  };
}

describe("client collaboration (owner)", () => {
  it("explains when sharing is not configured on the server", async () => {
    const { json } = mockBackend({
      "/api/v1/workspaces": () => json({ error: { code: "collaboration_unavailable", message: "Client sharing is not configured.", request_id: "x" } }, 503),
    });
    const user = await analyseSample();
    await user.click(nav().getByRole("link", { name: /Client review/ }));
    await user.click(await screen.findByRole("button", { name: /Create shared review/ }));
    expect(await screen.findByText("Client sharing is not enabled on this server")).toBeInTheDocument();
  });

  it("creates a workspace, shows client responses and creates a one-time invite link", async () => {
    const ws = ownerWorkspace();
    const { calls, json } = mockBackend({
      "/api/v1/workspaces": () => json({ workspace_id: ws.workspace_id, owner_token: "bro_ownerTokenForTests_0123456789", version: 1, expires_at: ws.expires_at }, 201),
      [`/api/v1/workspaces/${ws.workspace_id}`]: () => json(ws),
      [`/api/v1/workspaces/${ws.workspace_id}/invitations`]: () => json({ token: "bri_inviteTokenForTests_0123456789", invitation: {
        id: "i2", label: "Client", created_at: ws.created_at, expires_at: ws.expires_at, revoked_at: null, last_used_at: null, status: "active" } }, 201),
    });
    const user = await analyseSample();
    await user.click(nav().getByRole("link", { name: /Client review/ }));
    await user.click(await screen.findByRole("button", { name: /Create shared review/ }));
    expect(await screen.findByRole("heading", { level: 1, name: "Bakery site" })).toBeInTheDocument();
    expect(screen.getByText("Launch on 10 February.")).toBeInTheDocument();
    expect(calls.find((c) => c.path === `/api/v1/workspaces/${ws.workspace_id}`)?.auth).toBe("Bearer bro_ownerTokenForTests_0123456789");
    await user.click(screen.getByRole("button", { name: /Create link/ }));
    const dialog = await screen.findByRole("dialog", { name: "Invitation link created" });
    expect(within(dialog).getByText(/\/review#bri_inviteTokenForTests_0123456789/)).toBeInTheDocument();
  });

  it("brings a client's words into Compare instead of changing the brief directly", async () => {
    const ws = ownerWorkspace();
    const { json } = mockBackend({
      "/api/v1/workspaces": () => json({ workspace_id: ws.workspace_id, owner_token: "bro_ownerTokenForTests_0123456789", version: 1, expires_at: ws.expires_at }, 201),
      [`/api/v1/workspaces/${ws.workspace_id}`]: () => json(ws),
    });
    const user = await analyseSample();
    await user.click(nav().getByRole("link", { name: /Client review/ }));
    await user.click(await screen.findByRole("button", { name: /Create shared review/ }));
    await user.click(await screen.findByRole("button", { name: /Bring into Compare/ }));
    expect(screen.getByRole("tab", { name: "Compare reply" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByLabelText("Client reply")).toHaveValue("Launch on 10 February.");
  });
});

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
    await user.type(await screen.findByLabelText("Passcode"), "wrong-one");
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
    expect(await screen.findByText(/locked after too many wrong passcodes/)).toBeInTheDocument();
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
    expect(await screen.findByText("This review link has been withdrawn")).toBeInTheDocument();
  });

  it("does not call a busy server an invalid link", async () => {
    window.history.replaceState(null, "", "/review#bri_clientKeyForTests_0123456789");
    const { json } = mockBackend({
      "/api/v1/review": () => json({ error: { code: "rate_limited", message: "Too many requests.", request_id: "x" } }, 429),
    });
    render(<App />);
    expect(await screen.findByText("The review could not be opened just now")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
    expect(screen.queryByText("This review link is not valid")).not.toBeInTheDocument();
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
