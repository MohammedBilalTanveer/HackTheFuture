"""Run one provider call off the event loop with a concurrency cap and one bounded retry."""

import asyncio
import logging

from anyio import to_thread

from app.providers.base import ExtractionProvider, ProviderError
from app.schemas.candidates import CandidateExtraction

logger = logging.getLogger("briefready.extract")


class ExtractionRunner:
    def __init__(self, max_concurrency: int, max_retries: int) -> None:
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._max_retries = max_retries

    async def run(
        self, provider: ExtractionProvider, text: str, request_id: str
    ) -> CandidateExtraction:
        attempts = 1 + self._max_retries
        async with self._semaphore:
            for attempt in range(1, attempts + 1):
                try:
                    return await to_thread.run_sync(provider.extract_candidates, text)
                except ProviderError as exc:
                    # Log category only — never client text, prompts or provider bodies.
                    logger.warning(
                        "provider_error request_id=%s provider=%s code=%s attempt=%d",
                        request_id,
                        provider.name,
                        exc.code,
                        attempt,
                    )
                    if not exc.retryable or attempt == attempts:
                        raise
        raise ProviderError("provider_unavailable", "no attempts")  # pragma: no cover
