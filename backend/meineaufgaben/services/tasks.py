"""Aufgaben: anlegen, lesen, ändern, verschieben, löschen."""

from dataclasses import dataclass
from datetime import date

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from meineaufgaben.db.models import (
    Bucket,
    ChecklistItem,
    Label,
    Plan,
    Progress,
    Task,
    TaskLink,
    utcnow,
)
from meineaufgaben.domain import limits
from meineaufgaben.domain.recurrence import RecurUnit, Rule, days_to_mask, next_due
from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import QuickTaskCreate, TaskCreate, TaskTarget, TaskUpdate
from meineaufgaben.services import settings as settings_service
from meineaufgaben.services.buckets import get_bucket
from meineaufgaben.services.plans import DEFAULT_BUCKET_NAME, get_plan


def local_today() -> date:
    """Heute auf diesem PC – eigene Funktion, damit Tests sie ersetzen können."""
    return date.today()


def list_tasks(session: Session, plan_id: int) -> list[Task]:
    get_plan(session, plan_id)  # unbekannter Plan → 404 statt leerer Liste
    query = (
        select(Task)
        .where(Task.plan_id == plan_id)
        .options(
            selectinload(Task.labels),
            selectinload(Task.checklist_items),
            selectinload(Task.links),
        )
        .order_by(Task.bucket_id, Task.sort_order, Task.id)
    )
    return list(session.scalars(query))


def list_open_tasks(session: Session) -> list[Task]:
    """Offene Aufgaben aller nicht archivierten Pläne – Ansicht „Übersicht“.
    Nach Fälligkeit sortiert, ohne Datum zuletzt; die Feinsortierung macht das Frontend."""
    query = (
        select(Task)
        .join(Plan, Task.plan_id == Plan.id)
        .where(Plan.archived.is_(False), Task.progress != Progress.COMPLETED)
        .options(
            selectinload(Task.labels),
            selectinload(Task.checklist_items),
            selectinload(Task.links),
        )
        .order_by(Task.due_date.is_(None), Task.due_date, Task.id)
    )
    return list(session.scalars(query))


def get_task(session: Session, task_id: int) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise NotFoundError("Aufgabe", task_id)
    return task


def _has_room(session: Session, plan_id: int) -> bool:
    count = session.scalar(select(func.count()).select_from(Task).where(Task.plan_id == plan_id))
    return count < limits.MAX_TASKS


def _require_room(session: Session, plan_id: int) -> None:
    if not _has_room(session, plan_id):
        raise DomainError(
            "too_many_tasks", f"Ein Plan kann höchstens {limits.MAX_TASKS} Aufgaben haben."
        )


def _top_of(session: Session, bucket_id: int) -> int:
    """sort_order für „ganz oben im Bucket“ (wie im Planner)."""
    first = session.scalar(select(func.min(Task.sort_order)).where(Task.bucket_id == bucket_id))
    return 0 if first is None else first - 1


def create_task(session: Session, bucket_id: int, data: TaskCreate) -> Task:
    """Neue Aufgabe ganz oben im Bucket (wie im Planner)."""
    bucket = get_bucket(session, bucket_id)
    _require_room(session, bucket.plan_id)
    task = Task(
        plan_id=bucket.plan_id,
        bucket=bucket,
        title=data.title,
        sort_order=_top_of(session, bucket.id),
    )
    session.add(task)
    session.commit()
    return task


def active_plan(session: Session, plan_id: int) -> Plan:
    plan = get_plan(session, plan_id)
    if plan.archived:
        raise DomainError(
            "plan_archived", "Der Plan ist archiviert. Bitte einen anderen Plan wählen."
        )
    return plan


def _first_bucket(session: Session, plan: Plan) -> Bucket:
    """Erster Bucket des Plans, notfalls ein neuer „Zu erledigen“ (noch ohne Commit)."""
    bucket = session.scalar(
        select(Bucket)
        .where(Bucket.plan_id == plan.id)
        .order_by(Bucket.sort_order, Bucket.id)
        .limit(1)
    )
    if bucket is None:
        bucket = Bucket(plan_id=plan.id, name=DEFAULT_BUCKET_NAME, sort_order=0)
        session.add(bucket)
        session.flush()
    return bucket


