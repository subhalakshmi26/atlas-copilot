"""Environment-based configuration for reliable LLM calls."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class LLMSettings:
    """Validated settings for LLM provider operations."""

    api_key: str | None
    model: str
    timeout_seconds: float
    max_attempts: int
    max_output_tokens: int
    max_cost_usd: float
    input_cost_per_1m: float
    output_cost_per_1m: float
    telemetry_db: Path

    @classmethod
    def from_env(
        cls,
        environ: Mapping[str, str] | None = None,
    ) -> "LLMSettings":
        """Create validated settings from environment variables."""

        values = os.environ if environ is None else environ

        def get_float(name: str, default: str) -> float:
            try:
                return float(values.get(name, default))
            except ValueError as exc:
                raise ValueError(
                    f"{name} must be a valid number."
                ) from exc

        def get_int(name: str, default: str) -> int:
            try:
                return int(values.get(name, default))
            except ValueError as exc:
                raise ValueError(
                    f"{name} must be a valid integer."
                ) from exc

        settings = cls(
            api_key=values.get("OPENAI_API_KEY") or None,
            model=values.get("ATLAS_LLM_MODEL", "gpt-4.1-mini").strip(),
            timeout_seconds=get_float("ATLAS_LLM_TIMEOUT_SECONDS", "20"),
            max_attempts=get_int("ATLAS_LLM_MAX_ATTEMPTS", "2"),
            max_output_tokens=get_int(
                "ATLAS_LLM_MAX_OUTPUT_TOKENS", "300"
            ),
            max_cost_usd=get_float("ATLAS_LLM_MAX_COST_USD", "0.01"),
            input_cost_per_1m=get_float(
                "ATLAS_LLM_INPUT_COST_PER_1M", "0.10"
            ),
            output_cost_per_1m=get_float(
                "ATLAS_LLM_OUTPUT_COST_PER_1M", "0.50"
            ),
            telemetry_db=Path(
                values.get(
                    "ATLAS_LLM_TELEMETRY_DB",
                    "atlas_telemetry.db",
                )
            ),
        )

        if not settings.model:
            raise ValueError("ATLAS_LLM_MODEL cannot be empty.")

        if settings.timeout_seconds <= 0:
            raise ValueError("ATLAS_LLM_TIMEOUT_SECONDS must be positive.")

        if settings.max_attempts < 1:
            raise ValueError("ATLAS_LLM_MAX_ATTEMPTS must be at least 1.")

        if settings.max_output_tokens < 1:
            raise ValueError(
                "ATLAS_LLM_MAX_OUTPUT_TOKENS must be at least 1."
            )

        if settings.max_cost_usd <= 0:
            raise ValueError("ATLAS_LLM_MAX_COST_USD must be positive.")

        if (
            settings.input_cost_per_1m < 0
            or settings.output_cost_per_1m < 0
        ):
            raise ValueError("LLM token pricing cannot be negative.")

        if not str(settings.telemetry_db).strip():
            raise ValueError("ATLAS_LLM_TELEMETRY_DB cannot be empty.")

        return settings