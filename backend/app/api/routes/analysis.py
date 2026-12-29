"""Provider status, analysis and deterministic recalculation."""

from fastapi import APIRouter, Depends, Request

from app.api.deps import (
    Runtime,
    enforce_compute_limit,
    enforce_rate_limit,
    get_provider_factory,
    get_runtime,
    resolve_provider,
)
from app.core.config import Settings, get_settings
from app.core.rate_limit import client_ip
from app.providers.registry import ProviderFactory, provider_infos
from app.providers.sample import SAMPLE_REPLY, SAMPLE_REQUEST
from app.schemas.api import AnalyseRequest, AnalysisResponse, ProvidersResponse, RecalculateRequest
from app.services.pipeline import analyse, derive, new_request_id

router = APIRouter(prefix="/api/v1", tags=["analysis"])


@router.get("/providers", response_model=ProvidersResponse)
def providers(settings: Settings = Depends(get_settings)) -> ProvidersResponse:
    return ProvidersResponse(
        providers=provider_infos(settings),
        default=settings.resolved_default(),
        sample_request=SAMPLE_REQUEST,
        sample_reply=SAMPLE_REPLY,
    )


@router.post(
    "/analyse", response_model=AnalysisResponse, dependencies=[Depends(enforce_rate_limit)]
)
async def analyse_request(
    request: Request,
    body: AnalyseRequest,
    settings: Settings = Depends(get_settings),
    runtime: Runtime = Depends(get_runtime),
    factory: ProviderFactory = Depends(get_provider_factory),
) -> AnalysisResponse:
    adapter, mode = resolve_provider(
        body.provider,
        body.request_text,
        settings,
        factory,
        runtime.budget,
        client_ip(request, settings.trusted_proxy_hops),
    )
    extraction = await runtime.runner.run(adapter, body.request_text, new_request_id())
    return analyse(body.request_text, extraction, adapter.name, mode)


@router.post(
    "/recalculate", response_model=AnalysisResponse, dependencies=[Depends(enforce_compute_limit)]
)
def recalculate(body: RecalculateRequest) -> AnalysisResponse:
    """Rebuild every derived output from the current findings. No AI call."""
    return derive(body.state, new_request_id())
