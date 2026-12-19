"""Links einer Aufgabe: verwalten und öffnen. Geöffnet wird im Test nie wirklich etwas
(conftest.py ersetzt services.links.start)."""

import pytest
from sqlalchemy import text

from meineaufgaben.domain import limits
from meineaufgaben.services import links as link_service

WEB = "https://example.org/angebot"
RULE = {"unit": "week", "interval": 1, "weekdays": None, "until": None}


@pytest.fixture
def task(make_plan, make_task):
    return make_task(make_plan()["buckets"][0]["id"])


def add_link(client, task_id, target=WEB, **fields):
    return client.post(f"/api/tasks/{task_id}/links", json={"target": target, **fields})


def test_add_links_in_order(client, task):
    add_link(client, task["id"], name=" Angebot ")
    response = add_link(client, task["id"], r'"C:\Mails\a.eml"')
    assert response.status_code == 201, response.text
    links = response.json()["links"]
    assert [(link["name"], link["target"]) for link in links] == [
        ("Angebot", WEB),
        ("", r"C:\Mails\a.eml"),
    ]
    listed = client.get(f"/api/plans/{task['plan_id']}/tasks").json()
    assert listed[0]["links"] == links


def test_change_and_delete_link(client, task):
    link = add_link(client, task["id"], name="Alt").json()["links"][0]
    body = client.patch(f"/api/links/{link['id']}", json={"name": ""}).json()
    assert body["links"] == [{"id": link["id"], "name": "", "target": WEB}]
    body = client.patch(f"/api/links/{link['id']}", json={"target": "C:/a.pdf"}).json()
    assert body["links"][0]["target"] == r"C:\a.pdf"
    response = client.delete(f"/api/links/{link['id']}")
    assert response.status_code == 200
    assert response.json()["links"] == []


@pytest.mark.parametrize("target", ["javascript:alert(1)", r"\\server\x\a.pdf", r"C:\x\a.exe"])
def test_forbidden_targets(client, task, target):
    response = add_link(client, task["id"], target)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_link"
    link = add_link(client, task["id"]).json()["links"][0]
    assert client.patch(f"/api/links/{link['id']}", json={"target": target}).status_code == 422


def test_name_too_long(client, task):
    assert add_link(client, task["id"], name="x" * 256).status_code == 422


def test_unknown_link_and_task(client):
    assert add_link(client, 999).status_code == 404
    assert client.patch("/api/links/999", json={"name": "x"}).status_code == 404
    assert client.delete("/api/links/999").status_code == 404
    assert client.post("/api/links/999/open").status_code == 404


def test_link_limit(client, task, monkeypatch):
    monkeypatch.setattr(limits, "MAX_LINKS", 1)
    add_link(client, task["id"])
    response = add_link(client, task["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_links"


def test_open_web_link(client, task, opened):
    link = add_link(client, task["id"]).json()["links"][0]
    assert client.post(f"/api/links/{link['id']}/open").status_code == 204
    assert opened == [WEB]


def test_open_file_and_folder(client, task, opened, tmp_path):
    mail = tmp_path / "Angebot.eml"
    mail.write_text("Hallo", encoding="utf-8")
    folder = tmp_path / "Projekt 2.0"
    folder.mkdir()
    for target in (mail, folder):
        link = add_link(client, task["id"], str(target)).json()["links"][-1]
        assert client.post(f"/api/links/{link['id']}/open").status_code == 204
    # Mit „\“ am Ende: sonst könnte Windows ein gleichnamiges Programm (….exe) starten.
    assert opened == [str(mail), f"{folder}\\"]


def test_open_missing_file(client, task, opened, tmp_path):
    link = add_link(client, task["id"], str(tmp_path / "weg.eml")).json()["links"][0]
    response = client.post(f"/api/links/{link['id']}/open")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "link_target_missing"
    assert opened == []


@pytest.mark.parametrize("target", [r"C:\Windows\System32\calc.exe", r"\\server\x\a.pdf"])
def test_open_checks_again(client, app, task, opened, target):
    """Zeilen aus einer fremden Sicherung sind nie durch die Eingabeprüfung gegangen."""
    link = add_link(client, task["id"]).json()["links"][0]
    with app.state.engine.begin() as connection:
        connection.execute(text("UPDATE task_link SET target = :t"), {"t": target})
    response = client.post(f"/api/links/{link['id']}/open")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_link"
    assert opened == []


def test_open_without_program(client, task, monkeypatch):
    def fail(_target):
        raise OSError(1155, "Keine Anwendung zugeordnet")

    monkeypatch.setattr(link_service, "start", fail)
    link = add_link(client, task["id"]).json()["links"][0]
    response = client.post(f"/api/links/{link['id']}/open")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "link_not_opened"


def test_successor_keeps_links(client, task):
    """Wiederkehrende Aufgabe: Die nächste bekommt dieselben Links."""
    add_link(client, task["id"], name="Anleitung")
    url = f"/api/tasks/{task['id']}"
    client.patch(url, json={"due_date": "2026-12-07", "recurrence": RULE})
    following = client.patch(url, json={"progress": "completed"}).json()["next_task"]
    assert [(link["name"], link["target"]) for link in following["links"]] == [("Anleitung", WEB)]
    # Ein neuer Link gilt als Bearbeitung: Zurücknehmen löscht die Nachfolgerin nicht mehr.
    add_link(client, following["id"])
    assert client.patch(url, json={"progress": "not_started"}).json()["removed_task_id"] is None


def test_deleting_task_deletes_links(client, app, task):
    add_link(client, task["id"])
    client.delete(f"/api/tasks/{task['id']}")
    with app.state.engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM task_link")).scalar() == 0


PROTON_ID = "Ab-_" * 21 + "Ab=="
PROTON = f"https://mail.proton.me/u/3/inbox/{PROTON_ID}"


def test_proton_mail_opens_in_app(client, task, opened, monkeypatch):
    monkeypatch.setattr(link_service, "proton_app_installed", lambda: True)
    link = add_link(client, task["id"], PROTON).json()["links"][0]
    assert link["target"] == PROTON  # gespeichert bleibt die Webadresse
    assert client.post(f"/api/links/{link['id']}/open").status_code == 204
    assert len(opened) == 1
    assert opened[0].startswith("proton-inbox://open_mail?labelID=5&elementID=Ab-_")


def test_proton_mail_without_app_opens_in_browser(client, task, opened, monkeypatch):
    monkeypatch.setattr(link_service, "proton_app_installed", lambda: False)
    link = add_link(client, task["id"], PROTON).json()["links"][0]
    assert client.post(f"/api/links/{link['id']}/open").status_code == 204
    assert opened == [PROTON]
