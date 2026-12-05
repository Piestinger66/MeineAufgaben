"""Einstellungen: zuletzt geöffneter Plan (bestimmt auch den Fenstertitel)."""

from fastapi import APIRouter, Request

from meineaufgaben.api.deps import SessionDep, show_plan_in_title
from meineaufgaben.schemas import CurrentPlan
from meineaufgaben.services import settings as settings_service

router = APIRouter(prefix="/api/settings", tags=["Einstellungen"])


@router.get("/current-plan")
def read_current_plan(session: SessionDep) -> CurrentPlan:
    plan = settings_service.current_plan(session)
    return CurrentPlan(plan_id=None if plan is None else plan.id)


@router.put("/current-plan")
def set_current_plan(data: CurrentPlan, session: SessionDep, request: Request) -> CurrentPlan:
    plan = settings_service.set_current_plan(session, data.plan_id)
    show_plan_in_title(request, None if plan is None else plan.name)
    return CurrentPlan(plan_id=data.plan_id)
