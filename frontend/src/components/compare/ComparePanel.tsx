import type { CompareFlow } from "../../features/useCompare";
import { MAX_CHARS } from "../../lib/format";
import type { AnalysisResponse } from "../../types/api";
import { ProposalCard } from "./ProposalCard";

/** Consent-Gated Scope Delta: nothing changes until the user accepts individual proposals. */
export function ComparePanel({ result, flow, canCompare, sampleReply, onCompare, canUndo, onUndo, providerSlot }: {
  result: AnalysisResponse;
  flow: CompareFlow;
  canCompare: boolean;
  sampleReply: string | null;
  onCompare: () => void;
  canUndo: boolean;
  onUndo: () => void;
  providerSlot: React.ReactNode;
}) {
  const { reply, setReply, comparison, decisions, choices, busy, error } = flow;
  const actionable = comparison?.proposals.filter((p) => p.actionable) ?? [];
  const passive = comparison?.proposals.filter((p) => !p.actionable) ?? [];
  const acceptedCount = Object.values(decisions).filter((d) => d === "accept").length;
  const over = reply.length > MAX_CHARS;

  return (
    <div className="space-y-4">
      <p className="text-sm text-slate-600">
        Paste the client's reply. BriefReady proposes changes with old and new evidence; you accept
        or reject each one. Omission is never treated as removal, and nothing is applied silently.
      </p>
      {canUndo && (
        <div className="flex items-center gap-2 rounded-lg bg-sky-50 p-2.5 text-sm text-sky-900">
          A change set was applied. The previous version is kept for this session.
          <button type="button" className="btn-ghost" onClick={onUndo}>Undo last change set</button>
        </div>
      )}
      {!comparison && (
        <form className="space-y-2" onSubmit={(e) => { e.preventDefault(); onCompare(); }}>
          <div className="flex flex-wrap items-end justify-between gap-2">
            <label htmlFor="reply" className="text-sm font-medium">Client reply</label>
            {providerSlot}
          </div>
          <textarea id="reply" className="input min-h-32" value={reply} onChange={(e) => setReply(e.target.value)}
            maxLength={MAX_CHARS + 500} aria-describedby="reply-count" disabled={busy} />
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <span id="reply-count" className={over ? "font-semibold text-rose-700" : "text-slate-600"}>
              {reply.length.toLocaleString()} / {MAX_CHARS.toLocaleString()}
            </span>
            {sampleReply && result.mode === "sample" && (
              <button type="button" className="btn-ghost" onClick={() => setReply(sampleReply)} disabled={busy}>Use sample reply</button>
            )}
            <button type="submit" className="btn-primary ml-auto" disabled={busy || !canCompare || !reply.trim() || over}>
              {busy ? "Comparing…" : "Compare reply"}
            </button>
          </div>
        </form>
      )}
      {error && <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{error} Your reply text is kept.</p>}
      {comparison && (
        <section aria-labelledby="proposals-heading" className="space-y-3">
          <h3 id="proposals-heading" className="font-semibold">Proposed changes ({actionable.length})</h3>
          {comparison.unverified_count > 0 && (
            <p className="text-sm text-amber-900">{comparison.unverified_count} reply statement(s) had quotes that could not be verified and were not proposed.</p>
          )}
          {actionable.length === 0 && <p className="text-sm text-slate-600">The reply does not propose any change.</p>}
          <ul className="space-y-2">
            {actionable.map((p) => (
              <ProposalCard key={p.id} proposal={p} findings={result.state.findings} decision={decisions[p.id]}
                choice={choices[p.id]} disabled={busy} onDecide={(d) => flow.decide(p.id, d)} onChoose={(c) => flow.choose(p.id, c)} />
            ))}
          </ul>
          {passive.length > 0 && (
            <details className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
              <summary className="cursor-pointer font-medium">Unchanged or not mentioned — kept as is ({passive.length})</summary>
              <ul className="mt-2 space-y-2">
                {passive.map((p) => (
                  <ProposalCard key={p.id} proposal={p} findings={result.state.findings} decision={undefined}
                    choice={undefined} disabled onDecide={() => undefined} onChoose={() => undefined} />
                ))}
              </ul>
            </details>
          )}
          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn-primary" onClick={() => void flow.apply()} disabled={busy}>
              Apply {acceptedCount} accepted change{acceptedCount === 1 ? "" : "s"}
            </button>
            <button type="button" className="btn-secondary" onClick={flow.discard} disabled={busy}>Discard comparison</button>
          </div>
          <p className="text-xs text-slate-500">Undecided proposals are treated as “Keep current”.</p>
        </section>
      )}
    </div>
  );
}
