import { useCallback, useEffect, useRef, useState } from "react";

import { api, ApiError } from "../lib/api";
import { clearSession, loadSession, saveSession } from "../lib/session";
import type { AnalysisProvider, AnalysisResponse, WorkspaceState } from "../types/api";

export type Phase = "idle" | "analysing" | "updating";

/** Core workspace state: input, analysis result, review recalculation and undo. */
export function useWorkspace(announce: (message: string) => void) {
  const [saved] = useState(loadSession);
  const [input, setInput] = useState(saved?.input ?? "");
  const [result, setResult] = useState<AnalysisResponse | null>(saved?.result ?? null);
  const [previous, setPrevious] = useState<AnalysisResponse | null>(saved?.previous ?? null);
  const [briefDraft, setBriefDraft] = useState<string | null>(saved?.briefDraft ?? null);
  const [phase, setPhase] = useState<Phase>("idle");
  const [error, setError] = useState<ApiError | null>(null);
  const controller = useRef<AbortController | null>(null);

  useEffect(() => {
    saveSession({ input, result, previous, briefDraft });
  }, [input, result, previous, briefDraft]);

  const analyse = useCallback(
    async (provider: AnalysisProvider): Promise<AnalysisResponse | null> => {
      controller.current?.abort();
      const ctrl = new AbortController();
      controller.current = ctrl;
      setPhase("analysing");
      setError(null);
      announce("Analysing your request…");
      try {
        const data = await api.analyse(input, provider, ctrl.signal);
        setResult(data);
        setPrevious(null);
        setBriefDraft(null);
        const open = data.questions.length;
        announce(`Analysis complete. ${data.findings.length} findings, ${open} open questions.`);
        return data;
      } catch (err) {
        const apiErr = err instanceof ApiError ? err : new ApiError("unknown", "Analysis failed.", 0);
        if (apiErr.code !== "cancelled") setError(apiErr);
        announce(apiErr.message);
        return null;
      } finally {
        if (controller.current === ctrl) controller.current = null;
        setPhase("idle");
      }
    },
    [input, announce],
  );

  const cancel = useCallback(() => controller.current?.abort(), []);

  /** Apply a pure state change, then let the server recalculate every derived output. */
  const update = useCallback(
    async (change: (state: WorkspaceState) => WorkspaceState, message?: string) => {
      if (!result) return;
      setPhase("updating");
      setError(null);
      try {
        const data = await api.recalculate(change(result.state));
        setResult(data);
        if (message) announce(message);
      } catch (err) {
        setError(err instanceof ApiError ? err : new ApiError("unknown", "Update failed.", 0));
        announce("Update failed. Nothing was changed.");
      } finally {
        setPhase("idle");
      }
    },
    [result, announce],
  );

  /** Replace the result after an accepted Scope Delta change set, keeping an undo copy. */
  const replaceWithUndo = useCallback(
    (next: AnalysisResponse) => {
      setPrevious(result);
      setResult(next);
    },
    [result],
  );

  /** Bring back an older version: the server re-verifies it; the current one stays undoable. */
  const restore = useCallback(
    async (state: WorkspaceState, message: string): Promise<AnalysisResponse | null> => {
      setPhase("updating");
      setError(null);
      try {
        const data = await api.recalculate(state);
        setPrevious(result);
        setResult(data);
        setBriefDraft(null);
        announce(message);
        return data;
      } catch (err) {
        setError(err instanceof ApiError ? err : new ApiError("unknown", "Restore failed.", 0));
        announce("Restore failed. Nothing was changed.");
        return null;
      } finally {
        setPhase("idle");
      }
    },
    [result, announce],
  );

  const undo = useCallback(() => {
    if (!previous) return;
    setResult(previous);
    setPrevious(null);
    announce("Last change set undone.");
  }, [previous, announce]);

  const reset = useCallback(() => {
    controller.current?.abort();
    setInput("");
    setResult(null);
    setPrevious(null);
    setBriefDraft(null);
    setError(null);
    clearSession();
    announce("Started a new analysis. Previous draft cleared.");
  }, [announce]);

  return {
    input, setInput, result, previous, briefDraft, setBriefDraft, phase, error, setError,
    analyse, cancel, update, replaceWithUndo, restore, undo, reset,
  };
}

export type Workspace = ReturnType<typeof useWorkspace>;
