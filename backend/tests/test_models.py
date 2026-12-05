"""Datenmodell: Standardwerte und Löschregeln – auf dem Schema aus der Migration."""

import uuid

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError

from meineaufgaben.db.models import (
    Bucket,
    ChecklistItem,
    Label,
    Plan,
    Priority,
    Progress,
    Task,
    task_label,
)


def make_task(session, title="Steuererklärung") -> Task:
    plan = Plan(name="Haushalt", color="blau")
    bucket = Bucket(plan=plan, name="Zu erledigen")
    session.add(plan)
    session.flush()  # erst IDs vergeben – task braucht plan_id und bucket_id
    task = Task(plan_id=plan.id, bucket_id=bucket.id, title=title)
    session.add(task)
    session.flush()
    return task


def count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_new_task_gets_uid_and_defaults(session):
    task = make_task(session)
    session.commit()
    assert uuid.UUID(task.uid).version == 4
    assert task.progress is Progress.NOT_STARTED
    assert task.priority is Priority.MEDIUM
    assert task.notes == ""
    assert task.completed_at is None
    assert task.created_at is not None


def test_uid_is_unique(session):
    first = make_task(session, "A")
    second = make_task(session, "B")
    second.uid = first.uid
    with pytest.raises(IntegrityError):
        session.flush()


def test_deleting_plan_removes_everything(session):
    task = make_task(session)
    plan = session.get(Plan, task.plan_id)
    label = Label(plan=plan, name="Steuer", color="rot")
    session.add(label)
    task.labels.append(label)
    task.checklist_items.append(ChecklistItem(text="Belege sammeln"))
    session.commit()

    session.delete(plan)
    session.commit()

    for model in (Plan, Bucket, Label, Task, ChecklistItem):
        assert count(session, model) == 0, model.__name__
    assert count(session, task_label) == 0


def test_sql_delete_of_bucket_cascades_in_database(session):
    """ON DELETE CASCADE steht im Schema – nicht nur im ORM."""
    task = make_task(session)
    task.checklist_items.append(ChecklistItem(text="Punkt"))
    session.commit()

    session.execute(delete(Bucket))
    session.commit()

    assert count(session, Task) == 0
    assert count(session, ChecklistItem) == 0


def test_database_rejects_unknown_progress(session):
    task = make_task(session)
    session.commit()
    with pytest.raises(IntegrityError):
        session.execute(text("UPDATE task SET progress = 'bogus' WHERE id = :id"), {"id": task.id})
