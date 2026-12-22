"""Kalenderdatei zum Speichern (Plan 14)."""

from typing import Annotated

from fastapi import APIRouter, Query, Response

from meineaufgaben.api.deps import SessionDep
from meineaufgaben.domain.limits import MAX_EXPORT_PLANS
from meineaufgaben.schemas import RowId
from meineaufgaben.services import calendar_export

router = APIRouter(prefix="/api/calendar", tags=["Kalender"])


@router.get("/export", response_class=Response)
def export(
    plan_id: Annotated[list[RowId], Query(min_length=1, max_length=MAX_EXPORT_PLANS)],
    session: SessionDep,
) -> Response:
    return Response(
        calendar_export.export_calendar(session, set(plan_id)),
        media_type="text/calendar",
        headers={"Cache-Control": "no-store"},
    )
