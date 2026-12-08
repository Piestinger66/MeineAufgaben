"""Sicherungen: die Datenbank als ZIP im Sicherungsordner (nach Ahnengrün, ohne Fotos).

Kopiert wird über die Backup-API von SQLite statt als Datei: Die Kopie ist auch dann
konsistent, wenn das Programm gerade schreibt (WAL). Gesichert wird über den Dateipfad, nicht
über die Engine – so geht es auch beim Start vor der Migration, wenn es noch keine Engine gibt.
"""

import re
import sqlite3
import tempfile
import zipfile
import zlib
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from meineaufgaben.errors import DomainError, NotFoundError

DB_ENTRY = "aufgaben.db"
# Anlass im Dateinamen; ohne Anlass = von Hand. Nur Start-Sicherungen werden aufgeräumt.
REASONS = ("start", "vor-update", "vor-wiederherstellen", "vor-beispiel")
START_KEEP = 14
# aufgaben-<Datum>-<Uhrzeit>[-<Zähler>][-<Anlass>].zip – Zähler nur, wenn in derselben Sekunde
# schon eine Sicherung entstand. Die Anlässe stehen fest im Muster: Kein beliebiger Text kann
# so in einen Dateinamen gelangen, und fremde Namen (Pfade) passen nie.
BACKUP_NAME = re.compile(
    r"^aufgaben-(\d{8})-(\d{6})(?:-(\d+))?(?:-(" + "|".join(REASONS) + r"))?\.zip$"
)
# Einträge, die größer sind, werden zum Zählen nicht entpackt (eine echte DB hat wenige MB).
COUNT_MAX_BYTES = 200 * 1024**2


@dataclass(frozen=True)
class BackupInfo:
    name: str
    created: datetime
    reason: str | None  # None = von Hand
    size: int  # Bytes
    tasks: int | None  # None = Sicherung unlesbar/beschädigt


def _free_name(backup_dir: Path, stamp: str, reason: str | None) -> Path:
    """Nie eine vorhandene Sicherung überschreiben: in derselben Sekunde -2, -3 … anhängen."""
    suffix = f"-{reason}" if reason else ""
    target = backup_dir / f"aufgaben-{stamp}{suffix}.zip"
    counter = 2
    while target.exists():
        target = backup_dir / f"aufgaben-{stamp}-{counter}{suffix}.zip"
        counter += 1
    return target


def _copy_database(db_path: Path, target: Path) -> None:
    source = sqlite3.connect(db_path)
    try:
        destination = sqlite3.connect(target)
        try:
            source.backup(destination)
            # Die Kopie übernimmt den WAL-Modus der Quelle; als eigenständige Datei soll sie
            # ohne -wal/-shm lesbar sein (auch nur lesend geöffnet).
            destination.execute("PRAGMA journal_mode=DELETE")
        finally:
            destination.close()
    finally:
        source.close()


def create_backup(
    db_path: Path,
    backup_dir: Path,
    *,
    now: datetime | None = None,
    reason: str | None = None,
) -> Path:
    """Sichert die Datenbank db_path als ZIP nach backup_dir und liefert den Pfad.
    reason: Anlass aus REASONS; None = von Hand."""
    if reason is not None and reason not in REASONS:
        raise ValueError(f"Ungültiger Anlass für eine Sicherung: {reason!r}")
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    target = _free_name(backup_dir, stamp, reason)
    db_copy = target.with_suffix(".db.tmp")
    try:
        _copy_database(db_path, db_copy)
        with zipfile.ZipFile(target, "w") as archive:
            archive.write(db_copy, DB_ENTRY, compress_type=zipfile.ZIP_DEFLATED)
    except BaseException:
        target.unlink(missing_ok=True)  # keine halbe Sicherung liegen lassen
        raise
    finally:
        db_copy.unlink(missing_ok=True)
    return target


