"""Tests for Atlas Copilot domain models."""

from datetime import UTC, datetime, timedelta

import pytest

from atlas_copilot.core.exceptions import ModelValidationError
from atlas_copilot.models import (
    AgentRun,
    AgentRunStatus,
    Answer,
    Document,
    Ticket,
    TicketPriority,
    TicketStatus,
)


def test_ticket_accepts_valid_values() -> None:
    ticket = Ticket(
        ticket_id="T-100",
        title="Login issue",
        description="User cannot sign in",
        priority=TicketPriority.HIGH,
        tags=("login", "access"),
    )
    assert ticket.status is TicketStatus.OPEN
    assert ticket.priority is TicketPriority.HIGH
    assert ticket.tags == ("login", "access")


@pytest.mark.parametrize("field", ["ticket_id", "title", "description"])
def test_ticket_rejects_empty_required_fields(field: str) -> None:
    values = {
        "ticket_id": "T-1",
        "title": "Title",
        "description": "Details",
    }
    values[field] = " "
    with pytest.raises(ModelValidationError):
        Ticket(**values)


def test_ticket_rejects_invalid_status_and_tags() -> None:
    with pytest.raises(ModelValidationError, match="status"):
        Ticket("T-1", "Title", "Details", status="open")  # type: ignore[arg-type]

    with pytest.raises(ModelValidationError, match="tags"):
        Ticket("T-1", "Title", "Details", tags=("valid", " "))


def test_ticket_rejects_non_string_tag() -> None:
    with pytest.raises(ModelValidationError, match="tags"):
        Ticket(
            "T-1",
            "Title",
            "Details",
            tags=("valid", 42),  # type: ignore[arg-type]
        )


def test_document_accepts_valid_values_and_freezes_metadata() -> None:
    metadata = {"department": "support"}
    document = Document("D-1", "Runbook", "Restart service", "wiki", metadata)

    metadata["department"] = "changed"

    assert document.metadata["department"] == "support"

    with pytest.raises(TypeError):
        document.metadata["owner"] = "team"  # type: ignore[index]


@pytest.mark.parametrize(
    "field",
    ["document_id", "title", "content", "source"],
)
def test_document_rejects_empty_required_fields(field: str) -> None:
    values = {
        "document_id": "D-1",
        "title": "Title",
        "content": "Content",
        "source": "wiki",
    }
    values[field] = ""

    with pytest.raises(ModelValidationError):
        Document(**values)


def test_document_rejects_invalid_metadata() -> None:
    with pytest.raises(ModelValidationError, match="metadata"):
        Document("D-1", "Title", "Content", "wiki", {"": "value"})


def test_document_rejects_non_mapping_metadata() -> None:
    with pytest.raises(ModelValidationError, match="metadata"):
        Document(
            "D-1",
            "Title",
            "Content",
            "wiki",
            metadata=[],  # type: ignore[arg-type]
        )


def test_answer_accepts_valid_values() -> None:
    answer = Answer(
        "A-1",
        "T-1",
        "Try resetting your password",
        ("D-1",),
        0.95,
    )
    assert answer.confidence == 0.95
    assert answer.source_document_ids == ("D-1",)


@pytest.mark.parametrize("confidence", [-0.1, 1.1, True])
def test_answer_rejects_invalid_confidence(confidence: float) -> None:
    with pytest.raises(ModelValidationError, match="confidence"):
        Answer("A-1", "T-1", "Answer", confidence=confidence)


def test_answer_rejects_empty_source_reference() -> None:
    with pytest.raises(ModelValidationError, match="source_document_ids"):
        Answer(
            "A-1",
            "T-1",
            "Answer",
            source_document_ids=("D-1", " "),
        )


def test_answer_rejects_blank_required_fields() -> None:
    with pytest.raises(ModelValidationError, match="answer_id"):
        Answer(" ", "T-1", "Answer")


def test_agent_run_accepts_pending_and_successful_states() -> None:
    start = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)

    pending = AgentRun(
        "R-1", "support-agent", "T-1", started_at=start
    )

    completed = AgentRun(
        "R-2",
        "support-agent",
        "T-1",
        status=AgentRunStatus.SUCCEEDED,
        started_at=start,
        finished_at=start + timedelta(seconds=3),
    )

    assert pending.status is AgentRunStatus.PENDING
    assert completed.finished_at == start + timedelta(seconds=3)


def test_agent_run_rejects_naive_timestamp() -> None:
    with pytest.raises(ModelValidationError, match="timezone-aware"):
        AgentRun(
            "R-1",
            "agent",
            "T-1",
            started_at=datetime(2026, 12, 5),
        )


def test_agent_run_rejects_inconsistent_terminal_state() -> None:
    with pytest.raises(ModelValidationError, match="terminal runs"):
        AgentRun(
            "R-1",
            "agent",
            "T-1",
            status=AgentRunStatus.SUCCEEDED,
        )


def test_failed_agent_run_requires_error_message() -> None:
    start = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)

    with pytest.raises(ModelValidationError, match="error_message"):
        AgentRun(
            "R-1",
            "agent",
            "T-1",
            status=AgentRunStatus.FAILED,
            started_at=start,
            finished_at=start + timedelta(seconds=1),
        )


def test_agent_run_rejects_finish_before_start() -> None:
    start = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)

    with pytest.raises(ModelValidationError, match="earlier"):
        AgentRun(
            "R-1",
            "agent",
            "T-1",
            status=AgentRunStatus.CANCELLED,
            started_at=start,
            finished_at=start - timedelta(seconds=1),
        )


