
"""Pydantic schemas for Atlas Copilot ingestion."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from atlas_copilot.models.ticket import TicketPriority, TicketStatus


class TicketInput(BaseModel):
    """Validate ticket data received from external sources."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    ticket_id: str
    title: str
    description: str
    status: TicketStatus = TicketStatus.OPEN
    priority: TicketPriority = TicketPriority.MEDIUM
    tags: tuple[str, ...] = ()

    @field_validator("ticket_id", "title", "description")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        """Reject missing or whitespace-only required text."""
        if not value:
            raise ValueError("Field must not be empty")
        return value

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        """Reject empty or whitespace-only tags."""
        if any(not tag.strip() for tag in value):
            raise ValueError("Tags must not contain empty values")
        return value


class IngestionRecord(BaseModel):
    """Common normalized representation of an ingested record."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    record_id: str
    record_type: Literal["document", "ticket"]
    title: str
    content: str
    source: str
    metadata: dict[str, str] = Field(default_factory=dict)

    @field_validator("record_id", "title", "content", "source")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        """Reject missing or whitespace-only required text."""
        if not value:
            raise ValueError("Field must not be empty")
        return value

    @field_validator("metadata")
    @classmethod
    def validate_metadata(
        cls,
        value: dict[str, str],
    ) -> dict[str, str]:
        """Ensure metadata keys are non-empty."""
        if any(not key.strip() for key in value):
            raise ValueError("Metadata keys must not be empty")
        return value