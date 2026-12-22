"""Aufgaben in einen anderen Plan verschieben oder kopieren (Plan 13)."""

from datetime import date

import pytest
from apiclient import anonymous_client

from meineaufgaben.domain import limits
from meineaufgaben.security import APP_HEADER
from meineaufgaben.services import tasks as task_service

WEEKLY = {"unit": "week", "interval": 1, "weekdays": None, "until": None}


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(task_service, "local_today", lambda: date(2026, 12, 8))


@pytest.fixture
def source(make_plan):
    return make_plan("Haushalt")


@pytest.fixture
def target(make_plan):
    return make_plan("Garten")


@pytest.fixture
def task(source, make_task):
    return make_task(source["buckets"][0]["id"], "Hecke schneiden")


def send(client, action, task_id, plan_id, bucket_id=None, **extra):
    body = {"plan_id": plan_id, "bucket_id": bucket_id, **extra}
    return client.post(f"/api/tasks/{task_id}/{action}", json=body)


def tasks_of(client, plan_id):
    return client.get(f"/api/plans/{plan_id}/tasks").json()


def plan_of(client, plan_id):
    return client.get(f"/api/plans/{plan_id}").json()


def patch(client, task_id, **changes):
    response = client.patch(f"/api/tasks/{task_id}", json=changes)
    assert response.status_code == 200, response.text
    return response.json()


def add_label(client, plan_id, name, color="gruen"):
    response = client.post(f"/api/plans/{plan_id}/labels", json={"name": name, "color": color})
    assert response.status_code == 201, response.text
    return response.json()


def fill(client, task_id):
    """Alles setzen, was eine Aufgabe haben kann; gibt den Endstand zurück."""
    patch(
        client,
        task_id,
        notes="Mit der Leiter",
        priority="urgent",
        progress="in_progress",
        start_date="2026-12-10",
        due_date="2026-12-11",
        recurrence=WEEKLY,
    )
    client.post(f"/api/tasks/{task_id}/links", json={"target": "https://x.example", "name": "X"})
    client.post(f"/api/tasks/{task_id}/checklist", json={"text": "Leiter holen"})
    item = client.post(f"/api/tasks/{task_id}/checklist", json={"text": "Schere"}).json()[
        "checklist_items"
    ][0]
    return client.patch(f"/api/checklist/{item['id']}", json={"done": True}).json()


PLACE = ("plan_id", "bucket_id", "sort_order")


def test_move_keeps_everything(client, task, source, target):
    before = fill(client, task["id"])
    response = send(client, "move", task["id"], target["id"])
    assert response.status_code == 200, response.text
    moved = response.json()
    assert moved["plan_id"] == target["id"]
    assert moved["bucket_id"] == target["buckets"][0]["id"]
    assert {k: v for k, v in moved.items() if k not in PLACE} == {
        k: v for k, v in before.items() if k not in PLACE
    }
    assert tasks_of(client, source["id"]) == []
    assert [t["id"] for t in tasks_of(client, target["id"])] == [task["id"]]


@pytest.mark.parametrize("action", ["move", "copy"])
def test_lands_on_top_of_chosen_bucket(client, task, target, make_task, action):
    bucket = client.post(f"/api/plans/{target['id']}/buckets", json={"name": "Später"}).json()
    make_task(bucket["id"], "Alt")
    result = send(client, action, task["id"], target["id"], bucket["id"]).json()
    assert result["bucket_id"] == bucket["id"]
    in_bucket = [t for t in tasks_of(client, target["id"]) if t["bucket_id"] == bucket["id"]]
    assert [t["title"] for t in in_bucket] == ["Hecke schneiden", "Alt"]


@pytest.mark.parametrize("action", ["move", "copy"])
def test_plan_without_bucket_gets_one(client, task, target, action):
    client.delete(f"/api/buckets/{target['buckets'][0]['id']}")
    result = send(client, action, task["id"], target["id"])
    assert result.status_code in (200, 201), result.text
    buckets = plan_of(client, target["id"])["buckets"]
    assert [b["name"] for b in buckets] == ["Zu erledigen"]
    assert result.json()["bucket_id"] == buckets[0]["id"]


