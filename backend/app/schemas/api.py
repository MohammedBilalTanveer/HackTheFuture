"""HTTP request/response contracts for /api/v1."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.config import MAX_REQUEST_CHARS, ProviderName
from app.schemas.findings import Document, Finding, WorkspaceState
from app.schemas.intel import ProfileInfo, Ripple, RiskIndicator
from app.schemas.outputs import (
    Brief,
    ChecklistEntry,
    EstimateBlocker,
    Notice,
    Question,
    Readiness,
    Span,
    VagueFlag,
)

AnalysisProvider = Literal["gemini", "openai", "sample"]


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("Text must not be empty.")
    return value


class AnalyseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Not trimmed: the original wording is preserved character-for-character.
    request_text: str = Field(max_length=MAX_REQUEST_CHARS)
    provider: AnalysisProvider | None = None

    _check_text = field_validator("request_text")(_not_blank)


class RecalculateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: WorkspaceState


class CompareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: WorkspaceState
    reply_text: str = Field(max_length=MAX_REQUEST_CHARS)
    provider: AnalysisProvider | None = None

    _check_text = field_validator("reply_text")(_not_blank)


ChangeLabel = Literal[
    "unchanged",
    "added",
    "modified",
    "explicit_exclusion",
    "explicit_removal",
    "omitted",
    "possible_conflict",
    "ambiguous_mapping",
]


class ChangeProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(max_length=80)
    label: ChangeLabel
    item_id: str = Field(max_length=64)
    summary: str = Field(max_length=500)
    actionable: bool
    new_finding: Finding | None = None
    old_finding_ids: list[str] = Field(default_factory=list, max_length=20)
    old_quotes: list[str] = Field(default_factory=list, max_length=20)
    alternatives: list[str] = Field(default_factory=list, max_length=20)


class CompareResponse(BaseModel):
    request_id: str
    reply: Document
    proposals: list[ChangeProposal]
    unverified_count: int


class ApplyChangesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: WorkspaceState
    reply: Document
    proposals: list[ChangeProposal] = Field(max_length=100)
    accepted_ids: list[str] = Field(max_length=100)
    # For ambiguous mappings: proposal id → chosen existing finding id (or null = add new).
    choices: dict[str, str | None] = Field(default_factory=dict)


class AnalysisResponse(BaseModel):
    request_id: str
    mode: Literal["live", "sample"]
    provider: str | None
    original_text: str
    state: WorkspaceState
    findings: list[Finding]
    not_yet_classified: list[Span]
    vague_flags: list[VagueFlag]
    checklist: list[ChecklistEntry]
    brief: Brief
    questions: list[Question]
    answered_questions: list[Question]
    readiness: Readiness
    estimate_blockers: list[EstimateBlocker]
    ripple: Ripple
    risks: list[RiskIndicator]
    profile: ProfileInfo
    rejected_candidates: int = 0
    notices: list[Notice] = []


class ProviderInfo(BaseModel):
    name: ProviderName
    label: str
    configured: bool
    model: str | None


class ProvidersResponse(BaseModel):
    providers: list[ProviderInfo]
    default: ProviderName | None
    sample_available: bool = True
    # Built-in sample texts for the labelled walkthrough (single source of truth).
    sample_request: str
    sample_reply: str
