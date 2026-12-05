"""Zuletzt geöffneter Plan und Fenstertitel."""

import pytest
from apiclient import api_client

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
    assert titles[-1] == "Haushalt – MeineAufgaben"


def test_unknown_plan_is_not_remembered(client, make_plan):
    plan = make_plan()
    client.put(URL, json={"plan_id": plan["id"]})
    assert client.put(URL, json={"plan_id": 999}).status_code == 404
    assert client.get(URL).json() == {"plan_id": plan["id"]}


def test_no_plan_resets_title(client, titles):
    client.put(URL, json={"plan_id": None})
    assert titles[-1] == "MeineAufgaben"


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
    assert titles[-1] == "Haushalt – MeineAufgaben"
    client.patch(f"/api/plans/{plan['id']}", json={"name": "Wohnung"})
    assert titles[-1] == "Wohnung – MeineAufgaben"
