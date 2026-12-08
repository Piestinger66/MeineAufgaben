"""Gemeinsame Abhängigkeiten der Router."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

APP_NAME = "Meine Aufgaben"


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.sessionmaker() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def window_title(plan_name: str | None) -> str:
    return f"{plan_name} – {APP_NAME}" if plan_name else APP_NAME


def show_plan_in_title(request: Request, plan_name: str | None) -> None:
    """Fenstertitel setzen – im Browserbetrieb ohne Wirkung."""
    request.app.state.set_window_title(window_title(plan_name))
