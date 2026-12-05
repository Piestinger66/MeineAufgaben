"""Bezeichnungen (farbige Etiketten) eines Plans."""

from sqlalchemy.orm import Session

from meineaufgaben.db.models import Label
from meineaufgaben.domain import limits
from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import LabelCreate, LabelUpdate
from meineaufgaben.services.plans import get_plan


def get_label(session: Session, label_id: int) -> Label:
    label = session.get(Label, label_id)
    if label is None:
        raise NotFoundError("Bezeichnung", label_id)
    return label


def create_label(session: Session, plan_id: int, data: LabelCreate) -> Label:
    plan = get_plan(session, plan_id)
    if len(plan.labels) >= limits.MAX_LABELS:
        raise DomainError(
            "too_many_labels", f"Ein Plan kann höchstens {limits.MAX_LABELS} Bezeichnungen haben."
        )
    label = Label(name=data.name, color=data.color)
    plan.labels.append(label)
    session.commit()
    return label


def update_label(session: Session, label_id: int, data: LabelUpdate) -> Label:
    label = get_label(session, label_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(label, field, value)
    session.commit()
    return label


def delete_label(session: Session, label_id: int) -> None:
    """Entfernt die Bezeichnung auch von allen Aufgaben (ON DELETE CASCADE in task_label)."""
    session.delete(get_label(session, label_id))
    session.commit()
