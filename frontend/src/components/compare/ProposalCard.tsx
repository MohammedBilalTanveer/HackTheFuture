import { CHANGE_LABEL, ITEM_LABEL } from "../../lib/format";
import type { ChangeLabel, ChangeProposal, Finding } from "../../types/api";
import type { Decision } from "../../features/useCompare";


const ACCEPT_TEXT: Partial<Record<ChangeLabel, string>> = {
  explicit_removal: "Remove the earlier item",
  possible_conflict: "Use the new statement",
  modified: "Apply update",
};

export function ProposalCard({ proposal: p, findings, decision, choice, disabled, onDecide, onChoose }: {
  proposal: ChangeProposal;
  findings: Finding[];
  decision: Decision | undefined;
  choice: string | null | undefined;
  disabled: boolean;
  onDecide: (d: Decision) => void;
  onChoose: (findingId: string | null) => void;
}) {
  const name = `decision-${p.id}`;
  const removal = p.label === "explicit_removal";
  return (
    <li className={`rounded-lg border bg-white p-3 ${removal ? "border-rose-300" : "border-slate-200"}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${
          removal || p.label === "possible_conflict" ? "bg-rose-50 text-rose-800 ring-rose-600/30" : "bg-teal-50 text-teal-900 ring-teal-600/30"}`}>
          {CHANGE_LABEL[p.label]}
        </span>
        <span className="text-xs font-medium text-slate-600">{ITEM_LABEL[p.item_id] ?? p.item_id}</span>
      </div>
      <p className="mt-2 text-sm text-slate-700">{p.summary}</p>
      <dl className="mt-2 grid gap-2 text-sm sm:grid-cols-2">
        {p.old_quotes.length > 0 && (
          <div>
            <dt className="text-xs font-semibold uppercase text-slate-500">Current evidence</dt>
            {p.old_quotes.map((q) => <dd key={q} className="italic">“{q}”</dd>)}
          </div>
        )}
        {p.new_finding && (
          <div>
            <dt className="text-xs font-semibold uppercase text-slate-500">New (from reply)</dt>
            <dd className="italic">“{p.new_finding.source_quote}”</dd>
            <dd className="text-xs text-slate-600">{p.new_finding.text}</dd>
          </div>
        )}
      </dl>
      {p.label === "ambiguous_mapping" && (
        <div className="mt-2">
          <label htmlFor={`choice-${p.id}`} className="text-sm">Applies to</label>{" "}
          <select id={`choice-${p.id}`} className="input w-auto" value={choice ?? ""}
            onChange={(e) => onChoose(e.target.value || null)}>
            <option value="">Add as a new statement</option>
            {p.alternatives.map((id) => {
              const f = findings.find((x) => x.id === id);
              return <option key={id} value={id}>Replace: {f?.text ?? id}</option>;
            })}
          </select>
        </div>
      )}
      {p.actionable && (
        <fieldset className="mt-3 flex flex-wrap gap-4 text-sm" disabled={disabled}>
          <legend className="sr-only">Decision for this change</legend>
          <label className="inline-flex items-center gap-1.5">
            <input type="radio" name={name} checked={decision === "accept"} onChange={() => onDecide("accept")} />
            {ACCEPT_TEXT[p.label] ?? "Accept change"}
          </label>
          <label className="inline-flex items-center gap-1.5">
            <input type="radio" name={name} checked={decision === "reject"} onChange={() => onDecide("reject")} />
            Keep current
          </label>
        </fieldset>
      )}
    </li>
  );
}
