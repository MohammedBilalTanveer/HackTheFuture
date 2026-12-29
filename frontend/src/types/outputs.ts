/** Derived outputs of an analysis: readiness, questions, checklist, brief, spans (mirror
 * backend app/schemas/outputs.py). */

import type { FieldId } from "./api";

export interface ItemReadiness {
  item_id: string;
  label: string;
  required: boolean;
  state: "settled" | "open" | "missing" | "not_applicable";
  reason: string;
}

export interface FieldReadiness {
  field_id: FieldId;
  label: string;
  state: "explicit" | "partial" | "not_stated" | "not_applicable";
  points: number | null;
  reason: string;
  items: ItemReadiness[];
  na_allowed: boolean;
  na_reason: string | null;
}

export interface Readiness {
  score: number | null;
  scoreable: boolean;
  explicit: number;
  partial: number;
  not_stated: number;
  applicable: number;
  fields: FieldReadiness[];
  note: string;
}

export interface EstimateBlocker {
  item_id: string;
  field_id: FieldId;
  label: string;
  reason: string;
}

export interface Question {
  id: string;
  text: string;
  field_id: FieldId;
  item_ids: string[];
  kind: "missing" | "unclear" | "conflict";
  priority: number;
  /** Deterministic impact score (see Decision Ripple); 0 when nothing downstream is affected. */
  impact_score: number;
  reasons: string[];
}

export interface ChecklistEntry {
  id: string;
  kind: "task" | "constraint" | "pending";
  text: string;
  item_id: string;
  source_type: "client" | "user" | null;
}

export interface Brief {
  sections: { id: string; title: string; lines: string[] }[];
  text: string;
}

export interface Span {
  id: string;
  start_offset: number;
  end_offset: number;
  text: string;
}

export interface VagueFlag {
  term: string;
  category: string;
  start_offset: number;
  end_offset: number;
}

export interface Notice {
  code: "profile_mobile" | "profile_shop" | "language";
  title: string;
  message: string;
}
