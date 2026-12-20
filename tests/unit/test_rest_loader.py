
"""Unit tests for the paginated REST ticket loader."""

import httpx
import pytest

from atlas_copilot.ingestion.rest_loader import load_tickets_rest


def create_client(
    handler: httpx.MockTransport,
) -> httpx.Client:
    """Create an HTTP client using a mocked transport."""
    return httpx.Client(transport=handler)


def valid_ticket(ticket_id: str = "TKT-001") -> dict[str, object]:
    """Return a valid API ticket record."""
    return {
        "ticket_id": ticket_id,
        "title": "Login issue",
        "description": "Unable to log in",
        "status": "open",
        "priority": "high",
        "tags": ["login", "authentication"],
    }


def test_load_single_page() -> None:
    """Load valid tickets from a single API page."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"items": [valid_ticket()], "next_page": None},
        )

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
        )

    assert len(result.tickets) == 1
    assert result.tickets[0].ticket_id == "TKT-001"
    assert result.errors == ()


def test_load_multiple_pages() -> None:
    """Load tickets across multiple API pages."""

    def handler(request: httpx.Request) -> httpx.Response:
        page = request.url.params.get("page")

        if page == "1":
            return httpx.Response(
                200,
                json={
                    "items": [valid_ticket("TKT-001")],
                    "next_page": 2,
                },
            )

        return httpx.Response(
            200,
            json={
                "items": [valid_ticket("TKT-002")],
                "next_page": None,
            },
        )

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
        )

    assert len(result.tickets) == 2
    assert result.errors == ()


def test_skip_invalid_record_and_continue() -> None:
    """Skip malformed records without losing valid records."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "items": [
                    valid_ticket("TKT-001"),
                    {"ticket_id": "", "title": "Invalid"},
                    valid_ticket("TKT-003"),
                ],
                "next_page": None,
            },
        )

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
        )

    assert len(result.tickets) == 2
    assert len(result.errors) == 1


def test_skip_duplicate_ticket_ids() -> None:
    """Reject duplicate ticket IDs."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "items": [
                    valid_ticket("TKT-001"),
                    valid_ticket("TKT-001"),
                ],
                "next_page": None,
            },
        )

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
        )

    assert len(result.tickets) == 1
    assert len(result.errors) == 1
    assert "Duplicate ticket ID" in result.errors[0]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"items": "invalid"},
        {"items": None},
    ],
)
def test_invalid_items_field(
    payload: dict[str, object],
) -> None:
    """Stop processing when the items field is invalid."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
        )

    assert result.tickets == ()
    assert len(result.errors) == 1


def test_invalid_json_response() -> None:
    """Handle malformed JSON without crashing."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=b"invalid-json",
            headers={"Content-Type": "application/json"},
        )

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
        )

    assert result.tickets == ()
    assert len(result.errors) == 1


def test_retry_after_server_error() -> None:
    """Retry a server error and load the successful response."""
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            return httpx.Response(503)

        return httpx.Response(
            200,
            json={"items": [valid_ticket()], "next_page": None},
        )

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
            max_retries=2,
            backoff_factor=0.5,
            sleep=delays.append,
        )

    assert len(result.tickets) == 1
    assert attempts == 2
    assert delays == [0.5]


def test_retry_after_rate_limit() -> None:
    """Retry HTTP 429 responses."""
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            return httpx.Response(429)

        return httpx.Response(
            200,
            json={"items": [valid_ticket()], "next_page": None},
        )

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
            max_retries=2,
            sleep=delays.append,
        )

    assert len(result.tickets) == 1
    assert attempts == 2
    assert delays == [0.5]


def test_stop_after_non_retryable_client_error() -> None:
    """Do not retry non-retryable HTTP 4xx responses."""
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(400)

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
            max_retries=3,
            sleep=delays.append,
        )

    assert result.tickets == ()
    assert len(result.errors) == 1
    assert attempts == 1
    assert delays == []


def test_retry_after_timeout() -> None:
    """Retry a timeout and preserve the successful result."""
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1

        if attempts == 1:
            raise httpx.ReadTimeout(
                "Request timed out",
                request=request,
            )

        return httpx.Response(
            200,
            json={"items": [valid_ticket()], "next_page": None},
        )

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
            max_retries=2,
            sleep=delays.append,
        )

    assert len(result.tickets) == 1
    assert attempts == 2
    assert delays == [0.5]


def test_stop_after_retry_exhaustion() -> None:
    """Return an error when all retry attempts fail."""
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(503)

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
            max_retries=2,
            sleep=delays.append,
        )

    assert result.tickets == ()
    assert len(result.errors) == 1
    assert attempts == 3
    assert delays == [0.5, 1.0]


def test_preserve_records_when_later_page_fails() -> None:
    """Keep valid records when a subsequent page fails."""

    def handler(request: httpx.Request) -> httpx.Response:
        page = request.url.params.get("page")

        if page == "1":
            return httpx.Response(
                200,
                json={
                    "items": [valid_ticket()],
                    "next_page": 2,
                },
            )

        return httpx.Response(500)

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
            max_retries=0,
        )

    assert len(result.tickets) == 1
    assert len(result.errors) == 1


def test_invalid_next_page_value() -> None:
    """Stop when the pagination value is invalid."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "items": [valid_ticket()],
                "next_page": 1,
            },
        )

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
        )

    assert len(result.tickets) == 1
    assert len(result.errors) == 1
    assert "Invalid next_page" in result.errors[0]


