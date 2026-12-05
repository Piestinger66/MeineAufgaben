"""Einstellungen in app_setting: Schlüssel nur aus fester Liste, Werte als JSON.

Serverseitig statt localStorage, weil das Fenster bei jedem Start einen anderen Port (und
damit einen anderen Ursprung) hat.
"""

import json

from sqlalchemy.orm import Session

from meineaufgaben.db.models import AppSetting, Plan
from meineaufgaben.services.plans import get_plan

CURRENT_PLAN = "current_plan_id"
KNOWN_KEYS = frozenset({CURRENT_PLAN})


def _read(session: Session, key: str) -> object:
    if key not in KNOWN_KEYS:
        raise KeyError(key)
    row = session.get(AppSetting, key)
    return None if row is None else json.loads(row.value)


def _write(session: Session, key: str, value: object) -> None:
    if key not in KNOWN_KEYS:
        raise KeyError(key)
    row = session.get(AppSetting, key)
    if row is None:
        session.add(AppSetting(key=key, value=json.dumps(value)))
    else:
        row.value = json.dumps(value)
    session.commit()


def current_plan(session: Session) -> Plan | None:
    """Zuletzt geöffneter Plan – None, wenn keiner gemerkt ist oder er gelöscht wurde."""
    plan_id = _read(session, CURRENT_PLAN)
    if type(plan_id) is not int:  # bool ist auch int – bewusst ausschließen
        return None
    return session.get(Plan, plan_id)


def set_current_plan(session: Session, plan_id: int | None) -> Plan | None:
    """Merkt den geöffneten Plan. Unbekannte ID: NotFoundError, nichts wird geändert."""
    plan = None if plan_id is None else get_plan(session, plan_id)
    _write(session, CURRENT_PLAN, plan_id)
    return plan
