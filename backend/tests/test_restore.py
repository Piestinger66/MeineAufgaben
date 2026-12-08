"""Wiederherstellen: Prüfkette für Sicherungen als fremde Dateien, dann Daten übernehmen."""

import sqlite3
import zipfile

import pytest
from alembic import command
from alembic.util import CommandError
from sqlalchemy import select
from sqlalchemy.orm import Session

from meineaufgaben.db.migrate import alembic_config, upgrade_to_head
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


def _normalized(sql):
    """Reihenfolge der Zeilen in CREATE TABLE ohne Bedeutung: Ein Tabellen-Neuaufbau durch Alembic
    (batch, Migration 9995d187c4ff) ordnet die Constraints bei jedem Lauf anders an. Indizes und
    alle übrigen Objekte bleiben exakt verglichen."""
    if sql is None or not sql.startswith("CREATE TABLE"):
        return sql
    head, _, body = sql.partition("(")
    return head, sorted(line.strip().rstrip(",") for line in body.rstrip(")").splitlines())


def _schema_sql(engine):
    with engine.connect() as connection:
        return sorted(
            (kind, name, _normalized(sql))
            for kind, name, sql in connection.exec_driver_sql(
                "SELECT type, name, sql FROM sqlite_master"
            )
        )


def test_foreign_index_definition_does_not_reach_live_db(settings, engine, backup_with):
    """Befund F2 (Security-Scan 2026-12-06): Gleicher Name, andere Definition – ein UNIQUE-Index
    unter dem Namen eines eigenen Index. Übernommen werden nur Zeilen, nie das fremde Schema."""
    before = _schema_sql(engine)
    zip_path = backup_with(
        "DROP INDEX ix_task_plan_id; CREATE UNIQUE INDEX ix_task_plan_id ON task(plan_id);"
    )
    restore_backup(engine, settings, zip_path)
    assert _schema_sql(engine) == before
    fill(engine)  # zwei Aufgaben im selben Plan – mit dem fremden Index unmöglich
    assert task_count(engine) == 2


def test_restored_rows_arrive(settings, engine):
    fill(engine, "Haushalt", 3)
    saved = create_backup(settings.db_path, settings.backup_dir)
    fill(engine, "Garten", 1)
    restore_backup(engine, settings, saved)
    assert plan_names(engine) == ["Haushalt"]
    assert task_count(engine) == 3


def test_bzip2_backup_is_rejected(settings, engine, backup_with, tmp_path):
    """Befund F3: bzip2 wird ohne Grenze entpackt – nur stored/deflated annehmen."""
    with zipfile.ZipFile(backup_with()) as archive:
        data = archive.read("aufgaben.db")
    path = tmp_path / "bz2.zip"
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_BZIP2) as archive:
        archive.writestr("aufgaben.db", data)
    assert_rejected("invalid_backup", engine, settings, path)


def test_trigger_is_rejected_before_migration(settings, engine, backup_with):
    fill(engine)
    zip_path = backup_with("CREATE TRIGGER t AFTER UPDATE ON task BEGIN DELETE FROM plan; END;")
    error = assert_rejected("invalid_backup", engine, settings, zip_path)
    assert "Struktur" in error.message
    assert task_count(engine) == 2


@pytest.mark.parametrize(
    ("create", "name", "kind"),
    [
        (
            "CREATE TRIGGER {n} AFTER INSERT ON task BEGIN DELETE FROM plan; END;",
            "sqliteXw",
            "TRIGGER",
        ),
        ("CREATE VIEW {n} AS SELECT * FROM task;", "sqliteXv", "VIEW"),
    ],
)
def test_foreign_code_with_uppercase_type_is_rejected(
    settings, engine, backup_with, create, name, kind
):
    """Befund F1 (Security-Scan 2026-12-06): SQLite lädt Objekte auch mit großgeschriebenem
    type in sqlite_master; die Sperre darf das nicht übersehen (auch nicht bei Namen „sqlite…“)."""
    fill(engine)
    zip_path = backup_with(
        create.format(n=name)
        + "PRAGMA writable_schema=ON;"
        + f"UPDATE sqlite_master SET type='{kind}' WHERE name='{name}';"
    )
    assert_rejected("invalid_backup", engine, settings, zip_path)
    assert task_count(engine) == 2


