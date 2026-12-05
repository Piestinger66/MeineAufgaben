"""Bezeichnungen über die API."""

from meineaufgaben.domain import limits


def add(client, plan_id, name="Steuer", color="rot"):
    response = client.post(f"/api/plans/{plan_id}/labels", json={"name": name, "color": color})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_label(client, make_plan):
    plan = make_plan()
    label = add(client, plan["id"])
    assert (label["name"], label["color"]) == ("Steuer", "rot")
    assert client.get(f"/api/plans/{plan['id']}").json()["labels"] == [label]


def test_update_label(client, make_plan):
    label = add(client, make_plan()["id"])
    response = client.patch(f"/api/labels/{label['id']}", json={"color": "gelb"})
    assert (response.json()["name"], response.json()["color"]) == ("Steuer", "gelb")


def test_unknown_color_is_rejected(client, make_plan):
    label = add(client, make_plan()["id"])
    assert client.patch(f"/api/labels/{label['id']}", json={"color": "x"}).status_code == 422


def test_delete_label(client, make_plan):
    plan = make_plan()
    label = add(client, plan["id"])
    assert client.delete(f"/api/labels/{label['id']}").status_code == 204
    assert client.get(f"/api/plans/{plan['id']}").json()["labels"] == []


def test_unknown_label(client):
    assert client.patch("/api/labels/999", json={"name": "X"}).status_code == 404


def test_label_limit(client, make_plan, monkeypatch):
    monkeypatch.setattr(limits, "MAX_LABELS", 1)
    plan = make_plan()
    add(client, plan["id"])
    response = client.post(f"/api/plans/{plan['id']}/labels", json={"name": "B", "color": "rot"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_labels"
