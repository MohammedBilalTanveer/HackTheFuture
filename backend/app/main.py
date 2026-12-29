"""FastAPI application factory."""

import asyncio
import contextlib
import logging
import secrets
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import Runtime
from app.api.routes import (
    analysis,
    compare,
    health,
    intel,
    projects,
    review,
    workspace_versions,
    workspaces,
)
from app.core.config import Settings, get_settings
from app.core.durable_budget import DurableBudget
from app.core.errors import install_error_handlers
from app.core.middleware import install_middleware
from app.core.rate_limit import Budget, DailyBudget, RateLimiter
from app.db.session import Database
from app.services import provenance, retention
from app.services.extract import ExtractionRunner

log = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    settings.require_production_secrets()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    for warning in settings.production_warnings():
        log.warning(warning)
    provenance.configure(settings.signing_secret())
    db = _database(settings)

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        task = None
        if db is not None and settings.retention_interval_minutes > 0:
            task = asyncio.create_task(
                retention.run_periodically(db, settings.retention_interval_minutes * 60)
            )
        yield
        if task is not None:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    # The interactive docs and schema are a development aid: not served in production.
    dev = settings.app_env != "production"
    app = FastAPI(
        title="BriefReady API",
        version="0.3.0",
        docs_url="/docs" if dev else None,
        openapi_url="/openapi.json" if dev else None,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.runtime = Runtime(
        limiter=RateLimiter(settings.rate_limit_per_minute, settings.rate_limit_per_day),
        runner=ExtractionRunner(settings.llm_max_concurrency, settings.llm_max_retries),
        budget=_budget(settings, db),
        collab_limiter=RateLimiter(
            settings.collab_rate_per_minute,
            settings.collab_rate_per_day,
            message="Too many sharing requests from this address. Please wait and retry.",
        ),
        compute_limiter=RateLimiter(
            settings.compute_rate_per_minute,
            settings.compute_rate_per_day,
            message="Too many updates from this address. Please wait a moment and retry.",
        ),
        db=db,
    )
    install_error_handlers(app)
    install_middleware(app, settings.max_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,  # explicit allowlist, never "*"
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization", "X-Review-Passcode"],
        expose_headers=["X-Request-ID"],
        max_age=600,
    )
    app.include_router(health.router)
    app.include_router(analysis.router)
    app.include_router(compare.router)
    app.include_router(intel.router)
    app.include_router(projects.router)
    app.include_router(workspaces.router)
    app.include_router(workspace_versions.router)
    app.include_router(review.router)
    return app


def _database(settings: Settings) -> Database | None:
    """Collaboration is enabled only with a configured, reachable database (migrated at startup).

    An unreachable or expired database must not take analysis down with it: the API starts with
    collaboration off (`/health/ready` shows it) and the in-memory AI budget applies.
    """
    dsn = settings.database_dsn()
    if dsn is None:
        return None
    db = Database(dsn)
    try:
        db.migrate()
    except Exception:
        log.exception("database unavailable at startup; collaboration is off until restart")
        db.engine.dispose()
        return None
    retention.run_once(db)
    return db


def _budget(settings: Settings, db: Database | None) -> Budget:
    """Shared, restart-proof limits when a database exists; otherwise one instance's memory."""
    if db is None:
        return DailyBudget(settings.live_requests_per_day)
    return DurableBudget(
        db,
        settings.live_requests_per_day,
        settings.rate_limit_per_day,
        settings.rate_limit_per_minute,
        (settings.signing_secret() or secrets.token_hex(32)).encode(),
    )


app = create_app()
