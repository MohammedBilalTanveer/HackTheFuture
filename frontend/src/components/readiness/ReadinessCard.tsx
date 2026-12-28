import { useState } from "react";

import { Icon } from "../../design-system/Icon";
import { Pill } from "../../design-system/primitives";
import { Meter, ProgressRing } from "../../design-system/ProgressRing";
import type { EstimateBlocker, FieldId, FieldReadiness, Readiness, RiskIndicator } from "../../types/api";

const STATE: Record<FieldReadiness["state"], { label: string; tone: "green" | "amber" | "slate"; icon: "check" | "info" | "x" }> = {
  explicit: { label: "Explicit", tone: "green", icon: "check" },
  partial: { label: "Partial", tone: "amber", icon: "info" },
  not_stated: { label: "Not stated", tone: "slate", icon: "x" },
  not_applicable: { label: "N/A", tone: "slate", icon: "x" },
};
const RISK_TONE = { high: "red", medium: "amber", low: "slate" } as const;

function NaControl({ field, disabled, onSet }: {
  field: FieldReadiness;
  disabled: boolean;
  onSet: (field: FieldId, reason: string | null) => void;
}) {
  const [reason, setReason] = useState("");
  if (field.na_reason) {
    return (
      <button type="button" className="btn-ghost mt-2 text-xs" disabled={disabled} onClick={() => onSet(field.field_id, null)}>
        Count this field again
      </button>
    );
  }
  const id = `na-${field.field_id}`;
  return (
    <form className="mt-2 flex flex-wrap items-center gap-2"
      onSubmit={(e) => { e.preventDefault(); if (reason.trim()) onSet(field.field_id, reason.trim()); }}>
      <label htmlFor={id} className="text-xs text-ink-600">Not applicable because</label>
      <input id={id} className="input w-48 py-1 text-xs" value={reason} maxLength={200} onChange={(e) => setReason(e.target.value)} />
      <button type="submit" className="btn-ghost text-xs" disabled={disabled || !reason.trim()}>Mark N/A</button>
    </form>
  );
}

function FieldRow({ f, disabled, onSetNa }: {
  f: FieldReadiness;
  disabled: boolean;
  onSetNa: (field: FieldId, reason: string | null) => void;
}) {
  const s = STATE[f.state];
  const required = f.items.filter((i) => i.required && i.state !== "not_applicable");
  const settled = required.filter((i) => i.state === "settled").length;
  const pct = required.length ? (settled / required.length) * 100 : 100;
  return (
    <li>
      <details className="group rounded-lg border border-slate-200 bg-white">
        <summary className="flex cursor-pointer list-none flex-col gap-2 p-3 [&::-webkit-details-marker]:hidden">
          <span className="flex flex-wrap items-center gap-2 text-sm">
            <Icon name="chevron" className="h-4 w-4 text-ink-500 transition-transform group-open:rotate-90 motion-reduce:transition-none" />
            <span className="font-medium">{f.label}</span>
            <span className="text-xs text-ink-600">{settled}/{required.length} required settled</span>
            <span className="ml-auto"><Pill tone={s.tone} icon={s.icon}>{s.label}</Pill></span>
          </span>
          <Meter value={pct} label={`${f.label}: ${settled} of ${required.length} required items settled`}
            tone={f.state === "explicit" ? "brand" : f.state === "partial" ? "amber" : "slate"} />
        </summary>
        <div className="border-t border-slate-100 px-3 pt-2 pb-3">
          <p className="text-sm text-ink-700">{f.reason}</p>
          <ul className="mt-2 space-y-1 text-sm">
            {f.items.map((i) => (
              <li key={i.item_id} className="flex gap-2">
                <Icon name={i.state === "settled" ? "check" : i.state === "missing" ? "x" : "info"}
                  className={`mt-0.5 h-4 w-4 ${i.state === "settled" ? "text-emerald-700" : "text-ink-500"}`} />
                <span><span className="font-medium">{i.label}</span>{i.required ? "" : " (optional)"} — <span className="text-ink-600">{i.reason}</span></span>
              </li>
            ))}
          </ul>
          {f.na_allowed && <NaControl field={f} disabled={disabled} onSet={onSetNa} />}
        </div>
      </details>
    </li>
  );
}

