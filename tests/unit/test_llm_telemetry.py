"""Tests for persistent LLM telemetry."""

from pathlib import Path

import pytest

from atlas_copilot.llm.telemetry import LLMTelemetry


def test_database_initialization(tmp_path: Path) -> None:
    """Create the telemetry database and table."""

    database = tmp_path / "telemetry.db"

    telemetry = LLMTelemetry(database)

    assert database.exists()
    assert telemetry.get_usage_records() == []
    assert telemetry.get_total_cost() == 0.0


def test_record_usage(tmp_path: Path) -> None:
    """Persist and retrieve an LLM usage record."""

    telemetry = LLMTelemetry(tmp_path / "telemetry.db")

    telemetry.record_usage(
        model="test-model",
        input_tokens=100,
        output_tokens=50,
        cost_usd=0.0002,
    )

    records = telemetry.get_usage_records()

    assert len(records) == 1
    assert records[0]["model"] == "test-model"
    assert records[0]["input_tokens"] == 100
    assert records[0]["output_tokens"] == 50
    assert records[0]["cost_usd"] == pytest.approx(0.0002)
    assert records[0]["status"] == "SUCCESS"
    assert records[0]["timestamp"]


def test_record_custom_status(tmp_path: Path) -> None:
    """Persist a custom request status."""

    telemetry = LLMTelemetry(tmp_path / "telemetry.db")

    telemetry.record_usage(
        model="test-model",
        input_tokens=10,
        output_tokens=5,
        cost_usd=0.0001,
        status="FAILED",
    )

    assert telemetry.get_usage_records()[0]["status"] == "FAILED"


def test_multiple_usage_records(tmp_path: Path) -> None:
    """Persist multiple usage records."""

    telemetry = LLMTelemetry(tmp_path / "telemetry.db")

    telemetry.record_usage(
        model="model-a",
        input_tokens=100,
        output_tokens=50,
        cost_usd=0.001,
    )
    telemetry.record_usage(
        model="model-b",
        input_tokens=200,
        output_tokens=100,
        cost_usd=0.002,
    )

    records = telemetry.get_usage_records()

    assert len(records) == 2
    assert records[0]["model"] == "model-a"
    assert records[1]["model"] == "model-b"


def test_total_cost(tmp_path: Path) -> None:
    """Calculate the total cost of recorded requests."""

    telemetry = LLMTelemetry(tmp_path / "telemetry.db")

    telemetry.record_usage(
        model="test-model",
        input_tokens=100,
        output_tokens=50,
        cost_usd=0.001,
    )
    telemetry.record_usage(
        model="test-model",
        input_tokens=200,
        output_tokens=100,
        cost_usd=0.002,
    )

    assert telemetry.get_total_cost() == pytest.approx(0.003)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        (
            {
                "model": " ",
                "input_tokens": 10,
                "output_tokens": 5,
                "cost_usd": 0.001,
            },
            "Model name cannot be empty",
        ),
        (
            {
                "model": "test-model",
                "input_tokens": -1,
                "output_tokens": 5,
                "cost_usd": 0.001,
            },
            "Token counts cannot be negative",
        ),
        (
            {
                "model": "test-model",
                "input_tokens": 10,
                "output_tokens": -1,
                "cost_usd": 0.001,
            },
            "Token counts cannot be negative",
        ),
        (
            {
                "model": "test-model",
                "input_tokens": 10,
                "output_tokens": 5,
                "cost_usd": -0.001,
            },
            "Cost cannot be negative",
        ),
        (
            {
                "model": "test-model",
                "input_tokens": 10,
                "output_tokens": 5,
                "cost_usd": 0.001,
                "status": " ",
            },
            "Status cannot be empty",
        ),
    ],
)
def test_reject_invalid_usage(
    tmp_path: Path,
    kwargs: dict[str, object],
    message: str,
) -> None:
    """Reject invalid telemetry records."""

    telemetry = LLMTelemetry(tmp_path / "telemetry.db")

    with pytest.raises(ValueError, match=message):
        telemetry.record_usage(**kwargs)  # type: ignore[arg-type]


def test_database_persistence(tmp_path: Path) -> None:
    """Verify records remain after reopening the database."""

    database = tmp_path / "telemetry.db"

    first = LLMTelemetry(database)
    first.record_usage(
        model="test-model",
        input_tokens=100,
        output_tokens=50,
        cost_usd=0.001,
    )

    second = LLMTelemetry(database)

    assert len(second.get_usage_records()) == 1
    assert second.get_total_cost() == pytest.approx(0.001)