def test_agent_run_rejects_blank_identifiers() -> None:
    with pytest.raises(ModelValidationError, match="agent_name"):
        AgentRun("R-1", " ", "T-1")


def test_agent_run_rejects_invalid_error_message() -> None:
    start = datetime.now(UTC)

    with pytest.raises(ModelValidationError, match="error_message"):
        AgentRun(
            "R-1",
            "agent",
            "T-1",
            status=AgentRunStatus.FAILED,
            started_at=start,
            finished_at=start + timedelta(seconds=1),
            error_message=" ",
        )

# Additional Ticket validation tests

def test_ticket_rejects_invalid_priority() -> None:
    with pytest.raises(ModelValidationError, match="priority"):
        Ticket(
            "T-1",
            "Title",
            "Details",
            priority="high",  # type: ignore[arg-type]
        )


def test_ticket_rejects_tags_that_are_not_a_tuple() -> None:
    with pytest.raises(ModelValidationError, match="tags"):
        Ticket(
            "T-1",
            "Title",
            "Details",
            tags=["login"],  # type: ignore[arg-type]
        )


# Additional Document validation tests

def test_document_rejects_non_string_metadata_key() -> None:
    with pytest.raises(ModelValidationError, match="metadata"):
        Document(
            "D-1",
            "Title",
            "Content",
            "wiki",
            {1: "value"},  # type: ignore[dict-item]
        )


def test_document_rejects_non_string_metadata_value() -> None:
    with pytest.raises(ModelValidationError, match="metadata"):
        Document(
            "D-1",
            "Title",
            "Content",
            "wiki",
            {"owner": 123},  # type: ignore[dict-item]
        )


# Additional Answer validation tests

@pytest.mark.parametrize(
    ("answer_id", "ticket_id", "content"),
    [
        ("", "T-1", "Answer"),
        ("A-1", " ", "Answer"),
        ("A-1", "T-1", ""),
    ],
)
def test_answer_rejects_empty_required_values(
    answer_id: str,
    ticket_id: str,
    content: str,
) -> None:
    with pytest.raises(ModelValidationError):
        Answer(answer_id, ticket_id, content)


def test_answer_rejects_non_tuple_source_ids() -> None:
    with pytest.raises(ModelValidationError, match="source_document_ids"):
        Answer(
            "A-1",
            "T-1",
            "Answer",
            source_document_ids=["D-1"],  # type: ignore[arg-type]
        )


def test_answer_rejects_non_string_source_id() -> None:
    with pytest.raises(ModelValidationError, match="source_document_ids"):
        Answer(
            "A-1",
            "T-1",
            "Answer",
            source_document_ids=("D-1", 123),  # type: ignore[arg-type]
        )


def test_answer_rejects_non_numeric_confidence() -> None:
    with pytest.raises(ModelValidationError, match="confidence"):
        Answer(
            "A-1",
            "T-1",
            "Answer",
            confidence="high",  # type: ignore[arg-type]
        )


# Additional AgentRun validation tests

@pytest.mark.parametrize(
    ("run_id", "agent_name", "ticket_id"),
    [
        ("", "agent", "T-1"),
        ("R-1", " ", "T-1"),
        ("R-1", "agent", ""),
    ],
)
def test_agent_run_rejects_empty_identifiers(
    run_id: str,
    agent_name: str,
    ticket_id: str,
) -> None:
    with pytest.raises(ModelValidationError):
        AgentRun(run_id, agent_name, ticket_id)


def test_agent_run_rejects_invalid_status() -> None:
    with pytest.raises(ModelValidationError, match="status"):
        AgentRun(
            "R-1",
            "agent",
            "T-1",
            status="running",  # type: ignore[arg-type]
        )


def test_agent_run_rejects_non_datetime_start() -> None:
    with pytest.raises(ModelValidationError, match="started_at"):
        AgentRun(
            "R-1",
            "agent",
            "T-1",
            started_at="now",  # type: ignore[arg-type]
        )


def test_agent_run_rejects_naive_finish_time() -> None:
    start = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)

    with pytest.raises(ModelValidationError, match="timezone-aware"):
        AgentRun(
            "R-1",
            "agent",
            "T-1",
            status=AgentRunStatus.SUCCEEDED,
            started_at=start,
            finished_at=datetime(2026, 12, 5, 10, 0),
        )


def test_agent_run_rejects_finish_time_for_running_status() -> None:
    start = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)

    with pytest.raises(ModelValidationError, match="terminal runs"):
        AgentRun(
            "R-1",
            "agent",
            "T-1",
            status=AgentRunStatus.RUNNING,
            started_at=start,
            finished_at=start + timedelta(seconds=1),
        )


def test_agent_run_rejects_non_string_error_message() -> None:
    start = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)

    with pytest.raises(ModelValidationError, match="error_message"):
        AgentRun(
            "R-1",
            "agent",
            "T-1",
            status=AgentRunStatus.FAILED,
            started_at=start,
            finished_at=start + timedelta(seconds=1),
            error_message=123,  # type: ignore[arg-type]
        )

# This gives us tests for:
# - Valid Ticket, Document, Answer and AgentRun objects.
# - Empty and invalid fields.
# - Invalid enum values.
# - Metadata immutability.
# - Invalid confidence scores.
# - Agent lifecycle validation.
# - Timestamp validation.