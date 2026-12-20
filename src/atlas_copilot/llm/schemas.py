"""Validated structured output contracts for LLM summaries."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Severity(StrEnum):
    """Supported support-ticket severity levels."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class TicketCategory(StrEnum):
    """Supported support-ticket categories."""

    AUTHENTICATION = "AUTHENTICATION"
    BILLING = "BILLING"
    TECHNICAL = "TECHNICAL"
    ACCOUNT = "ACCOUNT"
    GENERAL = "GENERAL"


class TicketSummary(BaseModel):
    """Schema-validated summary returned by the language model."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    severity: Severity
    category: TicketCategory
    entities: list[str] = Field(min_length=1, max_length=20)
    summary: str = Field(min_length=10, max_length=1000)