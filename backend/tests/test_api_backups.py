"""API für Sicherungen: auflisten, anlegen, löschen, wiederherstellen (auch per Upload)."""

import sqlite3

from apiclient import anonymous_client

from meineaufgaben.api import backups as backups_api
from meineaufgaben.db.migrate import upgrade_to_head
from meineaufgaben.security import APP_HEADER
from meineaufgaben.services.backup import create_backup

ZIP = {"Content-Type": "application/zip"}


def plan_names(client):
    return [plan["name"] for plan in client.get("/api/plans").json()]


def test_list_is_empty_at_first(client, settings):
    response = client.get("/api/backups")
    assert response.status_code == 200
    assert response.json() == {"folder": str(settings.backup_dir), "backups": []}


def test_create_backup(client, make_plan, make_task):
    plan = make_plan()
    make_task(plan["buckets"][0]["id"])
    response = client.post("/api/backups")
    assert response.status_code == 201
    created = response.json()
    assert created["reason"] is None
    assert created["tasks"] == 1
    assert created["name"].startswith("aufgaben-")
    assert client.get("/api/backups").json()["backups"] == [created]


def test_delete_backup(client, settings):
    name = client.post("/api/backups").json()["name"]
    assert client.delete(f"/api/backups/{name}").status_code == 204
    assert client.get("/api/backups").json()["backups"] == []


def test_delete_rejects_foreign_names(client, settings):
    client.post("/api/backups")
    response = client.delete("/api/backups/..%5Caufgaben.db")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_name"
    assert client.delete("/api/backups/aufgaben.db").status_code == 422
    assert settings.db_path.is_file()


def test_delete_missing_backup(client):
    assert client.delete("/api/backups/aufgaben-20261205-120000.zip").status_code == 404


def test_restore_by_name(client, make_plan):
    make_plan("Haushalt")
    name = client.post("/api/backups").json()["name"]
    make_plan("Job")

    response = client.post(f"/api/backups/{name}/restore")

    assert response.status_code == 200
    assert response.json()["safety_backup"].endswith("-vor-wiederherstellen.zip")
    assert plan_names(client) == ["Haushalt"]


def test_restore_upload(client, make_plan, settings):
    make_plan("Haushalt")
    name = client.post("/api/backups").json()["name"]
    data = (settings.backup_dir / name).read_bytes()
    make_plan("Job")

    response = client.post("/api/backups/restore", content=data, headers=ZIP)

    assert response.status_code == 200, response.text
    assert plan_names(client) == ["Haushalt"]
    assert not list(settings.data_dir.glob("upload-*"))


def test_upload_too_large(client, settings, monkeypatch):
    monkeypatch.setattr(backups_api, "MAX_UPLOAD_BYTES", 10)
    response = client.post("/api/backups/restore", content=b"x" * 100, headers=ZIP)
    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "backup_too_large"
    assert not list(settings.data_dir.glob("upload-*"))


def test_upload_too_large_without_length(client, settings, monkeypatch):
    """Ohne Content-Length (gestreamt) zählt der Server selbst mit."""
    monkeypatch.setattr(backups_api, "MAX_UPLOAD_BYTES", 10)

    def chunks():
        yield b"x" * 8
        yield b"x" * 8

    response = client.post("/api/backups/restore", content=chunks(), headers=ZIP)
    assert response.status_code == 413
    assert not list(settings.data_dir.glob("upload-*"))


def test_upload_with_trigger_is_rejected(client, make_plan, tmp_path):
    make_plan("Haushalt")
    db_path = tmp_path / "fremd" / "aufgaben.db"
    db_path.parent.mkdir()
    upgrade_to_head(f"sqlite:///{db_path.as_posix()}")
    connection = sqlite3.connect(db_path)
    connection.execute("CREATE TRIGGER t AFTER INSERT ON task BEGIN DELETE FROM plan; END")
    connection.close()
    zip_path = create_backup(db_path, tmp_path / "fremd")

    response = client.post("/api/backups/restore", content=zip_path.read_bytes(), headers=ZIP)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_backup"
    assert plan_names(client) == ["Haushalt"]


def test_backups_need_session(app):
    anonymous = anonymous_client(app)
    assert anonymous.get("/api/backups").status_code == 401
    assert anonymous.post("/api/backups").status_code == 401
    assert anonymous.post("/api/backups/restore", content=b"x").status_code == 401


def test_upload_needs_app_header_and_own_origin(client):
    response = client.post("/api/backups/restore", content=b"x", headers={**ZIP, APP_HEADER: "0"})
    assert response.status_code == 403
    response = client.post(
        "/api/backups/restore", content=b"x", headers={**ZIP, "Origin": "http://evil.example"}
    )
    assert response.status_code == 403
