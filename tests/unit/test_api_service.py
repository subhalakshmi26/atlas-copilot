
"""Tests for asynchronous API service behavior."""

import httpx
import pytest

from atlas_copilot.api.service import IngestionService, retry_async


@pytest.mark.asyncio
async def test_retry_async_recovers_from_transient_error() -> None:
    """Retry succeeds after a temporary network failure."""
    attempts = 0

    async def operation() -> str:
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            raise httpx.ConnectError("Temporary connection failure")

        return "success"

    result = await retry_async(
        operation,
        attempts=3,
        backoff_seconds=0,
    )

    assert result == "success"
    assert attempts == 2


@pytest.mark.asyncio
async def test_retry_async_raises_after_maximum_attempts() -> None:
    """Retry propagates the error after exhausting attempts."""
    attempts = 0

    async def operation() -> str:
        nonlocal attempts
        attempts += 1
        raise httpx.ConnectError("Connection unavailable")

    with pytest.raises(httpx.ConnectError):
        await retry_async(
            operation,
            attempts=2,
            backoff_seconds=0,
        )

    assert attempts == 2


@pytest.mark.asyncio
async def test_retry_async_rejects_zero_attempts() -> None:
    """Retry requires at least one attempt."""

    async def operation() -> str:
        return "success"

    with pytest.raises(ValueError, match="at least one"):
        await retry_async(operation, attempts=0)


@pytest.mark.asyncio
async def test_retry_async_rejects_negative_backoff() -> None:
    """Retry does not accept a negative backoff."""

    async def operation() -> str:
        return "success"

    with pytest.raises(ValueError, match="cannot be negative"):
        await retry_async(operation, backoff_seconds=-1)


@pytest.mark.asyncio
async def test_retry_async_does_not_retry_unexpected_errors() -> None:
    """Non-network errors are propagated immediately."""
    attempts = 0

    async def operation() -> str:
        nonlocal attempts
        attempts += 1
        raise ValueError("Invalid operation")

    with pytest.raises(ValueError, match="Invalid operation"):
        await retry_async(
            operation,
            attempts=3,
            backoff_seconds=0,
        )

    assert attempts == 1


def test_ingestion_service_rejects_zero_concurrency() -> None:
    """The service requires a positive concurrency limit."""
    with pytest.raises(ValueError, match="at least one"):
        IngestionService(max_concurrency=0)


@pytest.mark.asyncio
async def test_list_documents_filters_and_paginates() -> None:
    """Document listing supports filtering and pagination."""
    service = IngestionService()

    service._records = {
        "DOC-001": {
            "record_id": "DOC-001",
            "record_type": "document",
            "title": "Guide One",
            "content": "First guide",
            "source": "guide-one.md",
            "metadata": {},
        },
        "TKT-001": {
            "record_id": "TKT-001",
            "record_type": "ticket",
            "title": "Ticket One",
            "content": "First ticket",
            "source": "tickets.csv",
            "metadata": {},
        },
        "DOC-002": {
            "record_id": "DOC-002",
            "record_type": "document",
            "title": "Guide Two",
            "content": "Second guide",
            "source": "guide-two.md",
            "metadata": {},
        },
    }

    total, documents = await service.list_documents(
        offset=0,
        limit=1,
        record_type="document",
    )

    assert total == 2
    assert len(documents) == 1
    assert documents[0]["record_id"] == "DOC-001"