"""Fällige Aufgaben als Kalenderdatei (Plan 14)."""

import pytest
from apiclient import anonymous_client

URL = "/api/calendar/export"


@pytest.fixture
def add(client, make_task):
    def _add(plan, title, **changes):
        task = make_task(plan["buckets"][0]["id"], title)
        changes = {"due_date": "2026-12-31"} | changes
        response = client.patch(f"/api/tasks/{task['id']}", json=changes)
        assert response.status_code == 200, response.text
        return response.json()

    return _add


def export(client, *plan_ids):
    return client.get(URL, params={"plan_id": list(plan_ids)})


def lines(response):
    assert response.status_code == 200, response.text
    return response.text.replace("\r\n ", "").split("\r\n")


def titles(response):
    return [line[8:] for line in lines(response) if line.startswith("SUMMARY:")]


def test_exports_open_due_tasks_of_chosen_plans(client, make_plan, add):
    home, garden, other = make_plan("Haushalt"), make_plan("Garten"), make_plan("Privat")
    add(home, "Später", due_date="2027-01-05")
    add(garden, "Früher", due_date="2026-12-01")
    add(home, "Ohne Datum", due_date=None, start_date="2026-12-24")
    add(home, "Fertig", progress="completed")
    add(other, "Nicht gewählt")
    response = export(client, home["id"], garden["id"])
    assert titles(response) == ["Früher", "Später"]
    assert response.headers["content-type"] == "text/calendar; charset=utf-8"
    assert response.headers["cache-control"] == "no-store"


def test_entry_contains_plan_notes_and_checklist_but_no_links(client, make_plan, add):
    task = add(make_plan("Auto"), "Reifen", notes="Erst anrufen.\n\nDann hin.\n")
    client.post(f"/api/tasks/{task['id']}/links", json={"target": "https://x.example"})
    client.post(f"/api/tasks/{task['id']}/checklist", json={"text": "Keller"})
    item = client.post(f"/api/tasks/{task['id']}/checklist", json={"text": "Anrufen"}).json()[
        "checklist_items"
    ][1]
    client.patch(f"/api/checklist/{item['id']}", json={"done": True})
    result = lines(export(client, task["plan_id"]))
    assert f"UID:{task['uid']}" in result
    expected = r"Plan: Auto\n\nErst anrufen.\n\nDann hin.\n\n☐ Keller\n☑ Anrufen"
    assert f"DESCRIPTION:{expected}" in result


def test_recurring_task_is_a_single_entry(client, make_plan, add):
    rule = {"unit": "week", "interval": 1, "weekdays": None, "until": None}
    task = add(make_plan(), "Müll", recurrence=rule)
    response = export(client, task["plan_id"])
    assert titles(response) == ["Müll"]
    assert "RRULE" not in response.text


def test_nothing_due(client, make_plan):
    response = export(client, make_plan()["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "nothing_to_export"


def test_missing_and_archived_plans_are_reported(client, make_plan, add):
    plan, archived = make_plan("Haushalt"), make_plan("Alt")
    add(plan, "Da")
    client.patch(f"/api/plans/{archived['id']}", json={"archived": True})
    assert export(client, plan["id"], 999).status_code == 404
    response = export(client, plan["id"], archived["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "plan_archived"


@pytest.mark.parametrize("ids", [[], ["x"], [0], [2**63], list(range(1, 502))])
def test_rejects_bad_selection(client, ids):
    assert export(client, *ids).status_code == 422


def test_export_needs_session(app):
    assert export(anonymous_client(app), 1).status_code == 401
