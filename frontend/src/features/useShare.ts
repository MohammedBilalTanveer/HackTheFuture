import { useCallback, useEffect, useState } from "react";

import { ApiError, owner } from "../lib/api";
import { isObject } from "../lib/guards";
import type { WorkspaceState } from "../types/api";
import type { OwnerStatus, OwnerWorkspace } from "../types/collab";

/** Owner access to one shared workspace. Kept for this tab only (sessionStorage). */
export interface OwnerAccess {
  workspaceId: string;
  token: string;
}

const KEY = "briefready.share.v1";

function loadAccess(): OwnerAccess | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    const data: unknown = raw ? JSON.parse(raw) : null;
    if (!isObject(data)) return null;
    const { workspaceId, token } = data;
    // Same format check as a pasted owner link; anything else is ignored.
    return typeof workspaceId === "string" && typeof token === "string"
      ? parseOwnerFragment(`owner=${workspaceId}.${token}`) : null;
  } catch {
    return null;
  }
}

/** `/share#owner=<id>.<token>` — lets the owner reopen the workspace on another tab or device. */
export function ownerLink(access: OwnerAccess): string {
  return `${window.location.origin}/share#owner=${access.workspaceId}.${access.token}`;
}

export function parseOwnerFragment(fragment: string | null): OwnerAccess | null {
  const m = fragment?.match(/^owner=([0-9a-f-]{36})\.(bro_[A-Za-z0-9_-]{20,})$/);
  return m ? { workspaceId: m[1]!, token: m[2]! } : null;
}

export function inviteLink(token: string): string {
  return `${window.location.origin}/review#${token}`;
}

/** Owner side of client collaboration: create, publish versions, invite, revoke, resolve. */
export function useShare(announce: (m: string) => void) {
  const [access, setAccess] = useState<OwnerAccess | null>(loadAccess);
  const [data, setData] = useState<OwnerWorkspace | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    try {
      if (access) sessionStorage.setItem(KEY, JSON.stringify(access));
      else sessionStorage.removeItem(KEY);
    } catch {
      // ignore
    }
  }, [access]);

  const run = useCallback(async <T,>(fn: () => Promise<T>, message?: string): Promise<T | null> => {
    setBusy(true);
    setError(null);
    try {
      const out = await fn();
      if (message) announce(message);
      return out;
    } catch (err) {
      const e = err instanceof ApiError ? err : new ApiError("unknown", "Request failed.", 0);
      setError(e);
      announce(e.message);
      return null;
    } finally {
      setBusy(false);
    }
  }, [announce]);

  const refresh = useCallback(async (a: OwnerAccess | null = access) => {
    if (!a) return;
    const out = await run(() => owner.get(a.workspaceId, a.token));
    if (out) setData(out);
  }, [access, run]);

  useEffect(() => {
    if (!access || data) return;
    let alive = true;
    owner.get(access.workspaceId, access.token).then(
      (d) => { if (alive) setData(d); },
      (err: unknown) => {
        if (alive) setError(err instanceof ApiError ? err : new ApiError("unknown", "Could not open the workspace.", 0));
      },
    );
    return () => { alive = false; };
  }, [access, data]);

  const create = useCallback(async (state: WorkspaceState, title: string) => {
    const out = await run(() => owner.create(state, title), "Shared workspace created.");
    if (!out) return;
    setData(null);
    setAccess({ workspaceId: out.workspace_id, token: out.owner_token }); // the load effect fetches it
  }, [run]);

  const adopt = useCallback((a: OwnerAccess) => {
    setData(null);
    setAccess(a);
  }, []);

  const withAccess = useCallback(async <T,>(fn: (a: OwnerAccess) => Promise<T>, message: string) => {
    if (!access) return null;
    const out = await run(() => fn(access), message);
    if (out) await refresh(access);
    return out;
  }, [access, run, refresh]);

  const publish = (state: WorkspaceState, label: string) =>
    withAccess((a) => owner.saveVersion(a.workspaceId, a.token, state, label), "New version published to the client.");
  const restore = (n: number) =>
    withAccess((a) => owner.restore(a.workspaceId, a.token, n), `Version ${n} restored as a new version.`);
  const invite = (label: string, days: number, passcode?: string) =>
    withAccess((a) => owner.invite(a.workspaceId, a.token, label, days, passcode), "Invitation link created.");
  const revoke = (id: string) =>
    withAccess((a) => owner.revoke(a.workspaceId, a.token, id), "Invitation revoked.");
  const resolve = (id: string, status: OwnerStatus) =>
    withAccess((a) => owner.resolve(a.workspaceId, a.token, id, status), "Response updated.");
  const diff = (base: number, target: number) =>
    access ? run(() => owner.diff(access.workspaceId, access.token, base, target)) : Promise.resolve(null);

  const remove = useCallback(async () => {
    if (!access) return;
    const out = await run(() => owner.remove(access.workspaceId, access.token), "Shared workspace deleted.");
    if (out) {
      setAccess(null);
      setData(null);
    }
  }, [access, run]);

  const forget = useCallback(() => {
    setAccess(null);
    setData(null);
    announce("This tab no longer holds the owner key.");
  }, [announce]);

  return { access, data, busy, error, setError, create, adopt, refresh, publish, restore, invite, revoke,
    resolve, diff, remove, forget };
}

export type Share = ReturnType<typeof useShare>;
