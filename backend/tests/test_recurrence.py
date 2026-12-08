"""Nächster Termin einer wiederkehrenden Aufgabe – reine Logik."""

from datetime import date

import pytest

from meineaufgaben.domain.recurrence import (
    RecurUnit,
    Rule,
    days_to_mask,
    mask_to_days,
    next_due,
)

D, W, M, Y = RecurUnit.DAY, RecurUnit.WEEK, RecurUnit.MONTH, RecurUnit.YEAR
MO_DO = days_to_mask([0, 3])
WERKTAGE = days_to_mask([0, 1, 2, 3, 4])


@pytest.mark.parametrize(
    ("rule", "due", "today", "expected"),
    [
        # Tage
        (Rule(D), date(2026, 12, 1), date(2026, 12, 1), date(2026, 12, 2)),
        (Rule(D), date(2026, 12, 1), date(2026, 12, 10), date(2026, 12, 10)),  # verpasste weg
        (Rule(D, 3), date(2026, 12, 1), date(2026, 12, 10), date(2026, 12, 10)),
        (Rule(D, 3), date(2026, 12, 1), date(2026, 12, 11), date(2026, 12, 13)),
        (Rule(D), date(2026, 12, 20), date(2026, 12, 8), date(2026, 12, 21)),  # früh erledigt
        # Wochen ohne Tage: Wochentag der Fälligkeit
        (Rule(W), date(2026, 11, 30), date(2026, 11, 30), date(2026, 12, 7)),
        (Rule(W), date(2026, 11, 30), date(2026, 12, 9), date(2026, 12, 14)),
        (Rule(W, 2), date(2026, 11, 30), date(2026, 12, 1), date(2026, 12, 14)),
        # Wochen mit Tagen
        (Rule(W, 1, WERKTAGE), date(2026, 12, 4), date(2026, 12, 4), date(2026, 12, 7)),
        (Rule(W, 2, MO_DO), date(2026, 11, 30), date(2026, 11, 30), date(2026, 12, 3)),
        (Rule(W, 2, MO_DO), date(2026, 12, 3), date(2026, 12, 3), date(2026, 12, 14)),
        (Rule(W, 2, MO_DO), date(2026, 11, 30), date(2026, 12, 8), date(2026, 12, 14)),
        # Monate: Monatsende und Rückkehr zum gemerkten Tag
        (Rule(M, month_day=31), date(2027, 1, 31), date(2027, 1, 31), date(2027, 2, 28)),
        (Rule(M, month_day=31), date(2027, 2, 28), date(2027, 2, 28), date(2027, 3, 31)),
        (Rule(M), date(2026, 1, 15), date(2026, 12, 8), date(2026, 12, 15)),
        (Rule(M), date(2026, 1, 15), date(2026, 12, 16), date(2027, 1, 15)),
        (Rule(M, 3, month_day=15), date(2026, 1, 15), date(2026, 1, 15), date(2026, 4, 15)),
        # Jahre und Schaltjahr
        (Rule(Y, month_day=29), date(2028, 2, 29), date(2028, 2, 29), date(2029, 2, 28)),
        (Rule(Y, month_day=29), date(2031, 2, 28), date(2031, 2, 28), date(2032, 2, 29)),
    ],
)
def test_next_due(rule, due, today, expected):
    assert next_due(rule, due, today) == expected


def test_until_ends_series():
    rule = Rule(W, until=date(2026, 12, 6))
    assert next_due(rule, date(2026, 11, 30), date(2026, 11, 30)) is None
    rule = Rule(W, until=date(2026, 12, 7))
    assert next_due(rule, date(2026, 11, 30), date(2026, 11, 30)) == date(2026, 12, 7)


def test_end_of_calendar_gives_none_not_crash():
    assert next_due(Rule(D), date(9999, 12, 30), date(9999, 12, 30)) == date(9999, 12, 31)
    assert next_due(Rule(D), date(9999, 12, 31), date(9999, 12, 31)) is None
    assert next_due(Rule(Y), date(9999, 6, 1), date(9999, 6, 1)) is None
    assert next_due(Rule(W, 99, MO_DO), date(9999, 12, 30), date(9999, 12, 30)) is None


def test_far_overdue_is_fast_and_correct():
    """Kein Weiterzählen Tag für Tag: 2000 Jahre zurück liegt sofort richtig."""
    assert next_due(Rule(D), date(1, 1, 1), date(2026, 12, 8)) == date(2026, 12, 8)
    assert next_due(Rule(M), date(1, 1, 8), date(2026, 12, 9)) == date(2027, 1, 8)


def test_strange_values_are_tamed():
    """Werte außerhalb der Grenzen (z. B. aus einer manipulierten Datenbank) führen nicht zum
    Absturz: Intervall wird auf 1–99 begrenzt, leere Wochentagsmaske ergibt keinen Termin."""
    assert next_due(Rule(D, 0), date(2026, 12, 1), date(2026, 12, 1)) == date(2026, 12, 2)
    assert next_due(Rule(W, 1, 0b10000000), date(2026, 12, 1), date(2026, 12, 1)) is None
    assert next_due(Rule(M, month_day=99), date(2027, 1, 31), date(2027, 1, 31)) == date(
        2027, 2, 28
    )


def test_mask_round_trip():
    assert days_to_mask([0, 3]) == 0b1001
    assert mask_to_days(0b1001) == [0, 3]
    assert mask_to_days(days_to_mask([6, 0, 6])) == [0, 6]
