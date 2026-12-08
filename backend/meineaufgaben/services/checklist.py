"""Checklisten-Einträge. Jede Änderung gibt die ganze Aufgabe zurück – Karte (☑ 2/5) und
Panel sind damit mit einer Antwort aktuell."""

from sqlalchemy.orm import Session

from meineaufgaben.db.models import ChecklistItem, Task
from meineaufgaben.domain import limits
from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import ChecklistCreate, ChecklistUpdate
from meineaufgaben.services.tasks import get_task


def get_item(session: Session, item_id: int) -> ChecklistItem:
    item = session.get(ChecklistItem, item_id)
    if item is None:
        raise NotFoundError("Checklisten-Eintrag", item_id)
    return item


def add_item(session: Session, task_id: int, data: ChecklistCreate) -> Task:
    task = get_task(session, task_id)
    if len(task.checklist_items) >= limits.MAX_CHECKLIST_ITEMS:
        raise DomainError(
            "too_many_checklist_items",
            f"Eine Checkliste kann höchstens {limits.MAX_CHECKLIST_ITEMS} Einträge haben.",
        )
    last = max((item.sort_order for item in task.checklist_items), default=-1)
    task.checklist_items.append(ChecklistItem(text=data.text, sort_order=last + 1))
    task.untouched = False  # Nachfolgerin einer Wiederholung gilt jetzt als bearbeitet
    session.commit()
    return task


def update_item(session: Session, item_id: int, data: ChecklistUpdate) -> Task:
    item = get_item(session, item_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(item, field, value)
    item.task.untouched = False
    session.commit()
    return item.task


def delete_item(session: Session, item_id: int) -> Task:
    item = get_item(session, item_id)
    task = item.task
    task.checklist_items.remove(item)  # delete-orphan löscht die Zeile
    task.untouched = False
    session.commit()
    return task
