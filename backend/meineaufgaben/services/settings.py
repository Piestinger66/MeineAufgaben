"""Einstellungen in app_setting: Schlüssel nur aus fester Liste (bzw. aus einer Plan-ID
gebaut), Werte als JSON.

Serverseitig statt localStorage, weil das Fenster bei jedem Start einen anderen Port (und
damit einen anderen Ursprung) hat.
"""

import json
from datetime import datetime

from pydantic import ValidationError
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from meineaufgaben.db.models import AppSetting, Plan
from meineaufgaben.schemas import (
    CalendarView,
    CurrentView,
    PlanView,
    PrintOptions,
    ReminderSetting,
    Theme,
    ThemeSetting,
    ViewMode,
)
from meineaufgaben.services.plans import get_plan

CURRENT_PLAN = "current_plan_id"
CURRENT_VIEW = "current_view"
THEME = "theme"
CALENDAR_VIEW = "calendar_view"
REMINDER = "reminder"
# Name aus der ersten Fassung, die nur den Tag speicherte; ein alter Tag gilt als 0:00 Uhr
REMINDER_LAST = "reminder_last_date"
HIDE_HINT_SHOWN = "hide_hint_shown"
QUICK_ADD_PLAN = "quick_add_plan_id"
PRINT_OPTIONS = "print_options"
KNOWN_KEYS = frozenset(
    {
        CURRENT_PLAN,
        CURRENT_VIEW,
        THEME,
        CALENDAR_VIEW,
        REMINDER,
        REMINDER_LAST,
        HIDE_HINT_SHOWN,
        QUICK_ADD_PLAN,
        PRINT_OPTIONS,
    }
)
PLAN_VIEW_PREFIX = "plan_view:"


def _plan_view_key(plan_id: int) -> str:
    return f"{PLAN_VIEW_PREFIX}{int(plan_id)}"


def _check_key(key: str) -> None:
    if key in KNOWN_KEYS:
        return
    suffix = key.removeprefix(PLAN_VIEW_PREFIX)
    if suffix == key or not suffix.isdigit():
        raise KeyError(key)


def _read(session: Session, key: str) -> object:
    _check_key(key)
    row = session.get(AppSetting, key)
    if row is None:
        return None
    try:
        return json.loads(row.value)
    except ValueError:
        return None  # kaputter Wert: wie „nicht gesetzt“


def _write(session: Session, key: str, value: object, *, commit: bool = True) -> None:
    _check_key(key)
    row = session.get(AppSetting, key)
    if row is None:
        session.add(AppSetting(key=key, value=json.dumps(value)))
    else:
        row.value = json.dumps(value)
    if commit:
        session.commit()


def current_plan(session: Session) -> Plan | None:
    """Zuletzt geöffneter Plan – None, wenn keiner gemerkt ist oder er gelöscht wurde."""
    plan_id = _read(session, CURRENT_PLAN)
    if type(plan_id) is not int:  # bool ist auch int – bewusst ausschließen
        return None
    return session.get(Plan, plan_id)


def set_current_plan(session: Session, plan_id: int | None) -> Plan | None:
    """Merkt den geöffneten Plan (und damit die Ansicht „plan“). Unbekannte ID:
    NotFoundError, nichts wird geändert."""
    plan = None if plan_id is None else get_plan(session, plan_id)
    _write(session, CURRENT_PLAN, plan_id)
    _write(session, CURRENT_VIEW, "plan")
    return plan


def current_view(session: Session) -> ViewMode:
    """Zuletzt offene Ansicht; ohne (gültigen) gespeicherten Wert „plan“."""
    try:
        return CurrentView(view=_read(session, CURRENT_VIEW)).view
    except ValidationError:
        return "plan"


def set_current_view(session: Session, view: ViewMode) -> ViewMode:
    _write(session, CURRENT_VIEW, view)
    return view


def theme(session: Session) -> Theme:
    """Darstellung; ohne (gültigen) gespeicherten Wert „Wie Windows“."""
    try:
        return ThemeSetting(theme=_read(session, THEME)).theme
    except ValidationError:
        return "system"


def set_theme(session: Session, value: Theme) -> Theme:
    _write(session, THEME, value)
    return value


def plan_view(session: Session, plan_id: int) -> PlanView:
    """Gemerkte Ansicht des Plans; Standard, wenn keine (gültige) gespeichert ist."""
    get_plan(session, plan_id)  # 404 für unbekannte Pläne
    stored = _read(session, _plan_view_key(plan_id))
    if stored is None:
        return PlanView()
    try:
        return PlanView.model_validate(stored)
    except ValidationError:
        return PlanView()


