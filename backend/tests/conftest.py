import pytest
from apiclient import api_client
from sqlalchemy.orm import Session

from meineaufgaben.config import Settings
from meineaufgaben.db.migrate import upgrade_to_head
from meineaufgaben.db.session import make_engine
from meineaufgaben.main import create_app
from meineaufgaben.services import links as link_service


@pytest.fixture(autouse=True)
def opened(monkeypatch):
    """Kein Test öffnet wirklich ein Programm; die Liste zeigt, was geöffnet worden wäre."""
    targets: list[str] = []
    monkeypatch.setattr(link_service, "start", targets.append)
    return targets


@pytest.fixture
def settings(tmp_path):
    """Jeder Test bekommt einen eigenen, leeren Datenordner."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    return Settings(data_dir=data_dir)


@pytest.fixture
def engine(settings):
    """Datenbank, deren Schema aus den Migrationen stammt (nicht aus create_all)."""
    upgrade_to_head(settings.db_url)
    engine = make_engine(settings.db_url)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as db_session:
        yield db_session


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with api_client(app) as test_client:
        yield test_client


@pytest.fixture
def make_plan(client):
    """Legt einen Plan über die API an und gibt ihn (PlanDetail) zurück."""

    def _make(name="Haushalt", **fields):
        response = client.post("/api/plans", json={"name": name, **fields})
        assert response.status_code == 201, response.text
        return response.json()

    return _make


@pytest.fixture
def make_task(client):
    """Legt eine Aufgabe über die API an und gibt sie (TaskOut) zurück."""

    def _make(bucket_id, title="Aufgabe"):
        response = client.post(f"/api/buckets/{bucket_id}/tasks", json={"title": title})
        assert response.status_code == 201, response.text
        return response.json()

    return _make
