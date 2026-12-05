"""Beispielplan für Tests und zum Ausprobieren."""

from datetime import date, timedelta

import pytest
from sqlalchemy import select

from meineaufgaben import beispiel
from meineaufgaben.db.migrate import upgrade_to_head
from meineaufgaben.db.models import Plan, Progress
from meineaufgaben.errors import DomainError
from meineaufgaben.instance import single_instance
from meineaufgaben.schemas import PlanCreate
from meineaufgaben.services import plans as plan_service
from meineaufgaben.services import tasks as task_service
from meineaufgaben.services.backup import list_backups

TODAY = date(2026, 12, 5)  # ein Samstag


def test_example_plan(session):
    plan = beispiel.add_example(session, today=TODAY)

    assert plan.name == beispiel.EXAMPLE_NAME
    assert [b.name for b in plan.buckets] == ["Zu erledigen", "In Arbeit", "Warten auf", "Erledigt"]
    assert len(plan.labels) >= 3
    tasks = task_service.list_tasks(session, plan.id)
    assert 10 <= len(tasks) <= 15
    due = {t.due_date for t in tasks}
    assert TODAY - timedelta(days=1) in due  # überfällig
    assert TODAY in due  # heute
    assert None in due  # ohne Datum
    assert any(d is not None and d > TODAY + timedelta(days=7) for d in due)  # später
    assert {t.priority for t in tasks} == {"urgent", "important", "medium", "low"}
    assert {t.progress for t in tasks} == set(Progress)
    assert sum(t.progress == Progress.COMPLETED for t in tasks) == 2
    assert any(t.notes for t in tasks)
    assert any(t.labels for t in tasks)
    checklists = [t.checklist_items for t in tasks if t.checklist_items]
    assert [(sum(i.done for i in items), len(items)) for items in checklists] == [(2, 4)]


def test_this_week_is_never_in_the_past(session):
    """„Diese Woche“-Aufgabe liegt zwischen heute und Sonntag – auch an einem Sonntag."""
    sunday = date(2026, 12, 6)
    plan = beispiel.add_example(session, today=sunday)
    titles = {t.title: t.due_date for t in task_service.list_tasks(session, plan.id)}
    assert titles[beispiel.THIS_WEEK_TITLE] == sunday


def test_other_plans_stay(session):
    plan_service.create_plan(session, PlanCreate(name="Haushalt"))
    beispiel.add_example(session, today=TODAY)
    names = list(session.scalars(select(Plan.name).order_by(Plan.id)))
    assert names == ["Haushalt", beispiel.EXAMPLE_NAME]


def test_example_only_once(session):
    beispiel.add_example(session, today=TODAY)
    with pytest.raises(DomainError) as error:
        beispiel.add_example(session, today=TODAY)
    assert error.value.code == "example_exists"
    assert len(list(session.scalars(select(Plan)))) == 1


@pytest.fixture
def data_env(settings, monkeypatch):
    monkeypatch.setenv("MEINEAUFGABEN_DATA_DIR", str(settings.data_dir))
    monkeypatch.delenv("MEINEAUFGABEN_DEV_ORIGIN", raising=False)
    return settings


def test_main_in_new_folder(data_env, capsys):
    beispiel.main()
    assert "Beispielplan angelegt" in capsys.readouterr().out
    assert list_backups(data_env.backup_dir) == []
    assert data_env.db_path.is_file()


def test_main_backs_up_existing_database(data_env):
    upgrade_to_head(data_env.db_url)
    beispiel.main()
    assert [b.reason for b in list_backups(data_env.backup_dir)] == ["vor-beispiel"]


def test_main_twice(data_env):
    beispiel.main()
    with pytest.raises(SystemExit) as exit_info:
        beispiel.main()
    assert "gibt es schon" in str(exit_info.value.code)
    assert list_backups(data_env.backup_dir) == []  # keine unnötige Sicherung


def test_main_while_program_runs(data_env):
    with single_instance(data_env.data_dir), pytest.raises(SystemExit) as exit_info:
        beispiel.main()
    assert "schließen" in str(exit_info.value.code)
