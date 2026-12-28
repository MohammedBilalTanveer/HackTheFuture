import { useState } from "react";

import { ITEM_LABEL } from "../../lib/format";
import type { Span } from "../../types/api";

/** Original text no finding covers. The user assigns it to an item or dismisses it. */
export function UnclassifiedList({ spans, disabled, onAssign, onDismiss }: {
  spans: Span[];
  disabled: boolean;
  onAssign: (spanId: string, itemId: string) => void;
  onDismiss: (spanId: string) => void;
}) {
  const [choice, setChoice] = useState<Record<string, string>>({});
  if (!spans.length) return null;
  return (
    <section aria-labelledby="unclassified-heading">
      <h3 id="unclassified-heading" className="font-semibold">Not yet classified ({spans.length})</h3>
      <p className="mb-2 text-sm text-slate-600">
        Client text that no finding covers. Nothing is dropped silently — assign it to a checklist
        item (it will be marked “from you”) or dismiss it.
      </p>
      <ul className="space-y-2">
        {spans.map((s) => {
          const selectId = `assign-${s.id}`;
          const item = choice[s.id] ?? "";
          return (
            <li key={s.id} className="rounded-lg border border-dashed border-slate-300 bg-white p-3">
              <p className="text-sm italic text-slate-800">“{s.text}”</p>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <label htmlFor={selectId} className="text-sm">Assign to</label>
                <select id={selectId} className="input w-auto" value={item}
                  onChange={(e) => setChoice({ ...choice, [s.id]: e.target.value })}>
                  <option value="">Choose an item…</option>
                  {Object.entries(ITEM_LABEL).map(([id, label]) => (
                    <option key={id} value={id}>{label}</option>
                  ))}
                </select>
                <button type="button" className="btn-secondary" disabled={disabled || !item} onClick={() => onAssign(s.id, item)}>
                  Assign
                </button>
                <button type="button" className="btn-ghost" disabled={disabled} onClick={() => onDismiss(s.id)}>
                  Dismiss
                </button>
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
