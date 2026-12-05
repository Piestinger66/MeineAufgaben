"""Sicherung wiederherstellen (nach Ahnengrün, ohne Fotos).

Grundsatz: Eine Sicherung kann von außen kommen (USB-Stick, Cloud) und wird deshalb wie eine
fremde Datei behandelt. Erst wird alles in einem Arbeitsordner geprüft – dabei ändert sich an
den laufenden Daten nichts –, dann wird übernommen:

1. ZIP prüfen: keine Pfade aus dem Arbeitsordner hinaus, keine riesigen entpackten Größen,
   nur der Eintrag aufgaben.db wird entpackt.
2. Datenbank prüfen (nur lesend, trusted_schema=OFF): Integrität, Pflichttabellen, **keine
   Trigger oder Views** – das eigene Schema hat keine; vor der Migration ablehnen, sonst würden
   deren Änderungen präparierte Trigger auslösen (Ahnengrün F6).
3. Schema-Stand bekannt? Sonst stammt die Sicherung aus einer neueren Programmversion.
4. Kopie migrieren und ihre Struktur mit der laufenden Datenbank vergleichen.
5. Sicherheitskopie des jetzigen Stands, dann über die SQLite-Backup-API in die geöffnete
   Datenbank kopieren (atomar, kein Dateitausch – unter Windows ist die Datei gesperrt).
"""

import re
import secrets
import shutil
import sqlite3
import zipfile
from pathlib import Path, PurePosixPath

from sqlalchemy import Engine

from meineaufgaben.config import Settings
from meineaufgaben.db.migrate import known_revisions, upgrade_to_head
from meineaufgaben.errors import DomainError
from meineaufgaben.services.backup import DB_ENTRY, create_backup

# Obergrenze für die entpackte Größe aller Einträge (Schutz vor „Zip-Bomben“). Eine echte
# Sicherung ist wenige MB groß.
MAX_UNPACKED_BYTES = 500 * 1024**2
REQUIRED_TABLES = {"plan", "bucket", "task", "alembic_version"}
UNEXPECTED_STRUCTURE = (
    "Die Sicherung enthält eine unerwartete Datenbank-Struktur und wird nicht verwendet."
)


def _is_unsafe(name: str) -> bool:
    """Absolute Pfade, Laufwerksbuchstaben und „..“ würden aus dem Arbeitsordner führen."""
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        return True
    return ".." in PurePosixPath(normalized).parts


def _check_archive(archive: zipfile.ZipFile) -> None:
    infos = archive.infolist()
    if any(_is_unsafe(info.filename) for info in infos):
        raise DomainError(
            "unsafe_backup", "Die Sicherung enthält ungültige Dateipfade und wird nicht verwendet."
        )
    if sum(info.file_size for info in infos) > MAX_UNPACKED_BYTES:
        raise DomainError("backup_too_large", "Die Sicherung ist entpackt zu groß.")
    if DB_ENTRY not in archive.namelist():
        raise DomainError("invalid_backup", "Die Datei ist keine Sicherung von MeineAufgaben.")


