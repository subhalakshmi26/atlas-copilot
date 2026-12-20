
"""Tests for the Atlas Copilot HTTP API."""

from fastapi.testclient import TestClient

from atlas_copilot.api.app import create_app


def test_health_endpoint() -> None:
    """The health endpoint returns service status."""
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "atlas-copilot",
        "version": "0.1.0",
    }


def test_openapi_schema_is_available() -> None:
    """The API publishes its OpenAPI schema."""
    client = TestClient(create_app())

    response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert "/health" in schema["paths"]
    assert "/ingest" in schema["paths"]
    assert "/documents" in schema["paths"]


def test_ingest_requires_at_least_one_source() -> None:
    """An ingestion request without a source is rejected."""
    client = TestClient(create_app())

    response = client.post("/ingest", json={})

    assert response.status_code == 422
    assert "Provide markdown_directory or csv_file." in str(
        response.json()
    )


def test_ingest_rejects_unknown_request_fields() -> None:
    """Unexpected request fields are rejected."""
    client = TestClient(create_app())

    response = client.post(
        "/ingest",
        json={
            "markdown_directory": "somewhere",
            "unexpected": "value",
        },
    )

    assert response.status_code == 422


def test_documents_endpoint_returns_empty_list_initially() -> None:
    """The documents endpoint starts with no ingested records."""
    client = TestClient(create_app())

    response = client.get("/documents")

    assert response.status_code == 200
    assert response.json() == {
        "total": 0,
        "offset": 0,
        "limit": 100,
        "documents": [],
    }


def test_documents_rejects_invalid_pagination() -> None:
    """Invalid pagination values are rejected."""
    client = TestClient(create_app())

    response = client.get("/documents?offset=-1")

    assert response.status_code == 422


def test_documents_rejects_invalid_record_type() -> None:
    """Unsupported record types are rejected."""
    client = TestClient(create_app())

    response = client.get("/documents?record_type=unknown")

    assert response.status_code == 422


def test_ingest_markdown_and_list_documents(tmp_path) -> None:
    """Markdown records can be ingested and retrieved."""
    markdown_directory = tmp_path / "knowledge"
    markdown_directory.mkdir()

    markdown_file = markdown_directory / "password-guide.md"
    markdown_file.write_text(
        "# Password Help\n\nReset your password from settings.",
        encoding="utf-8",
    )

    client = TestClient(create_app())

    response = client.post(
        "/ingest",
        json={"markdown_directory": str(markdown_directory)},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["records_ingested"] >= 1
    assert result["documents"]

    listed = client.get("/documents")

    assert listed.status_code == 200
    assert listed.json()["total"] >= 1
    assert listed.json()["documents"][0]["title"]


def test_ingest_invalid_directory_returns_error() -> None:
    """An invalid source directory is handled safely."""
    client = TestClient(create_app())

    response = client.post(
        "/ingest",
        json={"markdown_directory": "Z:\\nonexistent\\atlas-folder"},
    )

    assert response.status_code == 200
    assert response.json()["errors"]
