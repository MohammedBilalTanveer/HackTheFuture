/** Decision intelligence contracts (mirror backend app/schemas/intel.py, versions.py, collab.py). */

export type Resolution = "resolved" | "awaiting_review" | "needs_client_input" | "missing" | "not_applicable";
export type ImpactLevel = "high" | "medium" | "low" | "none";
export type ActivityStatus = "blocked" | "at_risk" | "clear";
export type ActivityCategory = "planning" | "design" | "build" | "content" | "quality" | "delivery";
export type EdgeType = "blocks" | "may_delay" | "requires_clarification" | "potentially_affects" | "informational";
export type Severity = "high" | "medium" | "low";

export interface RippleDecision {
  item_id: string;
  field_id: string;
  label: string;
  required: boolean;
  resolution: Resolution;
  reason: string;
  impact_score: number;
  impact_level: ImpactLevel;
  factors: string[];
  blocks_estimate: boolean;
  evidence: string[];
  affected_activity_ids: string[];
  question_id: string | null;
}

export interface RippleActivity {
  id: string;
  label: string;
  category: ActivityCategory;
  status: ActivityStatus;
  driver_item_ids: string[];
}

export interface RippleEdge {
  id: string;
  source: string;
  target: string;
  type: EdgeType;
  severity: Severity;
  rationale: string;
  active: boolean;
}

export interface Ripple {
  version: string;
  profile_id: string;
  summary: {
    open_decisions: number;
    resolved_decisions: number;
    high_impact_decisions: number;
    affected_activities: number;
    blocked_activities: number;
    active_edges: number;
    headline: string;
  };
  decisions: RippleDecision[];
  activities: RippleActivity[];
  edges: RippleEdge[];
  note: string;
}

export interface RiskIndicator {
  id: string;
  label: string;
  level: Severity;
  explanation: string;
  item_ids: string[];
}

export interface ProfileInfo {
  id: string;
  label: string;
  description: string;
  checklist_version: string;
  ripple_version: string;
}

export interface VersionSummary {
  readiness: number | null;
  findings: number;
  confirmed: number;
  open_decisions: number;
  blockers: number;
  open_questions: number;
}

export interface FindingChange {
  id: string;
  item_id: string;
  text: string;
  status: string;
  previous_status: string | null;
  previous_text: string | null;
}

export interface DecisionChange {
  item_id: string;
  label: string;
  before: Resolution;
  after: Resolution;
  before_reason: string;
  after_reason: string;
  activities: string[];
}

export interface VersionDiff {
  before: VersionSummary;
  after: VersionSummary;
  findings_added: FindingChange[];
  findings_removed: FindingChange[];
  findings_changed: FindingChange[];
  decisions_resolved: DecisionChange[];
  decisions_reopened: DecisionChange[];
  blockers_added: string[];
  blockers_cleared: string[];
  scope_added: string[];
  scope_removed: string[];
}
