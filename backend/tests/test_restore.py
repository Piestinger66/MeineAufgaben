"""Wiederherstellen: Prüfkette für Sicherungen als fremde Dateien, dann Daten übernehmen."""

import sqlite3
import zipfile

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from meineaufgaben.db.migrate import upgrade_to_head
from meineaufgaben.db.models import Plan, Task
from meineaufgaben.errors import DomainError
from meineaufgaben.schemas import PlanCreate, TaskCreate
from meineaufgaben.services import plans as plan_service
from meineaufgaben.services import restore
from meineaufgaben.services import tasks as task_service
from meineaufgaben.services.backup import create_backup, list_backups
from meineaufgaben.services.restore import restore_backup


def fill(engine, name="Haushalt", count=2):
    with Session(engine) as session:
        plan = plan_service.create_plan(session, PlanCreate(name=name))
        for number in range(count):
            task_service.create_task(session, plan.buckets[0].id, TaskCreate(title=f"A{number}"))


def plan_names(engine):
    with Session(engine) as session:
        return list(session.scalars(select(Plan.name).order_by(Plan.id)))


def task_count(engine):
    with Session(engine) as session:
        return len(list(session.scalars(select(Task))))


@pytest.fixture
def backup_with(tmp_path):
    """Sicherung einer frisch migrierten Datenbank, an der vorher `sql` ausgeführt wurde."""

    def _make(sql="", name="fremd"):
        folder = tmp_path / name
        folder.mkdir()
        db_path = folder / "aufgaben.db"
        upgrade_to_head(f"sqlite:///{db_path.as_posix()}")
        connection = sqlite3.connect(db_path)
        connection.executescript(sql)
        connection.close()
        return create_backup(db_path, folder / "backups")

    return _make


def make_zip(path, entries):
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return path


def assert_rejected(code, engine, settings, zip_path):
    names_before = plan_names(engine)
    with pytest.raises(DomainError) as error:
        restore_backup(engine, settings, zip_path)
    assert error.value.code == code
    assert plan_names(engine) == names_before
    assert not list(settings.data_dir.glob("restore-*"))
    return error.value


def test_restore_brings_back_old_state(settings, engine):
    fill(engine, "Haushalt", 2)
    saved = create_backup(settings.db_path, settings.backup_dir)
    fill(engine, "Neu", 3)

    safety = restore_backup(engine, settings, saved)

    assert plan_names(engine) == ["Haushalt"]
    assert task_count(engine) == 2
    assert safety.endswith("-vor-wiederherstellen.zip")
    [info] = [b for b in list_backups(settings.backup_dir) if b.name == safety]
    assert info.tasks == 5  # Sicherheitskopie enthält den Stand vor dem Wiederherstellen
    assert not list(settings.data_dir.glob("restore-*"))


def test_restore_of_foreign_backup(settings, engine, backup_with):
    zip_path = backup_with(
        "INSERT INTO plan (name, color, sort_order, archived, created_at, updated_at) "
        "VALUES ('Garten', 'gruen', 1, 0, '2026-01-01', '2026-01-01');"
    )
    fill(engine)
    restore_backup(engine, settings, zip_path)
    assert plan_names(engine) == ["Garten"]


def test_not_a_zip(settings, engine, tmp_path):
    path = tmp_path / "x.zip"
    path.write_text("kein zip")
    assert_rejected("invalid_backup", engine, settings, path)


def test_zip_without_database(settings, engine, tmp_path):
    path = make_zip(tmp_path / "x.zip", {"notiz.txt": b"x"})
    assert_rejected("invalid_backup", engine, settings, path)


@pytest.mark.parametrize("entry", ["../x", "/x", "C:/x", "a\\..\\x", "photos/../../x"])
def test_unsafe_entry_names(settings, engine, tmp_path, entry):
    path = make_zip(tmp_path / "x.zip", {"aufgaben.db": b"", entry: b"x"})
    assert_rejected("unsafe_backup", engine, settings, path)


def test_unpacked_size_limit(settings, engine, monkeypatch, backup_with):
    zip_path = backup_with()
    monkeypatch.setattr(restore, "MAX_UNPACKED_BYTES", 100)
    assert_rejected("backup_too_large", engine, settings, zip_path)


def test_damaged_database(settings, engine, tmp_path):
    path = make_zip(tmp_path / "x.zip", {"aufgaben.db": b"SQLite format 3\x00" + b"\x01" * 5000})
    assert_rejected("invalid_backup", engine, settings, path)


def test_trigger_is_rejected_before_migration(settings, engine, backup_with):
    fill(engine)
    zip_path = backup_with("CREATE TRIGGER t AFTER UPDATE ON task BEGIN DELETE FROM plan; END;")
    error = assert_rejected("invalid_backup", engine, settings, zip_path)
    assert "Struktur" in error.message
    assert task_count(engine) == 2


def test_view_is_rejected(settings, engine, backup_with):
    zip_path = backup_with("CREATE VIEW v AS SELECT * FROM task;")
    assert_rejected("invalid_backup", engine, settings, zip_path)


@pytest.mark.parametrize(
    "sql",
    [
        "CREATE TABLE extra (x INTEGER);",
        "ALTER TABLE task ADD COLUMN extra TEXT;",
        "DROP INDEX ix_task_due_date;",
    ],
)
def test_schema_must_match(settings, engine, backup_with, sql):
    zip_path = backup_with(sql)
    assert_rejected("invalid_backup", engine, settings, zip_path)


def test_changed_default_is_rejected(settings, engine, backup_with):
    """Gleiche Spaltennamen reichen nicht: Ein Default könnte eigenen Code mitbringen."""
    zip_path = backup_with(
        "ALTER TABLE app_setting RENAME TO alt;"
        "CREATE TABLE app_setting (key VARCHAR(50) NOT NULL, value TEXT NOT NULL "
        "DEFAULT (upper('x')), CONSTRAINT pk_app_setting PRIMARY KEY (key));"
        "DROP TABLE alt;"
    )
    assert_rejected("invalid_backup", engine, settings, zip_path)


def test_missing_required_table(settings, engine, backup_with):
    zip_path = backup_with("DROP TABLE checklist_item; DROP TABLE task_label; DROP TABLE task;")
    assert_rejected("invalid_backup", engine, settings, zip_path)


def test_newer_backup(settings, engine, backup_with):
    zip_path = backup_with("UPDATE alembic_version SET version_num = 'zukunft';")
    assert_rejected("newer_backup", engine, settings, zip_path)


def test_failed_copy_leaves_data_unchanged(settings, engine, backup_with, monkeypatch):
    fill(engine)
    zip_path = backup_with()

    def failing_copy(_source, _engine):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(restore, "_copy_into_live_database", failing_copy)
    error = assert_rejected("restore_failed", engine, settings, zip_path)
    assert "unverändert" in error.message
    assert task_count(engine) == 2