def test_failed_migration_leaves_no_work_dir(settings, engine, backup_with):
    """Befund F4 (Security-Scan 2026-12-06): Scheitert die Migration der Sicherung, muss ihre
    Datenbankverbindung trotzdem geschlossen werden – sonst bleibt unter Windows die
    entpackte Kopie in data/restore-* liegen."""
    fill(engine)
    zip_path = backup_with("INSERT INTO alembic_version VALUES ('ffffffffffff');")
    with pytest.raises(CommandError):  # Alembic kennt die zweite Revision nicht
        restore_backup(engine, settings, zip_path)
    assert task_count(engine) == 2
    assert not list(settings.data_dir.glob("restore-*"))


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


def test_backup_of_version_1_1_can_be_restored(settings, engine, tmp_path):
    """Sicherungen ohne die neuen Spalten werden erst migriert, dann übernommen."""
    folder = tmp_path / "v11"
    folder.mkdir()
    db_path = folder / "aufgaben.db"
    old_engine_url = f"sqlite:///{db_path.as_posix()}"
    command.upgrade(alembic_config(old_engine_url), "996f50ef1d7b")
    connection = sqlite3.connect(db_path)
    connection.executescript(
        "INSERT INTO plan (id, name, color, sort_order, archived, created_at, updated_at)"
        " VALUES (1, 'Alt', 'blau', 0, 0, '2026-12-01', '2026-12-01');"
        "INSERT INTO bucket (id, plan_id, name, sort_order) VALUES (1, 1, 'B', 0);"
        "INSERT INTO task (id, uid, plan_id, bucket_id, title, notes, progress, priority,"
        " sort_order, created_at, updated_at) VALUES (1, 'u-1', 1, 1, 'Müll', '',"
        " 'not_started', 'medium', 0, '2026-12-01', '2026-12-01');"
    )
    connection.close()
    backup = create_backup(db_path, folder / "backups")

    restore_backup(engine, settings, backup)

    assert plan_names(engine) == ["Alt"]
    assert task_count(engine) == 1


def test_backup_with_invalid_rule_is_rejected(settings, engine, backup_with):
    fill(engine)
    zip_path = backup_with(
        "PRAGMA ignore_check_constraints = ON;"
        "INSERT INTO plan (id, name, color, sort_order, archived, created_at, updated_at)"
        " VALUES (1, 'P', 'blau', 0, 0, '2026-12-01', '2026-12-01');"
        "INSERT INTO bucket (id, plan_id, name, sort_order) VALUES (1, 1, 'B', 0);"
        "INSERT INTO task (id, uid, plan_id, bucket_id, title, notes, progress, priority,"
        " sort_order, created_at, updated_at, recur_unit, recur_interval, untouched)"
        " VALUES (1, 'u-1', 1, 1, 'T', '', 'not_started', 'medium', 0, '2026-12-01',"
        " '2026-12-01', 'day', 5000, 0);"
    )
    assert_rejected("invalid_backup", engine, settings, zip_path)


def test_backup_with_dangling_previous_task_is_rejected(settings, engine, backup_with):
    fill(engine)
    zip_path = backup_with(
        "INSERT INTO plan (id, name, color, sort_order, archived, created_at, updated_at)"
        " VALUES (1, 'P', 'blau', 0, 0, '2026-12-01', '2026-12-01');"
        "INSERT INTO bucket (id, plan_id, name, sort_order) VALUES (1, 1, 'B', 0);"
        "INSERT INTO task (id, uid, plan_id, bucket_id, title, notes, progress, priority,"
        " sort_order, created_at, updated_at, previous_task_id, untouched)"
        " VALUES (1, 'u-1', 1, 1, 'T', '', 'not_started', 'medium', 0, '2026-12-01',"
        " '2026-12-01', 999, 0);"
    )
    assert_rejected("invalid_backup", engine, settings, zip_path)
