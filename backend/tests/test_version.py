"""Version steht im Paket, in pyproject.toml und in frontend/package.json gleich.

Bei einer neuen Version alle drei Stellen gemeinsam ändern (danach `uv lock` und
`npm install --package-lock-only`).
"""

import json
import re
import tomllib
from pathlib import Path

from meineaufgaben import __version__

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent


def test_version_matches_pyproject():
    project = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["version"] == __version__


def test_version_matches_frontend_package():
    package = json.loads((REPO / "frontend" / "package.json").read_text(encoding="utf-8"))
    assert package["version"] == __version__


def test_version_is_semver():
    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__)
