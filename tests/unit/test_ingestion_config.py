
"""Tests for environment-based ingestion configuration."""

import pytest

from atlas_copilot.ingestion.config import (
    IngestionConfig,
    load_ingestion_config,
)


def test_load_default_configuration() -> None:
    """Load defaults when no environment values are provided."""
    config = load_ingestion_config({})

    assert config.rest_api_url is None
    assert config.rest_api_key is None
    assert config.rest_timeout == 10.0
    assert config.rest_max_retries == 3
    assert config.rest_backoff_factor == 0.5
    assert config.rest_max_pages == 1000


def test_load_configuration_from_environment() -> None:
    """Load configured values from environment variables."""
    config = load_ingestion_config(
        {
            "ATLAS_REST_API_URL": "https://example.com/tickets",
            "ATLAS_REST_API_KEY": "test-secret",
            "ATLAS_REST_TIMEOUT": "15",
            "ATLAS_REST_MAX_RETRIES": "5",
            "ATLAS_REST_BACKOFF_FACTOR": "1.5",
            "ATLAS_REST_MAX_PAGES": "50",
        }
    )

    assert config.rest_api_url == "https://example.com/tickets"
    assert config.rest_api_key == "test-secret"
    assert config.rest_timeout == 15.0
    assert config.rest_max_retries == 5
    assert config.rest_backoff_factor == 1.5
    assert config.rest_max_pages == 50


@pytest.mark.parametrize(
    ("environment", "message"),
    [
        ({"ATLAS_REST_TIMEOUT": "invalid"}, "numeric value"),
        ({"ATLAS_REST_MAX_RETRIES": "invalid"}, "numeric value"),
        ({"ATLAS_REST_BACKOFF_FACTOR": "invalid"}, "numeric value"),
        ({"ATLAS_REST_MAX_PAGES": "invalid"}, "numeric value"),
        ({"ATLAS_REST_API_URL": " "}, "URL"),
        ({"ATLAS_REST_API_KEY": " "}, "API key"),
        ({"ATLAS_REST_TIMEOUT": "0"}, "timeout"),
        ({"ATLAS_REST_MAX_RETRIES": "-1"}, "retries"),
        ({"ATLAS_REST_BACKOFF_FACTOR": "-1"}, "backoff"),
        ({"ATLAS_REST_MAX_PAGES": "0"}, "pages"),
    ],
)
def test_reject_invalid_environment_configuration(
    environment: dict[str, str],
    message: str,
) -> None:
    """Reject invalid environment configuration."""
    with pytest.raises(ValueError, match=message):
        load_ingestion_config(environment)


def test_reject_invalid_direct_configuration() -> None:
    """Validate values when constructing configuration directly."""
    with pytest.raises(ValueError, match="timeout"):
        IngestionConfig(rest_timeout=0)