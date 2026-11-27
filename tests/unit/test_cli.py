import subprocess
import sys

from atlas_copilot import __version__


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
