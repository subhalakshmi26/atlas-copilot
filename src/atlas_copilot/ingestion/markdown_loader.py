
"""Load and validate Markdown knowledge documents."""

import logging
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from atlas_copilot.ingestion.schemas import IngestionRecord
from atlas_copilot.models.document import Document

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class MarkdownLoadResult:
    """Documents successfully loaded and errors encountered."""

    documents: tuple[Document, ...]
    errors: tuple[str, ...]


def _extract_title(content: str, fallback: str) -> str:
    """Extract the first Markdown heading or use the filename."""
    for line in content.splitlines():
        heading = line.strip()
        if heading.startswith("#"):
            title = heading.lstrip("#").strip()
            if title:
                return title

    return fallback


def load_markdown_directory(directory: Path) -> MarkdownLoadResult:
    """Load Markdown files while isolating individual file failures."""
    documents: list[Document] = []
    errors: list[str] = []

    if not directory.is_dir():
        message = f"Markdown directory does not exist: {directory}"
        logger.warning(message)
        return MarkdownLoadResult(documents=(), errors=(message,))

    for file_path in sorted(directory.rglob("*.md")):
        try:
            content = file_path.read_text(encoding="utf-8").strip()

            if not content:
                raise ValueError("Markdown file is empty")

            relative_path = file_path.relative_to(directory).as_posix()
            title = _extract_title(content, file_path.stem)

            record = IngestionRecord(
                record_id=f"markdown:{relative_path}",
                record_type="document",
                title=title,
                content=content,
                source="markdown",
                metadata={"source_path": relative_path},
            )

            document = Document(
                document_id=record.record_id,
                title=record.title,
                content=record.content,
                source=record.source,
                metadata=record.metadata,
            )
            documents.append(document)

        except (OSError, UnicodeError, ValueError, ValidationError) as exc:
            message = f"Skipped {file_path}: {exc}"
            errors.append(message)
            logger.warning(message)

    return MarkdownLoadResult(
        documents=tuple(documents),
        errors=tuple(errors),
    )