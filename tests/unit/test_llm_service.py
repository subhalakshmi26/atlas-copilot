
"""Tests for reliable LLM summarization."""

import asyncio
from pathlib import Path
from typing import cast
from unittest.mock import AsyncMock

import httpx
import pytest

from atlas_copilot.llm.base import LLMProvider, ModelResult, ModelUsage
from atlas_copilot.llm.config import LLMSettings
from atlas_copilot.llm.schemas import (
    Severity,
    TicketCategory,
    TicketSummary,
)
from atlas_copilot.llm.service import (
    LLMCostLimitError,
    LLMProviderError,
    LLMService,
)


def make_settings(**overrides: str) -> LLMSettings:
    """Create test settings with optional overrides."""

    values = {
        "ATLAS_LLM_MAX_ATTEMPTS": "2",
        "ATLAS_LLM_MAX_COST_USD": "0.01",
        "ATLAS_LLM_INPUT_COST_PER_1M": "0.10",
        "ATLAS_LLM_OUTPUT_COST_PER_1M": "0.50",
    }
    values.update(overrides)
    return LLMSettings.from_env(values)


def make_result() -> ModelResult:
    """Create a valid model result."""

    summary = TicketSummary(
        severity=Severity.HIGH,
        category=TicketCategory.AUTHENTICATION,
        entities=["login", "user account"],
        summary="The user cannot log in to their account.",
    )

    return ModelResult(
        output=summary,
        usage=ModelUsage(input_tokens=100, output_tokens=50),
        model="test-model",
    )


@pytest.mark.asyncio
async def test_summarize_success() -> None:
    """Return a successful summary."""

    provider = AsyncMock(spec=LLMProvider)
    provider.summarize.return_value = make_result()

    service = LLMService(provider, make_settings())

    result = await service.summarize("Login is not working.")

    assert result == make_result()
    provider.summarize.assert_awaited_once()


@pytest.mark.asyncio
async def test_calculate_cost() -> None:
    """Calculate input and output token costs."""

    service = LLMService(
        AsyncMock(spec=LLMProvider),
        make_settings(
            ATLAS_LLM_INPUT_COST_PER_1M="1.0",
            ATLAS_LLM_OUTPUT_COST_PER_1M="2.0",
        ),
    )

    cost = service.calculate_cost(make_result())

    assert cost == pytest.approx(0.0002)


@pytest.mark.asyncio
async def test_summarize_retries_after_network_error() -> None:
    """Retry after a temporary network failure."""

    provider = AsyncMock(spec=LLMProvider)
    provider.summarize.side_effect = [
        httpx.ConnectError("Temporary network error"),
        make_result(),
    ]

    service = LLMService(provider, make_settings())

    async def no_delay(_: float) -> None:
        return None

    original_sleep = asyncio.sleep

    async def fake_sleep(delay: float) -> None:
        await no_delay(delay)

    asyncio.sleep = fake_sleep
    try:
        result = await service.summarize("Login is not working.")
    finally:
        asyncio.sleep = original_sleep

    assert result == make_result()
    assert provider.summarize.await_count == 2


@pytest.mark.asyncio
async def test_summarize_stops_after_max_attempts() -> None:
    """Raise an error after exhausting retry attempts."""

    provider = AsyncMock(spec=LLMProvider)
    provider.summarize.side_effect = httpx.ConnectError("Network unavailable")

    service = LLMService(
        provider,
        make_settings(ATLAS_LLM_MAX_ATTEMPTS="2"),
    )

    async def no_delay(_: float) -> None:
        return None

    original_sleep = asyncio.sleep

    async def fake_sleep(delay: float) -> None:
        await no_delay(delay)

    asyncio.sleep = fake_sleep
    try:
        with pytest.raises(LLMProviderError, match="after 2 attempts"):
            await service.summarize("Login is not working.")
    finally:
        asyncio.sleep = original_sleep

    assert provider.summarize.await_count == 2


@pytest.mark.asyncio
async def test_summarize_rejects_cost_limit() -> None:
    """Reject results exceeding the configured cost limit."""

    provider = AsyncMock(spec=LLMProvider)
    provider.summarize.return_value = ModelResult(
        output=make_result().output,
        usage=ModelUsage(input_tokens=1000, output_tokens=1000),
        model="test-model",
    )

    service = LLMService(
        provider,
        make_settings(
            ATLAS_LLM_INPUT_COST_PER_1M="1.0",
            ATLAS_LLM_OUTPUT_COST_PER_1M="1.0",
            ATLAS_LLM_MAX_COST_USD="0.001",
        ),
    )

    with pytest.raises(LLMCostLimitError, match="exceeds"):
        await service.summarize("Login is not working.")

    provider.summarize.assert_awaited_once()


@pytest.mark.asyncio
async def test_summarize_rejects_invalid_provider_output() -> None:
    """Retry when a provider returns an invalid output object."""

    invalid_result = ModelResult(
        output=cast(TicketSummary, object()),
        usage=ModelUsage(input_tokens=10, output_tokens=10),
        model="test-model",
    )

    provider = AsyncMock(spec=LLMProvider)
    provider.summarize.side_effect = [
        invalid_result,
        make_result(),
    ]

    service = LLMService(provider, make_settings())

    original_sleep = asyncio.sleep

    async def fake_sleep(delay: float) -> None:
        return None

    asyncio.sleep = fake_sleep
    try:
        result = await service.summarize("Login is not working.")
    finally:
        asyncio.sleep = original_sleep

    assert result == make_result()
    assert provider.summarize.await_count == 2


@pytest.mark.asyncio
async def test_summarize_rejects_empty_ticket() -> None:
    """Reject empty input without calling the provider."""

    provider = AsyncMock(spec=LLMProvider)
    service = LLMService(provider, make_settings())

    with pytest.raises(ValueError, match="Ticket text cannot be empty"):
        await service.summarize(" ")

    provider.summarize.assert_not_awaited()

def test_successful_summary_records_telemetry(
    tmp_path: Path,
) -> None:
    """Persist usage after a successful summary."""
    import asyncio

    from atlas_copilot.llm.telemetry import LLMTelemetry

    provider = AsyncMock(spec=LLMProvider)
    provider.summarize.return_value = make_result()

    telemetry = LLMTelemetry(tmp_path / "usage.db")
    service = LLMService(
        provider,
        make_settings(),
        telemetry=telemetry,
    )

    result = asyncio.run(service.summarize("Login is not working."))

    records = telemetry.get_usage_records()

    assert result == make_result()
    assert len(records) == 1
    assert records[0]["status"] == "SUCCESS"
    assert records[0]["model"] == "test-model"