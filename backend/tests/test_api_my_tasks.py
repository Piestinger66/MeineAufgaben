"""Ansicht „Meine Aufgaben“: offene Aufgaben aller nicht archivierten Pläne."""

import time
from datetime import date

from apiclient import anonymous_client
from sqlalchemy.orm import Session

from meineaufgaben.db.models import Task

URL = "/api/my-tasks"


def ids(response) -> list[int]:
    assert response.status_code == 200, response.text
    return [task["id"] for task in response.json()]


def first_bucket(plan) -> int:
    return plan["buckets"][0]["id"]


def test_open_tasks_of_all_active_plans(client, make_plan, make_task):
    home, job = make_plan("Haushalt"), make_plan("Job")
    window = make_task(first_bucket(home), "Fenster")
    report = make_task(first_bucket(job), "Bericht")
    assert sorted(ids(client.get(URL))) == sorted([window["id"], report["id"]])


def test_completed_tasks_are_left_out(client, make_plan, make_task):
    bucket = first_bucket(make_plan())
    done = make_task(bucket, "Fertig")
    started = make_task(bucket, "Begonnen")
    client.patch(f"/api/tasks/{done['id']}", json={"progress": "completed"})
    client.patch(f"/api/tasks/{started['id']}", json={"progress": "in_progress"})
    assert ids(client.get(URL)) == [started["id"]]


def test_archived_plans_are_left_out(client, make_plan, make_task):
    active, archived = make_plan("Aktiv"), make_plan("Alt")
    kept = make_task(first_bucket(active))
    make_task(first_bucket(archived))
    client.patch(f"/api/plans/{archived['id']}", json={"archived": True})
    assert ids(client.get(URL)) == [kept["id"]]


def test_sorted_by_due_date_without_date_last(client, make_plan, make_task):
    bucket = first_bucket(make_plan())
    later, none, soon = (make_task(bucket, title) for title in ("Später", "Ohne", "Bald"))
    client.patch(f"/api/tasks/{later['id']}", json={"due_date": "2027-01-10"})
    client.patch(f"/api/tasks/{soon['id']}", json={"due_date": "2026-12-24"})
    assert ids(client.get(URL)) == [soon["id"], later["id"], none["id"]]


def test_labels_and_checklist_are_included(client, make_plan, make_task):
    plan = make_plan()
    task = make_task(first_bucket(plan))
    label = client.post(
        f"/api/plans/{plan['id']}/labels", json={"name": "Steuer", "color": "rot"}
    ).json()
    client.patch(f"/api/tasks/{task['id']}", json={"label_ids": [label["id"]]})
    client.post(f"/api/tasks/{task['id']}/checklist", json={"text": "Belege"})
    (body,) = client.get(URL).json()
    assert body["label_ids"] == [label["id"]]
    assert [item["text"] for item in body["checklist_items"]] == ["Belege"]


def test_no_plans_gives_empty_list(client):
    assert ids(client.get(URL)) == []


def test_needs_session(app):
    assert anonymous_client(app).get(URL).status_code == 401


def test_many_tasks_answer_quickly(client, make_plan, engine):
    """Lasttest: 5.000 offene Aufgaben (Höchstzahl eines Plans) über zwei Pläne."""
    plans = [make_plan("Eins"), make_plan("Zwei")]
    with Session(engine) as session:
        session.add_all(
            Task(
                plan_id=plan["id"],
                bucket_id=first_bucket(plan),
                title=f"Aufgabe {i}",
                due_date=date(2027, 1, 1 + i % 28) if i % 3 else None,
                sort_order=i,
            )
            for i in range(2500)
            for plan in plans
        )
        session.commit()
    start = time.perf_counter()
    assert len(ids(client.get(URL))) == 5000
    assert time.perf_counter() - start < 3.0  # großzügig, CI-Rechner sind langsamer
