"""Version history contracts: summaries and before/after diffs."""

from pydantic import BaseModel, ConfigDict

from app.schemas.findings import WorkspaceState


class VersionSummary(BaseModel):
    readiness: float | None
    findings: int
    confirmed: int
    open_decisions: int
    blockers: int
    open_questions: int


class FindingChange(BaseModel):
    id: str
    item_id: str
    text: str
    status: str
    previous_status: str | None = None
    previous_text: str | None = None


class DecisionChange(BaseModel):
    item_id: str
    label: str
    before: str
    after: str
    before_reason: str
    after_reason: str
    activities: list[str]


class VersionDiff(BaseModel):
    before: VersionSummary
    after: VersionSummary
    findings_added: list[FindingChange]
    findings_removed: list[FindingChange]
    findings_changed: list[FindingChange]
    decisions_resolved: list[DecisionChange]
    decisions_reopened: list[DecisionChange]
    blockers_added: list[str]
    blockers_cleared: list[str]
    scope_added: list[str]
    scope_removed: list[str]


class DiffRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    before: WorkspaceState
    after: WorkspaceState
