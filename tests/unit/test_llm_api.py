
"""Tests for the LLM summarization API endpoint."""

from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from atlas_copilot.api.app import create_app
from atlas_copilot.llm.base import ModelResult, ModelUsage
from atlas_copilot.llm.schemas import (
    Severity,
    TicketCategory,
    TicketSummary,
)
from atlas_copilot.llm.service import LLMProviderError


def make_result() -> ModelResult:
    """Build a valid model result for API tests."""
    return ModelResult(
        output=TicketSummary(
            severity=Severity.HIGH,
            category=TicketCategory.AUTHENTICATION,
            entities=["login", "user account"],
            summary="The user cannot log in to their account.",
        ),
        usage=ModelUsage(input_tokens=100, output_tokens=50),
        model="test-model",
    )


def test_summarize_success() -> None:
    """Return a validated summary for a successful request."""
    llm_service = AsyncMock()
    llm_service.summarize.return_value = make_result()

    client = TestClient(create_app(llm_service=llm_service))

    response = client.post(
        "/summarize",
        json={"ticket_text": "The user cannot log in to their account."},
    )

    assert response.status_code == 200
    assert response.json()["severity"] == "HIGH"
    assert response.json()["category"] == "AUTHENTICATION"
    assert response.json()["entities"] == ["login", "user account"]
    llm_service.summarize.assert_awaited_once()


def test_summarize_without_llm_configuration() -> None:
    """Return 503 when no LLM service is configured."""
    client = TestClient(create_app())

    response = client.post(
        "/summarize",
        json={"ticket_text": "The user cannot log in to their account."},
    )

    assert response.status_code == 503


def test_summarize_rejects_short_ticket_text() -> None:
    """Reject ticket text that does not meet request validation."""
    llm_service = AsyncMock()
    client = TestClient(create_app(llm_service=llm_service))

    response = client.post(
        "/summarize",
        json={"ticket_text": "short"},
    )

    assert response.status_code == 422
    llm_service.summarize.assert_not_awaited()


def test_summarize_handles_provider_failure() -> None:
    """Return 502 when the LLM provider fails."""
    llm_service = AsyncMock()
    llm_service.summarize.side_effect = LLMProviderError(
        "Provider unavailable"
    )

    client = TestClient(create_app(llm_service=llm_service))

    response = client.post(
        "/summarize",
        json={"ticket_text": "The user cannot log in to their account."},
    )

    assert response.status_code == 502


def test_summarize_handles_cost_limit() -> None:
    """Return 429 when the configured LLM cost limit is exceeded."""
    from atlas_copilot.llm.service import LLMCostLimitError

    llm_service = AsyncMock()
    llm_service.summarize.side_effect = LLMCostLimitError(
        "Cost limit exceeded"
    )

    client = TestClient(create_app(llm_service=llm_service))

    response = client.post(
        "/summarize",
        json={"ticket_text": "The user cannot log in to their account."},
    )

    assert response.status_code == 429
