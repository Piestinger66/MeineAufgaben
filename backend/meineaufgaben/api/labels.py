"""Einzelne Bezeichnungen ändern und löschen."""

from fastapi import APIRouter

from meineaufgaben.api.deps import SessionDep
from meineaufgaben.schemas import LabelOut, LabelUpdate
from meineaufgaben.services import labels as label_service

router = APIRouter(prefix="/api/labels", tags=["Bezeichnungen"])


@router.patch("/{label_id}")
def update_label(label_id: int, data: LabelUpdate, session: SessionDep) -> LabelOut:
    return LabelOut.model_validate(label_service.update_label(session, label_id, data))


@router.delete("/{label_id}", status_code=204)
def delete_label(label_id: int, session: SessionDep) -> None:
    label_service.delete_label(session, label_id)
