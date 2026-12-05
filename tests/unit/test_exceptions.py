
"""Tests for the Atlas Copilot exception hierarchy."""

from atlas_copilot.core.exceptions import (
    AgentExecutionError,
    AtlasError,
    FatalError,
    ModelValidationError,
    RecoverableError,
    ResourceNotFoundError,
)


def test_validation_error_is_recoverable_domain_and_value_error() -> None:
    error = ModelValidationError("invalid title")

    assert isinstance(error, AtlasError)
    assert isinstance(error, RecoverableError)
    assert isinstance(error, ValueError)


def test_resource_not_found_is_recoverable() -> None:
    error = ResourceNotFoundError("ticket missing")

    assert isinstance(error, RecoverableError)


def test_agent_execution_error_is_fatal() -> None:
    error = AgentExecutionError("agent stopped")

    assert isinstance(error, AtlasError)
    assert isinstance(error, FatalError)