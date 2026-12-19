"""Links einer Aufgabe (Plan 9). Jede Änderung gibt die ganze Aufgabe zurück, wie bei der
Checkliste. Regeln für erlaubte Ziele: domain/links.py."""

import ntpath
import os
import sys

from sqlalchemy.orm import Session

from meineaufgaben.db.models import Task, TaskLink
from meineaufgaben.domain import limits
from meineaufgaben.domain.links import LinkError, Target, parse_target, proton_app_url
from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import LinkCreate, LinkUpdate
from meineaufgaben.services.tasks import get_task


def get_link(session: Session, link_id: int) -> TaskLink:
    link = session.get(TaskLink, link_id)
    if link is None:
        raise NotFoundError("Link", link_id)
    return link


def _parse(raw: str) -> Target:
    try:
        return parse_target(raw)
    except LinkError as exc:
        raise DomainError("invalid_link", str(exc)) from exc


def _check_kind(target: Target) -> None:
    """Ein Pfad ohne erlaubte Dokument-Endung darf nur ein vorhandener Ordner sein."""
    if target.is_path and not target.is_document and not os.path.isdir(target.value):
        raise DomainError(
            "invalid_link",
            f"„{ntpath.basename(target.value) or target.value}“ ist weder ein vorhandener Ordner "
            "noch ein erlaubter Dateityp (z. B. E-Mail, PDF, Office, Text, Bild).",
        )


def _checked(raw: str) -> str:
    target = _parse(raw)
    _check_kind(target)
    return target.value


def add_link(session: Session, task_id: int, data: LinkCreate) -> Task:
    task = get_task(session, task_id)
    if len(task.links) >= limits.MAX_LINKS:
        raise DomainError(
            "too_many_links", f"Eine Aufgabe kann höchstens {limits.MAX_LINKS} Links haben."
        )
    last = max((link.sort_order for link in task.links), default=-1)
    task.links.append(TaskLink(name=data.name, target=_checked(data.target), sort_order=last + 1))
    task.untouched = False  # Nachfolgerin einer Wiederholung gilt jetzt als bearbeitet
    session.commit()
    return task


def update_link(session: Session, link_id: int, data: LinkUpdate) -> Task:
    link = get_link(session, link_id)
    if data.target is not None:
        link.target = _checked(data.target)
    if data.name is not None:
        link.name = data.name
    link.task.untouched = False
    session.commit()
    return link.task


def delete_link(session: Session, link_id: int) -> Task:
    link = get_link(session, link_id)
    task = link.task
    task.links.remove(link)  # delete-orphan löscht die Zeile
    task.untouched = False
    session.commit()
    return task


def start(target: str) -> None:
    """Mit dem Standardprogramm öffnen. Nur mit geprüftem Ziel aufrufen (open_link)."""
    os.startfile(target)


def proton_app_installed() -> bool:
    """Vorher nachsehen: Ohne die App meldet Windows keinen Fehler, sondern bietet an, im Store
    nach einem passenden Programm zu suchen."""
    if sys.platform != "win32":
        return False
    import winreg

    try:
        winreg.CloseKey(
            winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"proton-inbox\shell\open\command")
        )
    except OSError:
        return False
    return True


def open_link(session: Session, link_id: int) -> None:
    """Öffnet den gespeicherten Link. Das Ziel wird erneut geprüft: Zeilen aus einer fremden
    Sicherung sind nie durch add_link/update_link gegangen."""
    target = _parse(get_link(session, link_id).target)
    value = target.value
    if target.is_path:
        if os.path.isdir(value):
            # Mit „\“ am Ende: sonst könnte Windows statt des Ordners „C:\Ordner.exe“ starten.
            value = ntpath.join(value, "")
        else:
            _check_kind(target)
            if not os.path.isfile(value):
                raise DomainError(
                    "link_target_missing",
                    f"Datei nicht gefunden: {value}. Wurde sie verschoben oder umbenannt?",
                )
    elif (app_url := proton_app_url(value)) and proton_app_installed():
        value = app_url  # Mail in der Proton-App statt im Browser
    try:
        start(value)
    except OSError as exc:
        raise DomainError(
            "link_not_opened", "Windows hat kein passendes Programm für diesen Link gefunden."
        ) from exc
