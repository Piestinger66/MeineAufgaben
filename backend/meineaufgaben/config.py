"""Pfade und Netzwerk-Einstellungen."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from meineaufgaben.security import is_local_origin

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_FRONTEND_DIR = PROJECT_ROOT / "frontend" / "dist"
# Programmsymbol: Desktop-Verknüpfung, Fenster/Taskleiste und Browser-Tab (eine Quelle).
ICON_PATH = Path(__file__).resolve().parent / "assets" / "meineaufgaben.ico"

# Nur lokal erreichbar. Das Fenster nimmt einen freien Port, der Browserbetrieb diesen festen
# (Vite-Proxy und sitzung.url brauchen eine bekannte Adresse).
HOST = "127.0.0.1"
DEV_PORT = 8010


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    frontend_dir: Path | None = None  # gebautes Frontend (npm run build); None = keins
    # Zusätzlich erlaubter Ursprung für ändernde Anfragen (Vite-Dev-Server). Nie aus dem
    # Host-Header ableiten – nur ausdrücklich per Umgebungsvariable.
    dev_origin: str | None = None

    @property
    def db_path(self) -> Path:
        return self.data_dir / "aufgaben.db"

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path.as_posix()}"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def log_dir(self) -> Path:
        return self.data_dir / "logs"


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Einstellungen aus MEINEAUFGABEN_DATA_DIR und MEINEAUFGABEN_DEV_ORIGIN."""
    env = os.environ if env is None else env
    dev_origin = env.get("MEINEAUFGABEN_DEV_ORIGIN") or None
    if dev_origin is not None and not is_local_origin(dev_origin):
        raise ValueError(
            f"MEINEAUFGABEN_DEV_ORIGIN muss ein lokaler Ursprung sein, z. B. "
            f"http://localhost:5173 – nicht {dev_origin!r}."
        )
    return Settings(
        data_dir=Path(env.get("MEINEAUFGABEN_DATA_DIR", DEFAULT_DATA_DIR)),
        frontend_dir=DEFAULT_FRONTEND_DIR,
        dev_origin=dev_origin,
    )
