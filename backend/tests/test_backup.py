"""Sicherungen anlegen, auflisten, aufräumen; Namen prüfen."""

import zipfile
from datetime import date, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import PlanCreate, TaskCreate
from meineaufgaben.services import plans as plan_service
from meineaufgaben.services import tasks as task_service
from meineaufgaben.services.backup import (
    START_KEEP,
    backup_file,
    copy_db_entry,
    create_backup,
    has_start_backup_on,
    list_backups,
    prune_start_backups,
)

NOON = datetime(2026, 12, 5, 12, 0, 0)


def fill(engine, count=2):
    """Legt einen Plan mit `count` Aufgaben an."""
    with Session(engine) as session:
        plan = plan_service.create_plan(session, PlanCreate(name="Haushalt"))
        for number in range(count):
            task_service.create_task(session, plan.buckets[0].id, TaskCreate(title=f"A{number}"))


def test_backup_contains_database(settings, engine):
    path = create_backup(settings.db_path, settings.backup_dir, now=NOON)
    assert path.name == "aufgaben-20261205-120000.zip"
    assert path.parent == settings.backup_dir
    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == ["aufgaben.db"]
    assert list(settings.backup_dir.iterdir()) == [path]  # keine Arbeitsdatei bleibt liegen


def test_same_second_gets_counter(settings, engine):
    first = create_backup(settings.db_path, settings.backup_dir, now=NOON, reason="start")
    second = create_backup(settings.db_path, settings.backup_dir, now=NOON, reason="start")
    assert (first.name, second.name) == (
        "aufgaben-20261205-120000-start.zip",
        "aufgaben-20261205-120000-2-start.zip",
    )


@pytest.mark.parametrize("reason", ["../x", "boese", "", "START"])
def test_unknown_reason_is_rejected(settings, engine, reason):
    with pytest.raises(ValueError):
        create_backup(settings.db_path, settings.backup_dir, reason=reason)


def test_list_newest_first_with_task_count(settings, engine):
    create_backup(settings.db_path, settings.backup_dir, now=NOON)
    fill(engine)
    create_backup(settings.db_path, settings.backup_dir, now=NOON + timedelta(hours=1))
    backups = list_backups(settings.backup_dir)
    assert [(b.name, b.tasks, b.reason) for b in backups] == [
        ("aufgaben-20261205-130000.zip", 2, None),
        ("aufgaben-20261205-120000.zip", 0, None),
    ]
    assert backups[0].created == NOON + timedelta(hours=1)
    assert backups[0].size > 0


def test_list_orders_by_counter_within_second(settings, engine):
    for _ in range(3):
        create_backup(settings.db_path, settings.backup_dir, now=NOON)
    names = [b.name for b in list_backups(settings.backup_dir)]
    assert names == [
        "aufgaben-20261205-120000-3.zip",
        "aufgaben-20261205-120000-2.zip",
        "aufgaben-20261205-120000.zip",
    ]


def test_list_ignores_foreign_files(settings, engine):
    create_backup(settings.db_path, settings.backup_dir, now=NOON)
    (settings.backup_dir / "notiz.txt").write_text("x")
    (settings.backup_dir / "aufgaben-kaputt.zip").write_text("x")
    (settings.backup_dir / "aufgaben-20261205-120001.zip").mkdir()
    assert [b.name for b in list_backups(settings.backup_dir)] == ["aufgaben-20261205-120000.zip"]


def test_list_without_folder_is_empty(settings):
    assert list_backups(settings.backup_dir) == []


def test_damaged_backup_has_no_task_count(settings):
    settings.backup_dir.mkdir()
    (settings.backup_dir / "aufgaben-20261205-120000.zip").write_bytes(b"kein zip")
    [info] = list_backups(settings.backup_dir)
    assert info.tasks is None


def test_task_view_is_not_counted(settings, tmp_path):
    """Eine präparierte Sicherung mit einer View namens task liefert keine Zahl."""
    import sqlite3

    db = tmp_path / "aufgaben.db"
    connection = sqlite3.connect(db)
    connection.execute("CREATE VIEW task AS SELECT 1 AS x")
    connection.close()
    settings.backup_dir.mkdir()
    with zipfile.ZipFile(settings.backup_dir / "aufgaben-20261205-120000.zip", "w") as archive:
        archive.write(db, "aufgaben.db")
    [info] = list_backups(settings.backup_dir)
    assert info.tasks is None


