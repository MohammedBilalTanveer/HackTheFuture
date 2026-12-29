"""Project backup files (export/import). Versioned; see docs/implementation/EXPORT_IMPORT.md."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.api import AnalysisResponse
from app.schemas.findings import WorkspaceState

PROJECT_FORMAT = "briefready.project"
FORMAT_VERSION = 1


class ImportStateRequest(BaseModel):
    """One workspace state from a backup file. Its provenance tokens are re-checked."""

    model_config = ConfigDict(extra="forbid")

    format: Literal["briefready.project"]
    format_version: Literal[1]
    state: WorkspaceState


class ImportIntegrity(BaseModel):
    findings: int
    claimed_verified: int = Field(description="Findings the file says had verified evidence.")
    verified: int = Field(description="Findings whose evidence the server verified now.")
    demoted: list[str] = Field(description="Ids that claimed evidence the server cannot verify.")
    no_longer_confirmed: int


class ImportResult(BaseModel):
    result: AnalysisResponse
    integrity: ImportIntegrity
