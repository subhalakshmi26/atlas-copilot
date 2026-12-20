"""Integration tests for the complete ingestion pipeline."""

from pathlib import Path

import httpx
import pytest

from atlas_copilot.ingestion.config import load_ingestion_config
from atlas_copilot.ingestion.pipeline import run_ingestion


def test_ingest_markdown_csv_and_rest_together(
    tmp_path: Path,
) -> None:
    """Verify all three sources produce one normalized corpus."""
    markdown_directory = tmp_path / "knowledge"
    markdown_directory.mkdir()

    markdown_file = markdown_directory / "guide.md"
    markdown_file.write_text(
        "# Login Guide\n\nInstructions for resolving login issues.",
        encoding="utf-8",
    )

    csv_file = (
        Path(__file__).parents[1]
        / "fixtures"
        / "support_tickets.csv"
    )

    def mock_api(
        request: httpx.Request,
    ) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "ticket_id": "REST-001",
                        "title": "API login issue",
                        "description": "Unable to authenticate.",
                        "status": "open",
                        "priority": "high",
                        "tags": ["api", "login"],
                    }
                ],
                "next_page": None,
            },
        )

    transport = httpx.MockTransport(mock_api)

    config = load_ingestion_config(
        {
            "ATLAS_REST_API_URL": "https://example.test/tickets",
            "ATLAS_REST_API_KEY": "",
            "ATLAS_REST_TIMEOUT": "10",
            "ATLAS_REST_MAX_RETRIES": "0",
            "ATLAS_REST_BACKOFF_FACTOR": "0.5",
            "ATLAS_REST_MAX_PAGES": "10",
        }
    )

    with httpx.Client(transport=transport) as client:
        result = run_ingestion(
            markdown_directory=markdown_directory,
            csv_file=csv_file,
            rest_config=config,
            rest_client=client,
        )

    assert result.source_counts["markdown"] == 1
    assert result.source_counts["csv"] == 4
    assert result.source_counts["rest"] == 1

    assert len(result.records) == 6
    assert {record.record_type for record in result.records} == {
        "document",
        "ticket",
    }

    assert any(
        record.record_id == "REST-001"
        for record in result.records
    )
    assert result.errors == ()
def test_rest_failure_preserves_markdown_and_csv_records(
    tmp_path: Path,
) -> None:
    """Preserve local records when the REST API fails."""
    markdown_directory = tmp_path / "knowledge"
    markdown_directory.mkdir()

    (markdown_directory / "guide.md").write_text(
        "# Login Guide\n\nLogin troubleshooting instructions.",
        encoding="utf-8",
    )

    csv_file = (
        Path(__file__).parents[1]
        / "fixtures"
        / "support_tickets.csv"
    )

    def failing_api(
        request: httpx.Request,
    ) -> httpx.Response:
        return httpx.Response(500, request=request)

    transport = httpx.MockTransport(failing_api)

    config = load_ingestion_config(
        {
            "ATLAS_REST_API_URL": "https://example.test/tickets",
            "ATLAS_REST_API_KEY": "",
            "ATLAS_REST_TIMEOUT": "10",
            "ATLAS_REST_MAX_RETRIES": "0",
            "ATLAS_REST_BACKOFF_FACTOR": "0.5",
            "ATLAS_REST_MAX_PAGES": "10",
        }
    )

    with httpx.Client(transport=transport) as client:
        result = run_ingestion(
            markdown_directory=markdown_directory,
            csv_file=csv_file,
            rest_config=config,
            rest_client=client,
        )

    assert result.source_counts["markdown"] == 1
    assert result.source_counts["csv"] == 4
    assert result.source_counts["rest"] == 0
    assert len(result.records) == 5
    assert result.errors
def test_pipeline_without_sources_or_rest_url() -> None:
    """Return an empty corpus when no sources are configured."""
    config = load_ingestion_config(
        {
            "ATLAS_REST_API_URL": "",
            "ATLAS_REST_API_KEY": "",
        }
    )

    result = run_ingestion(rest_config=config)

    assert result.records == ()
    assert result.errors == ()
    assert result.source_counts == {
        "markdown": 0,
        "csv": 0,
        "rest": 0,
    }


def test_pipeline_preserves_error_when_configuration_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Capture REST configuration errors without crashing."""

    def fail_configuration() -> None:
        raise ValueError("Invalid REST configuration")

    monkeypatch.setattr(
        "atlas_copilot.ingestion.pipeline.load_ingestion_config",
        fail_configuration,
    )

    result = run_ingestion()

    assert result.records == ()
    assert len(result.errors) == 1
    assert "Invalid REST configuration" in result.errors[0]
    assert result.source_counts["rest"] == 0