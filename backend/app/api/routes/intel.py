"""Profiles and version comparison. Deterministic; no AI call."""

from fastapi import APIRouter, Depends

from app.api.deps import enforce_compute_limit
from app.domain.profiles import PROFILES
from app.schemas.intel import ProfileInfo
from app.schemas.versions import DiffRequest, VersionDiff
from app.services.pipeline import derive, new_request_id, profile_info
from app.services.versions import diff

router = APIRouter(prefix="/api/v1", tags=["decision-intelligence"])


@router.get("/profiles", response_model=list[ProfileInfo])
def profiles() -> list[ProfileInfo]:
    """Only supported profiles are listed (each has its own checklist, questions and map)."""
    return [profile_info(p) for p in PROFILES.values() if p.supported]


@router.post(
    "/versions/diff", response_model=VersionDiff, dependencies=[Depends(enforce_compute_limit)]
)
def versions_diff(body: DiffRequest) -> VersionDiff:
    """Compare two browser-held versions. Both are re-verified before comparing."""
    request_id = new_request_id()
    return diff(derive(body.before, request_id), derive(body.after, request_id))
