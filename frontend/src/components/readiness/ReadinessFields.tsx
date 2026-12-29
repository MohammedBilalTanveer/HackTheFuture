import { useState } from "react";

import { Icon } from "../../design-system/Icon";
import { Pill } from "../../design-system/primitives";
import { Meter } from "../../design-system/ProgressRing";
import type { FieldId, FieldReadiness } from "../../types/api";

const STATE: Record<FieldReadiness["state"], { label: string; tone: "green" | "amber" | "slate"; icon: "check" | "info" | "x" }> = {
  explicit: { label: "Explicit", tone: "green", icon: "check" },
  partial: { label: "Partial", tone: "amber", icon: "info" },
  not_stated: { label: "Not stated", tone: "slate", icon: "x" },
  not_applicable: { label: "N/A", tone: "slate", icon: "x" },
};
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

/** One checklist field: its state, items, reasons and the optional Not applicable control. */
export function FieldRow({ f, disabled, onSetNa }: {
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
