"""Buckets: die Spalten eines Plans."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from meineaufgaben.db.models import Bucket
from meineaufgaben.domain import limits
from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import BucketCreate, BucketUpdate
from meineaufgaben.services.plans import get_plan


def get_bucket(session: Session, bucket_id: int) -> Bucket:
    bucket = session.get(Bucket, bucket_id)
    if bucket is None:
        raise NotFoundError("Bucket", bucket_id)
    return bucket


def create_bucket(session: Session, plan_id: int, data: BucketCreate) -> Bucket:
    """Neuer Bucket ganz rechts."""
    plan = get_plan(session, plan_id)
    if len(plan.buckets) >= limits.MAX_BUCKETS:
        raise DomainError(
            "too_many_buckets", f"Ein Plan kann höchstens {limits.MAX_BUCKETS} Buckets haben."
        )
    last = session.scalar(select(func.max(Bucket.sort_order)).where(Bucket.plan_id == plan.id))
    bucket = Bucket(name=data.name, sort_order=0 if last is None else last + 1)
    plan.buckets.append(bucket)
    session.commit()
    return bucket


def rename_bucket(session: Session, bucket_id: int, data: BucketUpdate) -> Bucket:
    bucket = get_bucket(session, bucket_id)
    bucket.name = data.name
    session.commit()
    return bucket


def delete_bucket(session: Session, bucket_id: int) -> None:
    """Löscht den Bucket samt seinen Aufgaben (ON DELETE CASCADE)."""
    session.delete(get_bucket(session, bucket_id))
    session.commit()


def reorder_buckets(session: Session, plan_id: int, ids: list[int]) -> list[Bucket]:
    """ids: alle Bucket-IDs des Plans in der neuen Reihenfolge – jede genau einmal."""
    plan = get_plan(session, plan_id)
    buckets = {bucket.id: bucket for bucket in plan.buckets}
    if len(ids) != len(buckets) or set(ids) != set(buckets):
        raise DomainError("invalid_order", "Die Reihenfolge passt nicht zu den Buckets des Plans.")
    for position, bucket_id in enumerate(ids):
        buckets[bucket_id].sort_order = position
    session.commit()
    return [buckets[bucket_id] for bucket_id in ids]
