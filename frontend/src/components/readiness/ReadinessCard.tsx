import { useState } from "react";

import type { EstimateBlocker, FieldId, FieldReadiness, Readiness } from "../../types/api";

const STATE_STYLE: Record<FieldReadiness["state"], [string, string]> = {
  explicit: ["Explicit", "bg-emerald-50 text-emerald-800 ring-emerald-600/30"],
  partial: ["Partial", "bg-amber-50 text-amber-900 ring-amber-600/30"],
  not_stated: ["Not stated", "bg-slate-100 text-slate-700 ring-slate-500/30"],
  not_applicable: ["N/A", "bg-white text-slate-600 ring-slate-400/40"],
};

function NaControl({ field, disabled, onSet }: {
  field: FieldReadiness;
  disabled: boolean;
  onSet: (field: FieldId, reason: string | null) => void;
}) {
  const [reason, setReason] = useState("");
  if (field.na_reason) {
    return (
      <button type="button" className="btn-ghost text-xs" disabled={disabled} onClick={() => onSet(field.field_id, null)}>
        Count this field again
      </button>
    );
  }
  const id = `na-${field.field_id}`;
  return (
    <form className="mt-2 flex flex-wrap items-center gap-2" onSubmit={(e) => { e.preventDefault(); if (reason.trim()) onSet(field.field_id, reason.trim()); }}>
      <label htmlFor={id} className="text-xs text-slate-600">Not applicable because</label>
      <input id={id} className="input w-48 py-1 text-xs" value={reason} maxLength={200} onChange={(e) => setReason(e.target.value)} />
      <button type="submit" className="btn-ghost text-xs" disabled={disabled || !reason.trim()}>Mark N/A</button>
    </form>
  );
}

/** Decision Readiness Map: score, field-by-field reasons and estimate blockers. */
export function ReadinessCard({ readiness, blockers, disabled, onSetNa }: {
  readiness: Readiness;
  blockers: EstimateBlocker[];
  disabled: boolean;
  onSetNa: (field: FieldId, reason: string | null) => void;
}) {
  const score = readiness.score;
  return (
    <section aria-labelledby="readiness-heading" className="card p-4 sm:p-5">
      <h2 id="readiness-heading" className="section-title">Decision readiness</h2>
      <div className="mt-2 flex items-end gap-3">
        <p className="text-4xl font-bold tabular-nums" aria-describedby="readiness-note">
          {readiness.scoreable && score !== null ? `${Math.round(score)}%` : "Not scoreable"}
        </p>
        <p className="pb-1 text-sm text-slate-600">
          brief completeness · {readiness.explicit} explicit, {readiness.partial} partial,{" "}
          {readiness.not_stated} not stated of {readiness.applicable} fields
        </p>
      </div>
      <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-200" role="img"
        aria-label={`Readiness ${score === null ? "not scoreable" : `${Math.round(score)} percent`}`}>
        <div className="h-full bg-teal-600" style={{ width: `${score ?? 0}%` }} />
      </div>
      <p id="readiness-note" className="mt-2 text-xs text-slate-500">
        {readiness.note} Score = (Explicit + 0.5 × Partial) ÷ applicable fields.
      </p>
      <ul className="mt-4 space-y-2">
        {readiness.fields.map((f) => {
          const [label, style] = STATE_STYLE[f.state];
          return (
            <li key={f.field_id}>
              <details className="rounded-lg border border-slate-200 p-2.5">
                <summary className="flex cursor-pointer flex-wrap items-center gap-2 text-sm">
                  <span className="font-medium">{f.label}</span>
                  <span className={`ml-auto rounded-full px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${style}`}>{label}</span>
                </summary>
                <p className="mt-2 text-sm text-slate-700">{f.reason}</p>
                <ul className="mt-1 space-y-0.5 text-xs text-slate-600">
                  {f.items.map((i) => (
                    <li key={i.item_id}>
                      <span className="font-medium">{i.label}</span>{i.required ? "" : " (optional)"}: {i.reason}
                    </li>
                  ))}
                </ul>
                {f.na_allowed && <NaControl field={f} disabled={disabled} onSet={onSetNa} />}
              </details>
            </li>
          );
        })}
      </ul>
      <h3 className="mt-4 text-sm font-semibold">Ready-to-estimate blockers ({blockers.length})</h3>
      {blockers.length ? (
        <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-slate-700">
          {blockers.map((b) => <li key={b.item_id}><span className="font-medium">{b.label}</span> — {b.reason}</li>)}
        </ul>
      ) : (
        <p className="mt-1 text-sm text-emerald-800">No blockers: every required non-design item is client-confirmed and reviewed.</p>
      )}
    </section>
  );
}
