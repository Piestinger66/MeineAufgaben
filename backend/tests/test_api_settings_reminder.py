"""Einstellungen für Erinnerung und Autostart."""

from datetime import datetime

import pytest
from apiclient import anonymous_client, api_client
from sqlalchemy.orm import Session

from meineaufgaben.db.models import AppSetting
from meineaufgaben.main import create_app
from meineaufgaben.services import settings as settings_service

REMINDER = "/api/settings/reminder"
AUTOSTART = "/api/settings/autostart"


class FakeAutostart:
    def __init__(self, enabled=False, fail=False):
        self.enabled, self.fail = enabled, fail

    def is_enabled(self):
        return self.enabled

    def set_enabled(self, enabled):
        if self.fail:
            raise OSError(5, "Zugriff verweigert")
        self.enabled = enabled


def test_reminder_defaults(client):
    assert client.get(REMINDER).json() == {"enabled": True, "time": "08:00"}


def test_reminder_is_saved(client):
    data = {"enabled": False, "time": "06:45"}
    assert client.put(REMINDER, json=data).json() == data
    assert client.get(REMINDER).json() == data


@pytest.mark.parametrize("value", ["8:00", "24:00", "07:60", "0800", "07:00:00", ""])
def test_invalid_time_is_rejected(client, value):
    assert client.put(REMINDER, json={"enabled": True, "time": value}).status_code == 422


def test_unknown_field_is_rejected(client):
    assert client.put(REMINDER, json={"enabled": True, "time": "08:00", "x": 1}).status_code == 422


def test_broken_stored_value_falls_back_to_default(client, app):
    with Session(app.state.engine) as session:
        session.add(AppSetting(key="reminder", value='{"enabled": true, "time": "99:99"}'))
        session.commit()
    assert client.get(REMINDER).json() == {"enabled": True, "time": "08:00"}


def test_last_reminder_and_hint_roundtrip(session):
    assert settings_service.reminder_last(session) is None
    settings_service.set_reminder_last(session, datetime(2026, 12, 21, 9, 27))
    assert settings_service.reminder_last(session) == datetime(2026, 12, 21, 9, 27)
    assert settings_service.hide_hint_shown(session) is False
    settings_service.set_hide_hint_shown(session)
    assert settings_service.hide_hint_shown(session) is True


def test_autostart_not_available_in_browser_mode(client):
    assert client.get(AUTOSTART).json() == {"available": False, "enabled": False}
    response = client.put(AUTOSTART, json={"enabled": True})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "autostart_unavailable"


@pytest.fixture
def autostart():
    return FakeAutostart()


@pytest.fixture
def window_client(settings, autostart):
    with api_client(create_app(settings, autostart=autostart)) as test_client:
        yield test_client


def test_autostart_switches(window_client, autostart):
    assert window_client.get(AUTOSTART).json() == {"available": True, "enabled": False}
    assert window_client.put(AUTOSTART, json={"enabled": True}).json() == {
        "available": True,
        "enabled": True,
    }
    assert autostart.enabled is True


def test_autostart_failure_is_explained(window_client, autostart):
    autostart.fail = True
    response = window_client.put(AUTOSTART, json={"enabled": True})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "autostart_failed"
    assert "Zugriff verweigert" in response.json()["detail"]["message"]


@pytest.mark.parametrize("url", [REMINDER, AUTOSTART])
def test_needs_session(settings, url):
    app = create_app(settings)
    assert anonymous_client(app).get(url).status_code == 401
    assert anonymous_client(app).put(url, json={}).status_code == 401
