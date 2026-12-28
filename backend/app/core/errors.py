"""Typed application errors and a consistent, safe JSON error envelope.

Responses never include stack traces, SDK payloads, prompts, client text or secrets.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.providers.base import ProviderError

logger = logging.getLogger("briefready.errors")

_PROVIDER_STATUS = {"provider_not_configured": 400, "provider_rate_limited": 503}


class AppError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(code)
        self.status, self.code, self.message = status, code, message


def request_id_of(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


def error_response(request: Request, status: int, code: str, message: str) -> JSONResponse:
    rid = request_id_of(request)
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": message, "request_id": rid}},
        headers={"X-Request-ID": rid},
    )


def _validation_summary(exc: RequestValidationError) -> tuple[int, str, str]:
    for err in exc.errors():
        loc = err.get("loc", ())
        field = loc[-1] if loc else ""
        if field in ("request_text", "reply_text", "original_text"):
            if err.get("type") == "string_too_long":
                return 413, "input_too_long", "Text is longer than 3,000 characters."
            if err.get("type") in ("value_error", "string_too_short", "missing"):
                return 400, "empty_input", "Please paste some text first."
    return 422, "invalid_request", "The request did not match the expected format."


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(request: Request, exc: AppError) -> JSONResponse:
        return error_response(request, exc.status, exc.code, exc.message)

    @app.exception_handler(ProviderError)
    async def _provider_error(request: Request, exc: ProviderError) -> JSONResponse:
        status = _PROVIDER_STATUS.get(exc.code, 503)
        return error_response(request, status, exc.code, exc.public_message)

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        status, code, message = _validation_summary(exc)
        return error_response(request, status, code, message)

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = "not_found" if exc.status_code == 404 else "http_error"
        message = "Not found." if exc.status_code == 404 else "Request could not be processed."
        return error_response(request, exc.status_code, code, message)

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "unexpected_error request_id=%s type=%s", request_id_of(request), type(exc).__name__
        )
        return error_response(request, 500, "internal_error", "Something went wrong. Please retry.")
