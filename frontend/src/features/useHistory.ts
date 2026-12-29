import { useCallback, useEffect, useState } from "react";

import { isObject, isState } from "../lib/guards";
import type { AnalysisResponse, VersionSummary, WorkspaceState } from "../types/api";

/** A browser-held version. State is re-verified by the server whenever it is used again. */
export interface Snapshot {
  id: string;
  label: string;
  at: string;
  state: WorkspaceState;
  summary: VersionSummary;
}

const KEY = "briefready.history.v1";
export const MAX_SNAPSHOTS = 15;

export function summarise(r: AnalysisResponse): VersionSummary {
  const active = r.findings.filter((f) => f.review_state !== "rejected");
  return {
    readiness: r.readiness.score,
    findings: active.length,
    confirmed: active.filter((f) => f.status === "confirmed").length,
    open_decisions: r.ripple.summary.open_decisions,
    blockers: r.estimate_blockers.length,
    open_questions: r.questions.length,
  };
}

const isSnapshot = (v: unknown): v is Snapshot =>
  isObject(v) && typeof v.id === "string" && typeof v.label === "string" && typeof v.at === "string"
  && isState(v.state) && isObject(v.summary);

function load(): Snapshot[] {
  try {
    const raw = sessionStorage.getItem(KEY);
    const data: unknown = raw ? JSON.parse(raw) : [];
    return Array.isArray(data) ? data.filter(isSnapshot) : [];
  } catch {
    return [];
  }
}

/**
 * Version history for this tab: snapshots are taken at key moments (first analysis, accepted
 * change sets, restores) or on demand. Older snapshots are never edited; only the oldest is
 * dropped beyond MAX_SNAPSHOTS.
 */
export function useHistory() {
  const [snapshots, setSnapshots] = useState<Snapshot[]>(load);

  useEffect(() => {
    try {
      sessionStorage.setItem(KEY, JSON.stringify(snapshots));
    } catch {
      // Storage full or disabled: history still works in memory for this page.
    }
  }, [snapshots]);

  const record = useCallback((label: string, result: AnalysisResponse, at?: string) => {
    const snap: Snapshot = {
      id: `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`,
      label,
      at: at || new Date().toISOString(),
      state: result.state,
      summary: summarise(result),
    };
    setSnapshots((cur) => [snap, ...cur].slice(0, MAX_SNAPSHOTS));
  }, []);

  const clear = useCallback(() => setSnapshots([]), []);
  return { snapshots, record, clear };
}

export type History = ReturnType<typeof useHistory>;
