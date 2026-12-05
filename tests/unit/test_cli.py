import subprocess
import sys
from argparse import ArgumentParser
from unittest.mock import patch

import pytest

from atlas_copilot import __version__
from atlas_copilot.cli import build_parser, main


def test_cli_version_flag() -> None:
    """Test that the CLI returns the correct version."""
    result = subprocess.run(
        [sys.executable, "-m", "atlas_copilot.cli", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert f"atlas {__version__}" in result.stdout
def test_build_parser_returns_argument_parser() -> None:
    parser = build_parser()

    assert isinstance(parser, ArgumentParser)
    assert parser.prog == "atlas"


def test_main_without_arguments_returns_zero() -> None:
    assert main([]) == 0


def test_main_version_argument_exits_successfully() -> None:
    with patch("sys.stdout") as mock_stdout:
        with pytest.raises(SystemExit) as exc_info:
            main(["--version"])

    assert exc_info.value.code == 0
    mock_stdout.write.assert_called()