def _read_only(db_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
    connection.execute("PRAGMA trusted_schema=OFF")  # nichts aus dem fremden Schema ausführen
    return connection


def _check_database(db_path: Path) -> None:
    try:
        connection = _read_only(db_path)
        try:
            if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise sqlite3.DatabaseError("integrity_check")
            tables = {
                row[0]
                for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            foreign_code = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type IN ('trigger', 'view') LIMIT 1"
            ).fetchone()
        finally:
            connection.close()
    except sqlite3.Error as exc:
        raise DomainError(
            "invalid_backup", "Die Datenbank in der Sicherung ist beschädigt."
        ) from exc
    if not REQUIRED_TABLES <= tables:
        raise DomainError("invalid_backup", "Die Datei ist keine Sicherung von MeineAufgaben.")
    if foreign_code:
        raise DomainError("invalid_backup", UNEXPECTED_STRUCTURE)


def prepare_restore(zip_path: Path, work_dir: Path) -> Path:
    """Prüft das ZIP, entpackt aufgaben.db nach work_dir und prüft die Datenbank.
    Liefert den Pfad der Datenbank. Aufräumen von work_dir ist Sache des Aufrufers."""
    work_dir.mkdir(parents=True)
    try:
        archive = zipfile.ZipFile(zip_path)
    except (zipfile.BadZipFile, OSError) as exc:
        raise DomainError(
            "invalid_backup", "Die Datei ist keine Sicherung von MeineAufgaben (kein ZIP-Archiv)."
        ) from exc
    db_path = work_dir / DB_ENTRY  # fester Name, unabhängig vom Inhalt des Archivs
    with archive:
        _check_archive(archive)
        with archive.open(DB_ENTRY) as source, open(db_path, "wb") as destination:
            shutil.copyfileobj(source, destination)
    _check_database(db_path)
    return db_path


def _check_revision(db_path: Path) -> None:
    connection = _read_only(db_path)
    try:
        revision = connection.execute("SELECT version_num FROM alembic_version").fetchone()
    finally:
        connection.close()
    if revision is None or revision[0] not in known_revisions():
        raise DomainError(
            "newer_backup",
            "Die Sicherung stammt aus einer neueren Programmversion und kann hier nicht "
            "wiederhergestellt werden.",
        )


def _objects(connection: sqlite3.Connection) -> set[tuple[str, str, str]]:
    """Alle Schema-Objekte (Art, Name, Tabelle) ohne SQLites eigene."""
    return set(
        connection.execute(
            "SELECT type, name, tbl_name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
        ).fetchall()
    )


def _columns(connection: sqlite3.Connection, tables: list[str]) -> dict[str, set[tuple]]:
    """Spalten je Tabelle mit Name, Typ, NOT NULL, Default, Primärschlüssel und „hidden“
    (berechnete Spalten) – gleiche Namen allein reichen nicht, ein Default könnte sonst
    eigenen Code mitbringen."""
    return {
        name: {row[1:] for row in connection.execute(f'PRAGMA table_xinfo("{name}")')}
        for name in tables
    }


def _check_schema(db_path: Path, engine: Engine) -> None:
    """Die migrierte Kopie muss genau dieselbe Struktur haben wie die laufende Datenbank –
    die Backup-API kopiert das Schema 1:1 mit. Erst die Objektlisten vergleichen, erst bei
    Gleichheit die Spalten lesen: So gelangen nur eigene, bekannte Tabellennamen in ein PRAGMA."""
    backup = _read_only(db_path)
    live = engine.raw_connection()
    try:
        expected = _objects(live.driver_connection)
        if _objects(backup) != expected:
            raise DomainError("invalid_backup", UNEXPECTED_STRUCTURE)
        tables = sorted(name for kind, name, _ in expected if kind == "table")
        if _columns(backup, tables) != _columns(live.driver_connection, tables):
            raise DomainError("invalid_backup", UNEXPECTED_STRUCTURE)
    finally:
        backup.close()
        live.close()


def _copy_into_live_database(source: Path, engine: Engine) -> None:
    """Kopiert über die SQLite-Backup-API **in** die geöffnete Datenbank. Der Vorgang gelingt
    ganz oder ändert die Zieldatenbank nicht."""
    destination = engine.raw_connection()
    try:
        connection = sqlite3.connect(source)
        try:
            connection.backup(destination.driver_connection)
        finally:
            connection.close()
    finally:
        destination.close()


def restore_backup(engine: Engine, settings: Settings, zip_path: Path) -> str:
    """Stellt eine Sicherung wieder her und liefert den Namen der Sicherheitskopie
    (Stand vor dem Wiederherstellen)."""
    work_dir = settings.data_dir / f"restore-{secrets.token_hex(4)}"
    try:
        db_path = prepare_restore(zip_path, work_dir)
        _check_revision(db_path)
        upgrade_to_head(f"sqlite:///{db_path.as_posix()}")
        _check_schema(db_path, engine)

        safety = create_backup(settings.db_path, settings.backup_dir, reason="vor-wiederherstellen")
        try:
            _copy_into_live_database(db_path, engine)
        except sqlite3.Error as exc:
            raise DomainError(
                "restore_failed",
                f"Die Daten konnten nicht übernommen werden ({exc}). "
                "Die bisherigen Daten sind unverändert.",
            ) from exc
        # Verbindungen im Pool könnten noch das alte Schema zwischengespeichert haben.
        engine.dispose()
        return safety.name
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
