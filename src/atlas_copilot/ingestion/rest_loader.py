
"""Load and validate support tickets from a paginated REST API."""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx
from pydantic import ValidationError

from atlas_copilot.ingestion.config import (
    IngestionConfig,
    load_ingestion_config,
)
from atlas_copilot.ingestion.schemas import TicketInput
from atlas_copilot.models.ticket import Ticket

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RESTLoadResult:
    """Tickets successfully loaded and errors encountered."""

    tickets: tuple[Ticket, ...]
    errors: tuple[str, ...]


def _get_page(
    client: httpx.Client,
    endpoint: str,
    page: int,
    max_retries: int,
    backoff_factor: float,
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """Fetch one API page with retries and exponential backoff."""
    for attempt in range(max_retries + 1):
        try:
            response = client.get(endpoint, params={"page": page})
            response.raise_for_status()

            payload = response.json()

            if not isinstance(payload, dict):
                raise ValueError("API response must be a JSON object")

            return payload

        except (httpx.TimeoutException, httpx.TransportError) as exc:
            if attempt == max_retries:
                raise

            delay = backoff_factor * (2**attempt)
            logger.warning(
                "REST request failed on attempt %s. Retrying in %s seconds: %s",
                attempt + 1,
                delay,
                exc,
            )
            sleep(delay)

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code

            if status_code != 429 and status_code < 500:
                raise

            if attempt == max_retries:
                raise

            delay = backoff_factor * (2**attempt)
            logger.warning(
                "REST API returned HTTP %s. Retrying in %s seconds.",
                status_code,
                delay,
            )
            sleep(delay)

    raise RuntimeError("REST request exhausted its retry attempts")


def load_tickets_rest(
    endpoint: str | None = None,
    timeout: float | None = None,
    max_retries: int | None = None,
    backoff_factor: float | None = None,
    max_pages: int | None = None,
    client: httpx.Client | None = None,
    sleep: Callable[[float], None] = time.sleep,
    config: IngestionConfig | None = None,
) -> RESTLoadResult:
    """Load paginated tickets using explicit or environment configuration."""
    settings = config or load_ingestion_config()

    active_endpoint = endpoint or settings.rest_api_url
    active_timeout = (
        settings.rest_timeout if timeout is None else timeout
    )
    active_retries = (
        settings.rest_max_retries if max_retries is None else max_retries
    )
    active_backoff = (
        settings.rest_backoff_factor
        if backoff_factor is None
        else backoff_factor
    )
    active_max_pages = (
        settings.rest_max_pages if max_pages is None else max_pages
    )

    if not active_endpoint or not active_endpoint.strip():
        raise ValueError("API endpoint must not be empty")

    if active_timeout <= 0:
        raise ValueError("Timeout must be greater than zero")

    if active_retries < 0:
        raise ValueError("Maximum retries cannot be negative")

    if active_backoff < 0:
        raise ValueError("Backoff factor cannot be negative")

    if active_max_pages < 1:
        raise ValueError("Maximum pages must be at least one")

    headers = (
        {"Authorization": f"Bearer {settings.rest_api_key}"}
        if settings.rest_api_key
        else None
    )

    owns_client = client is None
    active_client = (
        client
        if client is not None
        else httpx.Client(timeout=active_timeout, headers=headers)
    )

    tickets: list[Ticket] = []
    errors: list[str] = []
    seen_ids: set[str] = set()
    page = 1

    try:
        while page <= active_max_pages:
            try:
                payload = _get_page(
                    client=active_client,
                    endpoint=active_endpoint,
                    page=page,
                    max_retries=active_retries,
                    backoff_factor=active_backoff,
                    sleep=sleep,
                )

            except (httpx.HTTPError, ValueError, RuntimeError) as exc:
                message = f"Unable to load REST API page {page}: {exc}"
                errors.append(message)
                logger.warning(message)
                break

            items = payload.get("items")

            if not isinstance(items, list):
                message = f"Invalid or missing items in REST API page {page}"
                errors.append(message)
                logger.warning(message)
                break

            for index, item in enumerate(items):
                try:
                    ticket_data = TicketInput.model_validate(item)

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
                    message = (
                        f"Skipped REST page {page}, record {index + 1}: {exc}"
                    )
                    errors.append(message)
                    logger.warning(message)

            next_page = payload.get("next_page")

            if next_page is None:
                break

            if (
                not isinstance(next_page, int)
                or isinstance(next_page, bool)
                or next_page <= page
            ):
                message = f"Invalid next_page value in REST API page {page}"
                errors.append(message)
                logger.warning(message)
                break

            page = next_page

        else:
            message = (
                f"REST API exceeded maximum page limit: {active_max_pages}"
            )
            errors.append(message)
            logger.warning(message)

    finally:
        if owns_client:
            active_client.close()

    return RESTLoadResult(
        tickets=tuple(tickets),
        errors=tuple(errors),
    )
