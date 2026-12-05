"""Pläne und was direkt an einem Plan hängt (neue Buckets, Reihenfolge, Bezeichnungen)."""

from fastapi import APIRouter, Request

from meineaufgaben.api.deps import SessionDep, show_plan_in_title
from meineaufgaben.schemas import (
    BucketCreate,
    BucketOrder,
    BucketOut,
    LabelCreate,
    LabelOut,
    PlanCreate,
    PlanDetail,
    PlanSummary,
    PlanUpdate,
)
from meineaufgaben.services import buckets as bucket_service
from meineaufgaben.services import labels as label_service
from meineaufgaben.services import plans as plan_service
from meineaufgaben.services import settings as settings_service

router = APIRouter(prefix="/api/plans", tags=["Pläne"])

# Antworten werden noch im Endpunkt in Schemas umgewandelt – solange die Datenbank-Session
# offen ist (Buckets und Bezeichnungen werden dabei nachgeladen).


@router.get("")
def list_plans(session: SessionDep) -> list[PlanSummary]:
    return [PlanSummary.model_validate(plan) for plan in plan_service.list_plans(session)]


@router.post("", status_code=201)
def create_plan(data: PlanCreate, session: SessionDep) -> PlanDetail:
    return PlanDetail.model_validate(plan_service.create_plan(session, data))


@router.get("/{plan_id}")
def read_plan(plan_id: int, session: SessionDep) -> PlanDetail:
    return PlanDetail.model_validate(plan_service.get_plan(session, plan_id))


@router.patch("/{plan_id}")
def update_plan(
    plan_id: int, data: PlanUpdate, session: SessionDep, request: Request
) -> PlanDetail:
    plan = plan_service.update_plan(session, plan_id, data)
    current = settings_service.current_plan(session)
    if data.name is not None and current is not None and current.id == plan.id:
        show_plan_in_title(request, plan.name)
    return PlanDetail.model_validate(plan)


@router.delete("/{plan_id}", status_code=204)
def delete_plan(plan_id: int, session: SessionDep) -> None:
    plan_service.delete_plan(session, plan_id)
    settings_service.forget_plan(session, plan_id)


@router.post("/{plan_id}/buckets", status_code=201)
def create_bucket(plan_id: int, data: BucketCreate, session: SessionDep) -> BucketOut:
    return BucketOut.model_validate(bucket_service.create_bucket(session, plan_id, data))


@router.put("/{plan_id}/bucket-order")
def reorder_buckets(plan_id: int, data: BucketOrder, session: SessionDep) -> list[BucketOut]:
    buckets = bucket_service.reorder_buckets(session, plan_id, data.ids)
    return [BucketOut.model_validate(bucket) for bucket in buckets]


@router.post("/{plan_id}/labels", status_code=201)
def create_label(plan_id: int, data: LabelCreate, session: SessionDep) -> LabelOut:
    return LabelOut.model_validate(label_service.create_label(session, plan_id, data))
