import { STATUS_LABEL, STATUS_ORDER } from "../../lib/format";
import type { AnalysisResponse, Status } from "../../types/api";
import { StatusIcon } from "../common/StatusBadge";
import { FindingCard, type FindingActions } from "./FindingCard";
import { UnclassifiedList } from "./UnclassifiedList";

const GROUP_HELP: Record<Status, string> = {
  needs_review: "Quote not found, not supportive, or contradicts another statement. Never treated as confirmed.",
  confirmed: "Explicitly stated by the client, with a verified source phrase.",
  unclear: "Mentioned but vague, conditional or incomplete.",
  exclusion: "The client says this is not wanted — a constraint, not a task.",
  missing: "A checklist decision the request does not settle. No quote exists.",
};

export function FindingsPanel({ result, selectedId, disabled, actions, onAcceptAll, onAssign, onDismiss }: {
  result: AnalysisResponse;
  selectedId: string | null;
  disabled: boolean;
  actions: FindingActions;
  onAcceptAll: () => void;
  onAssign: (spanId: string, itemId: string) => void;
  onDismiss: (spanId: string) => void;
}) {
  const active = result.findings.filter((f) => f.review_state !== "rejected");
  const rejected = result.findings.filter((f) => f.review_state === "rejected");
  const pendingConfirmed = active.filter((f) => f.review_state === "unreviewed" && f.evidence_verified
    && f.source_type === "client" && (f.status === "confirmed" || f.status === "exclusion")).length;
  const counts = STATUS_ORDER.map((s) => [s, active.filter((f) => f.status === s).length] as const);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-2" aria-label="Finding counts">
        {counts.map(([s, n]) => (
          <span key={s} className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-1 text-sm">
            <StatusIcon status={s} className="h-3.5 w-3.5" /> {STATUS_LABEL[s]} <strong>{n}</strong>
          </span>
        ))}
        <button type="button" className="btn-primary ml-auto" onClick={onAcceptAll} disabled={disabled || pendingConfirmed === 0}>
          Accept all verified ({pendingConfirmed})
        </button>
      </div>
      <p className="text-sm text-slate-600">
        The draft brief uses only findings you accept. Review each quote — a matching quote proves
        where words came from, not what they mean.
      </p>
      {STATUS_ORDER.map((status) => {
        const group = active.filter((f) => f.status === status);
        if (!group.length) return null;
        return (
          <section key={status} aria-labelledby={`group-${status}`}>
            <h3 id={`group-${status}`} className="flex items-center gap-2 font-semibold">
              <StatusIcon status={status} /> {STATUS_LABEL[status]} <span className="text-slate-500">({group.length})</span>
            </h3>
            <p className="mb-2 text-sm text-slate-600">{GROUP_HELP[status]}</p>
            <ul className="space-y-2">
              {group.map((f) => (
                <FindingCard key={`${f.id}-${f.text}`} finding={f} selected={f.id === selectedId}
                  replies={result.state.replies} disabled={disabled} actions={actions} />
              ))}
            </ul>
          </section>
        );
      })}
      <UnclassifiedList spans={result.not_yet_classified} disabled={disabled} onAssign={onAssign} onDismiss={onDismiss} />
      {rejected.length > 0 && (
        <details className="rounded-lg border border-slate-200 bg-white p-3">
          <summary className="cursor-pointer font-medium">Rejected or replaced ({rejected.length})</summary>
          <ul className="mt-3 space-y-2">
            {rejected.map((f) => (
              <FindingCard key={f.id} finding={f} selected={false} replies={result.state.replies}
                disabled={disabled} actions={actions} />
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
