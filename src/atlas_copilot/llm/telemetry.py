"""Persistent SQLite telemetry for LLM usage and cost tracking."""

import sqlite3
from datetime import UTC, datetime
from pathlib import Path


class LLMTelemetry:
    """Store and retrieve persistent LLM usage records."""

    def __init__(self, database_path: Path) -> None:
        """Initialize the telemetry database."""

        self._database_path = database_path
        self._database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        self._initialize_database()

    def _connect(self) -> sqlite3.Connection:
        """Create a database connection."""

        connection = sqlite3.connect(self._database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_database(self) -> None:
        """Create the telemetry table when it does not exist."""

        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS llm_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    model TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    cost_usd REAL NOT NULL,
                    status TEXT NOT NULL
                )
                """
            )

    def record_usage(
        self,
        *,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cost_usd: float,
        status: str = "SUCCESS",
    ) -> None:
        """Persist one LLM usage record."""

        if not model.strip():
            raise ValueError("Model name cannot be empty.")

        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("Token counts cannot be negative.")

        if cost_usd < 0:
            raise ValueError("Cost cannot be negative.")

        if not status.strip():
            raise ValueError("Status cannot be empty.")

        timestamp = datetime.now(UTC).isoformat()

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO llm_usage (
                    timestamp,
                    model,
                    input_tokens,
                    output_tokens,
                    cost_usd,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    timestamp,
                    model,
                    input_tokens,
                    output_tokens,
                    cost_usd,
                    status,
                ),
            )

    def get_usage_records(self) -> list[dict[str, object]]:
        """Retrieve all usage records in chronological order."""

        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    timestamp,
                    model,
                    input_tokens,
                    output_tokens,
                    cost_usd,
                    status
                FROM llm_usage
                ORDER BY id ASC
                """
            ).fetchall()

        return [dict(row) for row in rows]

    def get_total_cost(self) -> float:
        """Calculate total recorded LLM cost."""

        with self._connect() as connection:
            row = connection.execute(
                "SELECT COALESCE(SUM(cost_usd), 0) AS total FROM llm_usage"
            ).fetchone()

        return float(row["total"])