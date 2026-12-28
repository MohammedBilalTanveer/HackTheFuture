/** Plain-text renderers for the copy actions, plus shared display labels. */

import type { ChangeLabel, ChecklistEntry, FieldId, Question, Status } from "../types/api";

export const MAX_CHARS = 3000;

export const STATUS_LABEL: Record<Status, string> = {
  confirmed: "Confirmed",
  unclear: "Unclear",
  missing: "Missing",
  exclusion: "Exclusion",
  needs_review: "Needs review",
};

export const STATUS_ORDER: Status[] = ["needs_review", "confirmed", "unclear", "exclusion", "missing"];

export const FIELD_LABEL: Record<FieldId, string> = {
  deliverables: "Deliverables",
  features: "Features",
  design: "Design & constraints",
  timeline: "Timeline",
  responsibilities: "Responsibilities",
  acceptance: "Acceptance",
};

export const ITEM_LABEL: Record<string, string> = {
  "deliverables.product": "What is being built",
  "deliverables.audience": "Who it is for",
  "features.core": "Core features",
  "features.pages": "Pages or screens",
  "features.later": "Optional or later items",
  "design.style": "Visual style or reference",
  "design.constraints": "Stated limits and exclusions",
  "timeline.deadline": "Launch date or deadline",
  "responsibilities.content": "Who supplies page text",
  "responsibilities.media": "Who supplies images and logo",
  "responsibilities.data": "Who supplies prices or data",
  "acceptance.criteria": "Completion criteria",
};

export function checklistText(entries: ChecklistEntry[]): string {
  const group = (kind: ChecklistEntry["kind"]) => entries.filter((e) => e.kind === kind);
  const lines = ["DELIVERABLES CHECKLIST (draft)", "", "Tasks"];
  const tasks = group("task");
  lines.push(...(tasks.length ? tasks.map((e) => `[ ] ${e.text}`) : ["(none confirmed yet)"]));
  lines.push("", "Constraints and exclusions");
  const constraints = group("constraint");
  lines.push(...(constraints.length ? constraints.map((e) => `- ${e.text}`) : ["- None stated"]));
  lines.push("", "Pending decisions (not tasks)");
  const pending = group("pending");
  lines.push(...(pending.length ? pending.map((e) => `- ${e.text}`) : ["- None"]));
  return lines.join("\n") + "\n";
}

export function questionsText(questions: Question[]): string {
  if (!questions.length) return "No open questions.\n";
  return questions.map((q, i) => `${i + 1}. ${q.text}`).join("\n") + "\n";
}

export const CHANGE_LABEL: Record<ChangeLabel, string> = {
  unchanged: "Unchanged",
  added: "Added",
  modified: "Modified",
  explicit_exclusion: "Explicit exclusion",
  explicit_removal: "Explicit removal",
  omitted: "Omitted (kept)",
  possible_conflict: "Possible conflict",
  ambiguous_mapping: "Ambiguous mapping",
};

/** Server timestamps are naive UTC; show them in the reader's locale. */
export const when = (iso: string) => new Date(`${iso}${iso.endsWith("Z") ? "" : "Z"}`).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
