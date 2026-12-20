
"""Load and validate support tickets from CSV files."""

import csv
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from atlas_copilot.ingestion.schemas import TicketInput
from atlas_copilot.models.ticket import (
    Ticket,
    TicketPriority,
    TicketStatus,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class CSVLoadResult:
    """Tickets successfully loaded and errors encountered."""

    tickets: tuple[Ticket, ...]
    errors: tuple[str, ...]


def _get_required_value(
    row: dict[str, str | None],
    field: str,
) -> str:
    """Return a required CSV value or raise a validation error."""
    value = row.get(field)

    if value is None:
        raise ValueError(f"Missing value for {field}")

    return value


def load_tickets_csv(file_path: Path) -> CSVLoadResult:
    """Load valid tickets while isolating malformed CSV rows."""
    tickets: list[Ticket] = []
    errors: list[str] = []
    seen_ids: set[str] = set()

    if not file_path.is_file():
        message = f"CSV file does not exist: {file_path}"
        logger.warning(message)
        return CSVLoadResult(tickets=(), errors=(message,))

    try:
        with file_path.open(
            mode="r",
            encoding="utf-8-sig",
            newline="",
        ) as csv_file:
            reader = csv.DictReader(csv_file)

            required_headers = {
                "ticket_id",
                "title",
                "description",
                "status",
                "priority",
                "tags",
            }

            headers = set(reader.fieldnames or [])
            missing_headers = required_headers - headers

            if missing_headers:
                message = (
                    "CSV is missing required columns: "
                    f"{', '.join(sorted(missing_headers))}"
                )
                logger.warning(message)
                return CSVLoadResult(tickets=(), errors=(message,))

            for row in reader:
                row_number = reader.line_num

                try:
                    if None in row:
                        raise ValueError("Row contains extra columns")

                    raw_tags = row.get("tags") or ""
                    tags = tuple(
                        tag.strip()
                        for tag in raw_tags.split(";")
                        if tag.strip()
                    )

                    raw_status = _get_required_value(row, "status").strip().lower()
                    raw_priority = _get_required_value(row, "priority").strip().lower()
                        
                    if not raw_status:
                        raw_status = "open"
                    if not raw_priority:
                        raw_priority = "medium"

                    ticket_data = TicketInput(
                        ticket_id=_get_required_value(row, "ticket_id"),
                        title=_get_required_value(row, "title"),
                        description=_get_required_value(row, "description"),
                        status=cast(TicketStatus, raw_status),
                        priority=cast(TicketPriority, raw_priority),
                        tags=tags,
                    )

                    if ticket_data.ticket_id in seen_ids:
                        raise ValueError(
                            f"Duplicate ticket ID: {ticket_data.ticket_id}"
                        )

                    ticket = Ticket(
                        ticket_id=ticket_data.ticket_id,
                        title=ticket_data.title,
                        description=ticket_data.description,
                        status=ticket_data.status,
                        priority=ticket_data.priority,
                        tags=ticket_data.tags,
                    )

                    tickets.append(ticket)
                    seen_ids.add(ticket.ticket_id)

                except (ValidationError, ValueError, TypeError) as exc:
                    message = f"Skipped CSV row {row_number}: {exc}"
                    errors.append(message)
                    logger.warning(message)

    except (OSError, UnicodeError, csv.Error) as exc:
        message = f"Unable to read CSV file {file_path}: {exc}"
        errors.append(message)
        logger.warning(message)

    return CSVLoadResult(
        tickets=tuple(tickets),
        errors=tuple(errors),
    )