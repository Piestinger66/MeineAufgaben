"""Einstellungen: zuletzt geöffneter Plan und zuletzt offene Ansicht (Fenstertitel),
Darstellung, Ansicht je Plan."""

from fastapi import APIRouter, Request

from meineaufgaben.api.deps import SessionDep, show_plan_in_title
from meineaufgaben.schemas import CalendarView, CurrentPlan, CurrentView, PlanView, ThemeSetting
from meineaufgaben.services import settings as settings_service

router = APIRouter(prefix="/api/settings", tags=["Einstellungen"])

# Fenstertitel der plan-übergreifenden Ansichten
VIEW_TITLES = {"my_tasks": "Übersicht", "calendar": "Kalender"}


@router.get("/current-plan")
def read_current_plan(session: SessionDep) -> CurrentPlan:
    plan = settings_service.current_plan(session)
    return CurrentPlan(plan_id=None if plan is None else plan.id)


@router.put("/current-plan")
def set_current_plan(data: CurrentPlan, session: SessionDep, request: Request) -> CurrentPlan:
    plan = settings_service.set_current_plan(session, data.plan_id)
    show_plan_in_title(request, None if plan is None else plan.name)
    return CurrentPlan(plan_id=data.plan_id)


@router.get("/current-view")
def read_current_view(session: SessionDep) -> CurrentView:
    return CurrentView(view=settings_service.current_view(session))


@router.put("/current-view")
def set_current_view(data: CurrentView, session: SessionDep, request: Request) -> CurrentView:
    view = settings_service.set_current_view(session, data.view)
    if view in VIEW_TITLES:
        show_plan_in_title(request, VIEW_TITLES[view])
    else:
        plan = settings_service.current_plan(session)
        show_plan_in_title(request, None if plan is None else plan.name)
    return CurrentView(view=view)


@router.get("/theme")
def read_theme(session: SessionDep) -> ThemeSetting:
    return ThemeSetting(theme=settings_service.theme(session))


@router.put("/theme")
def set_theme(data: ThemeSetting, session: SessionDep) -> ThemeSetting:
    return ThemeSetting(theme=settings_service.set_theme(session, data.theme))


@router.get("/calendar-view")
def read_calendar_view(session: SessionDep) -> CalendarView:
    return settings_service.calendar_view(session)


@router.put("/calendar-view")
def set_calendar_view(data: CalendarView, session: SessionDep) -> CalendarView:
    return settings_service.set_calendar_view(session, data)


@router.get("/plans/{plan_id}/view")
def read_plan_view(plan_id: int, session: SessionDep) -> PlanView:
    return settings_service.plan_view(session, plan_id)


@router.put("/plans/{plan_id}/view")
def set_plan_view(plan_id: int, data: PlanView, session: SessionDep) -> PlanView:
    return settings_service.set_plan_view(session, plan_id, data)
