/** Shared Decision Ripple presentation model: labels, filters and graph layout (2D and 3D). */

import type {
  ActivityCategory,
  EdgeType,
  Resolution,
  Ripple,
  RippleActivity,
  RippleDecision,
  RippleEdge,
  Severity,
} from "../../types/api";
import type { IconName } from "../../design-system/Icon";

export const RESOLUTION: Record<Resolution, { label: string; tone: "green" | "blue" | "amber" | "red" | "slate"; icon: IconName }> = {
  resolved: { label: "Resolved", tone: "green", icon: "check" },
  awaiting_review: { label: "Awaiting your review", tone: "blue", icon: "info" },
  needs_client_input: { label: "Needs client input", tone: "amber", icon: "question" },
  missing: { label: "Not stated", tone: "red", icon: "x" },
  not_applicable: { label: "Not applicable", tone: "slate", icon: "x" },
};

export const EDGE_LABEL: Record<EdgeType, string> = {
  blocks: "Blocks",
  may_delay: "May delay",
  requires_clarification: "Requires clarification",
  potentially_affects: "Potentially affects",
  informational: "Informational",
};

/** Line style per relationship, so type is never shown by colour alone. */
export const EDGE_STROKE: Record<EdgeType, { width: number; dash?: string }> = {
  blocks: { width: 2.6 },
  may_delay: { width: 2, dash: "7 4" },
  requires_clarification: { width: 2, dash: "2 4" },
  potentially_affects: { width: 1.4 },
  informational: { width: 1, dash: "1 5" },
};

export const SEVERITY_COLOR: Record<Severity, string> = { high: "#be123c", medium: "#b45309", low: "#64748b" };
export const SEVERITY_LABEL: Record<Severity, string> = { high: "High", medium: "Medium", low: "Low" };

export const CATEGORY_LABEL: Record<ActivityCategory, string> = {
  planning: "Planning",
  design: "Design",
  build: "Build",
  content: "Content",
  quality: "Quality",
  delivery: "Delivery",
};
export const CATEGORIES = Object.keys(CATEGORY_LABEL) as ActivityCategory[];

export const ACTIVITY_STATUS: Record<RippleActivity["status"], { label: string; color: string }> = {
  blocked: { label: "Blocked", color: "#be123c" },
  at_risk: { label: "At risk", color: "#b45309" },
  clear: { label: "Clear", color: "#0f766e" },
};

export type DecisionFilter = "all" | "blocking" | "high" | "client" | "resolved";
export const FILTERS: [DecisionFilter, string][] = [
  ["all", "All decisions"],
  ["blocking", "Blocking"],
  ["high", "High impact"],
  ["client", "Needs client input"],
  ["resolved", "Resolved"],
];

export const isOpen = (d: RippleDecision) =>
  d.resolution === "missing" || d.resolution === "needs_client_input" || d.resolution === "awaiting_review";

export function matchesFilter(d: RippleDecision, f: DecisionFilter, edges: RippleEdge[]): boolean {
  switch (f) {
    case "all":
      return true;
    case "blocking":
      return isOpen(d) && (d.blocks_estimate || edges.some((e) => e.source === d.item_id && e.active && e.type === "blocks"));
    case "high":
      return d.impact_level === "high";
    case "client":
      return d.resolution === "needs_client_input" || d.resolution === "missing";
    case "resolved":
      return d.resolution === "resolved";
  }
}

export interface View {
  decisions: RippleDecision[];
  activities: RippleActivity[];
  edges: RippleEdge[];
}

/** Apply the decision filter and activity category filter consistently for every view. */
export function filterRipple(r: Ripple, filter: DecisionFilter, category: ActivityCategory | "all"): View {
  const decisions = [...r.decisions]
    .filter((d) => matchesFilter(d, filter, r.edges))
    .sort((a, b) => b.impact_score - a.impact_score || a.label.localeCompare(b.label));
  const ids = new Set(decisions.map((d) => d.item_id));
  const activities = r.activities.filter((a) => category === "all" || a.category === category);
  const aids = new Set(activities.map((a) => a.id));
  const edges = r.edges.filter((e) => ids.has(e.source) && aids.has(e.target));
  return { decisions, activities, edges };
}

export interface Layout {
  width: number;
  height: number;
  decisions: Map<string, { x: number; y: number }>;
  activities: Map<string, { x: number; y: number }>;
  headers: { category: ActivityCategory; y: number }[];
}

/** Two-column layered layout: decisions (left, by impact) → activities (right, by category). */
export function layout(view: View, row = 34): Layout {
  const decisions = new Map<string, { x: number; y: number }>();
  view.decisions.forEach((d, i) => decisions.set(d.item_id, { x: 0, y: 24 + i * row }));
  const activities = new Map<string, { x: number; y: number }>();
  const headers: Layout["headers"] = [];
  let y = 24;
  for (const c of CATEGORIES) {
    const group = view.activities.filter((a) => a.category === c);
    if (!group.length) continue;
    headers.push({ category: c, y });
    y += 22;
    for (const a of group) {
      activities.set(a.id, { x: 460, y });
      y += row;
    }
    y += 6;
  }
  const height = Math.max(24 + view.decisions.length * row, y) + 8;
  return { width: 760, height, decisions, activities, headers };
}
