"""Aufgaben über die API."""

from meineaufgaben.domain import limits


def tasks_of(client, plan_id):
    response = client.get(f"/api/plans/{plan_id}/tasks")
    assert response.status_code == 200, response.text
    return response.json()


def patch(client, task_id, **changes):
    return client.patch(f"/api/tasks/{task_id}", json=changes)


def add_label(client, plan_id, name="Steuer"):
    response = client.post(f"/api/plans/{plan_id}/labels", json={"name": name, "color": "rot"})
    assert response.status_code == 201, response.text
    return response.json()


def first_bucket(plan):
    return plan["buckets"][0]["id"]


def test_new_task_has_defaults(make_plan, make_task):
    plan = make_plan()
    task = make_task(first_bucket(plan), "Steuererklärung")
    assert task["title"] == "Steuererklärung"
    assert (task["plan_id"], task["bucket_id"]) == (plan["id"], first_bucket(plan))
    assert (task["progress"], task["priority"]) == ("not_started", "medium")
    assert (task["notes"], task["label_ids"], task["checklist_items"]) == ("", [], [])
    assert task["start_date"] is None and task["due_date"] is None
    assert len(task["uid"]) == 36


def test_new_task_goes_on_top(client, make_plan, make_task):
    plan = make_plan()
    make_task(first_bucket(plan), "Älter")
    make_task(first_bucket(plan), "Neuer")
    ordered = sorted(tasks_of(client, plan["id"]), key=lambda t: t["sort_order"])
    assert [t["title"] for t in ordered] == ["Neuer", "Älter"]


def test_tasks_belong_to_their_plan(client, make_plan, make_task):
    plan, other = make_plan("A"), make_plan("B")
    make_task(first_bucket(plan))
    assert tasks_of(client, other["id"]) == []


def test_unknown_bucket_and_plan(client):
    assert client.post("/api/buckets/999/tasks", json={"title": "X"}).status_code == 404
    assert client.get("/api/plans/999/tasks").status_code == 404


def test_empty_title_is_rejected(client, make_plan):
    bucket_id = first_bucket(make_plan())
    response = client.post(f"/api/buckets/{bucket_id}/tasks", json={"title": "  "})
    assert response.status_code == 422


def test_update_fields(client, make_plan, make_task):
    task = make_task(first_bucket(make_plan()))
    response = patch(
        client,
        task["id"],
        title="Neu",
        notes="Zeile 1\nZeile 2",
        priority="urgent",
        progress="in_progress",
        start_date="2026-12-01",
        due_date="2026-12-24",
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["title"], body["notes"]) == ("Neu", "Zeile 1\nZeile 2")
    assert (body["priority"], body["progress"]) == ("urgent", "in_progress")
    assert (body["start_date"], body["due_date"]) == ("2026-12-01", "2026-12-24")


def test_unsent_fields_stay(client, make_plan, make_task):
    task = make_task(first_bucket(make_plan()))
    patch(client, task["id"], due_date="2026-12-24")
    assert patch(client, task["id"], title="Anders").json()["due_date"] == "2026-12-24"


def test_clear_date(client, make_plan, make_task):
    task = make_task(first_bucket(make_plan()))
    patch(client, task["id"], due_date="2026-12-24")
    assert patch(client, task["id"], due_date=None).json()["due_date"] is None


def test_title_cannot_be_null(client, make_plan, make_task):
    task = make_task(first_bucket(make_plan()))
    assert patch(client, task["id"], title=None).status_code == 422


def test_start_after_due_is_rejected(client, make_plan, make_task):
    plan = make_plan()
    task = make_task(first_bucket(plan))
    patch(client, task["id"], due_date="2026-12-01")
    response = patch(client, task["id"], start_date="2026-12-02")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_dates"
    assert tasks_of(client, plan["id"])[0]["start_date"] is None


