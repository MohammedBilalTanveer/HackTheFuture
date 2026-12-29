/** Client collaboration from the owner's side: sharing, responses, invite links, Compare. */
import { screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { OwnerWorkspace } from "../types/collab";
import { fixtures, mockBackend } from "./helpers";
import { analyseSample, nav } from "./flows";

beforeEach(() => window.history.replaceState(null, "", "/"));
afterEach(() => vi.unstubAllGlobals());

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

  it("keeps pasted owner links out of form history and spell-check", async () => {
    mockBackend();
    const user = await analyseSample();
    await user.click(nav().getByRole("link", { name: /Client review/ }));
    const field = await screen.findByLabelText("Owner link");
    expect(field).toHaveAttribute("autocomplete", "off");
    expect(field).toHaveAttribute("spellcheck", "false");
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
