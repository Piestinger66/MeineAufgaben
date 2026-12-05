"""Datenbank programmatisch auf den neuesten Stand bringen."""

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
