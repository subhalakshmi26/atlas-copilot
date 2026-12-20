
"""Tests for CSV ticket ingestion."""

from pathlib import Path

from atlas_copilot.ingestion.csv_loader import load_tickets_csv
from atlas_copilot.models.ticket import TicketPriority, TicketStatus


def test_load_valid_csv(tmp_path: Path) -> None:
    """Load all valid tickets and preserve their fields."""
    csv_file = tmp_path / "tickets.csv"
    csv_file.write_text(
        "ticket_id,title,description,status,priority,tags\n"
        "TKT-001,Login issue,Cannot log in,OPEN,HIGH,login;authentication\n"
        "TKT-002,Payment failure,Payment failed,IN_PROGRESS,URGENT,payment;billing\n",
        encoding="utf-8",
    )

    result = load_tickets_csv(csv_file)

    assert len(result.tickets) == 2
    assert result.errors == ()
    assert result.tickets[0].ticket_id == "TKT-001"
    assert result.tickets[0].status == TicketStatus.OPEN
    assert result.tickets[0].priority == TicketPriority.HIGH
    assert result.tickets[0].tags == ("login", "authentication")


def test_load_empty_tags(tmp_path: Path) -> None:
    """Allow tickets without tags."""
    csv_file = tmp_path / "tickets.csv"
    csv_file.write_text(
        "ticket_id,title,description,status,priority,tags\n"
        "TKT-001,Login issue,Cannot log in,OPEN,HIGH,\n",
        encoding="utf-8",
    )

    result = load_tickets_csv(csv_file)

    assert len(result.tickets) == 1
    assert result.tickets[0].tags == ()
    assert result.errors == ()


def test_apply_default_status_and_priority(tmp_path: Path) -> None:
    """Apply defaults when status and priority are blank."""
    csv_file = tmp_path / "tickets.csv"
    csv_file.write_text(
        "ticket_id,title,description,status,priority,tags\n"
        "TKT-001,Login issue,Cannot log in,,,login\n",
        encoding="utf-8",
    )

    result = load_tickets_csv(csv_file)

    assert len(result.tickets) == 1
    assert result.tickets[0].status == TicketStatus.OPEN
    assert result.tickets[0].priority == TicketPriority.MEDIUM


def test_skip_invalid_row_and_continue(tmp_path: Path) -> None:
    """Skip an invalid row and continue loading valid rows."""
    csv_file = tmp_path / "tickets.csv"
    csv_file.write_text(
        "ticket_id,title,description,status,priority,tags\n"
        "TKT-001,Valid ticket,Valid description,OPEN,HIGH,login\n"
        "TKT-002,,Missing title,OPEN,LOW,account\n"
        "TKT-003,Another valid ticket,Valid description,RESOLVED,MEDIUM,payment\n",
        encoding="utf-8",
    )

    result = load_tickets_csv(csv_file)

    assert len(result.tickets) == 2
    assert result.tickets[0].ticket_id == "TKT-001"
    assert result.tickets[1].ticket_id == "TKT-003"
    assert len(result.errors) == 1


def test_skip_duplicate_ticket_id(tmp_path: Path) -> None:
    """Reject duplicate ticket IDs."""
    csv_file = tmp_path / "tickets.csv"
    csv_file.write_text(
        "ticket_id,title,description,status,priority,tags\n"
        "TKT-001,First ticket,Description,OPEN,HIGH,login\n"
        "TKT-001,Duplicate ticket,Description,OPEN,LOW,account\n",
        encoding="utf-8",
    )

    result = load_tickets_csv(csv_file)

    assert len(result.tickets) == 1
    assert len(result.errors) == 1
    assert "Duplicate ticket ID" in result.errors[0]


def test_skip_invalid_status(tmp_path: Path) -> None:
    """Reject an unsupported ticket status."""
    csv_file = tmp_path / "tickets.csv"
    csv_file.write_text(
        "ticket_id,title,description,status,priority,tags\n"
        "TKT-001,Invalid status,Description,UNKNOWN,HIGH,login\n",
        encoding="utf-8",
    )

    result = load_tickets_csv(csv_file)

    assert result.tickets == ()
    assert len(result.errors) == 1


def test_skip_invalid_priority(tmp_path: Path) -> None:
    """Reject an unsupported ticket priority."""
    csv_file = tmp_path / "tickets.csv"
    csv_file.write_text(
        "ticket_id,title,description,status,priority,tags\n"
        "TKT-001,Invalid priority,Description,OPEN,CRITICAL,login\n",
        encoding="utf-8",
    )

    result = load_tickets_csv(csv_file)

    assert result.tickets == ()
    assert len(result.errors) == 1


def test_skip_row_with_extra_columns(tmp_path: Path) -> None:
    """Skip rows containing unexpected extra columns."""
    csv_file = tmp_path / "tickets.csv"
    csv_file.write_text(
        "ticket_id,title,description,status,priority,tags\n"
        "TKT-001,Login issue,Description,OPEN,HIGH,login,unexpected\n"
        "TKT-002,Payment issue,Description,OPEN,LOW,payment\n",
        encoding="utf-8",
    )

    result = load_tickets_csv(csv_file)

    assert len(result.tickets) == 1
    assert result.tickets[0].ticket_id == "TKT-002"
    assert len(result.errors) == 1


def test_missing_required_columns(tmp_path: Path) -> None:
    """Reject a CSV file missing required headers."""
    csv_file = tmp_path / "tickets.csv"
    csv_file.write_text(
        "ticket_id,title,description\n"
        "TKT-001,Login issue,Description\n",
        encoding="utf-8",
    )

    result = load_tickets_csv(csv_file)

    assert result.tickets == ()
    assert len(result.errors) == 1
    assert "missing required columns" in result.errors[0]


def test_missing_required_value(tmp_path: Path) -> None:
    """Skip a row with a missing required CSV value."""
    csv_file = tmp_path / "tickets.csv"
    csv_file.write_text(
        "ticket_id,title,description,status,priority,tags\n"
        "TKT-001,Login issue\n",
        encoding="utf-8",
    )

    result = load_tickets_csv(csv_file)

    assert result.tickets == ()
    assert len(result.errors) == 1
    assert "Missing value" in result.errors[0]


def test_missing_csv_file(tmp_path: Path) -> None:
    """Return an error when the CSV file does not exist."""
    result = load_tickets_csv(tmp_path / "missing.csv")

    assert result.tickets == ()
    assert len(result.errors) == 1
    assert "does not exist" in result.errors[0]


def test_invalid_utf8_file(tmp_path: Path) -> None:
    """Handle files that cannot be decoded as UTF-8."""
    csv_file = tmp_path / "invalid.csv"
    csv_file.write_bytes(b"\xff\xfe\xfa")

    result = load_tickets_csv(csv_file)

    assert result.tickets == ()
    assert len(result.errors) == 1
    assert "Unable to read CSV file" in result.errors[0]


def test_empty_csv_file(tmp_path: Path) -> None:
    """Report missing headers for an empty CSV file."""
    csv_file = tmp_path / "empty.csv"
    csv_file.write_text("", encoding="utf-8")

    result = load_tickets_csv(csv_file)

    assert result.tickets == ()
    assert len(result.errors) == 1
    assert "missing required columns" in result.errors[0]