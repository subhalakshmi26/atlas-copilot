"""Provider-independent LLM client contracts."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from atlas_copilot.llm.schemas import TicketSummary


@dataclass(frozen=True, slots=True)
class ModelUsage:
    """Token usage reported by the model provider."""

    input_tokens: int
    output_tokens: int


@dataclass(frozen=True, slots=True)
class ModelResult:
    """Structured model output and its usage information."""

    output: TicketSummary
    usage: ModelUsage
    model: str


class LLMProvider(ABC):
    """Abstract interface implemented by concrete model providers."""

    @abstractmethod
    async def summarize(
        self,
        ticket_text: str,
        *,
        timeout_seconds: float,
        max_output_tokens: int,
    ) -> ModelResult:
        """Generate a structured support-ticket summary."""
        raise NotImplementedError