def test_maximum_page_limit() -> None:
    """Stop pagination when the configured page limit is reached."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "items": [valid_ticket()],
                "next_page": 2,
            },
        )

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
            max_pages=1,
        )

    assert len(result.tickets) == 1
    assert len(result.errors) == 1
    assert "maximum page limit" in result.errors[0]



@pytest.mark.parametrize(
    (
        "endpoint",
        "timeout",
        "max_retries",
        "backoff_factor",
        "max_pages",
        "message",
    ),
    [
        (" ", 10.0, 3, 0.5, 1000, "endpoint"),
        ("https://example.com/tickets", 0.0, 3, 0.5, 1000, "Timeout"),
        ("https://example.com/tickets", 10.0, -1, 0.5, 1000, "retries"),
        ("https://example.com/tickets", 10.0, 3, -1.0, 1000, "Backoff"),
        ("https://example.com/tickets", 10.0, 3, 0.5, 0, "pages"),
    ],
)
def test_invalid_configuration(
    endpoint: str,
    timeout: float,
    max_retries: int,
    backoff_factor: float,
    max_pages: int,
    message: str,
) -> None:
    """Reject invalid loader configuration."""

    with pytest.raises(ValueError, match=message):
        load_tickets_rest(
            endpoint=endpoint,
            timeout=timeout,
            max_retries=max_retries,
            backoff_factor=backoff_factor,
            max_pages=max_pages,
        )
def test_invalid_non_object_json_response() -> None:
    """Reject an API response whose JSON value is not an object."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=["invalid", "response"])

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
        )

    assert result.tickets == ()
    assert len(result.errors) == 1
    assert "JSON object" in result.errors[0]


def test_timeout_after_all_retries_are_exhausted() -> None:
    """Return an error when every REST request times out."""
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        raise httpx.ReadTimeout("Request timed out", request=request)

    with create_client(httpx.MockTransport(handler)) as client:
        result = load_tickets_rest(
            "https://example.com/tickets",
            client=client,
            max_retries=0,
            sleep=delays.append,
        )

    assert result.tickets == ()
    assert len(result.errors) == 1
    assert attempts == 1
    assert delays == []


def test_loader_closes_client_it_creates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Close the HTTP client when the loader creates it."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"items": [valid_ticket()], "next_page": None},
        )

    owned_client = httpx.Client(
        transport=httpx.MockTransport(handler),
    )

    monkeypatch.setattr(
        "atlas_copilot.ingestion.rest_loader.httpx.Client",
        lambda **kwargs: owned_client,
    )

    result = load_tickets_rest(
        "https://example.com/tickets",
        max_retries=0,
    )

    assert len(result.tickets) == 1
    assert owned_client.is_closed