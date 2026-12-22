"""Zuletzt geöffneter Plan und Fenstertitel."""

import pytest
from apiclient import anonymous_client, api_client
from sqlalchemy.orm import Session

from meineaufgaben.db.models import AppSetting
from meineaufgaben.main import create_app

URL = "/api/settings/current-plan"


@pytest.fixture
def titles():
    return []


@pytest.fixture
def client(settings, titles):
    """Wie das Programmfenster: create_app bekommt eine Funktion zum Setzen des Titels."""
    app = create_app(settings, set_window_title=titles.append)
    with api_client(app) as test_client:
        yield test_client


def test_no_current_plan_at_start(client):
    assert client.get(URL).json() == {"plan_id": None}


def test_current_plan_is_remembered_and_shown_in_title(client, make_plan, titles):
    plan = make_plan()
    assert client.put(URL, json={"plan_id": plan["id"]}).json() == {"plan_id": plan["id"]}
    assert client.get(URL).json() == {"plan_id": plan["id"]}
    assert titles[-1] == "Haushalt – Meine Aufgaben"


def test_unknown_plan_is_not_remembered(client, make_plan):
    plan = make_plan()
    client.put(URL, json={"plan_id": plan["id"]})
    assert client.put(URL, json={"plan_id": 999}).status_code == 404
    assert client.get(URL).json() == {"plan_id": plan["id"]}


def test_no_plan_resets_title(client, titles):
    client.put(URL, json={"plan_id": None})
    assert titles[-1] == "Meine Aufgaben"


def test_deleted_plan_is_forgotten(client, make_plan):
    plan = make_plan()
    client.put(URL, json={"plan_id": plan["id"]})
    client.delete(f"/api/plans/{plan['id']}")
    assert client.get(URL).json() == {"plan_id": None}


def test_renaming_current_plan_updates_title(client, make_plan, titles):
    plan = make_plan()
    other = make_plan("Garten")
    client.put(URL, json={"plan_id": plan["id"]})
    client.patch(f"/api/plans/{other['id']}", json={"name": "Balkon"})
    assert titles[-1] == "Haushalt – Meine Aufgaben"
    client.patch(f"/api/plans/{plan['id']}", json={"name": "Wohnung"})
    assert titles[-1] == "Wohnung – Meine Aufgaben"


THEME_URL = "/api/settings/theme"


def view_url(plan_id):
    return f"/api/settings/plans/{plan_id}/view"


def test_theme_defaults_to_system(client):
    assert client.get(THEME_URL).json() == {"theme": "system"}


def test_theme_is_remembered(client):
    assert client.put(THEME_URL, json={"theme": "dark"}).json() == {"theme": "dark"}
    assert client.get(THEME_URL).json() == {"theme": "dark"}


def test_theme_rejects_unknown_value(client):
    assert client.put(THEME_URL, json={"theme": "blau"}).status_code == 422
    assert client.get(THEME_URL).json() == {"theme": "system"}


VIEW = {
    "view": "list",
    "sort": {"column": "due_date", "direction": "desc"},
    "filter": {
        "due": ["overdue", "today"],
        "priority": ["urgent"],
        "progress": [],
        "label_ids": [],
    },
}


def test_plan_view_defaults(client, make_plan):
    plan = make_plan()
    assert client.get(view_url(plan["id"])).json()["view"] == "board"


def test_plan_view_is_remembered_per_plan(client, make_plan):
    plan, other = make_plan(), make_plan("Garten")
    assert client.put(view_url(plan["id"]), json=VIEW).json() == VIEW
    assert client.get(view_url(plan["id"])).json() == VIEW
    assert client.get(view_url(other["id"])).json()["view"] == "board"


def test_plan_view_unknown_plan(client):
    assert client.get(view_url(999)).status_code == 404
    assert client.put(view_url(999), json=VIEW).status_code == 404


def test_plan_view_rejects_invalid(client, make_plan):
    plan = make_plan()
    bad = {**VIEW, "sort": {"column": "notes; DROP TABLE task", "direction": "asc"}}
    assert client.put(view_url(plan["id"]), json=bad).status_code == 422


def test_plan_view_is_deleted_with_plan(client, make_plan, session):
    plan = make_plan()
    client.put(view_url(plan["id"]), json=VIEW)
    client.delete(f"/api/plans/{plan['id']}")
    assert session.get(AppSetting, f"plan_view:{plan['id']}") is None


def test_broken_stored_view_falls_back_to_default(client, make_plan, session):
    plan = make_plan()
    session.add(AppSetting(key=f"plan_view:{plan['id']}", value='{"view": "kalender"}'))
    session.commit()
    assert client.get(view_url(plan["id"])).json()["view"] == "board"


VIEW_URL = "/api/settings/current-view"


