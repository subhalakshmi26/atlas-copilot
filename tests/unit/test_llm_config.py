"""Tests for LLM configuration."""

from pathlib import Path

import pytest

from atlas_copilot.llm.config import LLMSettings


def test_default_configuration() -> None:
    """Verify default LLM configuration values."""

    settings = LLMSettings.from_env({})

    assert settings.api_key is None
    assert settings.model == "gpt-4.1-mini"
    assert settings.timeout_seconds == 20
    assert settings.max_attempts == 2
    assert settings.max_output_tokens == 300
    assert settings.max_cost_usd == 0.01
    assert settings.telemetry_db == Path("atlas_telemetry.db")


def test_custom_configuration() -> None:
    """Verify environment values override defaults."""

    settings = LLMSettings.from_env(
        {
            "OPENAI_API_KEY": "test-key",
            "ATLAS_LLM_MODEL": "test-model",
            "ATLAS_LLM_TIMEOUT_SECONDS": "30",
            "ATLAS_LLM_MAX_ATTEMPTS": "3",
            "ATLAS_LLM_MAX_OUTPUT_TOKENS": "500",
            "ATLAS_LLM_MAX_COST_USD": "0.05",
            "ATLAS_LLM_INPUT_COST_PER_1M": "1.5",
            "ATLAS_LLM_OUTPUT_COST_PER_1M": "2.5",
            "ATLAS_LLM_TELEMETRY_DB": "test.db",
        }
    )

    assert settings.api_key == "test-key"
    assert settings.model == "test-model"
    assert settings.timeout_seconds == 30
    assert settings.max_attempts == 3
    assert settings.max_output_tokens == 500
    assert settings.max_cost_usd == 0.05
    assert settings.input_cost_per_1m == 1.5
    assert settings.output_cost_per_1m == 2.5
    assert settings.telemetry_db == Path("test.db")


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("ATLAS_LLM_MODEL", " ", "cannot be empty"),
        ("ATLAS_LLM_TIMEOUT_SECONDS", "0", "must be positive"),
        ("ATLAS_LLM_MAX_ATTEMPTS", "0", "at least 1"),
        ("ATLAS_LLM_MAX_OUTPUT_TOKENS", "0", "at least 1"),
        ("ATLAS_LLM_MAX_COST_USD", "0", "must be positive"),
        ("ATLAS_LLM_INPUT_COST_PER_1M", "-1", "cannot be negative"),
        ("ATLAS_LLM_OUTPUT_COST_PER_1M", "-1", "cannot be negative"),
        ("ATLAS_LLM_TIMEOUT_SECONDS", "invalid", "valid number"),
        ("ATLAS_LLM_MAX_ATTEMPTS", "invalid", "valid integer"),
    ],
)
def test_invalid_configuration(
    key: str,
    value: str,
    message: str,
) -> None:
    """Reject invalid environment configuration."""

    with pytest.raises(ValueError, match=message):
        LLMSettings.from_env({key: value})


def test_custom_telemetry_database_path() -> None:
    """Verify custom telemetry database path."""

    settings = LLMSettings.from_env(
        {"ATLAS_LLM_TELEMETRY_DB": "data/custom.db"}
    )

    assert settings.telemetry_db == Path("data/custom.db")