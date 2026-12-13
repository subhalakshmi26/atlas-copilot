
"""Agent execution domain model."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

from atlas_copilot.core.exceptions import ModelValidationError


class AgentRunStatus(StrEnum):
    """Execution states for an agent run."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


_TERMINAL_STATUSES = {
    AgentRunStatus.SUCCEEDED,
    AgentRunStatus.FAILED,
    AgentRunStatus.CANCELLED,
}


@dataclass(frozen=True, slots=True)
class AgentRun:
    """One execution of an Atlas Copilot agent against a support ticket."""

    run_id: str
    agent_name: str
    input_ticket_id: str
    status: AgentRunStatus = AgentRunStatus.PENDING
    started_at: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )
    finished_at: datetime | None = None
    error_message: str | None = None

    def __post_init__(self) -> None:
        """Validate identifiers, timestamps and lifecycle consistency."""
        for field_name in ("run_id", "agent_name", "input_ticket_id"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ModelValidationError(
                    f"{field_name} must be a non-empty string"
                )

        if not isinstance(self.status, AgentRunStatus):
            raise ModelValidationError(
                "status must be an AgentRunStatus value"
            )

        if (
            not isinstance(self.started_at, datetime)
            or self.started_at.tzinfo is None
        ):
            raise ModelValidationError(
                "started_at must be a timezone-aware datetime"
            )

        if self.finished_at is not None:
            if (
                not isinstance(self.finished_at, datetime)
                or self.finished_at.tzinfo is None
            ):
                raise ModelValidationError(
                    "finished_at must be a timezone-aware datetime"
                )

            if self.finished_at < self.started_at:
                raise ModelValidationError(
                    "finished_at cannot be earlier than started_at"
                )

        if (
            self.status in _TERMINAL_STATUSES
        ) != (self.finished_at is not None):
            raise ModelValidationError(
                "terminal runs require finished_at; "
                "non-terminal runs must not have it"
            )

        if self.error_message is not None and (
            not isinstance(self.error_message, str)
            or not self.error_message.strip()
        ):
            raise ModelValidationError(
                "error_message must be a non-empty string when provided"
            )

        if (
            self.status == AgentRunStatus.FAILED
            and self.error_message is None
        ):
            raise ModelValidationError(
                "failed runs must include an error_message"
            )

# Tracks agent execution.
# Supports five lifecycle statuses.
# Records start and finish timestamps.
# Requires timezone-aware timestamps.
# Prevents finish time from preceding start time.
# Requires an error message for failed runs.