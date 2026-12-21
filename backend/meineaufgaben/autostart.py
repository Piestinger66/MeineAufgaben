"""„Mit Windows starten“: Wert MeineAufgaben unter HKCU\\…\\CurrentVersion\\Run.

Derselbe Weg wie die Desktop-Verknüpfung (uvw → meineaufgaben-start, ohne Konsole), nur mit
--hintergrund: kein Fenster, nur das Symbol im Infobereich. Der Wert entsteht ausschließlich aus
festen Pfaden; was die Oberfläche schickt, ist nur an/aus. Der Zustand steht nur in der
Registry – so zeigt der Schalter auch, was man im Task-Manager (Autostart) geändert hat.
"""

import os
import sys
from pathlib import Path

from meineaufgaben.launcher import (
    BACKEND_DIR,
    BACKGROUND_ARG,
    LauncherError,
    find_uvw,
    shortcut_arguments,
)

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "MeineAufgaben"


def command_line(uvw: Path, backend_dir: Path) -> str:
    return f'"{uvw}" {shortcut_arguments(backend_dir)} {BACKGROUND_ARG}'


class Autostart:
    """Schalter für den Autostart. `registry` ist winreg (im Test ein Ersatz)."""

    def __init__(self, uvw: Path, backend_dir: Path, registry=None) -> None:
        if registry is None:
            import winreg as registry  # nur unter Windows vorhanden
        self._registry = registry
        self._command = command_line(uvw, backend_dir)

    @classmethod
    def for_this_installation(cls) -> "Autostart | None":
        """None außerhalb von Windows oder wenn uvw.exe fehlt (dann kein Schalter)."""
        if sys.platform != "win32":
            return None
        try:
            return cls(find_uvw(os.environ), BACKEND_DIR)
        except LauncherError:
            return None

    def _key(self, access: int):
        registry = self._registry
        return registry.OpenKey(registry.HKEY_CURRENT_USER, RUN_KEY, 0, access)

    def is_enabled(self) -> bool:
        """An, sobald der Wert da ist – auch mit veraltetem Pfad (Einschalten erneuert ihn)."""
        with self._key(self._registry.KEY_READ) as key:
            try:
                self._registry.QueryValueEx(key, VALUE_NAME)
            except FileNotFoundError:
                return False
        return True

    def set_enabled(self, enabled: bool) -> None:
        registry = self._registry
        with self._key(registry.KEY_SET_VALUE) as key:
            if enabled:
                registry.SetValueEx(key, VALUE_NAME, 0, registry.REG_SZ, self._command)
            else:
                try:
                    registry.DeleteValue(key, VALUE_NAME)
                except FileNotFoundError:
                    pass
