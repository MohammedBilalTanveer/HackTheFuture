"""Consent-Gated Scope Delta endpoints: propose (no state change) and apply accepted."""

from fastapi import APIRouter, Depends, Request

from app.api.deps import (
    Runtime,
    enforce_compute_limit,
    enforce_rate_limit,
    get_provider_factory,
    get_runtime,
    resolve_provider,
)
from app.core.config import MAX_REPLIES, Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import client_ip
from app.providers.registry import ProviderFactory
from app.schemas.api import AnalysisResponse, ApplyChangesRequest, CompareRequest, CompareResponse
from app.schemas.findings import Document
from app.services.integrity import verify
from app.services.ledger import build_findings
from app.services.pipeline import derive, new_request_id
from app.services.scope_apply import apply_changes
from app.services.scope_delta import propose_changes

router = APIRouter(prefix="/api/v1", tags=["scope-delta"])


@router.post("/compare", response_model=CompareResponse, dependencies=[Depends(enforce_rate_limit)])
async def compare(
    request: Request,
    body: CompareRequest,
    settings: Settings = Depends(get_settings),
    runtime: Runtime = Depends(get_runtime),
    factory: ProviderFactory = Depends(get_provider_factory),
) -> CompareResponse:
    n = len(body.state.replies) + 1
    if n > MAX_REPLIES:
        raise AppError(400, "too_many_replies", f"At most {MAX_REPLIES} replies per session.")
    adapter, _mode = resolve_provider(
        body.provider,
        body.reply_text,
        settings,
        factory,
        runtime.budget,
        client_ip(request, settings.trusted_proxy_hops),
    )
    request_id = new_request_id()
    extraction = await runtime.runner.run(adapter, body.reply_text, request_id)
    reply = Document(id=f"reply-{n}", label=f"client reply {n}", text=body.reply_text)
    reply_findings = build_findings(reply.text, reply.id, extraction.candidates, f"r{n}-")
    proposals = propose_changes(verify(body.state), reply, reply_findings)
    unverified = sum(1 for f in reply_findings if not f.evidence_verified)
    return CompareResponse(
        request_id=request_id, reply=reply, proposals=proposals, unverified_count=unverified
    )


@router.post(
    "/compare/apply", response_model=AnalysisResponse, dependencies=[Depends(enforce_compute_limit)]
)
def apply(body: ApplyChangesRequest) -> AnalysisResponse:
    """Apply only accepted proposals, then recalculate. Nothing else changes."""
    state = apply_changes(body.state, body.reply, body.proposals, body.accepted_ids, body.choices)
    return derive(state, new_request_id())
