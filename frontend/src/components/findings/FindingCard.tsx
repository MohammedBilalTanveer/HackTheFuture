import { useEffect, useId, useRef, useState } from "react";

import { ITEM_LABEL } from "../../lib/format";
import type { ClientDocument, Finding } from "../../types/api";
import { Icon } from "../../design-system/Icon";
import { StatusBadge } from "../common/StatusBadge";

export interface FindingActions {
  onSelect: (id: string) => void;
  onAccept: (id: string) => void;
  onReject: (id: string) => void;
  onRestore: (id: string) => void;
  onEdit: (id: string, text: string) => void;
  onAddNote: (itemId: string, text: string) => void;
}

const REVIEW_LABEL = { unreviewed: "Not reviewed", accepted: "Accepted", edited: "Edited by you", rejected: "Rejected" };

export function FindingCard({ finding: f, selected, replies, disabled, actions }: {
  finding: Finding;
  selected: boolean;
  replies: ClientDocument[];
  disabled: boolean;
  actions: FindingActions;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(f.text);
  const inputId = useId();
  const source = f.document_id === "original" ? null : replies.find((r) => r.id === f.document_id)?.label;
  const isMissing = f.status === "missing";
  const cardRef = useRef<HTMLLIElement | null>(null);
  const refocus = useRef(false);

  /*
   * Keep the keyboard position. While an update runs the actions are aria-disabled (not
   * disabled, which would drop focus to <body>), and when it finishes focus returns to this
   * card's first action — even if the button that was pressed (e.g. Accept) is gone.
   */
  const act = (fn: () => void) => () => {
    if (disabled) return;
    refocus.current = true;
    fn();
  };
  useEffect(() => {
    if (!refocus.current || disabled) return;
    refocus.current = false;
    const target = cardRef.current?.querySelector<HTMLElement>("[data-action]") ?? cardRef.current;
    target?.focus({ preventScroll: true });
  }, [disabled, f.review_state, editing]);

  // Selecting a highlight in the original text brings its card into view in the review panel.
  // Only where the two panels scroll separately (1024 px+); on one shared page scroll it would
  // undo OriginalText scrolling the highlight into view.
  useEffect(() => {
    if (!selected || !window.matchMedia?.("(min-width: 64rem)").matches) return;
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    cardRef.current?.scrollIntoView?.({ block: "nearest", behavior: reduce ? "auto" : "smooth" });
  }, [selected]);

  function save() {
    if (!draft.trim()) return;
    if (isMissing) actions.onAddNote(f.item_id, draft);
    else actions.onEdit(f.id, draft);
    setEditing(false);
  }

  return (
    <li ref={cardRef} tabIndex={-1} className={`scroll-my-20 rounded-xl border bg-white px-4 py-3.5 transition-shadow motion-reduce:transition-none ${
      selected ? "card-selected" : "border-slate-200 hover:shadow-[var(--shadow-soft)]"}`}>
      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge status={f.status} />
        <span className="text-xs font-medium text-ink-600">{ITEM_LABEL[f.item_id] ?? f.item_id}</span>
        {f.source_type === "user" && (
          <span className="rounded-full bg-sky-50 px-2 py-0.5 text-xs font-semibold text-sky-800 ring-1 ring-sky-600/30">from you</span>
        )}
        {!isMissing && (
          <span className={`ml-auto inline-flex items-center gap-1 text-xs ${f.review_state === "accepted" ? "font-semibold text-emerald-800" : "text-ink-600"}`}>
            {f.review_state === "accepted" && <Icon name="check" className="h-3.5 w-3.5" />}
            {REVIEW_LABEL[f.review_state]}
          </span>
        )}
      </div>
      {editing ? (
        <div className="mt-2 space-y-2">
          <label htmlFor={inputId} className="text-sm font-medium">
            {isMissing ? "Add what you know (kept separate from the client's words)" : "Edit statement"}
          </label>
          <textarea id={inputId} className="input" rows={2} value={draft} maxLength={500}
            onChange={(e) => setDraft(e.target.value)} />
          <div className="flex gap-2">
            <button type="button" className="btn-primary" onClick={() => { refocus.current = true; save(); }} disabled={disabled || !draft.trim()}>Save</button>
            <button type="button" className="btn-secondary" onClick={() => { setEditing(false); setDraft(f.text); }}>Cancel</button>
          </div>
        </div>
      ) : (
        <p className={`mt-2 font-medium ${f.review_state === "rejected" ? "text-slate-500 line-through" : ""}`}>{f.text}</p>
      )}
      {f.source_quote && (
        <button type="button" onClick={() => actions.onSelect(f.id)} aria-pressed={selected}
          className="mt-2 block w-full rounded-md border-l-4 border-brand-600 bg-lavender-50/70 px-3 py-1.5 text-left text-sm text-ink-800 italic hover:bg-lavender-100">
          <span className="sr-only">Show source phrase in original: </span>“{f.source_quote}”
          {source && <span className="text-xs text-ink-600 not-italic"> — {source}</span>}
          {f.evidence_verified
            ? <span className="ml-1 inline-flex items-center gap-0.5 text-xs font-semibold text-emerald-800 not-italic"><Icon name="shield" className="h-3 w-3" />verified</span>
            : <span className="ml-1 text-xs font-semibold text-rose-700 not-italic">(not found in text)</span>}
        </button>
      )}
      <div className="mt-2 flex flex-wrap items-end justify-between gap-x-4 gap-y-2">
        <div className="min-w-0 flex-1 basis-60">
          <p className="text-sm text-ink-600">{f.reason}{f.note ? ` ${f.note}` : ""}</p>
          {f.vague_terms.length > 0 && (
            <p className="mt-1 text-xs text-amber-900">Vague: {f.vague_terms.map((t) => `“${t}”`).join(", ")}</p>
          )}
        </div>
      {!editing && (
        <div className="flex flex-wrap gap-1.5">
          {isMissing ? (
            <button type="button" data-action className="btn-secondary" aria-disabled={disabled || undefined} onClick={act(() => { setDraft(""); setEditing(true); })}>
              Add detail from you
            </button>
          ) : f.review_state === "rejected" ? (
            <button type="button" data-action className="btn-secondary" aria-disabled={disabled || undefined} onClick={act(() => actions.onRestore(f.id))}>Restore</button>
          ) : (
            <>
              {f.review_state !== "accepted" && (
                <button type="button" data-action className="btn-accept" aria-disabled={disabled || undefined} onClick={act(() => actions.onAccept(f.id))}>
                  <Icon name="check" className="h-3.5 w-3.5" />Accept
                </button>
              )}
              <button type="button" data-action className="btn-secondary" aria-disabled={disabled || undefined} onClick={act(() => setEditing(true))}>Edit</button>
              <button type="button" data-action className="btn-quiet-danger" aria-disabled={disabled || undefined} onClick={act(() => actions.onReject(f.id))}>Reject</button>
            </>
          )}
        </div>
      )}
      </div>
    </li>
  );
}
