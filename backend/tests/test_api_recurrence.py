"""Wiederkehrende Aufgaben über die API (Plan 8)."""

from datetime import date

import pytest

from meineaufgaben.services import tasks as task_service

TODAY = date(2026, 12, 8)  # Dienstag


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(task_service, "local_today", lambda: TODAY)


@pytest.fixture
def task(make_plan, make_task):
    plan = make_plan()
    return make_task(plan["buckets"][0]["id"], "Müll rausbringen")


def patch(client, task_id, **changes):
    return client.patch(f"/api/tasks/{task_id}", json=changes)


WEEKLY = {"unit": "week", "interval": 1, "weekdays": None, "until": None}


def test_new_task_has_no_recurrence(task):
    assert task["recurrence"] is None


def test_set_and_remove_recurrence(client, task):
    response = patch(client, task["id"], due_date="2026-12-07", recurrence=WEEKLY)
    assert response.status_code == 200, response.text
    assert response.json()["recurrence"] == {**WEEKLY, "month_day": 7}
    response = patch(client, task["id"], recurrence=None)
    assert response.json()["recurrence"] is None


@pytest.mark.parametrize(
    "recurrence",
    [
        {"unit": "hourly", "interval": 1},
        {"unit": "day", "interval": 0},
        {"unit": "day", "interval": 100},
        {"unit": "day", "interval": 1, "weekdays": [0]},  # Tage nur bei Wochen
        {"unit": "week", "interval": 1, "weekdays": []},
        {"unit": "week", "interval": 1, "weekdays": [0, 0]},
        {"unit": "week", "interval": 1, "weekdays": [7]},
        {"unit": "week", "interval": 1, "weekdays": [0, 1, 2, 3, 4, 5, 6, 0]},
    ],
)
def test_invalid_recurrence_is_rejected(client, task, recurrence):
    response = patch(client, task["id"], due_date="2026-12-07", recurrence=recurrence)
    assert response.status_code == 422
    assert client.get(f"/api/plans/{task['plan_id']}/tasks").json()[0]["recurrence"] is None


@pytest.mark.parametrize("missing", ["interval", "weekdays", "until"])
def test_missing_recurrence_field_uses_default(client, task, missing):
    recurrence = {key: value for key, value in WEEKLY.items() if key != missing}
    response = patch(client, task["id"], due_date="2026-12-07", recurrence=recurrence)
    assert response.status_code == 200, response.text
    assert response.json()["recurrence"] == {**WEEKLY, "month_day": 7}


def tasks_of(client, plan_id):
    return client.get(f"/api/plans/{plan_id}/tasks").json()


def weekly_task(client, task, due="2026-12-07", **extra):
    response = patch(client, task["id"], due_date=due, recurrence={**WEEKLY, **extra})
    assert response.status_code == 200, response.text
    return response.json()


def complete(client, task_id):
    response = patch(client, task_id, progress="completed")
    assert response.status_code == 200, response.text
    return response.json()


def test_recurrence_without_due_sets_today(client, task):
    body = patch(client, task["id"], recurrence=WEEKLY).json()
    assert body["due_date"] == "2026-12-08"


def test_clearing_due_removes_recurrence(client, task):
    weekly_task(client, task)
    body = patch(client, task["id"], due_date=None).json()
    assert body["due_date"] is None and body["recurrence"] is None


def test_until_before_due_is_rejected(client, task):
    response = patch(
        client, task["id"], due_date="2026-12-07", recurrence={**WEEKLY, "until": "2026-12-01"}
    )
    assert response.status_code == 422


def test_completing_creates_next_task(client, task):
    plan_id = task["plan_id"]
    label = client.post(f"/api/plans/{plan_id}/labels", json={"name": "Haus", "color": "rot"})
    label_id = label.json()["id"]
    client.post(f"/api/tasks/{task['id']}/checklist", json={"text": "Gelbe Tonne"})
    item = tasks_of(client, plan_id)[0]["checklist_items"][0]
    client.patch(f"/api/checklist/{item['id']}", json={"done": True})
    patch(
        client,
        task["id"],
        notes="Vor 7 Uhr",
        priority="important",
        label_ids=[label_id],
        start_date="2026-12-05",
        progress="in_progress",
    )
    weekly_task(client, task)  # fällig Mo 7.12.

    body = complete(client, task["id"])

    assert body["progress"] == "completed"
    nxt = body["next_task"]
    assert nxt["due_date"] == "2026-12-14"  # Mo, verpasster 7.12. liegt vor heute
    assert nxt["start_date"] == "2026-12-12"  # gleicher Abstand
    assert (nxt["title"], nxt["notes"], nxt["priority"]) == (
        "Müll rausbringen",
        "Vor 7 Uhr",
        "important",
    )
    assert nxt["progress"] == "not_started" and nxt["label_ids"] == [label_id]
    assert [(i["text"], i["done"]) for i in nxt["checklist_items"]] == [("Gelbe Tonne", False)]
    assert nxt["recurrence"] == body["recurrence"]
    assert nxt["bucket_id"] == task["bucket_id"]
    assert nxt["sort_order"] < min(
        t["sort_order"] for t in tasks_of(client, plan_id) if t["id"] != nxt["id"]
    )
    assert body["series_ended"] is False


