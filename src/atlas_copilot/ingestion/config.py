
"""Environment-based configuration for Atlas Copilot ingestion."""

import os
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class IngestionConfig:
    """Configuration for ingestion sources and REST requests."""

    rest_api_url: str | None = None
    rest_api_key: str | None = None
    rest_timeout: float = 10.0
    rest_max_retries: int = 3
    rest_backoff_factor: float = 0.5
    rest_max_pages: int = 1000

    def __post_init__(self) -> None:
        """Validate configuration values."""
        if self.rest_api_url is not None and not self.rest_api_url.strip():
            raise ValueError("REST API URL must not be empty")

        if self.rest_api_key is not None and not self.rest_api_key.strip():
            raise ValueError("REST API key must not be empty")

        if self.rest_timeout <= 0:
            raise ValueError("REST timeout must be greater than zero")

        if self.rest_max_retries < 0:
            raise ValueError("REST maximum retries cannot be negative")

        if self.rest_backoff_factor < 0:
            raise ValueError("REST backoff factor cannot be negative")

        if self.rest_max_pages < 1:
            raise ValueError("REST maximum pages must be at least one")


def load_ingestion_config(
    environ: Mapping[str, str] | None = None,
) -> IngestionConfig:
    """Load and validate ingestion settings from environment variables."""
    settings = os.environ if environ is None else environ

    try:
        timeout = float(settings.get("ATLAS_REST_TIMEOUT", "10.0"))
        max_retries = int(settings.get("ATLAS_REST_MAX_RETRIES", "3"))
        backoff_factor = float(
            settings.get("ATLAS_REST_BACKOFF_FACTOR", "0.5")
        )
        max_pages = int(settings.get("ATLAS_REST_MAX_PAGES", "1000"))
    except ValueError as exc:
        raise ValueError(
            "REST configuration contains an invalid numeric value"
        ) from exc

    api_url = settings.get("ATLAS_REST_API_URL")
    api_key = settings.get("ATLAS_REST_API_KEY")

    return IngestionConfig(
        rest_api_url=api_url.strip() if api_url else None,
        rest_api_key=api_key.strip() if api_key else None,
        rest_timeout=timeout,
        rest_max_retries=max_retries,
        rest_backoff_factor=backoff_factor,
        rest_max_pages=max_pages,
    )