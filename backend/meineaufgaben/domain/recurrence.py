"""Wiederkehrende Aufgaben: nächsten Termin berechnen – reine Logik ohne Datenbank.

Gesucht ist der erste Termin im Rhythmus, der nach der bisherigen Fälligkeit **und**
frühestens heute liegt (verpasste Termine werden übersprungen). Weit verpasste Termine werden
nicht Schritt für Schritt nachgezählt, sondern direkt angesprungen; alle Schleifen haben eine
feste Obergrenze. Termine jenseits des Kalenders (Jahr 9999) ergeben None statt eines Absturzes.
"""

import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum


class RecurUnit(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"


MAX_INTERVAL = 99
ALL_WEEKDAYS = 0b1111111  # Mo = Bit 0 … So = Bit 6


@dataclass(frozen=True)
class Rule:
    unit: RecurUnit
    interval: int = 1
    weekdays: int | None = None  # Bitmaske, nur bei Wochen; None = Wochentag der Fälligkeit
    month_day: int | None = None  # gemerkter Monatstag; None = Tag der Fälligkeit
    until: date | None = None


def days_to_mask(days: list[int]) -> int:
    return sum(1 << day for day in set(days))


def mask_to_days(mask: int) -> list[int]:
    return [day for day in range(7) if mask & (1 << day)]


def next_due(rule: Rule, due: date, today: date) -> date | None:
    try:
        floor = max(due, today - timedelta(days=1))  # Ergebnis muss danach liegen
        candidate = _first_after(rule, due, floor)
    except (OverflowError, ValueError):
        return None
    if candidate is None or (rule.until is not None and candidate > rule.until):
        return None
    return candidate


def _first_after(rule: Rule, due: date, floor: date) -> date | None:
    interval = max(1, min(rule.interval, MAX_INTERVAL))
    if rule.unit == RecurUnit.DAY:
        return _by_days(due, floor, interval)
    if rule.unit == RecurUnit.WEEK:
        if rule.weekdays is None:
            return _by_days(due, floor, 7 * interval)
        return _by_weekdays(due, floor, interval, rule.weekdays & ALL_WEEKDAYS)
    months = interval if rule.unit == RecurUnit.MONTH else 12 * interval
    day = max(1, min(rule.month_day or due.day, 31))
    return _by_months(due, floor, months, day)


def _by_days(due: date, floor: date, step: int) -> date:
    steps = (floor - due).days // step + 1
    return due + timedelta(days=steps * step)


def _by_weekdays(due: date, floor: date, interval: int, mask: int) -> date | None:
    """Jede interval-te Woche ab der (Montags-)Woche der Fälligkeit, an den Tagen der Maske."""
    first_monday = due - timedelta(days=due.weekday())
    day = floor + timedelta(days=1)
    week = (day - first_monday).days // 7
    if week % interval:  # in eine gültige Woche springen
        week += interval - week % interval
        day = first_monday + timedelta(weeks=week)
    for _ in range(7 * interval + 7):  # spätestens in der nächsten gültigen Woche
        if ((day - first_monday).days // 7) % interval == 0 and mask & (1 << day.weekday()):
            return day
        day += timedelta(days=1)
    return None


def _by_months(due: date, floor: date, step: int, month_day: int) -> date | None:
    start = due.year * 12 + due.month - 1
    steps = max(1, (floor.year * 12 + floor.month - 1 - start) // step)
    for _ in range(3):  # zwei Versuche reichen immer, einer als Reserve
        candidate = _month_date(start + steps * step, month_day)
        if candidate > floor:
            return candidate
        steps += 1
    return None


def _month_date(index: int, day: int) -> date:
    """Monatsindex (Jahr·12 + Monat−1) → Datum; Tag aufs Monatsende gekappt."""
    year, month = divmod(index, 12)
    month += 1
    if not 1 <= year <= 9999:
        raise ValueError("außerhalb des Kalenders")
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))
