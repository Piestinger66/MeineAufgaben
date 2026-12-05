"""Pläne anlegen, lesen, ändern, löschen."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from meineaufgaben.db.models import Bucket, Plan
from meineaufgaben.errors import NotFoundError
from meineaufgaben.schemas import PlanCreate, PlanUpdate

DEFAULT_BUCKET_NAME = "Zu erledigen"


def list_plans(session: Session) -> list[Plan]:
    """Aktive Pläne zuerst, dann archivierte – jeweils in Anlage-Reihenfolge."""
    return list(session.scalars(select(Plan).order_by(Plan.archived, Plan.sort_order, Plan.id)))


def get_plan(session: Session, plan_id: int) -> Plan:
    plan = session.get(Plan, plan_id)
    if plan is None:
        raise NotFoundError("Plan", plan_id)
    return plan


def create_plan(session: Session, data: PlanCreate) -> Plan:
    last = session.scalar(select(func.max(Plan.sort_order)))
    plan = Plan(name=data.name, color=data.color, sort_order=(last or 0) + 1)
    # Wie im Planner: Ein neuer Plan ist sofort benutzbar.
    plan.buckets.append(Bucket(name=DEFAULT_BUCKET_NAME, sort_order=0))
    session.add(plan)
    session.commit()
    return plan


def update_plan(session: Session, plan_id: int, data: PlanUpdate) -> Plan:
    plan = get_plan(session, plan_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(plan, field, value)
    session.commit()
    return plan


def delete_plan(session: Session, plan_id: int) -> None:
    """Löscht den Plan samt Buckets, Bezeichnungen und Aufgaben (ON DELETE CASCADE)."""
    session.delete(get_plan(session, plan_id))
    session.commit()
