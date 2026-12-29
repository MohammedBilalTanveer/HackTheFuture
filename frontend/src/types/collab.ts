/** Client collaboration contracts (mirror backend app/schemas/collab.py). */

import type { AnalysisResponse } from "./api";
import type { VersionSummary } from "./intel";

export type ResponseKind = "answer" | "comment" | "scope_decision" | "additional";
export type ScopeDecision = "accept" | "request_change" | "needs_discussion";
export type ResponseStatus = "clarification_provided" | "change_proposed" | "accepted" | "needs_discussion";
export type OwnerStatus = "accepted" | "rejected" | "needs_discussion";

export interface VersionInfo {
  number: number;
  label: string;
  author: string;
  created_at: string;
  summary: VersionSummary;
}

export interface InvitationInfo {
  id: string;
  label: string;
  created_at: string;
  expires_at: string;
  revoked_at: string | null;
  last_used_at: string | null;
  status: "active" | "expired" | "revoked" | "locked";
  has_passcode: boolean;
}

export interface ResponseInfo {
  id: string;
  invitation_id: string;
  version_number: number;
  kind: ResponseKind;
  target_id: string | null;
  decision: ScopeDecision | null;
  body: string;
  status: ResponseStatus;
  owner_status: OwnerStatus | null;
  created_at: string;
  resolved_at: string | null;
}

export interface AuditInfo {
  at: string;
  actor: string;
  action: string;
  detail: Record<string, string | number | null>;
}

export interface WorkspaceCreated {
  workspace_id: string;
  owner_token: string;
  version: number;
  expires_at: string;
}

export interface OwnerWorkspace {
  workspace_id: string;
  title: string;
  created_at: string;
  expires_at: string;
  current_version: number;
  result: AnalysisResponse;
  versions: VersionInfo[];
  invitations: InvitationInfo[];
  responses: ResponseInfo[];
  audit: AuditInfo[];
}

export interface ClientRequirement {
  id: string;
  item_label: string;
  field_label: string;
  text: string;
  status: "confirmed" | "unclear" | "exclusion";
  quote: string | null;
}

export interface ClientView {
  title: string;
  version: number;
  updated_at: string;
  invitation_expires_at: string;
  brief_text: string;
  questions: { id: string; text: string }[];
  requirements: ClientRequirement[];
  still_to_decide: string[];
  deliverables: string[];
  constraints: string[];
  responses: ResponseInfo[];
}

export interface SubmitResponse {
  kind: ResponseKind;
  target_id: string | null;
  decision: ScopeDecision | null;
  body: string;
  /** The brief version the client was reading; an older one is refused (409). */
  version_number?: number;
}
