"""Version steht an genau einer Stelle im Paket und passt zu pyproject.toml."""

import tomllib
from pathlib import Path

from meineaufgaben import __version__


def test_version_matches_pyproject():
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    project = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]
    assert project["version"] == __version__
