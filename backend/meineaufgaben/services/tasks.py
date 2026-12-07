"""Aufgaben: anlegen, lesen, ändern, verschieben, löschen."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from meineaufgaben.db.models import Label, Plan, Progress, Task, utcnow
from meineaufgaben.domain import limits
from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import TaskCreate, TaskUpdate
from meineaufgaben.services.buckets import get_bucket
from meineaufgaben.services.plans import get_plan


def list_tasks(session: Session, plan_id: int) -> list[Task]:
    get_plan(session, plan_id)  # unbekannter Plan → 404 statt leerer Liste
    query = (
        select(Task)
        .where(Task.plan_id == plan_id)
        .options(selectinload(Task.labels), selectinload(Task.checklist_items))
        .order_by(Task.bucket_id, Task.sort_order, Task.id)
    )
    return list(session.scalars(query))


def list_open_tasks(session: Session) -> list[Task]:
    """Offene Aufgaben aller nicht archivierten Pläne – Ansicht „Meine Aufgaben“.
    Nach Fälligkeit sortiert, ohne Datum zuletzt; die Feinsortierung macht das Frontend."""
    query = (
        select(Task)
        .join(Plan, Task.plan_id == Plan.id)
        .where(Plan.archived.is_(False), Task.progress != Progress.COMPLETED)
        .options(selectinload(Task.labels), selectinload(Task.checklist_items))
        .order_by(Task.due_date.is_(None), Task.due_date, Task.id)
    )
    return list(session.scalars(query))


def get_task(session: Session, task_id: int) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise NotFoundError("Aufgabe", task_id)
    return task


def create_task(session: Session, bucket_id: int, data: TaskCreate) -> Task:
    """Neue Aufgabe ganz oben im Bucket (wie im Planner)."""
    bucket = get_bucket(session, bucket_id)
    count = session.scalar(
        select(func.count()).select_from(Task).where(Task.plan_id == bucket.plan_id)
    )
    if count >= limits.MAX_TASKS:
        raise DomainError(
            "too_many_tasks", f"Ein Plan kann höchstens {limits.MAX_TASKS} Aufgaben haben."
        )
    first = session.scalar(select(func.min(Task.sort_order)).where(Task.bucket_id == bucket.id))
    task = Task(
        plan_id=bucket.plan_id,
        bucket=bucket,
        title=data.title,
        sort_order=0 if first is None else first - 1,
    )
    session.add(task)
    session.commit()
    return task


def update_task(session: Session, task_id: int, data: TaskUpdate) -> Task:
    """Erst alles prüfen, dann ändern – ein Fehler lässt die Aufgabe unverändert."""
    task = get_task(session, task_id)
    changes = data.model_dump(exclude_unset=True)
    start = changes.get("start_date", task.start_date)
    due = changes.get("due_date", task.due_date)
    if start is not None and due is not None and start > due:
        raise DomainError("invalid_dates", "Das Startdatum liegt nach dem Fälligkeitsdatum.")
    if "label_ids" in changes:
        task.labels = _labels_of_plan(session, task.plan_id, changes.pop("label_ids"))
    if "progress" in changes and changes["progress"] != task.progress:
        task.completed_at = utcnow() if changes["progress"] == Progress.COMPLETED else None
    for field, value in changes.items():
        setattr(task, field, value)
    session.commit()
    return task


def _labels_of_plan(session: Session, plan_id: int, ids: list[int]) -> list[Label]:
    wanted = set(ids)
    labels = list(
        session.scalars(select(Label).where(Label.id.in_(wanted), Label.plan_id == plan_id))
    )
    if len(labels) != len(wanted):
        raise DomainError("invalid_label", "Eine Bezeichnung gehört nicht zu diesem Plan.")
    return labels


def delete_task(session: Session, task_id: int) -> None:
    """Löscht die Aufgabe samt Checkliste und Bezeichnungs-Zuordnungen (CASCADE)."""
    session.delete(get_task(session, task_id))
    session.commit()


def order_bucket(session: Session, bucket_id: int, ids: list[int]) -> list[Task]:
    """ids: alle Aufgaben, die danach im Bucket liegen, in der neuen Reihenfolge – die
    bisherigen vollständig, dazu Aufgaben, die aus anderen Buckets desselben Plans
    hierher wandern. Der Herkunfts-Bucket behält seine Reihenfolge (mit Lücke)."""
    bucket = get_bucket(session, bucket_id)
    current = {task.id for task in bucket.tasks}
    wanted = set(ids)
    if len(wanted) != len(ids) or not current <= wanted:
        raise _invalid_order()
    tasks = {
        task.id: task
        for task in session.scalars(
            select(Task).where(Task.id.in_(wanted), Task.plan_id == bucket.plan_id)
        )
    }
    if len(tasks) != len(wanted):
        raise _invalid_order()
    for position, task_id in enumerate(ids):
        tasks[task_id].bucket = bucket
        tasks[task_id].sort_order = position
    session.commit()
    return [tasks[task_id] for task_id in ids]


def _invalid_order() -> DomainError:
    return DomainError("invalid_order", "Die Reihenfolge passt nicht zu den Aufgaben des Buckets.")
