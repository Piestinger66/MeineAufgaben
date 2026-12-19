"""Palette und Grenzen sind im Backend und im Frontend identisch."""

import re

from meineaufgaben.config import PROJECT_ROOT
from meineaufgaben.db.models import LABEL_NAME_MAX, NAME_MAX, NOTES_MAX, TITLE_MAX
from meineaufgaben.domain.colors import COLORS, DEFAULT_COLOR
from meineaufgaben.domain.limits import MAX_CHECKLIST_ITEMS, MAX_LINKS
from meineaufgaben.domain.links import TARGET_MAX

FRONTEND_LIB = PROJECT_ROOT / "frontend" / "src" / "lib"


def test_palette_matches_frontend():
    source = (FRONTEND_LIB / "colors.ts").read_text(encoding="utf-8")
    keys = re.search(r"COLOR_KEYS = \[(.*?)\]", source, re.S).group(1)
    assert tuple(re.findall(r"'([a-z]+)'", keys)) == COLORS


def test_default_color_is_in_palette():
    assert DEFAULT_COLOR in COLORS


def test_name_limits_match_frontend():
    source = (FRONTEND_LIB / "limits.ts").read_text(encoding="utf-8")
    assert f"NAME_MAX = {NAME_MAX};" in source
    assert f"LABEL_NAME_MAX = {LABEL_NAME_MAX};" in source


def test_contrast_surfaces_match_app_css():
    """colors.test.ts prüft den Kontrast gegen SURFACES – das muss --panel aus app.css sein."""
    colors = (FRONTEND_LIB / "colors.ts").read_text(encoding="utf-8")
    light, dark = re.search(
        r"SURFACES = \{ light: '(#[0-9a-f]{6})', dark: '(#[0-9a-f]{6})' \}", colors
    ).groups()
    css = (FRONTEND_LIB.parent / "app.css").read_text(encoding="utf-8")
    assert f"--panel: light-dark({light}, {dark});" in css


def test_task_limits_match_frontend():
    source = (FRONTEND_LIB / "limits.ts").read_text(encoding="utf-8")
    assert f"TITLE_MAX = {TITLE_MAX};" in source
    assert f"NOTES_MAX = {NOTES_MAX};" in source
    assert f"MAX_CHECKLIST_ITEMS = {MAX_CHECKLIST_ITEMS};" in source
    assert f"MAX_LINKS = {MAX_LINKS};" in source
    assert f"LINK_TARGET_MAX = {TARGET_MAX};" in source
