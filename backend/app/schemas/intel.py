"""Decision intelligence outputs: Decision Ripple, risk indicators and profile info.

All values are derived by deterministic rules from verified findings and readiness. None are
statistical predictions or model output.
"""

from typing import Literal

from pydantic import BaseModel

from app.domain.ripple_web_v1 import ActivityCategory, EdgeType, Severity

Resolution = Literal[
    "resolved", "awaiting_review", "needs_client_input", "missing", "not_applicable"
]
ImpactLevel = Literal["high", "medium", "low", "none"]
ActivityStatus = Literal["blocked", "at_risk", "clear"]


class RippleDecision(BaseModel):
    item_id: str
    field_id: str
    label: str
    required: bool
    resolution: Resolution
    reason: str
    impact_score: int
    impact_level: ImpactLevel
    factors: list[str]
    blocks_estimate: bool
    evidence: list[str]
    affected_activity_ids: list[str]
    question_id: str | None = None


class RippleActivity(BaseModel):
    id: str
    label: str
    category: ActivityCategory
    status: ActivityStatus
    driver_item_ids: list[str]


class RippleEdge(BaseModel):
    id: str
    source: str
    target: str
    type: EdgeType
    severity: Severity
    rationale: str
    active: bool


class RippleSummary(BaseModel):
    open_decisions: int
    resolved_decisions: int
    high_impact_decisions: int
    affected_activities: int
    blocked_activities: int
    active_edges: int
    headline: str


class Ripple(BaseModel):
    version: str
    profile_id: str
    summary: RippleSummary
    decisions: list[RippleDecision]
    activities: list[RippleActivity]
    edges: list[RippleEdge]
    note: str = (
        "Dependencies come from a curated map for this project type. They show possible "
        "effects of open decisions, not predictions."
    )


RiskLevel = Literal["high", "medium", "low"]


class RiskIndicator(BaseModel):
    id: str
    label: str
    level: RiskLevel
    explanation: str
    item_ids: list[str]


class ProfileInfo(BaseModel):
    id: str
    label: str
    description: str
    checklist_version: str
    ripple_version: str