def test_current_view_is_plan_at_start(client):
    assert client.get(VIEW_URL).json() == {"view": "plan"}


def test_my_tasks_view_is_remembered_and_shown_in_title(client, titles):
    assert client.put(VIEW_URL, json={"view": "my_tasks"}).json() == {"view": "my_tasks"}
    assert client.get(VIEW_URL).json() == {"view": "my_tasks"}
    assert titles[-1] == "Übersicht – Meine Aufgaben"


def test_back_to_plan_view_shows_current_plan_in_title(client, make_plan, titles):
    plan = make_plan()
    client.put(URL, json={"plan_id": plan["id"]})
    client.put(VIEW_URL, json={"view": "my_tasks"})
    assert titles[-1] == "Übersicht – Meine Aufgaben"
    client.put(VIEW_URL, json={"view": "plan"})
    assert titles[-1] == "Haushalt – Meine Aufgaben"


def test_opening_a_plan_switches_view_to_plan(client, make_plan):
    plan = make_plan()
    client.put(VIEW_URL, json={"view": "my_tasks"})
    client.put(URL, json={"plan_id": plan["id"]})
    assert client.get(VIEW_URL).json() == {"view": "plan"}


def test_unknown_view_is_rejected(client):
    assert client.put(VIEW_URL, json={"view": "kalender"}).status_code == 422
    assert client.get(VIEW_URL).json() == {"view": "plan"}


def test_broken_stored_view_reads_as_plan(client, engine):
    with Session(engine) as session:
        session.add(AppSetting(key="current_view", value='"unsinn"'))
        session.commit()
    assert client.get(VIEW_URL).json() == {"view": "plan"}


def test_calendar_is_remembered_and_shown_in_title(client, titles):
    assert client.put(VIEW_URL, json={"view": "calendar"}).json() == {"view": "calendar"}
    assert client.get(VIEW_URL).json() == {"view": "calendar"}
    assert titles[-1] == "Kalender – Meine Aufgaben"


CALENDAR_URL = "/api/settings/calendar-view"
DEFAULT_CALENDAR = {"mode": "month", "hidden_plan_ids": [], "export_excluded_plan_ids": []}


def test_calendar_view_defaults_to_month(client):
    assert client.get(CALENDAR_URL).json() == DEFAULT_CALENDAR


def test_calendar_view_is_remembered_without_duplicates(client):
    sent = {"mode": "week", "hidden_plan_ids": [3, 1, 3], "export_excluded_plan_ids": [2, 2]}
    saved = {"mode": "week", "hidden_plan_ids": [3, 1], "export_excluded_plan_ids": [2]}
    assert client.put(CALENDAR_URL, json=sent).json() == saved
    assert client.get(CALENDAR_URL).json() == saved


@pytest.mark.parametrize(
    "bad",
    [
        {"mode": "jahr"},
        {"mode": "week", "hidden_plan_ids": ["x"]},
        {"mode": "week", "hidden_plan_ids": list(range(501))},
        {"mode": "week", "export_excluded_plan_ids": list(range(501))},
        {"mode": "week", "unbekannt": 1},
    ],
)
def test_calendar_view_rejects_invalid(client, bad):
    assert client.put(CALENDAR_URL, json=bad).status_code == 422
    assert client.get(CALENDAR_URL).json()["mode"] == "month"


def test_broken_stored_calendar_view_falls_back_to_default(client, session):
    session.add(AppSetting(key="calendar_view", value='{"mode": "jahr"}'))
    session.commit()
    assert client.get(CALENDAR_URL).json() == DEFAULT_CALENDAR


def test_calendar_view_saved_before_plan_14_stays_valid(client, session):
    session.add(AppSetting(key="calendar_view", value='{"mode": "week", "hidden_plan_ids": [3]}'))
    session.commit()
    saved = {"mode": "week", "hidden_plan_ids": [3], "export_excluded_plan_ids": []}
    assert client.get(CALENDAR_URL).json() == saved


@pytest.mark.parametrize("field", ["hidden_plan_ids", "export_excluded_plan_ids"])
def test_deleted_plan_is_forgotten_in_calendar(client, make_plan, field):
    """SQLite vergibt IDs neu: Ein neuer Plan darf nicht unsichtbar oder abgewählt starten."""
    plan = make_plan()
    client.put(CALENDAR_URL, json={"mode": "week", field: [plan["id"], 77]})
    client.delete(f"/api/plans/{plan['id']}")
    assert client.get(CALENDAR_URL).json()[field] == [77]


def test_calendar_view_needs_session(app):
    assert anonymous_client(app).get(CALENDAR_URL).status_code == 401
    assert anonymous_client(app).put(CALENDAR_URL, json={}).status_code == 401
