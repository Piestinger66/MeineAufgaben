"""Tägliche Erinnerung: reine Logik ohne Windows und ohne Datenbank.

Welche Aufgaben übergeben werden, entscheidet der Aufrufer (offene Aufgaben aktiver Pläne,
services.tasks.list_open_tasks). Gezählt wird nur, was heute oder früher fällig ist.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Protocol

from meineaufgaben.schemas import ReminderSetting

APP_NAME = "Meine Aufgaben"
# Grenzen von NOTIFYICONDATAW (Zeichen ohne abschließende Null)
TIP_MAX = 127
INFO_TITLE_MAX = 63
INFO_MAX = 255
MAX_TITLES = 3


class HasDue(Protocol):
    title: str
    due_date: date | None
    id: int


@dataclass(frozen=True)
class Summary:
    due_today: int
    overdue: int
    titles: tuple[str, ...]  # bis zu MAX_TITLES + 1, älteste Fälligkeit zuerst

    @property
    def total(self) -> int:
        return self.due_today + self.overdue


def slot(now: datetime, setting: ReminderSetting) -> datetime:
    """Heutiger Erinnerungszeitpunkt."""
    return datetime.combine(now.date(), time.fromisoformat(setting.time))


def is_due(now: datetime, setting: ReminderSetting, last: datetime | None) -> bool:
    """Ab der Uhrzeit, sofern für diesen Zeitpunkt noch nicht erinnert wurde.

    Verglichen wird mit dem gemerkten Zeitpunkt, nicht nur mit dem Tag: Wer die Uhrzeit
    auf später stellt, bekommt die Erinnerung zur neuen Zeit noch einmal.
    """
    if not setting.enabled:
        return False
    due_at = slot(now, setting)
    return now >= due_at and (last is None or last < due_at)


def summarize(tasks: Iterable[HasDue], today: date) -> Summary:
    due = sorted(
        (t for t in tasks if t.due_date is not None and t.due_date <= today),
        key=lambda t: (t.due_date, t.id),
    )
    overdue = sum(1 for t in due if t.due_date < today)
    titles = tuple(_plain(t.title) for t in due[: MAX_TITLES + 1])
    return Summary(due_today=len(due) - overdue, overdue=overdue, titles=titles)


def message(summary: Summary) -> tuple[str, str] | None:
    """(Titel, Text) der Benachrichtigung; None, wenn nichts fällig ist."""
    if summary.total == 0:
        return None
    counts = []
    if summary.due_today:
        counts.append(f"Heute fällig: {summary.due_today}")
    if summary.overdue:
        counts.append(f"Überfällig: {summary.overdue}")
    names = list(summary.titles[:MAX_TITLES])
    if summary.total > MAX_TITLES:
        names.append("…")
    text = " · ".join(counts) + "\n" + ", ".join(names)
    return APP_NAME, _cut(text, INFO_MAX)


def tooltip(summary: Summary) -> str:
    if summary.total == 0:
        return APP_NAME
    parts = []
    if summary.due_today:
        parts.append(f"heute {summary.due_today} fällig")
    if summary.overdue:
        parts.append(f"{summary.overdue} überfällig")
    return _cut(f"{APP_NAME} – {', '.join(parts)}", TIP_MAX)


def _plain(text: str) -> str:
    """Zeilenumbrüche, Tabs und Mehrfach-Leerzeichen zu einem Leerzeichen."""
    return " ".join(text.split())


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"
