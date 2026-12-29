"""Liveness/readiness. Never calls paid providers."""

from fastapi import APIRouter, Depends

from app.api.deps import Runtime, get_runtime
from app.core.config import Settings, get_settings

router = APIRouter(tags=["health"])


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
def ready(
    settings: Settings = Depends(get_settings), runtime: Runtime = Depends(get_runtime)
) -> dict[str, object]:
    return {
        "status": "ok",
        "providers_configured": len(settings.configured_providers()),
        # Whether provenance survives restarts (no secret value is exposed).
        "signing": "configured" if settings.signing_secret() else "ephemeral",
        # True only when the database was reachable and migrated at startup.
        "collaboration": runtime.db is not None,
    }