def create_task_in_plan(session: Session, plan_id: int, data: QuickTaskCreate) -> Task:
    """Schnellerfassung: ganz oben in den ersten Bucket, notfalls in einen neuen
    „Zu erledigen“. Merkt den Plan als Vorauswahl – alles in einem Commit."""
    plan = active_plan(session, plan_id)
    _require_room(session, plan.id)
    bucket = _first_bucket(session, plan)
    task = Task(
        plan_id=plan.id,
        bucket=bucket,
        title=data.title,
        due_date=data.due_date,
        sort_order=_top_of(session, bucket.id),
    )
    session.add(task)
    settings_service.remember_quick_add_plan(session, plan.id)
    session.commit()
    return task


_UNSET = object()


@dataclass
class TaskUpdateResult:
    """Was eine Änderung über die Aufgabe hinaus bewirkt hat (Wiederholung)."""

    task: Task
    next_task: Task | None = None
    removed_task_id: int | None = None
    series_ended: bool = False
    next_task_skipped: bool = False


def update_task(session: Session, task_id: int, data: TaskUpdate) -> TaskUpdateResult:
    """Erst alles prüfen, dann ändern – ein Fehler lässt die Aufgabe unverändert.

    Wiederholung: Eine Regel braucht eine Fälligkeit (fehlt sie, gilt heute; wird sie gelöscht,
    fällt die Regel weg). Abhaken legt die Nachfolgerin an, Zurücknehmen nimmt eine noch
    unangefasste wieder weg. Alles in einer Transaktion."""
    task = get_task(session, task_id)
    changes = data.model_dump(exclude_unset=True)
    rule = changes.pop("recurrence", _UNSET)
    rule_given = rule is not _UNSET
    if not rule_given:
        rule = _rule_of(task)
    elif data.recurrence is not None:
        rule = data.recurrence.model_dump()  # samt Standardwerten weggelassener Felder
    due = changes.get("due_date", task.due_date)
    if rule is not None and due is None:
        if "due_date" in changes:
            rule = None  # Fälligkeit gelöscht → Wiederholung weg
        else:
            due = changes["due_date"] = local_today()
    start = changes.get("start_date", task.start_date)
    if start is not None and due is not None and start > due:
        raise DomainError("invalid_dates", "Das Startdatum liegt nach dem Fälligkeitsdatum.")
    if rule is not None and rule["until"] is not None and rule["until"] < due:
        raise DomainError(
            "invalid_recurrence", "Das Enddatum der Wiederholung liegt vor der Fälligkeit."
        )
    if "label_ids" in changes:
        task.labels = _labels_of_plan(session, task.plan_id, changes.pop("label_ids"))
    old_progress = task.progress
    if "progress" in changes and changes["progress"] != task.progress:
        task.completed_at = utcnow() if changes["progress"] == Progress.COMPLETED else None
    for field, value in changes.items():
        setattr(task, field, value)
    _set_rule(task, rule, reset_anchor=rule_given or "due_date" in changes)
    task.untouched = False
    result = TaskUpdateResult(task)
    if task.progress != old_progress:
        if task.progress == Progress.COMPLETED:
            _spawn_successor(session, task, result)
        elif old_progress == Progress.COMPLETED:
            _withdraw_successor(session, task, result)
    session.commit()
    return result


def _rule_of(task: Task) -> dict | None:
    """Regel der Aufgabe im Format der API-Eingabe (ohne gemerkten Monatstag)."""
    recurrence = task.recurrence
    if recurrence is None:
        return None
    return {key: recurrence[key] for key in ("unit", "interval", "weekdays", "until")}


