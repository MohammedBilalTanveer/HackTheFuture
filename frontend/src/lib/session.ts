/** Tab-scoped draft persistence (sessionStorage). Never stores keys; cleared on New analysis. */

import type { AnalysisResponse } from "../types/api";

const KEY = "briefready.session.v1";

export interface SavedSession {
  input: string;
  result: AnalysisResponse | null;
  previous: AnalysisResponse | null;
  briefDraft: string | null;
}

export function loadSession(): SavedSession | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as SavedSession) : null;
  } catch {
    return null;
  }
}

export function saveSession(session: SavedSession): void {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(session));
  } catch {
    // Storage full or disabled: the in-memory session still works.
  }
}

export function clearSession(): void {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    // ignore
  }
}
