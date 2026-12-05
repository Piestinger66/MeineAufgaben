"""Test-Client wie die Oberfläche: eigener Ursprung, Pflicht-Header, Sitzungs-Cookie."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from meineaufgaben.config import DEV_PORT
from meineaufgaben.security import APP_HEADER, SESSION_COOKIE, own_origin

BASE_URL = own_origin(DEV_PORT)  # Der Server akzeptiert nur lokale Host-Angaben.


def anonymous_client(app: FastAPI) -> TestClient:
    """Wie ein fremder lokaler Prozess: kennt den Header, aber nicht das Sitzungsgeheimnis."""
    return TestClient(app, base_url=BASE_URL, headers={APP_HEADER: "1"})


def api_client(app: FastAPI) -> TestClient:
    """Angemeldeter Client – wie das Programmfenster nach /api/session."""
    client = anonymous_client(app)
    client.cookies.set(SESSION_COOKIE, app.state.sessions.create())
    return client
