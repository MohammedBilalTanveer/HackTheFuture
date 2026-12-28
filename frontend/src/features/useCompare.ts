import { useCallback, useState } from "react";

import { api, ApiError } from "../lib/api";
import type { AnalysisProvider, AnalysisResponse, CompareResponse } from "../types/api";

export type Decision = "accept" | "reject";

/** Consent-Gated Scope Delta flow: compare → decide per proposal → apply accepted only. */
export function useCompare(
  result: AnalysisResponse | null,
  onApplied: (next: AnalysisResponse) => void,
  announce: (m: string) => void,
) {
  const [reply, setReply] = useState("");
  const [comparison, setComparison] = useState<CompareResponse | null>(null);
  const [decisions, setDecisions] = useState<Record<string, Decision>>({});
  const [choices, setChoices] = useState<Record<string, string | null>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const compare = useCallback(async (provider: AnalysisProvider) => {
    if (!result) return;
    setBusy(true);
    setError(null);
    try {
      const data = await api.compare(result.state, reply, provider);
      setComparison(data);
      setDecisions({});
      setChoices({});
      const n = data.proposals.filter((p) => p.actionable).length;
      announce(`Comparison ready: ${n} proposed changes need your decision.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Comparison failed.");
    } finally {
      setBusy(false);
    }
  }, [result, reply, announce]);

  const apply = useCallback(async () => {
    if (!result || !comparison) return;
    const accepted = Object.entries(decisions).filter(([, d]) => d === "accept").map(([id]) => id);
    setBusy(true);
    setError(null);
    try {
      const next = await api.applyChanges(result.state, comparison.reply, comparison.proposals,
        accepted, choices);
      onApplied(next);
      setComparison(null);
      setReply("");
      announce(`${accepted.length} accepted changes applied. Everything else was kept as it was.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Applying changes failed.");
    } finally {
      setBusy(false);
    }
  }, [result, comparison, decisions, choices, onApplied, announce]);

  const discard = useCallback(() => {
    setComparison(null);
    setDecisions({});
    announce("Comparison discarded. Nothing changed.");
  }, [announce]);

  const decide = (id: string, d: Decision) => setDecisions((cur) => ({ ...cur, [id]: d }));
  const choose = (id: string, findingId: string | null) =>
    setChoices((cur) => ({ ...cur, [id]: findingId }));

  return { reply, setReply, comparison, decisions, decide, choices, choose, busy, error, compare,
    apply, discard };
}

export type CompareFlow = ReturnType<typeof useCompare>;
