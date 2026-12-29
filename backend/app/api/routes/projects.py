"""Project import: a backup is never trusted, only re-verified. Deterministic; no AI call."""

from fastapi import APIRouter, Depends

from app.api.deps import enforce_compute_limit
from app.schemas.projects import ImportIntegrity, ImportResult, ImportStateRequest
from app.services.pipeline import derive, new_request_id

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@router.post("/import", response_model=ImportResult, dependencies=[Depends(enforce_compute_limit)])
def import_state(body: ImportStateRequest) -> ImportResult:
    """Rebuild a state from a backup. A finding keeps verified evidence only if its quote,
    offsets and provenance token still check out against this server's signing key."""
    claimed = {f.id for f in body.state.findings if f.evidence_verified}
    was_confirmed = {f.id for f in body.state.findings if f.status == "confirmed"}
    result = derive(body.state, new_request_id())
    verified = {f.id for f in result.findings if f.evidence_verified}
    confirmed = {f.id for f in result.findings if f.status == "confirmed"}
    return ImportResult(
        result=result,
        integrity=ImportIntegrity(
            findings=len(body.state.findings),
            claimed_verified=len(claimed),
            verified=len(verified & {f.id for f in body.state.findings}),
            demoted=sorted(claimed - verified),
            no_longer_confirmed=len(was_confirmed - confirmed),
        ),
    )
