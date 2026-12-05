"""Datenbank beim Programmstart vorbereiten: vor Updates sichern, migrieren, täglich sichern."""

import logging
import sqlite3
from datetime import datetime

from meineaufgaben.config import Settings
from meineaufgaben.db.migrate import database_revision, head_revision, upgrade_to_head
from meineaufgaben.services.backup import (
    create_backup,
    has_start_backup_on,
    prune_start_backups,
)

log = logging.getLogger(__name__)


def prepare_database(settings: Settings, now: datetime | None = None) -> None:
    """1. Steht eine Migration an: vorher sichern (Anlass „vor-update“). Scheitert das, bricht
    der Start ab – keine Migration ohne Sicherung.
    2. Migrieren.
    3. Einmal am Tag sichern (Anlass „start“) und alte Start-Sicherungen aufräumen. Scheitert
    das, startet das Programm trotzdem (Warnung im Protokoll).

    Ein neuer, leerer Datenordner bekommt keine Sicherung – es gibt nichts zu schützen."""
    now = now or datetime.now()
    revision = database_revision(settings.db_path)
    existed = revision is not None
    if existed and revision != head_revision():
        create_backup(settings.db_path, settings.backup_dir, now=now, reason="vor-update")
    upgrade_to_head(settings.db_url)
    if existed and not has_start_backup_on(settings.backup_dir, now.date()):
        try:
            create_backup(settings.db_path, settings.backup_dir, now=now, reason="start")
            prune_start_backups(settings.backup_dir)
        except (OSError, sqlite3.Error):
            log.warning("Automatische Sicherung beim Start fehlgeschlagen", exc_info=True)
