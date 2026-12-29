import { useCallback, useEffect, useState } from "react";

import { ApiError, review } from "../lib/api";
import { takeFragment } from "../lib/router";
import { onServerReady } from "../lib/serverWake";
import type { ClientView, SubmitResponse } from "../types/collab";

const KEY = "briefready.invite.v1";

/** Read the invitation key from the link fragment once, then keep it for this tab only. */
function useInviteToken(): string | null {
  const [token] = useState(() => {
    const fromUrl = takeFragment();
    if (fromUrl?.startsWith("bri_")) {
      try { sessionStorage.setItem(KEY, fromUrl); } catch { /* ignore */ }
      return fromUrl;
    }
    try { return sessionStorage.getItem(KEY); } catch { return null; }
  });
  return token;
}

/** Loads the invited client's view (with an optional passcode) and sends their replies. */
export function useClientReview(announce: (m: string) => void) {
  const token = useInviteToken();
  const [view, setView] = useState<ClientView | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [sendError, setSendError] = useState<string | null>(null);
  const [passcode, setPasscode] = useState<string | undefined>(undefined);

  const load = useCallback(async (code: string | undefined = passcode) => {
    if (!token) return;
    try {
      setView(await review.view(token, code));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError("unknown", "Could not open the review.", 0));
    }
  }, [token, passcode]);
  useEffect(() => {
    if (!token) return;
    let alive = true;
    review.view(token).then(
      (v) => { if (alive) setView(v); },
      (err: unknown) => {
        if (alive) setError(err instanceof ApiError ? err : new ApiError("unknown", "Could not open the review.", 0));
      },
    );
    return () => { alive = false; };
  }, [token]);
  // If the server was asleep, open the review by itself once it has woken up.
  const unreachable = error?.status === 0;
  useEffect(() => (unreachable ? onServerReady(() => void load()) : undefined), [unreachable, load]);

  const send = useCallback(async (body: SubmitResponse) => {
    if (!token || !view) return false;
    setSendError(null);
    try {
      await review.respond(token, { ...body, version_number: view.version }, passcode);
      announce("Thank you — your response was sent.");
      // Refresh the list; if that fails (e.g. a busy server) keep the page — the response is saved.
      try { setView(await review.view(token, passcode)); } catch { /* keep the current view */ }
      return true;
    } catch (err) {
      if (err instanceof ApiError && err.code === "stale_version") {
        // The owner published a newer brief: show it, keep the typed text, ask to check again.
        try { setView(await review.view(token, passcode)); } catch { /* keep the current view */ }
        setSendError("The project team updated the brief while you were reading. Please check the latest version, then send again — your text is kept.");
        return false;
      }
      setSendError(err instanceof ApiError ? err.message : "Sending failed. Your text is kept.");
      return false;
    }
  }, [token, view, passcode, announce]);

  return { token, view, error, sendError, setPasscode, load, send };
}
