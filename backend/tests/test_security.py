"""Schutz der lokalen API – an der laufenden App geprüft."""

from dataclasses import replace

import pytest
from apiclient import BASE_URL, anonymous_client, api_client
from fastapi.testclient import TestClient

from meineaufgaben.main import create_app
from meineaufgaben.security import APP_HEADER, CONTENT_SECURITY_POLICY, SESSION_COOKIE

CHANGE = "/api/info"  # POST → 405, sobald Host, Origin, Header und Sitzung stimmen
PASSED = 405


def code(response) -> str:
    return response.json()["detail"]["code"]


# --- Host (DNS-Rebinding) ---------------------------------------------------------------


def test_foreign_host_is_rejected(client):
    assert client.get("/api/health", headers={"host": "evil.example"}).status_code == 400


@pytest.mark.parametrize("host", ["127.0.0.1:8010", "localhost:8010"])
def test_local_hosts_are_accepted(client, host):
    assert client.get("/api/health", headers={"host": host}).status_code == 200


# --- Origin (CSRF) ---------------------------------------------------------------------


def test_own_origin_passes(client):
    assert client.post(CHANGE, headers={"origin": BASE_URL}).status_code == PASSED


def test_request_without_origin_passes(client):
    assert client.post(CHANGE).status_code == PASSED


@pytest.mark.parametrize(
    "origin",
    [
        "https://evil.example",
        "null",
        "http://127.0.0.1:5173",  # anderer lokaler Port – in Ahnengrün noch erlaubt (F2)
        "http://localhost:8010",  # eigener Port, aber nicht der eigene Ursprung
    ],
)
def test_other_origins_cannot_change_data(client, origin):
    response = client.post(CHANGE, headers={"origin": origin})
    assert response.status_code == 403
    assert code(response) == "foreign_origin"


def test_configured_dev_origin_passes(settings):
    app = create_app(replace(settings, dev_origin="http://localhost:5173"))
    with api_client(app) as client:
        response = client.post(CHANGE, headers={"origin": "http://localhost:5173"})
    assert response.status_code == PASSED


# --- Pflicht-Header ----------------------------------------------------------------------


def test_change_without_app_header_is_refused(app):
    client = TestClient(app, base_url=BASE_URL)
    client.cookies.set(SESSION_COOKIE, app.state.sessions.create())
    response = client.post(CHANGE)
    assert response.status_code == 403
    assert code(response) == "missing_app_header"


def test_wrong_app_header_value_is_refused(client):
    assert client.post(CHANGE, headers={APP_HEADER: "0"}).status_code == 403


def test_reading_needs_no_app_header(app):
    client = TestClient(app, base_url=BASE_URL)
    client.cookies.set(SESSION_COOKIE, app.state.sessions.create())
    assert client.get("/api/info").status_code == 200


# --- Sitzung -----------------------------------------------------------------------------


def test_api_without_session_is_refused(app):
    response = anonymous_client(app).get("/api/info")
    assert response.status_code == 401
    assert code(response) == "no_session"


def test_wrong_session_cookie_is_refused(app):
    client = anonymous_client(app)
    client.cookies.set(SESSION_COOKIE, "geraten")
    assert client.get("/api/info").status_code == 401


def test_health_needs_no_session(app):
    assert anonymous_client(app).get("/api/health").status_code == 200


def test_session_with_wrong_token_sets_no_cookie(app):
    response = anonymous_client(app).get("/api/session?token=falsch", follow_redirects=False)
    assert response.status_code == 401
    assert "set-cookie" not in response.headers


def test_session_sets_strict_cookie_and_redirects(app):
    token = app.state.session_token
    response = anonymous_client(app).get(f"/api/session?token={token}", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{SESSION_COOKIE}=")
    assert "HttpOnly" in cookie
    assert "samesite=strict" in cookie.lower()
    assert token not in cookie  # im Cookie steht eine Sitzungs-ID, nicht das Geheimnis


def test_login_works_end_to_end(app):
    client = anonymous_client(app)
    client.get(f"/api/session?token={app.state.session_token}")
    assert client.get("/api/info").status_code == 200


def test_secret_as_cookie_is_refused(app):
    client = anonymous_client(app)
    client.cookies.set(SESSION_COOKIE, app.state.session_token)
    assert client.get("/api/info").status_code == 401


def test_every_app_gets_its_own_secret(settings):
    assert create_app(settings).state.session_token != create_app(settings).state.session_token


def test_start_code_can_choose_the_secret(settings):
    assert create_app(settings, session_token="vorgegeben").state.session_token == "vorgegeben"


# --- Schutz-Header -----------------------------------------------------------------------


@pytest.mark.parametrize("path", ["/api/health", "/api/info"])
def test_security_headers_on_every_response(app, path):
    response = anonymous_client(app).get(path)  # /api/info → 401, trotzdem mit Headern
    assert response.headers["content-security-policy"] == CONTENT_SECURITY_POLICY
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_no_cors_headers(client):
    response = client.options(
        CHANGE,
        headers={"origin": "https://evil.example", "access-control-request-method": "POST"},
    )
    assert "access-control-allow-origin" not in response.headers
