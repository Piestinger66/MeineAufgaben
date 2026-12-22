"""Offene Aufgaben mit Fälligkeit als Kalenderdatei (Plan 14)."""

from collections.abc import Collection
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from meineaufgaben.db.models import Progress, Task
from meineaufgaben.domain.ics import Event, calendar_text
from meineaufgaben.errors import DomainError
from meineaufgaben.services.tasks import active_plan


def _description(task: Task, plan_name: str) -> str:
    checklist = "\n".join(f"{'☑' if i.done else '☐'} {i.text}" for i in task.checklist_items)
    parts = (f"Plan: {plan_name}", task.notes.strip(), checklist)
    return "\n\n".join(part for part in parts if part)


def export_calendar(session: Session, plan_ids: Collection[int]) -> str:
    """Wiederkehrende Aufgaben erscheinen nur mit dem aktuellen Termin."""
    names = {plan_id: active_plan(session, plan_id).name for plan_id in plan_ids}
    tasks = session.scalars(
        select(Task)
        .where(
            Task.plan_id.in_(names),
            Task.due_date.is_not(None),
            Task.progress != Progress.COMPLETED,
        )
        .options(selectinload(Task.checklist_items))
        .order_by(Task.due_date, Task.id)
    )
    events = [
        Event(task.uid, task.due_date, task.title, _description(task, names[task.plan_id]))
        for task in tasks
    ]
    if not events:
        raise DomainError(
            "nothing_to_export", "In den gewählten Plänen ist keine offene Aufgabe fällig."
        )
    return calendar_text(events, datetime.now(UTC))
