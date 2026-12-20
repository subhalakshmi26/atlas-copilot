"""Tests for ingestion corpus quality checks."""
from typing import Literal

from atlas_copilot.ingestion.quality import assess_corpus
from atlas_copilot.ingestion.schemas import IngestionRecord


def make_record(
    record_id: str,
    record_type: Literal["document", "ticket"] = "document",
    source: str = "markdown",
) -> IngestionRecord:
    """Create a valid record for quality tests."""
    return IngestionRecord(
        record_id=record_id,
        record_type=record_type,
        title=f"Title {record_id}",
        content=f"Content {record_id}",
        source=source,
        metadata={},
    )


def test_assess_empty_corpus() -> None:
    report = assess_corpus([])

    assert report.total_records == 0
    assert report.document_count == 0
    assert report.ticket_count == 0
    assert report.source_counts == {}
    assert report.is_valid is True


def test_assess_mixed_corpus() -> None:
    records = [
        make_record("DOC-001"),
        make_record("TKT-001", "ticket", "csv"),
        make_record("TKT-002", "ticket", "rest"),
    ]

    report = assess_corpus(records)

    assert report.total_records == 3
    assert report.document_count == 1
    assert report.ticket_count == 2
    assert report.source_counts == {
        "csv": 1,
        "markdown": 1,
        "rest": 1,
    }
    assert report.is_valid is True


def test_detect_duplicate_record_ids() -> None:
    records = [
        make_record("DUP-001"),
        make_record("DUP-001", "ticket", "csv"),
    ]

    report = assess_corpus(records)

    assert report.duplicate_ids == ("DUP-001",)
    assert report.is_valid is False


def test_count_ingestion_errors() -> None:
    records = [make_record("DOC-001")]
    errors = ["One CSV row was invalid", "REST request failed"]

    report = assess_corpus(records, errors)

    assert report.ingestion_error_count == 2
    assert report.is_valid is True