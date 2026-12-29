"""Request ID, body-size limit and security headers (pure ASGI-friendly HTTP middleware)."""

import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import error_response

logger = logging.getLogger("briefready.http")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    # HTTPS only for a year. Browsers ignore it on plain HTTP, so local runs are unaffected.
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
}


class BodyLimit:
    """Counts body bytes as they arrive and answers 413 the moment the cap is passed.

    Covers chunked uploads (no Content-Length), which would otherwise be buffered whole before
    any size check. The buffered body is then replayed to the app unchanged.
    """

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app, self.max_bytes = app, max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in ("POST", "PUT", "PATCH"):
            await self.app(scope, receive, send)
            return
        messages: list[Message] = []
        total = 0
        while True:
            message = await receive()
            messages.append(message)
            if message["type"] != "http.request":
                break
            total += len(message.get("body", b""))
            if total > self.max_bytes:
                response = error_response(
                    Request(scope), 413, "body_too_large", "Request body is too large."
                )
                await response(scope, receive, send)
                return
            if not message.get("more_body", False):
                break

        async def replay() -> Message:
            return messages.pop(0) if messages else await receive()

        await self.app(scope, replay, send)


def install_middleware(app: FastAPI, max_body_bytes: int) -> None:
    # Added first, so it runs inside _guard and its 413 gets the same headers and logging.
    app.add_middleware(BodyLimit, max_bytes=max_body_bytes)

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
        else:
            try:
                response = await call_next(request)
            except Exception as exc:
                # Handled here (inside CORS) rather than by Starlette's outermost error
                # middleware, so a 500 still carries CORS, security headers and the log line.
                logging.getLogger("briefready.errors").error(
                    "unexpected_error request_id=%s type=%s",
                    request.state.request_id,
                    type(exc).__name__,
                )
                response = error_response(
                    request, 500, "internal_error", "Something went wrong. Please retry."
                )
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