@pytest.mark.parametrize("action", ["move", "copy"])
def test_labels_are_matched_or_created(client, task, source, target, action):
    known = add_label(client, source["id"], "einkauf", "rot")
    missing = add_label(client, source["id"], "Dringend", "blau")
    existing = add_label(client, target["id"], "Einkauf", "gruen")
    patch(client, task["id"], label_ids=[known["id"], missing["id"]])
    result = send(client, action, task["id"], target["id"]).json()
    labels = {label["id"]: label for label in plan_of(client, target["id"])["labels"]}
    assert sorted(labels[i]["name"] for i in result["label_ids"]) == ["Dringend", "Einkauf"]
    assert existing["id"] in result["label_ids"]
    assert labels[existing["id"]]["color"] == "gruen"  # Zielplan behält seine Farbe
    assert [x["color"] for x in labels.values() if x["name"] == "Dringend"] == ["blau"]
    assert len(labels) == 2
    assert len(plan_of(client, source["id"])["labels"]) == 2


def test_two_labels_may_meet_in_one(client, task, source, target):
    ids = [add_label(client, source["id"], name)["id"] for name in ("Einkauf", "EINKAUF")]
    only = add_label(client, target["id"], "einkauf")
    patch(client, task["id"], label_ids=ids)
    assert send(client, "move", task["id"], target["id"]).json()["label_ids"] == [only["id"]]


def test_exact_label_name_wins(client, task, source, target):
    wanted = add_label(client, source["id"], "Einkauf")
    add_label(client, target["id"], "EINKAUF")
    exact = add_label(client, target["id"], "Einkauf")
    patch(client, task["id"], label_ids=[wanted["id"]])
    assert send(client, "move", task["id"], target["id"]).json()["label_ids"] == [exact["id"]]


def test_moved_successor_survives_reopening(client, task, target):
    """Vorgängerin zurückgenommen: Die verschobene Aufgabe gilt als bearbeitet und bleibt."""
    patch(client, task["id"], due_date="2026-12-07", recurrence=WEEKLY)
    successor = patch(client, task["id"], progress="completed")["next_task"]
    send(client, "move", successor["id"], target["id"])
    reopened = patch(client, task["id"], progress="not_started")
    assert reopened["removed_task_id"] is None
    assert reopened["recurrence"] is None
    assert [t["id"] for t in tasks_of(client, target["id"])] == [successor["id"]]


def test_moved_series_continues_in_target(client, task, target):
    patch(client, task["id"], due_date="2026-12-07", recurrence=WEEKLY)
    send(client, "move", task["id"], target["id"])
    successor = patch(client, task["id"], progress="completed")["next_task"]
    assert successor["plan_id"] == target["id"]


