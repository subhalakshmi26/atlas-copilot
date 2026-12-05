
"""Generated answer domain model."""

from dataclasses import dataclass

from atlas_copilot.core.exceptions import ModelValidationError


@dataclass(frozen=True, slots=True)
class Answer:
    """An answer generated for a ticket, with optional source references."""

    answer_id: str
    ticket_id: str
    content: str
    source_document_ids: tuple[str, ...] = ()
    confidence: float | None = None

    def __post_init__(self) -> None:
        """Validate answer identity, content, references and confidence."""
        for field_name in ("answer_id", "ticket_id", "content"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ModelValidationError(
                    f"{field_name} must be a non-empty string"
                )

        if not isinstance(self.source_document_ids, tuple) or any(
            not isinstance(document_id, str) or not document_id.strip()
            for document_id in self.source_document_ids
        ):
            raise ModelValidationError(
                "source_document_ids must be a tuple of non-empty strings"
            )

        if self.confidence is not None and (
            isinstance(self.confidence, bool)
            or not isinstance(self.confidence, (int, float))
            or not 0.0 <= self.confidence <= 1.0
        ):
            raise ModelValidationError(
                "confidence must be between 0.0 and 1.0"
            )

        if self.confidence is not None:
            object.__setattr__(self, "confidence", float(self.confidence))
# Stores generated answers.
# Connects answers to support tickets.
# Stores source document references.
# Supports confidence scores between 0 and 1.
# Rejects invalid confidence values.