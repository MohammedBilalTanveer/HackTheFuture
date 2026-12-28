import { useId, useState } from "react";

import { ITEM_LABEL } from "../../lib/format";
import type { ClientDocument, Finding } from "../../types/api";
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

  function save() {
    if (!draft.trim()) return;
    if (isMissing) actions.onAddNote(f.item_id, draft);
    else actions.onEdit(f.id, draft);
    setEditing(false);
  }

  return (
    <li className={`rounded-lg border bg-white p-3 transition-shadow motion-reduce:transition-none ${
      selected ? "border-navy-900 shadow-md" : "border-slate-200"}`}>
      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge status={f.status} />
        <span className="text-xs font-medium text-slate-600">{ITEM_LABEL[f.item_id] ?? f.item_id}</span>
        {f.source_type === "user" && (
          <span className="rounded-full bg-sky-50 px-2 py-0.5 text-xs font-semibold text-sky-800 ring-1 ring-sky-600/30">from you</span>
        )}
        {!isMissing && <span className="ml-auto text-xs text-slate-500">{REVIEW_LABEL[f.review_state]}</span>}
      </div>
      {editing ? (
        <div className="mt-2 space-y-2">
          <label htmlFor={inputId} className="text-sm font-medium">
            {isMissing ? "Add what you know (kept separate from the client's words)" : "Edit statement"}
          </label>
          <textarea id={inputId} className="input" rows={2} value={draft} maxLength={500}
            onChange={(e) => setDraft(e.target.value)} />
          <div className="flex gap-2">
            <button type="button" className="btn-primary" onClick={save} disabled={disabled || !draft.trim()}>Save</button>
            <button type="button" className="btn-secondary" onClick={() => { setEditing(false); setDraft(f.text); }}>Cancel</button>
          </div>
        </div>
      ) : (
        <p className={`mt-2 font-medium ${f.review_state === "rejected" ? "text-slate-500 line-through" : ""}`}>{f.text}</p>
      )}
      {f.source_quote && (
        <button type="button" onClick={() => actions.onSelect(f.id)} aria-pressed={selected}
          className="mt-2 block w-full rounded-md border-l-4 border-teal-600 bg-slate-50 px-3 py-1.5 text-left text-sm italic text-slate-800 hover:bg-teal-50">
          <span className="sr-only">Show source phrase in original: </span>“{f.source_quote}”
          {source && <span className="not-italic text-xs text-slate-500"> — {source}</span>}
          {!f.evidence_verified && <span className="ml-1 not-italic text-xs font-semibold text-rose-700">(not found in text)</span>}
        </button>
      )}
      <p className="mt-2 text-sm text-slate-600">{f.reason}{f.note ? ` ${f.note}` : ""}</p>
      {f.vague_terms.length > 0 && (
        <p className="mt-1 text-xs text-amber-900">Vague: {f.vague_terms.map((t) => `“${t}”`).join(", ")}</p>
      )}
      {!editing && (
        <div className="mt-3 flex flex-wrap gap-2">
          {isMissing ? (
            <button type="button" className="btn-secondary" disabled={disabled} onClick={() => { setDraft(""); setEditing(true); }}>
              Add detail from you
            </button>
          ) : f.review_state === "rejected" ? (
            <button type="button" className="btn-secondary" disabled={disabled} onClick={() => actions.onRestore(f.id)}>Restore</button>
          ) : (
            <>
              {f.review_state !== "accepted" && (
                <button type="button" className="btn-secondary" disabled={disabled} onClick={() => actions.onAccept(f.id)}>Accept</button>
              )}
              <button type="button" className="btn-secondary" disabled={disabled} onClick={() => setEditing(true)}>Edit</button>
              <button type="button" className="btn-secondary" disabled={disabled} onClick={() => actions.onReject(f.id)}>Reject</button>
            </>
          )}
        </div>
      )}
    </li>
  );
}
