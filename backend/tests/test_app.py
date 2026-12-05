"""App-Fabrik: Datenbank beim Start, Lebenszeichen, Version, Oberfläche ausliefern."""

from dataclasses import replace

from apiclient import api_client
from sqlalchemy import create_engine, text

from meineaufgaben import __version__
from meineaufgaben.db.migrate import head_revision
from meineaufgaben.main import create_app


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_info_returns_version(client):
    assert client.get("/api/info").json() == {"version": __version__}


def test_database_is_created_and_migrated(settings):
    create_app(settings)
    engine = create_engine(settings.db_url)
    with engine.connect() as connection:
        version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    engine.dispose()
    assert version == head_revision()


def test_favicon(client):
    response = client.get("/favicon.ico")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/x-icon"


def _frontend(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>MeineAufgaben</title>", "utf-8")
    (dist / "assets" / "index-abc123.js").write_text("console.log(1)", "utf-8")
    return dist


def test_frontend_is_served_with_cache_rules(settings, tmp_path):
    app = create_app(replace(settings, frontend_dir=_frontend(tmp_path)))
    with api_client(app) as client:
        index = client.get("/")
        asset = client.get("/assets/index-abc123.js")
    assert "MeineAufgaben" in index.text
    assert index.headers["cache-control"] == "no-cache"
    assert "immutable" in asset.headers["cache-control"]


def test_api_takes_precedence_over_frontend(settings, tmp_path):
    app = create_app(replace(settings, frontend_dir=_frontend(tmp_path)))
    with api_client(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
