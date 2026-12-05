"""Buckets über die API."""

import pytest

from meineaufgaben.domain import limits


def bucket_names(client, plan_id) -> list[str]:
    return [b["name"] for b in client.get(f"/api/plans/{plan_id}").json()["buckets"]]


def add(client, plan_id, name):
    response = client.post(f"/api/plans/{plan_id}/buckets", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()


def test_new_bucket_goes_to_the_right(client, make_plan):
    plan = make_plan()
    bucket = add(client, plan["id"], "In Arbeit")
    assert bucket["sort_order"] == 1
    assert bucket_names(client, plan["id"]) == ["Zu erledigen", "In Arbeit"]


def test_bucket_for_unknown_plan(client):
    assert client.post("/api/plans/999/buckets", json={"name": "X"}).status_code == 404


def test_rename_bucket(client, make_plan):
    bucket = make_plan()["buckets"][0]
    response = client.patch(f"/api/buckets/{bucket['id']}", json={"name": "Offen"})
    assert response.json()["name"] == "Offen"


def test_rename_to_empty_is_rejected(client, make_plan):
    bucket = make_plan()["buckets"][0]
    assert client.patch(f"/api/buckets/{bucket['id']}", json={"name": ""}).status_code == 422


def test_unknown_bucket(client):
    assert client.patch("/api/buckets/999", json={"name": "X"}).status_code == 404
    assert client.delete("/api/buckets/999").status_code == 404


def test_delete_bucket(client, make_plan):
    plan = make_plan()
    bucket = add(client, plan["id"], "Weg damit")
    assert client.delete(f"/api/buckets/{bucket['id']}").status_code == 204
    assert bucket_names(client, plan["id"]) == ["Zu erledigen"]


def test_reorder_buckets(client, make_plan):
    plan = make_plan()
    first = plan["buckets"][0]["id"]
    second = add(client, plan["id"], "B")["id"]
    third = add(client, plan["id"], "C")["id"]
    response = client.put(
        f"/api/plans/{plan['id']}/bucket-order", json={"ids": [third, first, second]}
    )
    assert response.status_code == 200
    assert [b["id"] for b in response.json()] == [third, first, second]
    assert bucket_names(client, plan["id"]) == ["C", "Zu erledigen", "B"]


@pytest.mark.parametrize("variant", ["missing", "duplicate", "foreign"])
def test_incomplete_order_is_rejected(client, make_plan, variant):
    plan = make_plan()
    other = make_plan("Anderer Plan")
    first = plan["buckets"][0]["id"]
    second = add(client, plan["id"], "B")["id"]
    ids = {
        "missing": [first],
        "duplicate": [first, first],
        "foreign": [first, other["buckets"][0]["id"]],
    }[variant]
    response = client.put(f"/api/plans/{plan['id']}/bucket-order", json={"ids": ids})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_order"
    assert [b["id"] for b in client.get(f"/api/plans/{plan['id']}").json()["buckets"]] == [
        first,
        second,
    ]


def test_bucket_limit(client, make_plan, monkeypatch):
    monkeypatch.setattr(limits, "MAX_BUCKETS", 2)
    plan = make_plan()
    add(client, plan["id"], "Zwei")
    response = client.post(f"/api/plans/{plan['id']}/buckets", json={"name": "Drei"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_buckets"
