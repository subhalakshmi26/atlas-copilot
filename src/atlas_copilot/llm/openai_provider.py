"""OpenAI implementation of the provider-independent LLM interface."""

from openai import AsyncOpenAI

from atlas_copilot.llm.base import LLMProvider, ModelResult, ModelUsage
from atlas_copilot.llm.schemas import TicketSummary


class OpenAIProvider(LLMProvider):
    """Generate validated ticket summaries using the OpenAI Responses API."""

    def __init__(
        self,
        api_key: str | None,
        model: str,
    ) -> None:
        """Initialize the OpenAI provider."""

        if not api_key or not api_key.strip():
            raise ValueError("OPENAI_API_KEY is required.")

        if not model.strip():
            raise ValueError("The OpenAI model name cannot be empty.")

        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    async def summarize(
        self,
        ticket_text: str,
        *,
        timeout_seconds: float,
        max_output_tokens: int,
    ) -> ModelResult:
        """Generate a structured summary for a support ticket."""

        if not ticket_text.strip():
            raise ValueError("Ticket text cannot be empty.")

        if timeout_seconds <= 0:
            raise ValueError("Timeout must be positive.")

        if max_output_tokens < 1:
            raise ValueError("Maximum output tokens must be at least 1.")

        response = await self._client.responses.parse(
            model=self._model,
            instructions=(
                "You are an enterprise support-ticket analyst. "
                "Classify the ticket severity and category, identify "
                "important entities, and provide a concise summary. "
                "Only return information supported by the ticket text."
            ),
            input=ticket_text,
            text_format=TicketSummary,
            max_output_tokens=max_output_tokens,
            timeout=timeout_seconds,
        )

        summary = response.output_parsed
        usage = response.usage

        if summary is None:
            raise ValueError("The model did not return a valid ticket summary.")

        if usage is None:
            raise ValueError("The model response did not include token usage.")

        return ModelResult(
            output=summary,
            usage=ModelUsage(
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
            ),
            model=response.model,
        )