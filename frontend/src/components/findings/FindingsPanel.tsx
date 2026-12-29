import { useMemo, useState } from "react";

import { Icon } from "../../design-system/Icon";
import { ITEM_LABEL, STATUS_LABEL, STATUS_ORDER } from "../../lib/format";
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

type Filter = Status | "all" | "to_review";

export function FindingsPanel({ result, selectedId, disabled, actions, onAcceptAll, onAssign, onDismiss }: {
  result: AnalysisResponse;
  selectedId: string | null;
  disabled: boolean;
  actions: FindingActions;
  onAcceptAll: () => void;
  onAssign: (spanId: string, itemId: string) => void;
  onDismiss: (spanId: string) => void;
}) {
  const [filter, setFilter] = useState<Filter>("all");
  const [query, setQuery] = useState("");
  const active = useMemo(() => result.findings.filter((f) => f.review_state !== "rejected"), [result.findings]);
  const rejected = result.findings.filter((f) => f.review_state === "rejected");
  const pendingConfirmed = active.filter((f) => f.review_state === "unreviewed" && f.evidence_verified
    && f.source_type === "client" && (f.status === "confirmed" || f.status === "exclusion")).length;
  const toReview = active.filter((f) => f.status !== "missing" && f.review_state === "unreviewed").length;

  const q = query.trim().toLowerCase();
  const visible = active.filter((f) => {
    if (filter === "to_review" && !(f.status !== "missing" && f.review_state === "unreviewed")) return false;
    if (filter !== "all" && filter !== "to_review" && f.status !== filter) return false;
    if (!q) return true;
    return [f.text, f.source_quote ?? "", ITEM_LABEL[f.item_id] ?? ""].some((t) => t.toLowerCase().includes(q));
  });
  const chips: [Filter, string, number][] = [
    ["all", "All", active.length],
    ["to_review", "To review", toReview],
    ...STATUS_ORDER.map((s) => [s, STATUS_LABEL[s], active.filter((f) => f.status === s).length] as [Filter, string, number]),
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start gap-3">
        <p className="max-w-prose min-w-0 flex-1 basis-64 text-sm text-ink-600">
          The draft brief uses only findings you accept. A matching quote proves where words came from, not
          what they mean — review each one.
        </p>
        <button type="button" className="btn-primary" onClick={onAcceptAll} disabled={disabled || pendingConfirmed === 0}>
          <Icon name="check" /> Accept all verified ({pendingConfirmed})
        </button>
      </div>
      <div className="z-[5] -mx-1 flex flex-col-reverse gap-3 bg-white px-1 py-2 @3xl:flex-row-reverse @3xl:items-center @3xl:justify-between lg:sticky lg:-top-4 lg:border-b lg:border-slate-100">
        <div role="group" aria-label="Filter findings by status" className="flex flex-wrap gap-1.5">
          {chips.map(([id, label, n]) => (
            <button key={id} type="button" className="chip" aria-pressed={filter === id} onClick={() => setFilter(id)}>
              {id !== "all" && id !== "to_review" && <StatusIcon status={id} className="h-3.5 w-3.5" />}
              {label} <span className="tabular-nums opacity-80">{n}</span>
            </button>
          ))}
        </div>
        <label className="relative shrink-0 sm:max-w-xs @3xl:w-64">
          <span className="sr-only">Search findings</span>
          <Icon name="search" className="pointer-events-none absolute top-2.5 left-2.5 h-4 w-4 text-ink-500" />
          <input type="search" className="input pl-8" placeholder="Search findings" value={query}
            onChange={(e) => setQuery(e.target.value)} />
        </label>
      </div>
      <p className="sr-only" role="status">{visible.length} findings shown</p>
      {STATUS_ORDER.map((status) => {
        const group = visible.filter((f) => f.status === status);
        if (!group.length) return null;
        return (
          <section key={status} aria-labelledby={`group-${status}`}>
            <h3 id={`group-${status}`} className="flex items-center gap-2 font-semibold">
              <StatusIcon status={status} /> {STATUS_LABEL[status]} <span className="font-normal text-ink-600">({group.length})</span>
            </h3>
            <p className="mb-2 text-sm text-ink-600">{GROUP_HELP[status]}</p>
            <ul className="space-y-2">
              {group.map((f) => (
                <FindingCard key={`${f.id}-${f.text}`} finding={f} selected={f.id === selectedId}
                  replies={result.state.replies} disabled={disabled} actions={actions} />
              ))}
            </ul>
          </section>
        );
      })}
      {visible.length === 0 && (
        <p className="surface-muted p-4 text-sm text-ink-700">No findings match this filter.
          <button type="button" className="btn-ghost ml-2" onClick={() => { setFilter("all"); setQuery(""); }}>Show all</button>
        </p>
      )}
      {filter === "all" && !q && (
        <UnclassifiedList spans={result.not_yet_classified} disabled={disabled} onAssign={onAssign} onDismiss={onDismiss} />
      )}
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
