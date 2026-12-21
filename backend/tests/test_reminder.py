"""Tägliche Erinnerung: wann sie fällig ist und was sie sagt."""

from dataclasses import dataclass
from datetime import date, datetime

import pytest

from meineaufgaben.schemas import ReminderSetting
from meineaufgaben.services import reminder

TODAY = date(2026, 12, 21)


@dataclass
class FakeTask:
    title: str
    due_date: date | None
    id: int = 0


def at(hour, minute=0, day=TODAY):
    return datetime(day.year, day.month, day.day, hour, minute)


ON = ReminderSetting(enabled=True, time="08:00")


@pytest.mark.parametrize(
    ("now", "last", "expected"),
    [
        (at(7, 59), None, False),  # vor der Uhrzeit
        (at(8, 0), None, True),  # genau zur Uhrzeit
        (at(15, 30), None, True),  # PC war um 8 aus
        (at(9), at(8), False),  # heute schon erinnert
        (at(9), at(8, day=date(2026, 12, 20)), True),  # gestern erinnert
        (at(9), at(0), True),  # alter Stand (nur Tag gespeichert)
    ],
)
def test_is_due(now, last, expected):
    assert reminder.is_due(now, ON, last) is expected


def test_later_time_reminds_again_the_same_day():
    # Um 9 erinnert, dann die Uhrzeit auf 9:30 gestellt: um 9:30 noch einmal
    later = ReminderSetting(enabled=True, time="09:30")
    assert reminder.is_due(at(9, 29), later, at(9)) is False
    assert reminder.is_due(at(9, 30), later, at(9)) is True


def test_earlier_time_does_not_remind_again():
    earlier = ReminderSetting(enabled=True, time="07:00")
    assert reminder.is_due(at(9), earlier, at(8)) is False


def test_slot_is_today_at_the_set_time():
    assert reminder.slot(at(15, 30), ON) == at(8)


def test_switched_off_is_never_due():
    assert reminder.is_due(at(9), ReminderSetting(enabled=False, time="08:00"), None) is False


def test_summary_counts_today_and_overdue_but_not_later_or_undated():
    tasks = [
        FakeTask("Später", date(2026, 12, 22), 1),
        FakeTask("Heute", TODAY, 2),
        FakeTask("Ohne", None, 3),
        FakeTask("Alt", date(2026, 12, 1), 4),
    ]
    summary = reminder.summarize(tasks, TODAY)
    assert (summary.due_today, summary.overdue) == (1, 1)
    assert summary.titles == ("Alt", "Heute")  # älteste zuerst


def test_message_lists_counts_and_up_to_three_titles():
    tasks = [FakeTask(f"T{i}", TODAY, i) for i in range(5)] + [
        FakeTask("Alt", date(2026, 12, 1), 9)
    ]
    title, text = reminder.message(reminder.summarize(tasks, TODAY))
    assert title == "Meine Aufgaben"
    assert text == "Heute fällig: 5 · Überfällig: 1\nAlt, T0, T1, …"


def test_message_leaves_out_zero_counts():
    _, text = reminder.message(reminder.summarize([FakeTask("A", TODAY)], TODAY))
    assert text == "Heute fällig: 1\nA"


def test_nothing_due_means_no_message():
    assert reminder.message(reminder.summarize([FakeTask("A", None)], TODAY)) is None


def test_message_is_plain_and_fits_windows_limits():
    long_title = "x" * 300 + "\n\tumgebrochen"
    _, text = reminder.message(reminder.summarize([FakeTask(long_title, TODAY)], TODAY))
    assert len(text) <= reminder.INFO_MAX
    assert "\t" not in text and text.count("\n") == 1
    assert text.endswith("…")


def test_tooltip():
    assert reminder.tooltip(reminder.summarize([], TODAY)) == "Meine Aufgaben"
    tasks = [FakeTask("A", TODAY), FakeTask("B", date(2026, 12, 1))]
    assert (
        reminder.tooltip(reminder.summarize(tasks, TODAY))
        == "Meine Aufgaben – heute 1 fällig, 1 überfällig"
    )
