"""Gemerkte Häkchen im Druckdialog (Plan 15)."""

import pytest

from meineaufgaben.db.models import AppSetting
from tests.apiclient import anonymous_client

URL = "/api/settings/print-options"
DEFAULT = {"details": False, "completed": False}


def test_defaults_to_compact(client):
    assert client.get(URL).json() == DEFAULT


def test_is_remembered(client):
    sent = {"details": True, "completed": False}
    assert client.put(URL, json=sent).json() == sent
    assert client.get(URL).json() == sent


@pytest.mark.parametrize("bad", [{"details": "vielleicht"}, {"details": None}, {"unbekannt": True}])
def test_rejects_invalid(client, bad):
    assert client.put(URL, json=bad).status_code == 422
    assert client.get(URL).json() == DEFAULT


@pytest.mark.parametrize("value", ["kaputt", "[]", '{"details": "vielleicht"}'])
def test_broken_stored_value_falls_back_to_default(client, session, value):
    session.add(AppSetting(key="print_options", value=value))
    session.commit()
    assert client.get(URL).json() == DEFAULT


def test_needs_session(app):
    assert anonymous_client(app).get(URL).status_code == 401
    assert anonymous_client(app).put(URL, json=DEFAULT).status_code == 401
