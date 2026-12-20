"""Assess the quality of a normalized ingestion corpus."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from atlas_copilot.ingestion.schemas import IngestionRecord


@dataclass(frozen=True, slots=True)
class QualityReport:
    """Summarize corpus counts and data quality issues."""

    total_records: int
    document_count: int
    ticket_count: int
    source_counts: dict[str, int]
    duplicate_ids: tuple[str, ...]
    empty_content_ids: tuple[str, ...]
    ingestion_error_count: int
    is_valid: bool


def assess_corpus(
    records: Sequence[IngestionRecord],
    errors: Sequence[str] = (),
) -> QualityReport:
    """Check record uniqueness, content, and source distribution."""
    record_ids = [record.record_id for record in records]
    id_counts = Counter(record_ids)

    duplicate_ids = tuple(
        sorted(
            record_id
            for record_id, count in id_counts.items()
            if count > 1
        )
    )

    empty_content_ids = tuple(
        record.record_id
        for record in records
        if not record.content.strip()
    )

    source_counts = dict(
        sorted(
            Counter(record.source for record in records).items()
        )
    )

    document_count = sum(
        record.record_type == "document" for record in records
    )
    ticket_count = sum(
        record.record_type == "ticket" for record in records
    )

    is_valid = not duplicate_ids and not empty_content_ids

    return QualityReport(
        total_records=len(records),
        document_count=document_count,
        ticket_count=ticket_count,
        source_counts=source_counts,
        duplicate_ids=duplicate_ids,
        empty_content_ids=empty_content_ids,
        ingestion_error_count=len(errors),
        is_valid=is_valid,
    )