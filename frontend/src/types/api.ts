/** Typed mirror of the FastAPI /api/v1 contracts (backend/app/schemas). */

import type { ProfileInfo, RiskIndicator, Ripple } from "./intel";
import type {
  Brief,
  ChecklistEntry,
  EstimateBlocker,
  Notice,
  Question,
  Readiness,
  Span,
  VagueFlag,
} from "./outputs";

export type * from "./intel";
export type * from "./outputs";

export type ProviderName = "gemini" | "openai";
export type AnalysisProvider = ProviderName | "sample";
export type FieldId =
  | "deliverables"
  | "features"
  | "design"
  | "timeline"
  | "responsibilities"
  | "acceptance";
export type Status = "confirmed" | "unclear" | "missing" | "exclusion" | "needs_review";
export type ReviewState = "unreviewed" | "accepted" | "edited" | "rejected";

export interface Finding {
  id: string;
  field_id: FieldId;
  item_id: string;
  text: string;
  status: Status;
  source_type: "client" | "user";
  document_id: string;
  source_quote: string | null;
  start_offset: number | null;
  end_offset: number | null;
  evidence_verified: boolean;
  review_state: ReviewState;
  reason: string;
  vague_terms: string[];
  polarity: "included" | "excluded" | "unknown";
  modality: "asserted" | "conditional" | "vague";
  conflict_group: string | null;
  pre_conflict_status: Status | null;
  note: string | null;
  /** Opaque server signature over the finding's evidence. Sent back unchanged; never edited. */
  provenance?: string | null;
}

export interface ClientDocument {
  id: string;
  label: string;
  text: string;
}

export interface WorkspaceState {
  original_text: string;
  replies: ClientDocument[];
  findings: Finding[];
  dismissed_span_ids: string[];
  na_fields: Partial<Record<FieldId, string>>;
  answered_question_ids: string[];
  provider: string | null;
  mode: "live" | "sample";
  profile_id: string;
}

export interface AnalysisResponse {
  request_id: string;
  mode: "live" | "sample";
  provider: string | null;
  original_text: string;
  state: WorkspaceState;
  findings: Finding[];
  not_yet_classified: Span[];
  vague_flags: VagueFlag[];
  checklist: ChecklistEntry[];
  brief: Brief;
  questions: Question[];
  answered_questions: Question[];
  readiness: Readiness;
  estimate_blockers: EstimateBlocker[];
  rejected_candidates: number;
  /** Plain warnings about what the rules cannot check (older responses may omit it). */
  notices?: Notice[];
  ripple: Ripple;
  risks: RiskIndicator[];
  profile: ProfileInfo;
}

export type ChangeLabel =
  | "unchanged"
  | "added"
  | "modified"
  | "explicit_exclusion"
  | "explicit_removal"
  | "omitted"
  | "possible_conflict"
  | "ambiguous_mapping";

export interface ChangeProposal {
  id: string;
  label: ChangeLabel;
  item_id: string;
  summary: string;
  actionable: boolean;
  new_finding: Finding | null;
  old_finding_ids: string[];
  old_quotes: string[];
  alternatives: string[];
}

export interface CompareResponse {
  request_id: string;
  reply: ClientDocument;
  proposals: ChangeProposal[];
  unverified_count: number;
}

export interface ProviderInfo {
  name: ProviderName;
  label: string;
  configured: boolean;
  model: string | null;
}

export interface ProvidersResponse {
  providers: ProviderInfo[];
  default: ProviderName | null;
  sample_available: boolean;
  sample_request: string;
  sample_reply: string;
}

export interface ApiErrorBody {
  error: { code: string; message: string; request_id: string };
}
