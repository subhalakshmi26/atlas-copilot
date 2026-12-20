
"""Coordinate ingestion from Markdown, CSV, and REST sources."""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx

from atlas_copilot.ingestion.config import (
    IngestionConfig,
    load_ingestion_config,
)
from atlas_copilot.ingestion.csv_loader import load_tickets_csv
from atlas_copilot.ingestion.markdown_loader import load_markdown_directory
from atlas_copilot.ingestion.rest_loader import load_tickets_rest
from atlas_copilot.ingestion.schemas import IngestionRecord
from atlas_copilot.models.document import Document
from atlas_copilot.models.ticket import Ticket

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class IngestionResult:
    """Normalized corpus, source counts, and ingestion errors."""

    records: tuple[IngestionRecord, ...]
    source_counts: dict[str, int]
    errors: tuple[str, ...]


def _document_to_record(document: Document) -> IngestionRecord:
    """Normalize a knowledge document."""
    return IngestionRecord(
        record_id=document.document_id,
        record_type="document",
        title=document.title,
        content=document.content,
        source=document.source,
        metadata=dict(document.metadata),
    )


def _ticket_to_record(
    ticket: Ticket,
    source: str,
) -> IngestionRecord:
    """Normalize a support ticket."""
    return IngestionRecord(
        record_id=ticket.ticket_id,
        record_type="ticket",
        title=ticket.title,
        content=ticket.description,
        source=source,
        metadata={
            "status": ticket.status.value,
            "priority": ticket.priority.value,
            "tags": ";".join(ticket.tags),
        },
    )


def run_ingestion(
    markdown_directory: Path | None = None,
    csv_file: Path | None = None,
    rest_config: IngestionConfig | None = None,
    rest_client: httpx.Client | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> IngestionResult:
    """Load available sources into one validated corpus."""
    records: list[IngestionRecord] = []
    errors: list[str] = []
    source_counts: dict[str, int] = {
        "markdown": 0,
        "csv": 0,
        "rest": 0,
    }

    if markdown_directory is not None:
        markdown_result = load_markdown_directory(markdown_directory)
        records.extend(
            _document_to_record(document)
            for document in markdown_result.documents
        )
        errors.extend(markdown_result.errors)
        source_counts["markdown"] = len(markdown_result.documents)

    if csv_file is not None:
        csv_result = load_tickets_csv(csv_file)
        records.extend(
            _ticket_to_record(ticket, "csv")
            for ticket in csv_result.tickets
        )
        errors.extend(csv_result.errors)
        source_counts["csv"] = len(csv_result.tickets)

    try:
        settings = rest_config or load_ingestion_config()

        if settings.rest_api_url:
            rest_result = load_tickets_rest(
                config=settings,
                client=rest_client,
                sleep=sleep,
            )
            records.extend(
                _ticket_to_record(ticket, "rest")
                for ticket in rest_result.tickets
            )
            errors.extend(rest_result.errors)
            source_counts["rest"] = len(rest_result.tickets)

    except (ValueError, httpx.HTTPError) as exc:
        message = f"REST ingestion configuration or execution failed: {exc}"
        errors.append(message)
        logger.warning(message)

    return IngestionResult(
        records=tuple(records),
        source_counts=source_counts,
        errors=tuple(errors),
    )