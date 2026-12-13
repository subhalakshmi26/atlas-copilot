
"""Support ticket domain model."""

from dataclasses import dataclass
from enum import StrEnum

from atlas_copilot.core.exceptions import ModelValidationError


class TicketStatus(StrEnum):
    """Lifecycle states supported for a support ticket."""

    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketPriority(StrEnum):
    """Priority levels supported for a support ticket."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


@dataclass(frozen=True, slots=True)
class Ticket:
    """A customer support issue tracked by Atlas Copilot."""

    ticket_id: str
    title: str
    description: str
    status: TicketStatus = TicketStatus.OPEN
    priority: TicketPriority = TicketPriority.MEDIUM
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Reject missing identifiers and malformed ticket values."""
        for field_name in ("ticket_id", "title", "description"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ModelValidationError(
                    f"{field_name} must be a non-empty string"
                )

        if not isinstance(self.status, TicketStatus):
            raise ModelValidationError("status must be a TicketStatus value")

        if not isinstance(self.priority, TicketPriority):
            raise ModelValidationError("priority must be a TicketPriority value")

        if not isinstance(self.tags, tuple) or any(
            not isinstance(tag, str) or not tag.strip()
            for tag in self.tags
        ):
            raise ModelValidationError(
                "tags must be a tuple of non-empty strings"
            )
# Stores ticket ID, title and description.
# Supports ticket status and priority.
# Stores tags.
# Rejects empty required fields.
# Prevents invalid status and priority values.
# Uses an immutable dataclass.