"""Checkliste einer Aufgabe."""

import pytest

from meineaufgaben.domain import limits


@pytest.fixture
def task(make_plan, make_task):
    return make_task(make_plan()["buckets"][0]["id"])


def add_item(client, task_id, text):
    return client.post(f"/api/tasks/{task_id}/checklist", json={"text": text})


def test_add_items_in_order(client, task):
    add_item(client, task["id"], "Belege sammeln")
    response = add_item(client, task["id"], "Formular ausfüllen")
    assert response.status_code == 201, response.text
    items = response.json()["checklist_items"]
    assert [i["text"] for i in items] == ["Belege sammeln", "Formular ausfüllen"]
    assert [i["done"] for i in items] == [False, False]


def test_tick_and_rename_item(client, task):
    item = add_item(client, task["id"], "Belege").json()["checklist_items"][0]
    body = client.patch(f"/api/checklist/{item['id']}", json={"done": True}).json()
    assert body["checklist_items"][0]["done"] is True
    body = client.patch(f"/api/checklist/{item['id']}", json={"text": "Alle Belege"}).json()
    assert body["checklist_items"][0] == {"id": item["id"], "text": "Alle Belege", "done": True}


def test_delete_item(client, task):
    item = add_item(client, task["id"], "Weg").json()["checklist_items"][0]
    response = client.delete(f"/api/checklist/{item['id']}")
    assert response.status_code == 200
    assert response.json()["checklist_items"] == []


def test_empty_item_is_rejected(client, task):
    assert add_item(client, task["id"], "  ").status_code == 422


def test_unknown_item_and_task(client):
    assert client.patch("/api/checklist/999", json={"done": True}).status_code == 404
    assert client.delete("/api/checklist/999").status_code == 404
    assert add_item(client, 999, "X").status_code == 404


def test_checklist_limit(client, task, monkeypatch):
    monkeypatch.setattr(limits, "MAX_CHECKLIST_ITEMS", 1)
    add_item(client, task["id"], "Eins")
    response = add_item(client, task["id"], "Zwei")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_checklist_items"