def _set_rule(task: Task, rule: dict | None, reset_anchor: bool) -> None:
    """Regel in die Spalten schreiben. Den Monatstag nur neu merken, wenn Fälligkeit oder Regel
    gesetzt wurden – sonst würde aus „am 31.“ nach dem Februar dauerhaft „am 28.“."""
    if rule is None:
        task.recur_unit = task.recur_interval = task.recur_weekdays = None
        task.recur_month_day = task.recur_until = None
        return
    task.recur_unit = RecurUnit(rule["unit"])
    task.recur_interval = rule["interval"]
    task.recur_weekdays = days_to_mask(rule["weekdays"]) if rule["weekdays"] else None
    task.recur_until = rule["until"]
    if reset_anchor or task.recur_month_day is None:
        task.recur_month_day = task.due_date.day


def _duplicate(task: Task, **fields) -> Task:
    """Neue offene Aufgabe mit dem Inhalt von task; Ort, Termine und Bezeichnungen in fields.
    Gemeinsam für die Nachfolgerin einer Serie und für Kopien."""
    return Task(
        title=task.title,
        notes=task.notes,
        priority=task.priority,
        recur_unit=task.recur_unit,
        recur_interval=task.recur_interval,
        recur_weekdays=task.recur_weekdays,
        recur_month_day=task.recur_month_day,
        recur_until=task.recur_until,
        checklist_items=[
            ChecklistItem(text=item.text, sort_order=item.sort_order)
            for item in task.checklist_items
        ],
        links=[
            TaskLink(name=link.name, target=link.target, sort_order=link.sort_order)
            for link in task.links
        ],
        **fields,
    )


def _spawn_successor(session: Session, task: Task, result: TaskUpdateResult) -> None:
    """Nachfolgerin mit dem nächsten Termin oben im selben Bucket anlegen."""
    if task.recur_unit is None or task.due_date is None:
        return
    if session.scalar(select(Task.id).where(Task.previous_task_id == task.id)) is not None:
        return  # schon einmal abgehakt, die Nachfolgerin besteht
    rule = Rule(
        task.recur_unit,
        task.recur_interval or 1,
        task.recur_weekdays,
        task.recur_month_day,
        task.recur_until,
    )
    due = next_due(rule, task.due_date, local_today())
    if due is None:
        result.series_ended = True
        return
    if not _has_room(session, task.plan_id):
        result.next_task_skipped = True
        return
    try:
        start = task.start_date + (due - task.due_date) if task.start_date else None
    except OverflowError:
        start = None
    successor = _duplicate(
        task,
        plan_id=task.plan_id,
        bucket_id=task.bucket_id,
        start_date=start,
        due_date=due,
        sort_order=_top_of(session, task.bucket_id),
        previous_task_id=task.id,
        untouched=True,
        labels=list(task.labels),
    )
    session.add(successor)
    session.flush()
    result.next_task = successor


def _withdraw_successor(session: Session, task: Task, result: TaskUpdateResult) -> None:
    """Zurückgenommen: unangefasste Nachfolgerin wieder entfernen, sonst die Regel der
    zurückgenommenen Aufgabe löschen – sonst liefen zwei Serien nebeneinander."""
    successor = session.scalar(select(Task).where(Task.previous_task_id == task.id))
    if successor is None:
        return
    if successor.untouched:
        result.removed_task_id = successor.id
        session.delete(successor)
    else:
        _set_rule(task, None, reset_anchor=True)


def _labels_of_plan(session: Session, plan_id: int, ids: list[int]) -> list[Label]:
    wanted = set(ids)
    labels = list(
        session.scalars(select(Label).where(Label.id.in_(wanted), Label.plan_id == plan_id))
    )
    if len(labels) != len(wanted):
        raise DomainError("invalid_label", "Eine Bezeichnung gehört nicht zu diesem Plan.")
    return labels


def move_task(session: Session, task_id: int, data: TaskTarget) -> Task:
    """In einen anderen Plan verschieben, ganz oben in den Ziel-Bucket – ein Commit.

    Gilt als Bearbeitung (untouched): Das Zurücknehmen einer erledigten Vorgängerin löscht die
    verschobene Aufgabe nicht mehr."""
    task = get_task(session, task_id)
    if data.plan_id == task.plan_id:
        raise DomainError("same_plan", "Die Aufgabe ist schon in diesem Plan.")
    bucket, labels = _prepare_target(session, task, data)
    sort_order = _top_of(session, bucket.id)
    task.plan_id = bucket.plan_id
    task.bucket = bucket
    task.sort_order = sort_order
    task.labels = labels
    task.untouched = False
    session.commit()
    return task