def set_plan_view(session: Session, plan_id: int, view: PlanView) -> PlanView:
    get_plan(session, plan_id)
    _write(session, _plan_view_key(plan_id), view.model_dump(mode="json"))
    return view


def calendar_view(session: Session) -> CalendarView:
    """Gemerkter Kalender; Standard, wenn nichts (Gültiges) gespeichert ist."""
    stored = _read(session, CALENDAR_VIEW)
    if stored is None:
        return CalendarView()
    try:
        return CalendarView.model_validate(stored)
    except ValidationError:
        return CalendarView()


def set_calendar_view(session: Session, view: CalendarView) -> CalendarView:
    _write(session, CALENDAR_VIEW, view.model_dump(mode="json"))
    return view


def print_options(session: Session) -> PrintOptions:
    """Gemerkte Häkchen beim Drucken; Standard, wenn nichts (Gültiges) gespeichert ist."""
    stored = _read(session, PRINT_OPTIONS)
    if stored is None:
        return PrintOptions()
    try:
        return PrintOptions.model_validate(stored)
    except ValidationError:
        return PrintOptions()


def set_print_options(session: Session, value: PrintOptions) -> PrintOptions:
    _write(session, PRINT_OPTIONS, value.model_dump(mode="json"))
    return value


def reminder(session: Session) -> ReminderSetting:
    """Tägliche Erinnerung; Standard, wenn nichts (Gültiges) gespeichert ist."""
    stored = _read(session, REMINDER)
    if stored is None:
        return ReminderSetting()
    try:
        return ReminderSetting.model_validate(stored)
    except ValidationError:
        return ReminderSetting()


def set_reminder(session: Session, value: ReminderSetting) -> ReminderSetting:
    _write(session, REMINDER, value.model_dump(mode="json"))
    return value


def reminder_last(session: Session) -> datetime | None:
    """Zeitpunkt der letzten Erinnerung (auch wenn nichts fällig war und nichts gezeigt wurde)."""
    stored = _read(session, REMINDER_LAST)
    try:
        return datetime.fromisoformat(stored) if isinstance(stored, str) else None
    except ValueError:
        return None


def set_reminder_last(session: Session, moment: datetime) -> None:
    _write(session, REMINDER_LAST, moment.isoformat(timespec="minutes"))


def hide_hint_shown(session: Session) -> bool:
    """Wurde schon einmal erklärt, dass X nur ausblendet?"""
    return _read(session, HIDE_HINT_SHOWN) is True


def set_hide_hint_shown(session: Session) -> None:
    _write(session, HIDE_HINT_SHOWN, True)


def _active(session: Session, plan_id: object) -> Plan | None:
    if type(plan_id) is not int:  # bool ist auch int – bewusst ausschließen
        return None
    plan = session.get(Plan, plan_id)
    return plan if plan is not None and not plan.archived else None


def quick_add_plan(session: Session) -> Plan | None:
    """Vorauswahl der Schnellerfassung: zuletzt dort benutzter Plan, sonst der zuletzt
    geöffnete, sonst der erste aktive – jeweils nur, wenn er noch aktiv ist."""
    for key in (QUICK_ADD_PLAN, CURRENT_PLAN):
        plan = _active(session, _read(session, key))
        if plan is not None:
            return plan
    return session.scalar(
        select(Plan).where(Plan.archived.is_(False)).order_by(Plan.sort_order, Plan.id).limit(1)
    )


def remember_quick_add_plan(session: Session, plan_id: int) -> None:
    """Ohne Commit: wird zusammen mit der neuen Aufgabe gespeichert."""
    _write(session, QUICK_ADD_PLAN, plan_id, commit=False)


def forget_plan(session: Session, plan_id: int) -> None:
    """Nach dem Löschen eines Plans: seine gemerkte Ansicht, sein Ausblenden im Kalender und
    beim Export und seine Vorauswahl in der Schnellerfassung entfernen (SQLite kann die ID
    später wieder vergeben)."""
    view = calendar_view(session)
    remembered = [
        ids for ids in (view.hidden_plan_ids, view.export_excluded_plan_ids) if plan_id in ids
    ]
    for ids in remembered:
        ids.remove(plan_id)
    if remembered:
        set_calendar_view(session, view)
    forgotten = [_plan_view_key(plan_id)]
    if _read(session, QUICK_ADD_PLAN) == plan_id:
        forgotten.append(QUICK_ADD_PLAN)
    session.execute(delete(AppSetting).where(AppSetting.key.in_(forgotten)))
    session.commit()