SAFE_COMPRESSION = (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
_CHUNK = 1024**2


def copy_db_entry(archive: zipfile.ZipFile, target: Path, max_bytes: int) -> None:
    """Entpackt aufgaben.db aus einer (fremden) Sicherung nach target.

    Nur stored/deflated (so legt das Programm selbst an): bei bzip2, LZMA und zstd entpackt
    Python jeden Block ohne Grenze – eine Zip-Bombe sprengte den Speicher, bevor die Größe
    laut Archiv greift (Befund F3 des Security-Scans). Gezählt wird, was wirklich entpackt
    wird; über max_bytes bricht das Kopieren ab."""
    info = archive.getinfo(DB_ENTRY)
    if info.compress_type not in SAFE_COMPRESSION:
        raise DomainError("invalid_backup", "Die Datei ist keine Sicherung von Meine Aufgaben.")
    written = 0
    with archive.open(info) as source, open(target, "wb") as destination:
        while chunk := source.read(_CHUNK):
            written += len(chunk)
            if written > max_bytes:
                raise DomainError("backup_too_large", "Die Sicherung ist entpackt zu groß.")
            destination.write(chunk)


def _count_tasks(zip_path: Path) -> int | None:
    """Aufgaben in der Datenbank einer Sicherung – None, wenn sie sich nicht lesen lässt."""
    try:
        with zipfile.ZipFile(zip_path) as archive, tempfile.TemporaryDirectory() as tmp:
            if archive.getinfo(DB_ENTRY).file_size > COUNT_MAX_BYTES:
                return None
            db_path = Path(tmp) / DB_ENTRY
            copy_db_entry(archive, db_path, COUNT_MAX_BYTES)
            connection = sqlite3.connect(db_path)
            try:
                # Fremde Datei: nichts aus ihrem Schema ausführen, und nur eine echte Tabelle
                # zählen (eine View „task“ könnte beliebige Abfragen enthalten).
                connection.execute("PRAGMA trusted_schema=OFF")
                kind = connection.execute(
                    "SELECT type FROM sqlite_master WHERE name = 'task'"
                ).fetchone()
                if kind != ("table",):
                    return None
                return connection.execute("SELECT COUNT(*) FROM task").fetchone()[0]
            finally:
                connection.close()
    except (
        zipfile.BadZipFile,
        KeyError,
        sqlite3.Error,
        OSError,
        DomainError,
        EOFError,
        RuntimeError,  # z. B. verschlüsselter Eintrag
        NotImplementedError,  # unbekanntes Packverfahren
        zlib.error,
    ):
        return None


def _parse(path: Path) -> tuple[datetime, int, str | None] | None:
    """(Zeitpunkt, Zähler, Anlass) einer Sicherung – None bei fremden Dateien."""
    match = BACKUP_NAME.match(path.name)
    if not match or not path.is_file():
        return None
    day, time, counter, reason = match.groups()
    try:
        created = datetime.strptime(day + time, "%Y%m%d%H%M%S")
    except ValueError:
        return None  # z. B. 13. Monat
    return created, int(counter or 1), reason  # ohne Zähler = erste der Sekunde


def _scan(backup_dir: Path) -> list[tuple[datetime, int, str | None, Path]]:
    """Alle Sicherungen im Ordner, neueste zuerst."""
    if not backup_dir.is_dir():
        return []
    found = []
    for path in backup_dir.iterdir():
        parsed = _parse(path)
        if parsed is not None:
            found.append((*parsed, path))
    found.sort(key=lambda entry: entry[:2], reverse=True)
    return found


def list_backups(backup_dir: Path) -> list[BackupInfo]:
    """Alle Sicherungen (nur ZIPs nach Namensmuster), neueste zuerst."""
    return [
        BackupInfo(
            name=path.name,
            created=created,
            reason=reason,
            size=path.stat().st_size,
            tasks=_count_tasks(path),
        )
        for created, _counter, reason, path in _scan(backup_dir)
    ]


def has_start_backup_on(backup_dir: Path, day: date) -> bool:
    return any(
        reason == "start" and created.date() == day
        for created, _counter, reason, _path in _scan(backup_dir)
    )


def prune_start_backups(backup_dir: Path, keep: int = START_KEEP) -> list[str]:
    """Löscht Start-Sicherungen über die neuesten `keep` hinaus; liefert die gelöschten Namen.
    Andere Sicherungen bleiben, bis man sie selbst löscht."""
    starts = [path for *_, reason, path in _scan(backup_dir) if reason == "start"]
    removed = []
    for path in starts[keep:]:
        path.unlink(missing_ok=True)
        removed.append(path.name)
    return removed


def backup_file(backup_dir: Path, name: str) -> Path:
    """Pfad einer Sicherung aus einem Namen von außen (API). Nur Namen nach Muster und nur im
    Sicherungsordner – kein Weg zu anderen Dateien (Pfad-Traversal)."""
    if not BACKUP_NAME.match(name):
        raise DomainError("invalid_name", "Ungültiger Name einer Sicherung.")
    base = backup_dir.resolve()
    path = (base / name).resolve()
    if not path.is_relative_to(base):
        raise DomainError("invalid_name", "Ungültiger Name einer Sicherung.")
    if not path.is_file():
        raise NotFoundError("Sicherung", name)
    return path
