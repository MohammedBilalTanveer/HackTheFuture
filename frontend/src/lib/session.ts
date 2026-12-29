/** Tab-scoped draft persistence (sessionStorage). Never stores keys; cleared on New analysis. */

import type { AnalysisResponse } from "../types/api";
import { isAnalysisResponse, isObject } from "./guards";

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
    const data: unknown = raw ? JSON.parse(raw) : null;
    if (!isObject(data) || typeof data.input !== "string") return null;
    // A draft saved by an older version of the app may lack parts the page needs: drop it.
    if (data.result !== null && !isAnalysisResponse(data.result)) return null;
    return {
      input: data.input,
      result: data.result,
      previous: isAnalysisResponse(data.previous) ? data.previous : null,
      briefDraft: typeof data.briefDraft === "string" ? data.briefDraft : null,
    };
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
