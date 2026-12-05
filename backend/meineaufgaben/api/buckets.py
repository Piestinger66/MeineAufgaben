"""Einzelne Buckets ändern und löschen."""

from fastapi import APIRouter

from meineaufgaben.api.deps import SessionDep
from meineaufgaben.schemas import BucketOut, BucketUpdate
from meineaufgaben.services import buckets as bucket_service

router = APIRouter(prefix="/api/buckets", tags=["Buckets"])


@router.patch("/{bucket_id}")
def rename_bucket(bucket_id: int, data: BucketUpdate, session: SessionDep) -> BucketOut:
    return BucketOut.model_validate(bucket_service.rename_bucket(session, bucket_id, data))


@router.delete("/{bucket_id}", status_code=204)
def delete_bucket(bucket_id: int, session: SessionDep) -> None:
    bucket_service.delete_bucket(session, bucket_id)
