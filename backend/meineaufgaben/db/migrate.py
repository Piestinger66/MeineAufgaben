"""Datenbank programmatisch auf den neuesten Stand bringen."""

import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from meineaufgaben.config import PROJECT_ROOT

BACKEND_DIR = PROJECT_ROOT / "backend"


def alembic_config(db_url: str | None = None) -> Config:
    """Alembic-Konfiguration mit absoluten Pfaden – unabhängig vom Arbeitsverzeichnis."""
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    if db_url is not None:
        config.set_main_option("sqlalchemy.url", db_url)
    return config


def upgrade_to_head(db_url: str) -> None:
    command.upgrade(alembic_config(db_url), "head")


def head_revision() -> str:
    head = ScriptDirectory.from_config(alembic_config()).get_current_head()
    assert head is not None  # es gibt immer mindestens eine Migration
    return head


def database_revision(db_path: Path) -> str | None:
    """Schema-Stand einer vorhandenen Datenbankdatei – None, wenn es keinen gibt (fehlende
    oder leere Datei, nie migriert). Nur lesend geöffnet, damit nichts angelegt wird."""
    if not db_path.is_file():
        return None
    try:
        connection = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
    except sqlite3.Error:
        return None
    try:
        row = connection.execute("SELECT version_num FROM alembic_version").fetchone()
    except sqlite3.Error:
        return None  # keine Tabelle alembic_version → noch nie migriert
    finally:
        connection.close()
    return row[0] if row else None


def known_revisions() -> set[str]:
    """Alle Schema-Stände, die dieses Programm kennt. Eine Datenbank mit einem anderen Stand
    stammt aus einer neueren Programmversion."""
    script = ScriptDirectory.from_config(alembic_config())
    return {revision.revision for revision in script.walk_revisions()}
