"""Datenbank beim Programmstart vorbereiten: vor Updates sichern, migrieren, täglich sichern."""

import logging
import re
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from meineaufgaben.config import Settings
from meineaufgaben.db.migrate import database_revision, head_revision, upgrade_to_head
from meineaufgaben.services.backup import (
    create_backup,
    has_start_backup_on,
    prune_start_backups,
)

log = logging.getLogger(__name__)

# Arbeitsdateien von Wiederherstellen und Upload (restore.py, api/backups.py): token_hex(4).
LEFTOVER = re.compile(r"(restore-[0-9a-f]{8}|upload-[0-9a-f]{8}\.zip)")


def remove_leftovers(data_dir: Path) -> None:
    """Räumt Reste eines abgebrochenen Wiederherstellens oder Uploads auf (Befund F4 des
    Security-Scans). Läuft beim Start unter der Instanz-Sperre, also nie während eines
    Wiederherstellens. Nur Namen nach dem festen Muster, keine Verknüpfungen."""
    if not data_dir.is_dir():
        return
    for entry in data_dir.iterdir():
        if not LEFTOVER.fullmatch(entry.name) or entry.is_symlink():
            continue
        try:
            if entry.is_dir():
                shutil.rmtree(entry)
            else:
                entry.unlink()
        except OSError:
            log.warning("Rest %s konnte nicht gelöscht werden", entry.name, exc_info=True)


def prepare_database(settings: Settings, now: datetime | None = None) -> None:
    """1. Steht eine Migration an: vorher sichern (Anlass „vor-update“). Scheitert das, bricht
    der Start ab – keine Migration ohne Sicherung.
    2. Migrieren.
    3. Einmal am Tag sichern (Anlass „start“) und alte Start-Sicherungen aufräumen. Scheitert
    das, startet das Programm trotzdem (Warnung im Protokoll).

    Ein neuer, leerer Datenordner bekommt keine Sicherung – es gibt nichts zu schützen."""
    now = now or datetime.now()
    remove_leftovers(settings.data_dir)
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