def _prepare_target(session: Session, task: Task, data: TaskTarget) -> tuple[Bucket, list[Label]]:
    """Ziel prüfen, fehlenden Bucket und fehlende Bezeichnungen anlegen (ohne Commit)."""
    plan = active_plan(session, data.plan_id)
    _require_room(session, plan.id)
    if data.bucket_id is None:
        bucket = _first_bucket(session, plan)
    else:
        bucket = session.get(Bucket, data.bucket_id)
        if bucket is None or bucket.plan_id != plan.id:
            raise DomainError("invalid_bucket", "Der Bucket gehört nicht zum gewählten Plan.")
    return bucket, _labels_in(task, plan)


def _labels_in(task: Task, plan: Plan) -> list[Label]:
    """Bezeichnungen der Aufgabe im Zielplan: genau gleicher Name, sonst ohne Rücksicht auf
    Groß-/Kleinschreibung, sonst neu mit derselben Farbe."""
    if plan.id == task.plan_id:
        return list(task.labels)
    exact: dict[str, Label] = {}
    folded: dict[str, Label] = {}
    for label in plan.labels:
        exact.setdefault(label.name, label)
        folded.setdefault(label.name.casefold(), label)
    result: list[Label] = []
    for label in sorted(task.labels, key=lambda item: item.id):
        key = label.name.casefold()
        match = exact.get(label.name) or folded.get(key)
        if match is None:
            if len(plan.labels) >= limits.MAX_LABELS:
                raise DomainError(
                    "too_many_labels",
                    f"Der Zielplan hat schon {limits.MAX_LABELS} Bezeichnungen; "
                    f"„{label.name}“ kann dort nicht angelegt werden.",
                )
            match = folded[key] = Label(name=label.name, color=label.color)
            plan.labels.append(match)
        if match not in result:
            result.append(match)
    return result


def copy_task(session: Session, task_id: int, data: TaskTarget) -> Task:
    """Offene Kopie ganz oben im Ziel-Bucket, auch im selben Plan; eigene Serie – ein Commit."""
    task = get_task(session, task_id)
    bucket, labels = _prepare_target(session, task, data)
    copy = _duplicate(
        task,
        plan_id=bucket.plan_id,
        bucket_id=bucket.id,
        start_date=task.start_date,
        due_date=task.due_date,
        sort_order=_top_of(session, bucket.id),
        labels=labels,
    )
    session.add(copy)
    session.commit()
    return copy


def delete_task(session: Session, task_id: int) -> None:
    """Löscht die Aufgabe samt Checkliste, Links und Bezeichnungs-Zuordnungen (CASCADE)."""
    session.delete(get_task(session, task_id))
    session.commit()


def delete_completed_tasks(session: Session, plan_id: int) -> None:
    """Löscht alle erledigten Aufgaben des Plans auf einmal. Ein einziges SQL-DELETE: Abhängiges
    räumt die Datenbank ab (CASCADE), offene Nachfolgerinnen einer Serie bleiben (SET NULL)."""
    get_plan(session, plan_id)  # unbekannter Plan → 404
    session.execute(
        delete(Task).where(Task.plan_id == plan_id, Task.progress == Progress.COMPLETED)
    )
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
        if tasks[task_id].bucket_id != bucket.id:
            tasks[task_id].untouched = False  # in einen anderen Bucket verschoben = bearbeitet
        tasks[task_id].bucket = bucket
        tasks[task_id].sort_order = position
    session.commit()
    return [tasks[task_id] for task_id in ids]


def _invalid_order() -> DomainError:
    return DomainError("invalid_order", "Die Reihenfolge passt nicht zu den Aufgaben des Buckets.")
