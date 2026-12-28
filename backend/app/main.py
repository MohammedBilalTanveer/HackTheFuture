"""FastAPI application factory."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import Runtime
from app.api.routes import analysis, compare, health
from app.core.config import Settings, get_settings
from app.core.errors import install_error_handlers
from app.core.middleware import install_middleware
from app.core.rate_limit import DailyBudget, RateLimiter
from app.services import provenance
from app.services.extract import ExtractionRunner


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    provenance.configure(settings.signing_secret())
    app = FastAPI(title="BriefReady API", version="0.2.0", docs_url="/docs", redoc_url=None)
    app.state.runtime = Runtime(
        limiter=RateLimiter(settings.rate_limit_per_minute, settings.rate_limit_per_day),
        runner=ExtractionRunner(settings.llm_max_concurrency, settings.llm_max_retries),
        budget=DailyBudget(settings.live_requests_per_day),
    )
    install_error_handlers(app)
    install_middleware(app, settings.max_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,  # explicit allowlist, never "*"
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=["X-Request-ID"],
        max_age=600,
    )
    app.include_router(health.router)
    app.include_router(analysis.router)
    app.include_router(compare.router)
    return app


app = create_app()
