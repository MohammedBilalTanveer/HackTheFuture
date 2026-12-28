/** Pure state transitions for review actions. The server recalculates everything after. */

import type { FieldId, Finding, Span, WorkspaceState } from "../types/api";

type Patch = Partial<Pick<Finding, "review_state" | "text">>;

function patchFinding(state: WorkspaceState, id: string, patch: Patch): WorkspaceState {
  return {
    ...state,
    findings: state.findings.map((f) => (f.id === id ? { ...f, ...patch } : f)),
  };
}

export const accept = (s: WorkspaceState, id: string) =>
  patchFinding(s, id, { review_state: "accepted" });

export const reject = (s: WorkspaceState, id: string) =>
  patchFinding(s, id, { review_state: "rejected" });

export const restore = (s: WorkspaceState, id: string) =>
  patchFinding(s, id, { review_state: "unreviewed" });

export const edit = (s: WorkspaceState, id: string, text: string) =>
  patchFinding(s, id, { review_state: "edited", text: text.trim().slice(0, 500) });

/** Accept every verified, unreviewed Confirmed or Exclusion finding in one step. */
export function acceptAllVerified(s: WorkspaceState): WorkspaceState {
  return {
    ...s,
    findings: s.findings.map((f) =>
      f.review_state === "unreviewed" &&
      f.evidence_verified &&
      f.source_type === "client" &&
      (f.status === "confirmed" || f.status === "exclusion")
        ? { ...f, review_state: "accepted" }
        : f,
    ),
  };
}

function userFinding(itemId: string, text: string, extra: Partial<Finding>): Finding {
  return {
    id: `user-${itemId}-${Date.now().toString(36)}`,
    field_id: itemId.split(".")[0] as FieldId,
    item_id: itemId,
    text: text.trim().slice(0, 500),
    status: "unclear",
    source_type: "user",
    document_id: "original",
    source_quote: null,
    start_offset: null,
    end_offset: null,
    evidence_verified: false,
    review_state: "accepted",
    reason: "Added by you; confirm with the client.",
    vague_terms: [],
    polarity: "included",
    modality: "asserted",
    conflict_group: null,
    pre_conflict_status: null,
    note: null,
    ...extra,
  };
}

/** Assign a Not-yet-classified span to a checklist item. It stays labelled "from you". */
export function assignSpan(s: WorkspaceState, span: Span, itemId: string): WorkspaceState {
  const f = userFinding(itemId, span.text, {
    source_quote: span.text,
    start_offset: span.start_offset,
    end_offset: span.end_offset,
    evidence_verified: true,
    reason: "Client text assigned to this item by you; confirm the meaning with the client.",
  });
  return { ...s, findings: [...s.findings, f] };
}

export const addNote = (s: WorkspaceState, itemId: string, text: string): WorkspaceState => ({
  ...s,
  findings: [...s.findings, userFinding(itemId, text, {})],
});

export const dismissSpan = (s: WorkspaceState, spanId: string): WorkspaceState => ({
  ...s,
  dismissed_span_ids: [...s.dismissed_span_ids, spanId],
});

export function setNotApplicable(
  s: WorkspaceState,
  field: FieldId,
  reason: string | null,
): WorkspaceState {
  const na = { ...s.na_fields };
  if (reason) na[field] = reason.slice(0, 200);
  else delete na[field];
  return { ...s, na_fields: na };
}

export function toggleAnswered(s: WorkspaceState, questionId: string): WorkspaceState {
  const has = s.answered_question_ids.includes(questionId);
  return {
    ...s,
    answered_question_ids: has
      ? s.answered_question_ids.filter((q) => q !== questionId)
      : [...s.answered_question_ids, questionId],
  };
}
