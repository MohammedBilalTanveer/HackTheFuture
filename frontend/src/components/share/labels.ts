import type { AnalysisResponse } from "../../types/api";
import type { ResponseInfo } from "../../types/collab";

export const CLIENT_STATUS = {
  clarification_provided: { label: "Clarification provided", tone: "blue" },
  change_proposed: { label: "Change proposed", tone: "amber" },
  accepted: { label: "Accepted by client", tone: "green" },
  needs_discussion: { label: "Needs discussion", tone: "violet" },
} as const;

export function targetText(r: ResponseInfo, result: AnalysisResponse): string | null {
  if (!r.target_id) return null;
  const q = [...result.questions, ...result.answered_questions].find((x) => x.id === r.target_id);
  if (q) return q.text;
  return result.findings.find((f) => f.id === r.target_id)?.text ?? "An item from an earlier version";
}
