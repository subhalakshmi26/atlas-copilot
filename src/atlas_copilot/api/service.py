
"""Asynchronous orchestration around the ingestion pipeline."""

import asyncio
import logging
import os
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import TypeVar

import httpx

from atlas_copilot.ingestion.pipeline import IngestionResult, run_ingestion

logger = logging.getLogger(__name__)

T = TypeVar("T")


async def retry_async[T](
    operation: Callable[[], Awaitable[T]],
    *,
    attempts: int = 3,
    backoff_seconds: float = 0.25,
) -> T:
    """Retry transient network failures with exponential backoff."""

    if attempts < 1:
        raise ValueError("attempts must be at least one")

    if backoff_seconds < 0:
        raise ValueError("backoff_seconds cannot be negative")

    for attempt in range(attempts):
        try:
            return await operation()

        except (httpx.TimeoutException, httpx.NetworkError):
            if attempt == attempts - 1:
                raise

            delay = backoff_seconds * (2**attempt)
            logger.warning(
                "Transient network error. Retrying in %.2f seconds.",
                delay,
            )
            await asyncio.sleep(delay)

    raise RuntimeError("Retry loop exited unexpectedly")


class IngestionService:
    """Manage bounded asynchronous ingestion and normalized records."""

    def __init__(
        self,
        max_concurrency: int | None = None,
    ) -> None:
        configured = (
            max_concurrency
            if max_concurrency is not None
            else int(os.getenv("ATLAS_API_MAX_CONCURRENCY", "2"))
        )

        if configured < 1:
            raise ValueError("max_concurrency must be at least one")

        self._semaphore = asyncio.Semaphore(configured)
        self._lock = asyncio.Lock()

        self._records: dict[str, dict[str, object]] = {}

    async def ingest(
        self,
        markdown_directory: str | None = None,
        csv_file: str | None = None,
    ) -> IngestionResult:
        """Execute blocking ingestion in a worker thread."""

        async with self._semaphore:
            result = await asyncio.to_thread(
                run_ingestion,
                Path(markdown_directory) if markdown_directory else None,
                Path(csv_file) if csv_file else None,
            )

            async with self._lock:
                for record in result.records:
                    self._records[record.record_id] = {
                        "record_id": record.record_id,
                        "record_type": record.record_type,
                        "title": record.title,
                        "content": record.content,
                        "source": record.source,
                        "metadata": dict(record.metadata),
                    }

            return result

    async def list_documents(
        self,
        *,
        offset: int = 0,
        limit: int = 100,
        record_type: str | None = None,
    ) -> tuple[int, list[dict[str, object]]]:
        """Return filtered and paginated normalized records."""

        async with self._lock:
            records = list(self._records.values())

        if record_type is not None:
            records = [
                record
                for record in records
                if record["record_type"] == record_type
            ]

        total = len(records)
        documents = records[offset : offset + limit]

        return total, documents