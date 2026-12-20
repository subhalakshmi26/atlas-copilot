
"""Tests for ingestion Pydantic schemas."""

import pytest
from pydantic import ValidationError

from atlas_copilot.ingestion.schemas import (
    IngestionRecord,
    TicketInput,
)
from atlas_copilot.models.ticket import TicketPriority, TicketStatus


def test_ticket_input_accepts_valid_data() -> None:
    """Accept a valid incoming support ticket."""
    ticket = TicketInput(
        ticket_id="T100",
        title="Login issue",
        description="Unable to log in",
        status="open",
        priority="high",
        tags=("login", "authentication"),
    )

    assert ticket.ticket_id == "T100"
    assert ticket.status == TicketStatus.OPEN
    assert ticket.priority == TicketPriority.HIGH
    assert ticket.tags == ("login", "authentication")


def test_ticket_input_applies_defaults() -> None:
    """Apply default status, priority and tags."""
    ticket = TicketInput(
        ticket_id="T101",
        title="Password reset",
        description="Customer needs a reset",
    )

    assert ticket.status == TicketStatus.OPEN
    assert ticket.priority == TicketPriority.MEDIUM
    assert ticket.tags == ()


def test_ticket_input_rejects_empty_ticket_id() -> None:
    """Reject a ticket without an identifier."""
    with pytest.raises(ValidationError):
        TicketInput(
            ticket_id=" ",
            title="Login issue",
            description="Unable to log in",
        )


def test_ticket_input_rejects_empty_tags() -> None:
    """Reject whitespace-only tags."""
    with pytest.raises(ValidationError):
        TicketInput(
            ticket_id="T102",
            title="Login issue",
            description="Unable to log in",
            tags=("login", " "),
        )


def test_ticket_input_rejects_unexpected_fields() -> None:
    """Reject fields outside the ticket schema."""
    with pytest.raises(ValidationError):
        TicketInput(
            ticket_id="T103",
            title="Login issue",
            description="Unable to log in",
            unexpected_field="invalid",
        )


def test_ingestion_record_accepts_document() -> None:
    """Accept a normalized knowledge document."""
    record = IngestionRecord(
        record_id="DOC001",
        record_type="document",
        title="Password Policy",
        content="Use a strong password.",
        source="markdown",
        metadata={"category": "security"},
    )

    assert record.record_id == "DOC001"
    assert record.record_type == "document"
    assert record.metadata["category"] == "security"


def test_ingestion_record_accepts_ticket() -> None:
    """Accept a normalized support ticket."""
    record = IngestionRecord(
        record_id="T104",
        record_type="ticket",
        title="Email issue",
        content="Customer cannot send email.",
        source="csv",
        metadata={"priority": "high"},
    )

    assert record.record_type == "ticket"
    assert record.source == "csv"


def test_ingestion_record_rejects_empty_content() -> None:
    """Reject normalized records without content."""
    with pytest.raises(ValidationError):
        IngestionRecord(
            record_id="DOC002",
            record_type="document",
            title="Empty document",
            content=" ",
            source="markdown",
        )


def test_ingestion_record_rejects_invalid_record_type() -> None:
    """Reject unsupported record types."""
    with pytest.raises(ValidationError):
        IngestionRecord(
            record_id="DOC003",
            record_type="image",
            title="Invalid record",
            content="Some content",
            source="unknown",
        )


def test_ingestion_record_rejects_empty_metadata_key() -> None:
    """Reject metadata with an empty key."""
    with pytest.raises(ValidationError):
        IngestionRecord(
            record_id="DOC004",
            record_type="document",
            title="Policy",
            content="Policy content",
            source="markdown",
            metadata={" ": "security"},
        )