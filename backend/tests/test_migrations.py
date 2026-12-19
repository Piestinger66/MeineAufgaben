"""Die Migrationen erzeugen genau das Schema der Modelle."""

import sqlite3

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text

from meineaufgaben.db.migrate import alembic_config, head_revision, upgrade_to_head
from meineaufgaben.db.models import Base

TABLES = {
    "app_setting",
    "plan",
    "bucket",
    "label",
    "task",
    "task_label",
    "checklist_item",
    "task_link",
}


def test_fresh_database_has_all_tables(engine):
    assert TABLES <= set(inspect(engine).get_table_names())


def test_database_is_at_head(engine):
    with engine.connect() as connection:
        version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    assert version == head_revision()


def test_migrations_match_models(engine):
    """Schlägt fehl, wenn ein Modell geändert, aber keine Migration erzeugt wurde."""
    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"render_as_batch": True})
        assert compare_metadata(context, Base.metadata) == []


GRUNDSCHEMA = "996f50ef1d7b"


def test_upgrade_keeps_tasks_without_recurrence(tmp_path):
    """Erste Migration nach dem Grundschema: vorhandene Aufgaben bleiben, ohne Wiederholung."""
    db_path = tmp_path / "alt.db"
    url = f"sqlite:///{db_path.as_posix()}"
    command.upgrade(alembic_config(url), GRUNDSCHEMA)
    connection = sqlite3.connect(db_path)
    connection.executescript(
        "INSERT INTO plan (id, name, color, sort_order, archived, created_at, updated_at)"
        " VALUES (1, 'Alt', 'blau', 0, 0, '2026-12-01', '2026-12-01');"
        "INSERT INTO bucket (id, plan_id, name, sort_order) VALUES (1, 1, 'Zu erledigen', 0);"
        "INSERT INTO task (id, uid, plan_id, bucket_id, title, notes, progress, priority,"
        " sort_order, created_at, updated_at) VALUES (1, 'u-1', 1, 1, 'Müll', '',"
        " 'not_started', 'medium', 0, '2026-12-01', '2026-12-01');"
    )
    connection.close()

    upgrade_to_head(url)

    connection = sqlite3.connect(db_path)
    row = connection.execute(
        "SELECT title, recur_unit, recur_interval, previous_task_id, untouched FROM task"
    ).fetchone()
    connection.close()
    assert row == ("Müll", None, None, None, 0)


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE task SET recur_unit = 'hourly', recur_interval = 1",
        "UPDATE task SET recur_unit = 'day', recur_interval = 0",
        "UPDATE task SET recur_unit = 'day', recur_interval = 100",
        "UPDATE task SET recur_unit = 'day'",  # ohne Intervall
        "UPDATE task SET recur_interval = 1",  # ohne Einheit
        "UPDATE task SET recur_unit = 'week', recur_interval = 1, recur_weekdays = 128",
        "UPDATE task SET recur_unit = 'week', recur_interval = 1, recur_weekdays = 0",
        "UPDATE task SET recur_unit = 'month', recur_interval = 1, recur_month_day = 32",
    ],
)
def test_database_rejects_invalid_rules(tmp_path, sql):
    """Grenzen auch in der Datenbank – wichtig für Zeilen aus fremden Sicherungen."""
    db_path = tmp_path / "neu.db"
    upgrade_to_head(f"sqlite:///{db_path.as_posix()}")
    connection = sqlite3.connect(db_path)
    connection.executescript(
        "INSERT INTO plan (id, name, color, sort_order, archived, created_at, updated_at)"
        " VALUES (1, 'P', 'blau', 0, 0, '2026-12-01', '2026-12-01');"
        "INSERT INTO bucket (id, plan_id, name, sort_order) VALUES (1, 1, 'B', 0);"
        "INSERT INTO task (id, uid, plan_id, bucket_id, title, notes, progress, priority,"
        " sort_order, created_at, updated_at) VALUES (1, 'u-1', 1, 1, 'T', '',"
        " 'not_started', 'medium', 0, '2026-12-01', '2026-12-01');"
    )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(sql)
    connection.close()
