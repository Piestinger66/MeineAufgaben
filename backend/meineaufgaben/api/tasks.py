"""Aufgaben mit ihren Checklisten und Links."""

from fastapi import APIRouter

from meineaufgaben.api.deps import SessionDep
from meineaufgaben.schemas import (
    ChecklistCreate,
    ChecklistUpdate,
    LinkCreate,
    LinkUpdate,
    QuickTaskCreate,
    TaskCreate,
    TaskOrder,
    TaskOut,
    TaskTarget,
    TaskUpdate,
    TaskUpdateOut,
)
from meineaufgaben.services import checklist as checklist_service
from meineaufgaben.services import links as link_service
from meineaufgaben.services import tasks as task_service

router = APIRouter(prefix="/api", tags=["Aufgaben"])


@router.get("/plans/{plan_id}/tasks")
def list_tasks(plan_id: int, session: SessionDep) -> list[TaskOut]:
    return [TaskOut.model_validate(task) for task in task_service.list_tasks(session, plan_id)]


@router.post("/plans/{plan_id}/tasks", status_code=201)
def create_task_in_plan(plan_id: int, data: QuickTaskCreate, session: SessionDep) -> TaskOut:
    """Schnellerfassung aus Übersicht und Kalender: erster Bucket, ganz oben."""
    return TaskOut.model_validate(task_service.create_task_in_plan(session, plan_id, data))


@router.delete("/plans/{plan_id}/completed-tasks", status_code=204)
def delete_completed_tasks(plan_id: int, session: SessionDep) -> None:
    """Alle erledigten Aufgaben des Plans löschen."""
    task_service.delete_completed_tasks(session, plan_id)


@router.get("/my-tasks")
def list_my_tasks(session: SessionDep) -> list[TaskOut]:
    """Offene Aufgaben aller aktiven Pläne (Ansicht „Übersicht“)."""
    return [TaskOut.model_validate(task) for task in task_service.list_open_tasks(session)]


@router.post("/buckets/{bucket_id}/tasks", status_code=201)
def create_task(bucket_id: int, data: TaskCreate, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(task_service.create_task(session, bucket_id, data))


@router.put("/buckets/{bucket_id}/task-order")
def order_bucket(bucket_id: int, data: TaskOrder, session: SessionDep) -> list[TaskOut]:
    tasks = task_service.order_bucket(session, bucket_id, data.ids)
    return [TaskOut.model_validate(task) for task in tasks]


@router.patch("/tasks/{task_id}")
def update_task(task_id: int, data: TaskUpdate, session: SessionDep) -> TaskUpdateOut:
    result = task_service.update_task(session, task_id, data)
    return TaskUpdateOut(
        **TaskOut.model_validate(result.task).model_dump(),
        next_task=None if result.next_task is None else TaskOut.model_validate(result.next_task),
        removed_task_id=result.removed_task_id,
        series_ended=result.series_ended,
        next_task_skipped=result.next_task_skipped,
    )


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, session: SessionDep) -> None:
    task_service.delete_task(session, task_id)


@router.post("/tasks/{task_id}/move")
def move_task(task_id: int, data: TaskTarget, session: SessionDep) -> TaskOut:
    """In einen anderen Plan verschieben."""
    return TaskOut.model_validate(task_service.move_task(session, task_id, data))


@router.post("/tasks/{task_id}/copy", status_code=201)
def copy_task(task_id: int, data: TaskTarget, session: SessionDep) -> TaskOut:
    """Offene Kopie in einem Plan anlegen, auch im eigenen."""
    return TaskOut.model_validate(task_service.copy_task(session, task_id, data))


@router.post("/tasks/{task_id}/checklist", status_code=201)
def add_checklist_item(task_id: int, data: ChecklistCreate, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(checklist_service.add_item(session, task_id, data))


@router.patch("/checklist/{item_id}")
def update_checklist_item(item_id: int, data: ChecklistUpdate, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(checklist_service.update_item(session, item_id, data))


@router.delete("/checklist/{item_id}")
def delete_checklist_item(item_id: int, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(checklist_service.delete_item(session, item_id))


@router.post("/tasks/{task_id}/links", status_code=201)
def add_link(task_id: int, data: LinkCreate, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(link_service.add_link(session, task_id, data))


@router.patch("/links/{link_id}")
def update_link(link_id: int, data: LinkUpdate, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(link_service.update_link(session, link_id, data))


@router.delete("/links/{link_id}")
def delete_link(link_id: int, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(link_service.delete_link(session, link_id))


@router.post("/links/{link_id}/open", status_code=204)
def open_link(link_id: int, session: SessionDep) -> None:
    """Nimmt nur die Nummer, nie ein Ziel: Geöffnet wird allein, was gespeichert ist."""
    link_service.open_link(session, link_id)
