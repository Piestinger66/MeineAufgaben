"""Sicherungen auflisten, anlegen, löschen und wiederherstellen (nach Ahnengrün)."""

import secrets
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from meineaufgaben.schemas import BackupList, BackupOut, RestoreResult
from meineaufgaben.services.backup import backup_file, create_backup, list_backups
from meineaufgaben.services.restore import restore_backup

router = APIRouter(prefix="/api/backups", tags=["Sicherungen"])

# Grenze für hochgeladene Sicherungen. Eine echte Sicherung ist wenige KB bis MB groß.
MAX_UPLOAD_BYTES = 100 * 1024**2


def _too_large() -> HTTPException:
    return HTTPException(
        413, detail={"code": "backup_too_large", "message": "Die Datei ist zu groß."}
    )


def _info(path: Path) -> BackupOut:
    [info] = [b for b in list_backups(path.parent) if b.name == path.name]
    return BackupOut(**asdict(info))


async def receive_upload(request: Request, target: Path) -> None:
    """Schreibt den rohen Body gestreamt nach target und bricht ab, sobald die Grenze
    überschritten ist – auch wenn Content-Length fehlt oder nicht stimmt. Aufräumen der Datei
    ist Sache des Aufrufers."""
    length = request.headers.get("content-length")
    if length is not None and length.isdigit() and int(length) > MAX_UPLOAD_BYTES:
        raise _too_large()
    total = 0
    with open(target, "wb") as file:
        async for chunk in request.stream():
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES:
                raise _too_large()
            file.write(chunk)


def _restore(request: Request, zip_path: Path) -> RestoreResult:
    state = request.app.state
    return RestoreResult(safety_backup=restore_backup(state.engine, state.settings, zip_path))


@router.get("")
def get_backups(request: Request) -> BackupList:
    backup_dir = request.app.state.settings.backup_dir
    return BackupList(
        folder=str(backup_dir),
        backups=[BackupOut(**asdict(b)) for b in list_backups(backup_dir)],
    )


@router.post("", status_code=201)
def create(request: Request) -> BackupOut:
    settings = request.app.state.settings
    return _info(create_backup(settings.db_path, settings.backup_dir))


@router.post("/restore")
async def restore_upload(request: Request) -> RestoreResult:
    """Sicherung von einer anderen Stelle (USB-Stick, Cloud) hochladen und wiederherstellen.
    Roher Body statt Multipart: kein zusätzlicher Parser für fremde Eingaben."""
    upload = request.app.state.settings.data_dir / f"upload-{secrets.token_hex(4)}.zip"
    try:
        await receive_upload(request, upload)
        # Wiederherstellen dauert einen Moment – nicht im Event-Loop blockieren.
        return await run_in_threadpool(_restore, request, upload)
    finally:
        upload.unlink(missing_ok=True)


@router.post("/{name}/restore")
def restore_by_name(name: str, request: Request) -> RestoreResult:
    return _restore(request, backup_file(request.app.state.settings.backup_dir, name))


@router.delete("/{name}", status_code=204)
def delete_backup(name: str, request: Request) -> Response:
    backup_file(request.app.state.settings.backup_dir, name).unlink()
    return Response(status_code=204)