def test_completing_twice_creates_only_one(client, task):
    weekly_task(client, task)
    complete(client, task["id"])
    assert patch(client, task["id"], progress="completed").json()["next_task"] is None
    assert len(tasks_of(client, task["plan_id"])) == 2


def test_series_ends_at_until(client, task):
    weekly_task(client, task, until="2026-12-10")
    body = complete(client, task["id"])
    assert body["next_task"] is None and body["series_ended"] is True


def test_plan_limit_skips_next_task(client, task, monkeypatch):
    from meineaufgaben.domain import limits

    monkeypatch.setattr(limits, "MAX_TASKS", 1)
    weekly_task(client, task)
    body = complete(client, task["id"])
    assert body["progress"] == "completed"
    assert body["next_task"] is None and body["next_task_skipped"] is True


def test_reopen_removes_untouched_next_task(client, task):
    weekly_task(client, task)
    nxt = complete(client, task["id"])["next_task"]
    body = patch(client, task["id"], progress="not_started").json()
    assert body["removed_task_id"] == nxt["id"]
    assert body["recurrence"] is not None
    assert [t["id"] for t in tasks_of(client, task["plan_id"])] == [task["id"]]


@pytest.mark.parametrize(
    "touch",
    [
        lambda client, nxt: patch(client, nxt["id"], title="Neu"),
        lambda client, nxt: client.post(f"/api/tasks/{nxt['id']}/checklist", json={"text": "X"}),
    ],
)
def test_reopen_keeps_touched_next_task_and_drops_rule(client, task, touch):
    weekly_task(client, task)
    nxt = complete(client, task["id"])["next_task"]
    touch(client, nxt)
    body = patch(client, task["id"], progress="not_started").json()
    assert body["removed_task_id"] is None and body["recurrence"] is None
    assert len(tasks_of(client, task["plan_id"])) == 2


def test_moving_next_task_to_other_bucket_counts_as_touched(client, make_plan, make_task):
    plan = make_plan()
    first = plan["buckets"][0]["id"]
    response = client.post(f"/api/plans/{plan['id']}/buckets", json={"name": "Erledigt"})
    assert response.status_code == 201, response.text
    second = response.json()["id"]
    task = make_task(first)
    weekly_task(client, task)
    nxt = complete(client, task["id"])["next_task"]
    client.put(f"/api/buckets/{second}/task-order", json={"ids": [nxt["id"]]})
    body = patch(client, task["id"], progress="not_started").json()
    assert body["removed_task_id"] is None


def test_deleting_previous_task_keeps_next(client, task):
    weekly_task(client, task)
    nxt = complete(client, task["id"])["next_task"]
    assert client.delete(f"/api/tasks/{task['id']}").status_code == 204
    assert [t["id"] for t in tasks_of(client, task["plan_id"])] == [nxt["id"]]


def test_deleting_completed_tasks_keeps_series(client, task):
    """Erledigte gesammelt löschen: Die offene Nachfolgerin läuft mit ihrer Regel weiter."""
    weekly_task(client, task)
    nxt = complete(client, task["id"])["next_task"]
    assert client.delete(f"/api/plans/{task['plan_id']}/completed-tasks").status_code == 204
    (left,) = tasks_of(client, task["plan_id"])
    assert left["id"] == nxt["id"] and left["recurrence"] == nxt["recurrence"]


def test_month_day_survives_short_month(client, task, monkeypatch):
    monkeypatch.setattr(task_service, "local_today", lambda: date(2027, 1, 31))
    patch(
        client,
        task["id"],
        due_date="2027-01-31",
        recurrence={"unit": "month", "interval": 1, "weekdays": None, "until": None},
    )
    feb = complete(client, task["id"])["next_task"]
    assert feb["due_date"] == "2027-02-28" and feb["recurrence"]["month_day"] == 31
    patch(client, feb["id"], title="Miete Februar")  # andere Änderung: Monatstag bleibt
    monkeypatch.setattr(task_service, "local_today", lambda: date(2027, 2, 28))
    assert complete(client, feb["id"])["next_task"]["due_date"] == "2027-03-31"


def test_moving_a_recurring_task_keeps_rule_and_shifts_month_day(client, task):
    """So schreibt der Kalender beim Ziehen: Beginn und Fälligkeit zusammen."""
    monthly = {"unit": "month", "interval": 1, "weekdays": None, "until": "2026-12-31"}
    patch(client, task["id"], start_date="2026-12-08", due_date="2026-12-10", recurrence=monthly)
    moved = patch(client, task["id"], start_date="2026-12-13", due_date="2026-12-15")
    assert moved.status_code == 200, moved.text
    assert moved.json()["recurrence"] == {**monthly, "month_day": 15}
    too_late = patch(client, task["id"], start_date="2026-12-31", due_date="2027-01-02")
    assert too_late.status_code == 422
    (current,) = client.get("/api/my-tasks").json()
    assert (current["start_date"], current["due_date"]) == ("2026-12-13", "2026-12-15")
