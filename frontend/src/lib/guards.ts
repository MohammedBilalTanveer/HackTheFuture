/**
 * Shape checks for data the app reads back from storage or files. Saved data can come from an
 * older version of the app; anything that does not match is dropped rather than rendered.
 * The server still re-verifies every state it receives.
 */
import type { AnalysisResponse, WorkspaceState } from "../types/api";

export const isObject = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v);

export const isState = (v: unknown): v is WorkspaceState =>
  isObject(v) && typeof v.original_text === "string" && Array.isArray(v.findings);

const LISTS = ["findings", "not_yet_classified", "vague_flags", "checklist", "questions",
  "answered_questions", "estimate_blockers", "risks"] as const;
const RECORDS = ["brief", "readiness", "ripple", "profile"] as const;

/** Every part the workspace renders is present with the right kind. */
export function isAnalysisResponse(v: unknown): v is AnalysisResponse {
  return isObject(v) && typeof v.original_text === "string" && isState(v.state)
    && LISTS.every((k) => Array.isArray(v[k])) && RECORDS.every((k) => isObject(v[k]));
}