def test_move_within_plan_is_refused(client, task, source):
    response = send(client, "move", task["id"], source["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "same_plan"


def test_copy_is_open_and_complete(client, task, source, target):
    before = fill(client, task["id"])
    response = send(client, "copy", task["id"], target["id"])
    assert response.status_code == 201, response.text
    copy = response.json()
    assert copy["id"] != before["id"] and copy["uid"] != before["uid"]
    same = ("title", "notes", "priority", "start_date", "due_date", "recurrence")
    assert {k: copy[k] for k in same} == {k: before[k] for k in same}
    assert copy["progress"] == "not_started" and copy["completed_at"] is None
    assert [(i["text"], i["done"]) for i in copy["checklist_items"]] == [
        ("Leiter holen", False),
        ("Schere", False),
    ]
    assert [(x["name"], x["target"]) for x in copy["links"]] == [
        (x["name"], x["target"]) for x in before["links"]
    ]
    assert tasks_of(client, source["id"]) == [before]  # Original unverändert


def test_copy_within_plan_keeps_labels(client, task, source):
    label = add_label(client, source["id"], "Einkauf")
    patch(client, task["id"], label_ids=[label["id"]])
    copy = send(client, "copy", task["id"], source["id"]).json()
    assert copy["label_ids"] == [label["id"]]
    assert len(plan_of(client, source["id"])["labels"]) == 1
    assert [t["id"] for t in tasks_of(client, source["id"])] == [copy["id"], task["id"]]


def test_copy_is_an_independent_series(client, task, target):
    """Auch die Kopie einer unangefassten Nachfolgerin überlebt das Zurücknehmen."""
    patch(client, task["id"], due_date="2026-12-07", recurrence=WEEKLY)
    successor = patch(client, task["id"], progress="completed")["next_task"]
    copy = send(client, "copy", successor["id"], target["id"]).json()
    assert patch(client, task["id"], progress="not_started")["removed_task_id"] == successor["id"]
    assert [t["id"] for t in tasks_of(client, target["id"])] == [copy["id"]]
    assert patch(client, copy["id"], progress="completed")["next_task"] is not None


def test_copy_of_completed_task_is_open(client, task, target):
    patch(client, task["id"], progress="completed")
    copy = send(client, "copy", task["id"], target["id"]).json()
    assert copy["progress"] == "not_started" and copy["completed_at"] is None


@pytest.mark.parametrize("action", ["move", "copy"])
def test_archived_target(client, task, source, target, action):
    client.patch(f"/api/plans/{target['id']}", json={"archived": True})
    response = send(client, action, task["id"], target["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "plan_archived"
    assert len(tasks_of(client, source["id"])) == 1


@pytest.mark.parametrize("action", ["move", "copy"])
def test_unknown_task_or_plan(client, task, target, action):
    assert send(client, action, 999, target["id"]).status_code == 404
    assert send(client, action, task["id"], 999).status_code == 404


@pytest.mark.parametrize("action", ["move", "copy"])
def test_bucket_must_belong_to_target(client, task, source, target, action):
    for bucket_id in (source["buckets"][0]["id"], 999):
        response = send(client, action, task["id"], target["id"], bucket_id)
        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "invalid_bucket"
    assert tasks_of(client, target["id"]) == []


@pytest.mark.parametrize("action", ["move", "copy"])
def test_full_plan(client, task, target, make_task, monkeypatch, action):
    make_task(target["buckets"][0]["id"])
    monkeypatch.setattr(limits, "MAX_TASKS", 1)
    response = send(client, action, task["id"], target["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_tasks"


@pytest.mark.parametrize("action", ["move", "copy"])
def test_label_limit_leaves_nothing_behind(client, task, source, target, monkeypatch, action):
    """Scheitert die zweite Bezeichnung, bleiben weder die erste noch ein neuer Bucket zurück."""
    ids = [add_label(client, source["id"], name)["id"] for name in ("A", "B")]
    patch(client, task["id"], label_ids=ids)
    client.delete(f"/api/buckets/{target['buckets'][0]['id']}")
    monkeypatch.setattr(limits, "MAX_LABELS", 1)
    response = send(client, action, task["id"], target["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_labels"
    after = plan_of(client, target["id"])
    assert after["labels"] == [] and after["buckets"] == []
    assert [t["label_ids"] for t in tasks_of(client, source["id"])] == [ids]


@pytest.mark.parametrize("action", ["move", "copy"])
def test_bad_input(client, task, target, action):
    url = f"/api/tasks/{task['id']}/{action}"
    for body in (
        {},
        {"plan_id": None},
        {"plan_id": "x"},
        {"plan_id": 0},
        {"plan_id": 2**63},
        {"plan_id": target["id"], "bucket_id": 2**63},
        {"plan_id": target["id"], "title": "Neu"},
    ):
        assert client.post(url, json=body).status_code == 422, body


@pytest.mark.parametrize("action", ["move", "copy"])
def test_protection(app, client, task, target, action):
    url = f"/api/tasks/{task['id']}/{action}"
    body = {"plan_id": target["id"]}
    assert anonymous_client(app).post(url, json=body).status_code == 401
    assert client.post(url, json=body, headers={APP_HEADER: "0"}).status_code == 403
    foreign = {"Origin": "https://fremd.example"}
    assert client.post(url, json=body, headers=foreign).status_code == 403
    assert tasks_of(client, target["id"]) == []
