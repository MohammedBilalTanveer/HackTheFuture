"""Request ID, body-size limit and security headers (pure ASGI-friendly HTTP middleware)."""

import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

from app.core.errors import error_response

logger = logging.getLogger("briefready.http")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}


def install_middleware(app: FastAPI, max_body_bytes: int) -> None:
    @app.middleware("http")
    async def _guard(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.request_id = uuid.uuid4().hex[:16]
        started = time.perf_counter()
        length = request.headers.get("content-length")
        if length is not None and (not length.isdigit() or int(length) > max_body_bytes):
            response: Response = error_response(
                request, 413, "body_too_large", "Request body is too large."
            )
        elif request.method in ("POST", "PUT", "PATCH") and length is None:
            body = await request.body()  # chunked upload: enforce the same cap
            if len(body) > max_body_bytes:
                response = error_response(
                    request, 413, "body_too_large", "Request body is too large."
                )
            else:
                response = await call_next(request)
        else:
            response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        response.headers["X-Request-ID"] = request.state.request_id
        # Path and status only: never query strings, bodies or client text.
        logger.info(
            "request id=%s method=%s path=%s status=%d ms=%.0f",
            request.state.request_id,
            request.method,
            request.url.path,
            response.status_code,
            (time.perf_counter() - started) * 1000,
        )
        return response
