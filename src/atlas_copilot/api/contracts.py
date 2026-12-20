
"""Validated HTTP request and response contracts for Atlas Copilot."""

from pydantic import BaseModel, ConfigDict, Field


class IngestRequest(BaseModel):
    """Request contract for ingestion."""

    model_config = ConfigDict(extra="forbid")

    markdown_directory: str | None = Field(
        default=None,
        min_length=1,
        description="Directory containing Markdown knowledge files.",
    )

    csv_file: str | None = Field(
        default=None,
        min_length=1,
        description="Path to a CSV support-ticket export.",
    )


class HealthResponse(BaseModel):
    """Response contract for the health endpoint."""

    status: str
    service: str
    version: str


class DocumentResponse(BaseModel):
    """Response representation of a normalized record."""

    record_id: str
    record_type: str
    title: str
    content: str
    source: str
    metadata: dict[str, str]


class IngestResponse(BaseModel):
    """Response contract for ingestion."""

    records_ingested: int
    source_counts: dict[str, int]
    errors: list[str]
    documents: list[DocumentResponse]


class DocumentsResponse(BaseModel):
    """Response contract for paginated document retrieval."""

    total: int
    offset: int
    limit: int
    documents: list[DocumentResponse]

class SummarizeRequest(BaseModel):
    """Request contract for support-ticket summarization."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    ticket_text: str = Field(min_length=10, max_length=10000)
