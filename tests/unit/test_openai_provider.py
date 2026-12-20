"""Tests for the OpenAI LLM provider."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from atlas_copilot.llm.openai_provider import OpenAIProvider
from atlas_copilot.llm.schemas import (
    Severity,
    TicketCategory,
    TicketSummary,
)


def make_summary() -> TicketSummary:
    """Create a valid ticket summary for testing."""

    return TicketSummary(
        severity=Severity.HIGH,
        category=TicketCategory.AUTHENTICATION,
        entities=["login", "user account"],
        summary="The user cannot log in to their account.",
    )


def make_response(
    summary: TicketSummary | None = None,
    usage: MagicMock | None = None,
) -> MagicMock:
    """Create a mocked OpenAI response."""

    response = MagicMock()
    response.output_parsed = summary
    response.usage = usage
    response.model = "test-model"
    return response


def make_usage() -> MagicMock:
    """Create mocked token usage."""

    usage = MagicMock()
    usage.input_tokens = 100
    usage.output_tokens = 50
    return usage


def test_provider_requires_api_key() -> None:
    """Reject a missing API key."""

    with pytest.raises(ValueError, match="OPENAI_API_KEY is required"):
        OpenAIProvider(api_key=None, model="test-model")


def test_provider_rejects_empty_api_key() -> None:
    """Reject an empty API key."""

    with pytest.raises(ValueError, match="OPENAI_API_KEY is required"):
        OpenAIProvider(api_key=" ", model="test-model")


def test_provider_rejects_empty_model() -> None:
    """Reject an empty model name."""

    with pytest.raises(ValueError, match="model name cannot be empty"):
        OpenAIProvider(api_key="test-key", model=" ")


@pytest.mark.asyncio
async def test_summarize_success() -> None:
    """Return validated output and token usage."""

    expected_summary = make_summary()
    usage = make_usage()
    response = make_response(expected_summary, usage)

    mock_client = MagicMock()
    mock_client.responses.parse = AsyncMock(return_value=response)

    with patch(
        "atlas_copilot.llm.openai_provider.AsyncOpenAI",
        return_value=mock_client,
    ) as mock_openai:
        provider = OpenAIProvider(
            api_key="test-key",
            model="test-model",
        )

        result = await provider.summarize(
            "The user cannot log in.",
            timeout_seconds=20,
            max_output_tokens=300,
        )

    mock_openai.assert_called_once_with(api_key="test-key")
    mock_client.responses.parse.assert_awaited_once()

    assert result.output == expected_summary
    assert result.usage.input_tokens == 100
    assert result.usage.output_tokens == 50
    assert result.model == "test-model"

    call_kwargs = mock_client.responses.parse.await_args.kwargs
    assert call_kwargs["model"] == "test-model"
    assert call_kwargs["input"] == "The user cannot log in."
    assert call_kwargs["timeout"] == 20
    assert call_kwargs["max_output_tokens"] == 300
    assert call_kwargs["text_format"] is TicketSummary


@pytest.mark.asyncio
async def test_summarize_rejects_empty_ticket() -> None:
    """Reject empty ticket text without calling the provider."""

    with patch(
        "atlas_copilot.llm.openai_provider.AsyncOpenAI"
    ) as mock_openai:
        provider = OpenAIProvider(
            api_key="test-key",
            model="test-model",
        )

        with pytest.raises(ValueError, match="Ticket text cannot be empty"):
            await provider.summarize(
                " ",
                timeout_seconds=20,
                max_output_tokens=300,
            )

        mock_openai.return_value.responses.parse.assert_not_called()


@pytest.mark.asyncio
async def test_summarize_rejects_invalid_timeout() -> None:
    """Reject a non-positive timeout."""

    with patch(
        "atlas_copilot.llm.openai_provider.AsyncOpenAI"
    ):
        provider = OpenAIProvider(
            api_key="test-key",
            model="test-model",
        )

        with pytest.raises(ValueError, match="Timeout must be positive"):
            await provider.summarize(
                "Login problem",
                timeout_seconds=0,
                max_output_tokens=300,
            )


@pytest.mark.asyncio
async def test_summarize_rejects_invalid_token_limit() -> None:
    """Reject an invalid output token limit."""

    with patch(
        "atlas_copilot.llm.openai_provider.AsyncOpenAI"
    ):
        provider = OpenAIProvider(
            api_key="test-key",
            model="test-model",
        )

        with pytest.raises(
            ValueError,
            match="Maximum output tokens must be at least 1",
        ):
            await provider.summarize(
                "Login problem",
                timeout_seconds=20,
                max_output_tokens=0,
            )


@pytest.mark.asyncio
async def test_summarize_rejects_missing_parsed_output() -> None:
    """Reject a response without structured output."""

    response = make_response(summary=None, usage=make_usage())

    mock_client = MagicMock()
    mock_client.responses.parse = AsyncMock(return_value=response)

    with patch(
        "atlas_copilot.llm.openai_provider.AsyncOpenAI",
        return_value=mock_client,
    ):
        provider = OpenAIProvider(
            api_key="test-key",
            model="test-model",
        )

        with pytest.raises(
            ValueError,
            match="did not return a valid ticket summary",
        ):
            await provider.summarize(
                "Login problem",
                timeout_seconds=20,
                max_output_tokens=300,
            )


@pytest.mark.asyncio
async def test_summarize_rejects_missing_usage() -> None:
    """Reject a response without token usage."""

    response = make_response(summary=make_summary(), usage=None)

    mock_client = MagicMock()
    mock_client.responses.parse = AsyncMock(return_value=response)

    with patch(
        "atlas_copilot.llm.openai_provider.AsyncOpenAI",
        return_value=mock_client,
    ):
        provider = OpenAIProvider(
            api_key="test-key",
            model="test-model",
        )

        with pytest.raises(
            ValueError,
            match="did not include token usage",
        ):
            await provider.summarize(
                "Login problem",
                timeout_seconds=20,
                max_output_tokens=300,
            )