def test_prune_keeps_newest_start_backups_only(settings, engine):
    start = datetime(2026, 11, 1, 8, 0, 0)
    for day in range(START_KEEP + 3):
        create_backup(
            settings.db_path, settings.backup_dir, now=start + timedelta(days=day), reason="start"
        )
    manual = create_backup(settings.db_path, settings.backup_dir, now=start - timedelta(days=9))
    update = create_backup(
        settings.db_path, settings.backup_dir, now=start - timedelta(days=8), reason="vor-update"
    )

    removed = prune_start_backups(settings.backup_dir)

    assert len(removed) == 3
    remaining = list_backups(settings.backup_dir)
    starts = [b for b in remaining if b.reason == "start"]
    assert len(starts) == START_KEEP
    assert min(b.created for b in starts) == start + timedelta(days=3)
    assert manual.exists() and update.exists()


def test_has_start_backup_on(settings, engine):
    create_backup(settings.db_path, settings.backup_dir, now=NOON, reason="start")
    create_backup(settings.db_path, settings.backup_dir, now=NOON + timedelta(days=1))
    assert has_start_backup_on(settings.backup_dir, date(2026, 12, 5))
    assert not has_start_backup_on(settings.backup_dir, date(2026, 12, 6))  # nur von Hand


def test_has_start_backup_without_folder(settings):
    assert not has_start_backup_on(settings.backup_dir, date(2026, 12, 5))


def test_backup_file_finds_backup(settings, engine):
    path = create_backup(settings.db_path, settings.backup_dir, now=NOON)
    assert backup_file(settings.backup_dir, path.name) == path


@pytest.mark.parametrize(
    "name",
    [
        "../aufgaben.db",
        "..\\aufgaben.db",
        "aufgaben-20261205-120000.zip/..",
        "x.zip",
        "aufgaben-20261205-120000-boese.zip",
        "aufgaben.db",
    ],
)
def test_backup_file_rejects_foreign_names(settings, engine, name):
    with pytest.raises(DomainError) as error:
        backup_file(settings.backup_dir, name)
    assert error.value.code == "invalid_name"


def test_backup_file_missing(settings):
    with pytest.raises(NotFoundError):
        backup_file(settings.backup_dir, "aufgaben-20261205-120000.zip")


def _repack(zip_path, target, compression):
    """Packt aufgaben.db einer Sicherung mit anderem Verfahren neu."""
    with zipfile.ZipFile(zip_path) as archive:
        data = archive.read("aufgaben.db")
    with zipfile.ZipFile(target, "w", compression=compression) as archive:
        archive.writestr("aufgaben.db", data)
    return target


@pytest.mark.parametrize("compression", [zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA])
def test_unusual_compression_is_not_unpacked(settings, engine, compression):
    """Befund F3 (Security-Scan 2026-12-06): bzip2/LZMA entpackt Python ohne Grenze je Block –
    eine Zip-Bombe im Sicherungsordner sprengte sonst beim Öffnen des Dialogs den Speicher.
    Nur die eigenen Verfahren (stored/deflated) werden gelesen."""
    fill(engine)
    original = create_backup(settings.db_path, settings.backup_dir)
    _repack(original, settings.backup_dir / "aufgaben-20261205-120000.zip", compression)
    original.unlink()
    [info] = list_backups(settings.backup_dir)
    assert info.tasks is None


def test_copy_stops_at_limit(settings, engine, tmp_path):
    """Gezählt wird, was wirklich entpackt wird – nicht die Größe laut Archiv."""
    fill(engine)
    backup = create_backup(settings.db_path, settings.backup_dir)
    with zipfile.ZipFile(backup) as archive, pytest.raises(DomainError) as error:
        copy_db_entry(archive, tmp_path / "out.db", max_bytes=100)
    assert error.value.code == "backup_too_large"
