"""Schnellerfassung: Aufgabe direkt im Plan anlegen (Übersicht, Kalender)."""

from apiclient import anonymous_client

from meineaufgaben.db.models import AppSetting
from meineaufgaben.domain import limits
from meineaufgaben.security import APP_HEADER


def quick(client, plan_id, **body):
    return client.post(f"/api/plans/{plan_id}/tasks", json={"title": "Neu", **body})


def tasks_of(client, plan_id):
    return client.get(f"/api/plans/{plan_id}/tasks").json()


def test_goes_on_top_of_first_bucket_with_due_date(client, make_plan, make_task):
    plan = make_plan()
    first = plan["buckets"][0]["id"]
    client.post(f"/api/plans/{plan['id']}/buckets", json={"name": "Später"})
    make_task(first, "Älter")
    response = quick(client, plan["id"], title="Arzt anrufen", due_date="2026-12-23")
    assert response.status_code == 201, response.text
    task = response.json()
    assert (task["bucket_id"], task["due_date"], task["title"]) == (
        first,
        "2026-12-23",
        "Arzt anrufen",
    )
    ordered = sorted(tasks_of(client, plan["id"]), key=lambda t: t["sort_order"])
    assert [t["title"] for t in ordered] == ["Arzt anrufen", "Älter"]


def test_without_due_date(client, make_plan):
    plan = make_plan()
    assert quick(client, plan["id"]).json()["due_date"] is None


def test_first_bucket_follows_sort_order(client, make_plan):
    plan = make_plan()
    first = plan["buckets"][0]["id"]
    other = client.post(f"/api/plans/{plan['id']}/buckets", json={"name": "B"}).json()["id"]
    client.put(f"/api/plans/{plan['id']}/bucket-order", json={"ids": [other, first]})
    assert quick(client, plan["id"]).json()["bucket_id"] == other


def test_plan_without_bucket_gets_one(client, make_plan):
    plan = make_plan()
    client.delete(f"/api/buckets/{plan['buckets'][0]['id']}")
    task = quick(client, plan["id"]).json()
    buckets = client.get(f"/api/plans/{plan['id']}").json()["buckets"]
    assert [(b["id"], b["name"]) for b in buckets] == [(task["bucket_id"], "Zu erledigen")]


def test_archived_plan_is_refused(client, make_plan):
    plan = make_plan()
    client.patch(f"/api/plans/{plan['id']}", json={"archived": True})
    response = quick(client, plan["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "plan_archived"
    assert tasks_of(client, plan["id"]) == []


def test_unknown_plan(client):
    assert quick(client, 999).status_code == 404


def test_task_limit(client, make_plan, make_task, monkeypatch):
    monkeypatch.setattr(limits, "MAX_TASKS", 1)
    plan = make_plan()
    make_task(plan["buckets"][0]["id"])
    response = quick(client, plan["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_tasks"


def test_limit_creates_no_bucket(client, make_plan, monkeypatch):
    """Scheitert das Anlegen, bleibt auch kein neuer Bucket zurück."""
    monkeypatch.setattr(limits, "MAX_TASKS", 0)
    plan = make_plan()
    client.delete(f"/api/buckets/{plan['buckets'][0]['id']}")
    assert quick(client, plan["id"]).status_code == 422
    assert client.get(f"/api/plans/{plan['id']}").json()["buckets"] == []


def test_bad_input(client, make_plan):
    plan_id = make_plan()["id"]
    assert quick(client, plan_id, title="  ").status_code == 422
    assert quick(client, plan_id, title="x" * 1000).status_code == 422
    assert quick(client, plan_id, due_date="morgen").status_code == 422
    assert quick(client, plan_id, due_date="2026-02-30").status_code == 422
    assert quick(client, plan_id, bucket_id=1).status_code == 422
    assert client.post(f"/api/plans/{plan_id}/tasks", json={}).status_code == 422


def test_needs_session_and_header(app, client, make_plan):
    plan_id = make_plan()["id"]
    assert (
        anonymous_client(app).post(f"/api/plans/{plan_id}/tasks", json={"title": "X"}).status_code
        == 401
    )
    response = client.post(
        f"/api/plans/{plan_id}/tasks", json={"title": "X"}, headers={APP_HEADER: "0"}
    )
    assert response.status_code == 403
    assert tasks_of(client, plan_id) == []


def test_refuses_foreign_origin(client, make_plan):
    plan_id = make_plan()["id"]
    response = client.post(
        f"/api/plans/{plan_id}/tasks",
        json={"title": "X"},
        headers={"Origin": "https://fremd.example"},
    )
    assert response.status_code == 403
    assert tasks_of(client, plan_id) == []


URL = "/api/settings/quick-add-plan"


def preferred(client):
    response = client.get(URL)
    assert response.status_code == 200, response.text
    return response.json()["plan_id"]


def test_no_plans_no_preference(client):
    assert preferred(client) is None


def test_falls_back_to_first_active_plan(client, make_plan):
    first = make_plan("A")
    make_plan("B")
    assert preferred(client) == first["id"]


def test_falls_back_to_current_plan(client, make_plan):
    make_plan("A")
    second = make_plan("B")
    client.put("/api/settings/current-plan", json={"plan_id": second["id"]})
    assert preferred(client) == second["id"]


def test_remembers_last_quick_add_plan(client, make_plan):
    make_plan("A")
    second = make_plan("B")
    quick(client, second["id"])
    assert preferred(client) == second["id"]


def test_failed_quick_add_is_not_remembered(client, make_plan):
    first, second = make_plan("A"), make_plan("B")
    quick(client, second["id"], title=" ")
    assert preferred(client) == first["id"]


def test_archived_or_deleted_plan_falls_back(client, make_plan):
    first, second, third = make_plan("A"), make_plan("B"), make_plan("C")
    quick(client, second["id"])
    client.patch(f"/api/plans/{second['id']}", json={"archived": True})
    assert preferred(client) == first["id"]
    quick(client, third["id"])
    client.delete(f"/api/plans/{third['id']}")
    assert preferred(client) == first["id"]


def test_archived_current_plan_is_skipped(client, make_plan):
    first, second = make_plan("A"), make_plan("B")
    client.put("/api/settings/current-plan", json={"plan_id": first["id"]})
    client.patch(f"/api/plans/{first['id']}", json={"archived": True})
    assert preferred(client) == second["id"]


def test_broken_stored_value_falls_back(client, make_plan, session):
    first = make_plan("A")
    for raw in ("true", '"1"', "{", "null"):
        session.merge(AppSetting(key="quick_add_plan_id", value=raw))
        session.commit()
        assert preferred(client) == first["id"]


def test_preference_needs_session(app):
    assert anonymous_client(app).get(URL).status_code == 401


def test_deleted_plan_is_forgotten(client, make_plan, session):
    """SQLite vergibt IDs neu: Ein neuer Plan darf die Vorauswahl nicht erben."""
    make_plan("A")
    second = make_plan("B")
    quick(client, second["id"])
    client.delete(f"/api/plans/{second['id']}")
    assert session.get(AppSetting, "quick_add_plan_id") is None
