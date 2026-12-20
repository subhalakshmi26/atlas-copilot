
"""Tests for the Markdown ingestion loader."""

from pathlib import Path

from atlas_copilot.ingestion.markdown_loader import (
    load_markdown_directory,
)


def test_load_markdown_with_heading(tmp_path: Path) -> None:
    """Load a document and extract its first heading."""
    file_path = tmp_path / "password-policy.md"
    file_path.write_text(
        "# Password Policy\n\nUse a strong password.",
        encoding="utf-8",
    )

    result = load_markdown_directory(tmp_path)

    assert len(result.documents) == 1
    assert result.errors == ()

    document = result.documents[0]
    assert document.document_id == "markdown:password-policy.md"
    assert document.title == "Password Policy"
    assert document.content == "# Password Policy\n\nUse a strong password."
    assert document.source == "markdown"
    assert document.metadata["source_path"] == "password-policy.md"


def test_load_markdown_without_heading_uses_filename(
    tmp_path: Path,
) -> None:
    """Use the filename when no Markdown heading exists."""
    file_path = tmp_path / "account-help.md"
    file_path.write_text(
        "Contact support for account assistance.",
        encoding="utf-8",
    )

    result = load_markdown_directory(tmp_path)

    assert len(result.documents) == 1
    assert result.documents[0].title == "account-help"


def test_load_markdown_files_from_nested_directories(
    tmp_path: Path,
) -> None:
    """Load Markdown files recursively."""
    first_directory = tmp_path / "security"
    second_directory = tmp_path / "support"
    first_directory.mkdir()
    second_directory.mkdir()

    (first_directory / "guide.md").write_text(
        "# Security Guide\nContent",
        encoding="utf-8",
    )
    (second_directory / "guide.md").write_text(
        "# Support Guide\nContent",
        encoding="utf-8",
    )

    result = load_markdown_directory(tmp_path)

    assert len(result.documents) == 2
    assert result.documents[0].document_id == "markdown:security/guide.md"
    assert result.documents[1].document_id == "markdown:support/guide.md"


def test_skip_empty_markdown_file(tmp_path: Path) -> None:
    """Skip empty files and report an error."""
    (tmp_path / "empty.md").write_text("   ", encoding="utf-8")

    result = load_markdown_directory(tmp_path)

    assert result.documents == ()
    assert len(result.errors) == 1
    assert "empty" in result.errors[0].lower()


def test_skip_invalid_utf8_file(tmp_path: Path) -> None:
    """Skip files that cannot be decoded as UTF-8."""
    (tmp_path / "invalid.md").write_bytes(b"\xff\xfe\xfa")

    result = load_markdown_directory(tmp_path)

    assert result.documents == ()
    assert len(result.errors) == 1


def test_continue_loading_after_invalid_file(tmp_path: Path) -> None:
    """Load valid files even when another file is malformed."""
    (tmp_path / "invalid.md").write_bytes(b"\xff\xfe")
    (tmp_path / "valid.md").write_text(
        "# Valid Document\nContent",
        encoding="utf-8",
    )

    result = load_markdown_directory(tmp_path)

    assert len(result.documents) == 1
    assert result.documents[0].title == "Valid Document"
    assert len(result.errors) == 1


def test_missing_directory_returns_error(tmp_path: Path) -> None:
    """Return an error when the source directory is missing."""
    missing_directory = tmp_path / "missing"

    result = load_markdown_directory(missing_directory)

    assert result.documents == ()
    assert len(result.errors) == 1
    assert "does not exist" in result.errors[0]


def test_ignore_non_markdown_files(tmp_path: Path) -> None:
    """Ignore files that do not have a Markdown extension."""
    (tmp_path / "notes.txt").write_text(
        "This is not Markdown.",
        encoding="utf-8",
    )

    result = load_markdown_directory(tmp_path)

    assert result.documents == ()
    assert result.errors == ()