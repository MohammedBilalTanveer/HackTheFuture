import { Icon } from "../../design-system/Icon";
import { Pill } from "../../design-system/primitives";
import type { AnalysisResponse } from "../../types/api";
import type { OwnerStatus, ResponseInfo } from "../../types/collab";
import { CLIENT_STATUS, targetText } from "./labels";

const KIND = { answer: "Answer", comment: "Comment", scope_decision: "Scope decision", additional: "Additional detail" };
const OWNER = { accepted: "You accepted", rejected: "You rejected", needs_discussion: "You marked for discussion" };

/** Client responses, newest first. Accepting records your intent; the brief changes only via Compare. */
export function ResponsesList({ responses, result, busy, onResolve, onBring }: {
  responses: ResponseInfo[];
  result: AnalysisResponse;
  busy: boolean;
  onResolve: (id: string, s: OwnerStatus) => void;
  onBring: (text: string) => void;
}) {
  if (!responses.length) {
    return <p className="surface-muted p-3 text-sm text-ink-700">No client responses yet. They appear here as soon as the client submits them.</p>;
  }
  return (
    <ul className="space-y-2">
      {responses.map((r) => {
        const st = CLIENT_STATUS[r.status];
        const target = targetText(r, result);
        return (
          <li key={r.id} className="rounded-xl border border-slate-200 bg-white p-3.5 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-medium">{KIND[r.kind]}</span>
              <Pill tone={st.tone}>{st.label}</Pill>
              <span className="text-xs text-ink-600">on version {r.version_number}</span>
              {r.owner_status && <span className="ml-auto text-xs font-semibold text-ink-700">{OWNER[r.owner_status]}</span>}
            </div>
            {target && <p className="mt-1 text-xs text-ink-600">Re: {target}</p>}
            {r.body && <p className="mt-1.5 rounded-md bg-navy-50/70 px-3 py-2 whitespace-pre-wrap text-ink-900">{r.body}</p>}
            <div className="mt-2 flex flex-wrap gap-2">
              {r.body && (
                <button type="button" className="btn-secondary" disabled={busy} onClick={() => onBring(r.body)}>
                  <Icon name="compare" /> Bring into Compare
                </button>
              )}
              <button type="button" className="btn-ghost" disabled={busy} onClick={() => onResolve(r.id, "accepted")}><Icon name="check" /> Accept</button>
              <button type="button" className="btn-ghost" disabled={busy} onClick={() => onResolve(r.id, "needs_discussion")}><Icon name="question" /> Needs discussion</button>
              <button type="button" className="btn-ghost" disabled={busy} onClick={() => onResolve(r.id, "rejected")}><Icon name="x" /> Reject</button>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