def test_completing_sets_completed_at(client, make_plan, make_task):
    task = make_task(first_bucket(make_plan()))
    assert patch(client, task["id"], progress="completed").json()["completed_at"] is not None
    assert patch(client, task["id"], progress="not_started").json()["completed_at"] is None


def test_assign_labels(client, make_plan, make_task):
    plan = make_plan()
    first, second = add_label(client, plan["id"], "A"), add_label(client, plan["id"], "B")
    task = make_task(first_bucket(plan))
    body = patch(client, task["id"], label_ids=[second["id"], first["id"], first["id"]]).json()
    assert body["label_ids"] == sorted([first["id"], second["id"]])
    assert patch(client, task["id"], label_ids=[]).json()["label_ids"] == []


def test_label_of_other_plan_is_rejected(client, make_plan, make_task):
    plan, other = make_plan("A"), make_plan("B")
    foreign = add_label(client, other["id"])
    task = make_task(first_bucket(plan))
    response = patch(client, task["id"], label_ids=[foreign["id"]])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_label"


def test_deleting_label_removes_it_from_tasks(client, make_plan, make_task):
    plan = make_plan()
    label = add_label(client, plan["id"])
    task = make_task(first_bucket(plan))
    patch(client, task["id"], label_ids=[label["id"]])
    client.delete(f"/api/labels/{label['id']}")
    assert tasks_of(client, plan["id"])[0]["label_ids"] == []


def test_delete_task(client, make_plan, make_task):
    plan = make_plan()
    task = make_task(first_bucket(plan))
    assert client.delete(f"/api/tasks/{task['id']}").status_code == 204
    assert tasks_of(client, plan["id"]) == []
    assert client.delete(f"/api/tasks/{task['id']}").status_code == 404


def test_delete_completed_tasks_of_plan(client, make_plan, make_task):
    plan, other = make_plan("A"), make_plan("B")
    second = client.post(f"/api/plans/{plan['id']}/buckets", json={"name": "Zwei"}).json()
    done = [make_task(first_bucket(plan), "Fertig 1"), make_task(second["id"], "Fertig 2")]
    started = make_task(first_bucket(plan), "In Arbeit")
    opened = make_task(second["id"], "Offen")
    foreign = make_task(first_bucket(other), "Fertig woanders")
    client.post(f"/api/tasks/{done[0]['id']}/checklist", json={"text": "Punkt"})
    patch(client, started["id"], progress="in_progress")
    for task in [*done, foreign]:
        patch(client, task["id"], progress="completed")

    assert client.delete(f"/api/plans/{plan['id']}/completed-tasks").status_code == 204

    assert {t["id"] for t in tasks_of(client, plan["id"])} == {started["id"], opened["id"]}
    assert [t["id"] for t in tasks_of(client, other["id"])] == [foreign["id"]]


def test_delete_completed_tasks_without_any(client, make_plan, make_task):
    plan = make_plan()
    task = make_task(first_bucket(plan))
    assert client.delete(f"/api/plans/{plan['id']}/completed-tasks").status_code == 204
    assert [t["id"] for t in tasks_of(client, plan["id"])] == [task["id"]]


def test_delete_completed_tasks_of_unknown_plan(client):
    assert client.delete("/api/plans/999/completed-tasks").status_code == 404


def test_unknown_task(client):
    assert patch(client, 999, title="X").status_code == 404


def test_deleting_bucket_deletes_its_tasks(client, make_plan, make_task):
    plan = make_plan()
    make_task(first_bucket(plan))
    client.delete(f"/api/buckets/{first_bucket(plan)}")
    assert tasks_of(client, plan["id"]) == []


def test_task_limit(client, make_plan, make_task, monkeypatch):
    monkeypatch.setattr(limits, "MAX_TASKS", 1)
    plan = make_plan()
    make_task(first_bucket(plan))
    response = client.post(f"/api/buckets/{first_bucket(plan)}/tasks", json={"title": "Zu viel"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_tasks"
