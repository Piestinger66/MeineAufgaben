"""Startablauf: vor Updates sichern, migrieren, einmal täglich sichern."""

from datetime import datetime, timedelta

import pytest

from meineaufgaben.db.migrate import database_revision, head_revision, upgrade_to_head
from meineaufgaben.main import create_app
from meineaufgaben.services import startup
from meineaufgaben.services.backup import START_KEEP, create_backup, list_backups

NOW = datetime(2026, 12, 5, 9, 30, 0)


@pytest.fixture
def existing(settings):
    """Datenordner mit vorhandener, aktueller Datenbank."""
    upgrade_to_head(settings.db_url)
    return settings


def reasons(settings):
    return [b.reason for b in list_backups(settings.backup_dir)]


def test_new_folder_gets_database_but_no_backup(settings):
    startup.prepare_database(settings, now=NOW)
    assert database_revision(settings.db_path) == head_revision()
    assert reasons(settings) == []


def test_leftover_work_files_are_removed(settings):
    """Befund F4: Reste eines abgebrochenen Wiederherstellens/Uploads räumt der Start auf –
    aber nur Namen nach dem eigenen Muster."""
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    work = settings.data_dir / "restore-0a1b2c3d"
    work.mkdir()
    (work / "aufgaben.db").write_bytes(b"x")
    upload = settings.data_dir / "upload-0a1b2c3d.zip"
    upload.write_bytes(b"x")
    foreign = settings.data_dir / "restore-notizen"
    foreign.mkdir()
    startup.prepare_database(settings, now=NOW)
    assert not work.exists()
    assert not upload.exists()
    assert foreign.exists()


def test_existing_database_gets_start_backup(existing):
    startup.prepare_database(existing, now=NOW)
    assert [b.name for b in list_backups(existing.backup_dir)] == [
        "aufgaben-20261205-093000-start.zip"
    ]


def test_only_one_start_backup_per_day(existing):
    startup.prepare_database(existing, now=NOW)
    startup.prepare_database(existing, now=NOW + timedelta(hours=5))
    assert reasons(existing) == ["start"]


def test_new_day_gets_new_start_backup(existing):
    startup.prepare_database(existing, now=NOW - timedelta(days=1))
    startup.prepare_database(existing, now=NOW)
    assert reasons(existing) == ["start", "start"]


def test_old_start_backups_are_pruned(existing):
    for day in range(START_KEEP, 0, -1):
        create_backup(
            existing.db_path, existing.backup_dir, now=NOW - timedelta(days=day), reason="start"
        )
    startup.prepare_database(existing, now=NOW)
    backups = list_backups(existing.backup_dir)
    assert len(backups) == START_KEEP
    assert backups[0].created == NOW
    assert min(b.created for b in backups) == NOW - timedelta(days=START_KEEP - 1)


def test_pending_migration_is_backed_up_first(existing, monkeypatch):
    calls = []
    real_backup = startup.create_backup

    def backup(*args, **kwargs):
        calls.append(("backup", kwargs.get("reason")))
        return real_backup(*args, **kwargs)

    monkeypatch.setattr(startup, "head_revision", lambda: "zukunft")
    monkeypatch.setattr(startup, "upgrade_to_head", lambda _url: calls.append(("upgrade", None)))
    monkeypatch.setattr(startup, "create_backup", backup)

    startup.prepare_database(existing, now=NOW)

    assert calls == [("backup", "vor-update"), ("upgrade", None), ("backup", "start")]
    assert sorted(reasons(existing)) == ["start", "vor-update"]


def test_no_migration_without_backup(existing, monkeypatch):
    upgrades = []

    def failing_backup(*_args, **_kwargs):
        raise OSError("Datenträger voll")

    monkeypatch.setattr(startup, "head_revision", lambda: "zukunft")
    monkeypatch.setattr(startup, "upgrade_to_head", upgrades.append)
    monkeypatch.setattr(startup, "create_backup", failing_backup)

    with pytest.raises(OSError):
        startup.prepare_database(existing, now=NOW)
    assert upgrades == []


def test_failed_start_backup_only_warns(existing, monkeypatch):
    def failing_backup(*_args, **_kwargs):
        raise OSError("Datenträger voll")

    # caplog geht hier nicht: Alembic ersetzt bei jeder Migration die Root-Handler (fileConfig).
    warnings = []
    monkeypatch.setattr(startup, "create_backup", failing_backup)
    monkeypatch.setattr(startup.log, "warning", lambda message, **_kw: warnings.append(message))

    startup.prepare_database(existing, now=NOW)  # wirft nicht

    assert warnings == ["Automatische Sicherung beim Start fehlgeschlagen"]


def test_create_app_backs_up_existing_database(existing):
    create_app(existing)
    assert reasons(existing) == ["start"]
