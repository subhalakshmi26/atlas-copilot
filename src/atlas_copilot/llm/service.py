
"""Reliable LLM summarization with retries, cost controls and telemetry."""

import asyncio
import math

import httpx
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    RateLimitError,
)
from pydantic import ValidationError

from atlas_copilot.llm.base import LLMProvider, ModelResult
from atlas_copilot.llm.config import LLMSettings
from atlas_copilot.llm.schemas import TicketSummary
from atlas_copilot.llm.telemetry import LLMTelemetry


class LLMServiceError(Exception):
    """Base exception for LLM service failures."""


class LLMProviderError(LLMServiceError):
    """Raised when the LLM provider fails after retries."""


class LLMCostLimitError(LLMServiceError):
    """Raised when the request exceeds its configured cost limit."""


class LLMService:
    """Coordinate reliable ticket summarization."""

    def __init__(
        self,
        provider: LLMProvider,
        settings: LLMSettings,
        telemetry: LLMTelemetry | None = None,
    ) -> None:
        self._provider = provider
        self._settings = settings
        self._telemetry = telemetry

    def calculate_cost(self, result: ModelResult) -> float:
        """Calculate estimated model usage cost in USD."""

        cost = (
            result.usage.input_tokens * self._settings.input_cost_per_1m
            + result.usage.output_tokens * self._settings.output_cost_per_1m
        ) / 1_000_000

        return cost

    async def summarize(self, ticket_text: str) -> ModelResult:
        """Summarize a ticket with retry and cost protection."""

        if not ticket_text.strip():
            raise ValueError("Ticket text cannot be empty.")

        last_error: Exception | None = None

        retryable_errors = (
            ValidationError,
            ValueError,
            APITimeoutError,
            APIConnectionError,
            RateLimitError,
            httpx.TimeoutException,
            httpx.NetworkError,
            TimeoutError,
        )

        for attempt in range(self._settings.max_attempts):
            try:
                result = await asyncio.wait_for(
                    self._provider.summarize(
                        ticket_text,
                        timeout_seconds=self._settings.timeout_seconds,
                        max_output_tokens=self._settings.max_output_tokens,
                    ),
                    timeout=self._settings.timeout_seconds,
                )

                if not isinstance(result.output, TicketSummary):
                    raise ValueError(
                        "Provider returned an invalid TicketSummary object."
                    )

                cost = self.calculate_cost(result)

                if not math.isfinite(cost) or cost < 0:
                    raise LLMServiceError("Calculated LLM cost is invalid.")

                if cost > self._settings.max_cost_usd:
                    raise LLMCostLimitError(
                        "Estimated request cost exceeds the configured limit."
                    )

                if self._telemetry is not None:
                    self._telemetry.record_usage(
                        model=result.model,
                        input_tokens=result.usage.input_tokens,
                        output_tokens=result.usage.output_tokens,
                        cost_usd=cost,
                        status="SUCCESS",
                    )

                return result

            except LLMCostLimitError:
                raise
            except LLMServiceError:
                raise
            except APIStatusError as exc:
                if exc.status_code < 500 and exc.status_code != 429:
                    raise LLMProviderError(
                        "The LLM provider rejected the request."
                    ) from exc
                last_error = exc
            except retryable_errors as exc:
                last_error = exc

            if attempt + 1 < self._settings.max_attempts:
                await asyncio.sleep(0.5 * (2**attempt))

        raise LLMProviderError(
            f"LLM summarization failed after "
            f"{self._settings.max_attempts} attempts."
        ) from last_error
