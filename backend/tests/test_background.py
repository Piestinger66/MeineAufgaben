"""Steuerung im Hintergrund: Erinnerung, Ausblenden, Zeigen, Beenden."""

from datetime import date, datetime

import pytest
from sqlalchemy.orm import sessionmaker

from meineaufgaben.background import SHOW_OVERVIEW_HOOK, Background
from meineaufgaben.config import PROJECT_ROOT
from meineaufgaben.db.models import Bucket, Plan, Task
from meineaufgaben.schemas import ReminderSetting
from meineaufgaben.services import settings as settings_service


class FakeTray:
    def __init__(self):
        self.tips, self.notes = [], []

    def set_tooltip(self, text):
        self.tips.append(text)

    def notify(self, title, text, on_click=None):
        self.notes.append((title, text, on_click))


class FakeWindow:
    def __init__(self):
        self.calls = []

    def show(self):
        self.calls.append("show")

    def hide(self):
        self.calls.append("hide")

    def destroy(self):
        self.calls.append("destroy")

    def evaluate_js(self, script, callback=None):
        self.calls.append(script)


@pytest.fixture
def make_session(engine):
    return sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
def tray():
    return FakeTray()


@pytest.fixture
def window():
    return FakeWindow()


def background(make_session, tray, window, now):
    bg = Background(make_session, window, now=lambda: now, front=lambda: None)
    bg.attach_tray(tray)
    return bg


def add_task(session, due, *, archived=False, title="Zahnarzt"):
    plan = Plan(name="P", color="blue", archived=archived)
    session.add(plan)
    session.flush()
    bucket = Bucket(plan_id=plan.id, name="B")
    session.add(bucket)
    session.flush()
    session.add(Task(plan_id=plan.id, bucket_id=bucket.id, title=title, due_date=due))
    session.commit()


def test_reminder_is_shown_once_per_day(make_session, tray, window):
    with make_session() as s:
        add_task(s, date(2026, 12, 21))
    bg = background(make_session, tray, window, datetime(2026, 12, 21, 8, 5))
    bg.tick()
    bg.tick()
    assert len(tray.notes) == 1
    assert tray.notes[0][:2] == ("Meine Aufgaben", "Heute fällig: 1\nZahnarzt")
    assert tray.tips[-1] == "Meine Aufgaben – heute 1 fällig"


def test_archived_plans_do_not_count(make_session, tray, window):
    with make_session() as s:
        add_task(s, date(2026, 12, 21), archived=True)
    background(make_session, tray, window, datetime(2026, 12, 21, 9)).tick()
    assert tray.notes == []


def test_nothing_due_marks_day_but_shows_nothing(make_session, tray, window):
    background(make_session, tray, window, datetime(2026, 12, 21, 9)).tick()
    assert tray.notes == []
    with make_session() as s:
        assert settings_service.reminder_last(s) == datetime(2026, 12, 21, 8)


def test_before_time_nothing_happens(make_session, tray, window):
    with make_session() as s:
        add_task(s, date(2026, 12, 21))
        settings_service.set_reminder(s, ReminderSetting(enabled=True, time="10:00"))
    background(make_session, tray, window, datetime(2026, 12, 21, 9, 59)).tick()
    assert tray.notes == []


def test_click_on_reminder_opens_overview(make_session, tray, window):
    with make_session() as s:
        add_task(s, date(2026, 12, 1))
    bg = background(make_session, tray, window, datetime(2026, 12, 21, 9))
    bg.tick()
    tray.notes[0][2]()  # Klick
    assert window.calls[0] == "show"
    assert SHOW_OVERVIEW_HOOK in window.calls[1]
    with make_session() as s:
        assert settings_service.current_view(s) == "my_tasks"


def test_close_hides_and_hints_once(make_session, tray, window):
    bg = background(make_session, tray, window, datetime(2026, 12, 21, 9))
    assert bg.should_hide() is True
    bg.hidden()
    bg.hidden()
    assert len(tray.notes) == 1 and "Infobereich" in tray.notes[0][1]


def test_without_tray_close_quits(make_session, window):
    bg = Background(make_session, window, front=lambda: None)
    assert bg.should_hide() is False


def test_quit_closes_for_real(make_session, tray, window):
    bg = background(make_session, tray, window, datetime(2026, 12, 21, 9))
    bg.quit()
    assert bg.should_hide() is False
    assert window.calls == ["destroy"]


def test_session_end_stops_hiding(make_session, tray, window):
    bg = background(make_session, tray, window, datetime(2026, 12, 21, 9))
    bg.session_ending()
    assert bg.should_hide() is False


def test_errors_in_tick_are_swallowed(tray, window):
    def broken():
        raise RuntimeError("DB weg")

    bg = Background(broken, window, front=lambda: None)
    bg.attach_tray(tray)
    bg.tick()  # kein Fehler nach außen


def test_hook_name_matches_frontend():
    source = (PROJECT_ROOT / "frontend" / "src" / "lib" / "overview.ts").read_text("utf-8")
    assert f"'{SHOW_OVERVIEW_HOOK}'" in source