/** Decision Readiness Map: completeness score, field-level progress, blockers and risk signals. */
export function ReadinessCard({ readiness, blockers, risks, disabled, onSetNa }: {
  readiness: Readiness;
  blockers: EstimateBlocker[];
  risks: RiskIndicator[];
  disabled: boolean;
  onSetNa: (field: FieldId, reason: string | null) => void;
}) {
  const score = readiness.score;
  const scoreText = readiness.scoreable && score !== null ? `${Math.round(score)}%` : "Not scoreable";
  const na = readiness.fields.length - readiness.applicable;
  const parts = [
    ["Explicit", readiness.explicit, "bg-emerald-600"],
    ["Partial", readiness.partial, "bg-amber-500"],
    ["Not stated", readiness.not_stated, "bg-slate-300"],
  ] as const;
  return (
    <section aria-labelledby="readiness-heading" className="space-y-5">
      <div className="flex flex-wrap items-center gap-5">
        <ProgressRing value={score} label={`Decision readiness ${scoreText}`}>
          <span className="text-xl font-semibold tabular-nums">{scoreText === "Not scoreable" ? "—" : scoreText}</span>
        </ProgressRing>
        <div className="min-w-0 flex-1 space-y-2">
          <h3 id="readiness-heading" className="text-lg font-semibold">Decision readiness</h3>
          <p className="text-sm text-ink-700" id="readiness-note">
            A <strong>completeness</strong> measure — how many brief fields the client has settled. It is not AI
            confidence or a judgement of project quality. Score = (Explicit + 0.5 × Partial) ÷ applicable fields.
          </p>
          <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-navy-100" aria-hidden="true">
            {parts.map(([label, n, cls]) => n > 0 && (
              <div key={label} className={cls} style={{ width: `${(n / Math.max(1, readiness.applicable)) * 100}%` }} />
            ))}
          </div>
          <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-ink-700" aria-label="Field breakdown">
            {parts.map(([label, n, cls]) => (
              <li key={label} className="flex items-center gap-1.5">
                <span className={`h-2.5 w-2.5 rounded-sm ${cls}`} aria-hidden="true" /> {label} <strong>{n}</strong>
              </li>
            ))}
            {na > 0 && <li>Not applicable <strong>{na}</strong></li>}
          </ul>
        </div>
      </div>
      <p className="text-xs text-ink-600">{readiness.note}</p>

      <div>
        <h4 className="section-title">Fields — open each to see why it is incomplete</h4>
        <ul className="mt-2 space-y-2">
          {readiness.fields.map((f) => <FieldRow key={f.field_id} f={f} disabled={disabled} onSetNa={onSetNa} />)}
        </ul>
      </div>

      <div>
        <h4 className="section-title">Ready-to-estimate blockers ({blockers.length})</h4>
        {blockers.length ? (
          <ul className="mt-2 space-y-1.5 text-sm">
            {blockers.map((b) => (
              <li key={b.item_id} className="flex gap-2">
                <Icon name="lock" className="mt-0.5 h-4 w-4 text-amber-800" />
                <span><span className="font-medium">{b.label}</span> — <span className="text-ink-600">{b.reason}</span></span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-2 text-sm text-emerald-800">No blockers: every required non-design item is client-confirmed and reviewed.</p>
        )}
      </div>

      <div>
        <h4 className="section-title">Risk signals ({risks.length})</h4>
        <p className="mt-1 text-xs text-ink-600">Rule-based indicators from the findings — not statistical predictions.</p>
        {risks.length ? (
          <ul className="mt-2 space-y-2">
            {risks.map((r) => (
              <li key={r.id} className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
                <span className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{r.label}</span>
                  <Pill tone={RISK_TONE[r.level]} icon="alert">{r.level} attention</Pill>
                </span>
                <span className="mt-1 block text-ink-600">{r.explanation}</span>
              </li>
            ))}
          </ul>
        ) : <p className="mt-2 text-sm text-emerald-800">No risk signals right now.</p>}
      </div>
    </section>
  );
}
