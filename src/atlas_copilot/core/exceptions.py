
"""Domain exceptions used by Atlas Copilot."""


class AtlasError(Exception):
    """Base class for errors raised by Atlas Copilot."""


class RecoverableError(AtlasError):
    """An error a caller may handle and retry or correct."""


class FatalError(AtlasError):
    """An error indicating that the current operation cannot continue."""


class ModelValidationError(RecoverableError, ValueError):
    """Raised when a domain model is created with invalid data."""


class ResourceNotFoundError(RecoverableError):
    """Raised when a requested domain resource cannot be found."""


class AgentExecutionError(FatalError):
    """Raised when an agent run fails in a way that stops execution."""
# Why we need these exceptions:
# AtlasError: Base exception.
# RecoverableError: Caller can handle the issue.
# FatalError: Current operation cannot continue.
# ModelValidationError: Invalid model data.
# ResourceNotFoundError: Requested resource doesn't exist.
# AgentExecutionError: Agent execution failure.