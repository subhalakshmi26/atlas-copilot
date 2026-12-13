
"""Knowledge document domain model."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from atlas_copilot.core.exceptions import ModelValidationError


@dataclass(frozen=True, slots=True)
class Document:
    """A source document that can be ingested into the knowledge base."""

    document_id: str
    title: str
    content: str
    source: str
    metadata: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate required text and make metadata read-only."""
        for field_name in ("document_id", "title", "content", "source"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ModelValidationError(
                    f"{field_name} must be a non-empty string"
                )

        if not isinstance(self.metadata, Mapping):
            raise ModelValidationError(
                "metadata must be a mapping of strings to strings"
            )

        if any(
            not isinstance(key, str)
            or not key.strip()
            or not isinstance(value, str)
            for key, value in self.metadata.items()
        ):
            raise ModelValidationError(
                "metadata keys must be non-empty strings "
                "and values must be strings"
            )

        object.__setattr__(
            self,
            "metadata",
            MappingProxyType(dict(self.metadata)),
        )
# - Represents knowledge documents.
# - Stores document ID, title, content and source.
# - Supports metadata.
# - Validates mandatory fields.
# - Makes metadata read-only.
# The read-only metadata is important 
# because a frozen dataclass alone doesn't prevent modification of a mutable dictionary
# stored inside it.