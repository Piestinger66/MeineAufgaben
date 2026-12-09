"""Fensterposition merken: Größe, Lage und „maximiert“ vom letzten Beenden wiederherstellen.

Gelesen und gesetzt wird mit GetWindowPlacement/SetWindowPlacement. Die liefern die
„normale“ Lage auch dann, wenn das Fenster beim Schließen maximiert oder minimiert ist, und
Windows schiebt ein Fenster selbst zurück auf den Bildschirm, wenn der damalige Monitor fehlt
oder die Auflösung kleiner geworden ist. Koordinaten sind physische Pixel (Arbeitsbereich).

Gespeichert wird beim Schließen in <Datenordner>/fenster.json. Fehlt die Datei oder ist sie
kaputt, öffnet das Fenster wie bisher in Standardgröße mittig. Minimiert startet es nie.
"""

import ctypes
import json
import logging
import os
from dataclasses import asdict, dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

PLACEMENT_FILE = "fenster.json"
_MAX_FILE_SIZE = 4096
_MAX_COORD = 100_000  # weit jenseits jeder Bildschirmfläche; schützt vor Unsinn in der Datei

SW_HIDE = 0
SW_SHOWMINIMIZED = 2
SW_SHOWMAXIMIZED = 3
WPF_RESTORETOMAXIMIZED = 0x0002


class _Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _Rect(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class WindowPlacement(ctypes.Structure):
    """WINDOWPLACEMENT aus der Windows-API."""

    _fields_ = [
        ("length", ctypes.c_uint),
        ("flags", ctypes.c_uint),
        ("showCmd", ctypes.c_uint),
        ("ptMinPosition", _Point),
        ("ptMaxPosition", _Point),
        ("rcNormalPosition", _Rect),
    ]


@dataclass(frozen=True)
class Placement:
    """Normale (nicht maximierte) Lage des Fensters plus „war maximiert“."""

    left: int
    top: int
    right: int
    bottom: int
    maximized: bool = False

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top


def placement_path(data_dir: Path) -> Path:
    return data_dir / PLACEMENT_FILE


def _valid_coord(value: object) -> bool:
    return type(value) is int and -_MAX_COORD <= value <= _MAX_COORD


def load_placement(path: Path) -> Placement | None:
    """Gespeicherte Lage lesen; None bei fehlender, zu großer oder ungültiger Datei."""
    try:
        if path.stat().st_size > _MAX_FILE_SIZE:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        logger.warning("Fensterposition nicht lesbar: %s", path)
        return None
    if not isinstance(data, dict):
        return None
    coords = [data.get(key) for key in ("left", "top", "right", "bottom")]
    maximized = data.get("maximized", False)
    if not all(_valid_coord(c) for c in coords) or not isinstance(maximized, bool):
        return None
    placement = Placement(*coords, maximized=maximized)
    if placement.width <= 0 or placement.height <= 0:
        return None
    return placement


def save_placement(path: Path, placement: Placement) -> None:
    """Lage speichern (erst in eine Hilfsdatei, dann ersetzen). Fehler halten nichts auf."""
    tmp = path.with_suffix(".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(asdict(placement)), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        logger.exception("Fensterposition konnte nicht gespeichert werden")


def read_placement(user32, hwnd: int) -> Placement | None:
    """Aktuelle Lage des Fensters; None ohne Windows/Handle oder wenn Windows ablehnt."""
    if user32 is None or not hwnd:
        return None
    wp = WindowPlacement()
    wp.length = ctypes.sizeof(WindowPlacement)
    if not user32.GetWindowPlacement(hwnd, ctypes.byref(wp)):
        return None
    rect = wp.rcNormalPosition
    maximized = wp.showCmd == SW_SHOWMAXIMIZED or (
        wp.showCmd == SW_SHOWMINIMIZED and bool(wp.flags & WPF_RESTORETOMAXIMIZED)
    )
    placement = Placement(rect.left, rect.top, rect.right, rect.bottom, maximized=maximized)
    if placement.width <= 0 or placement.height <= 0:
        return None
    return placement


def apply_placement(user32, hwnd: int, placement: Placement) -> bool:
    """Normale Lage setzen, ohne das (noch unsichtbare) Fenster zu zeigen.

    „Maximiert“ übernimmt pywebview (create_window(maximized=…)); das Fenster maximiert dann
    auf dem Monitor, auf dem diese Lage liegt."""
    if user32 is None or not hwnd:
        return False
    wp = WindowPlacement()
    wp.length = ctypes.sizeof(WindowPlacement)
    wp.showCmd = SW_HIDE
    wp.rcNormalPosition = _Rect(placement.left, placement.top, placement.right, placement.bottom)
    return bool(user32.SetWindowPlacement(hwnd, ctypes.byref(wp)))
