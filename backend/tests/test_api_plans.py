"""Pläne über die API."""


def names(client) -> list[str]:
    return [plan["name"] for plan in client.get("/api/plans").json()]


def detail(response) -> str:
    return response.json()["detail"]


def test_no_plans_at_start(client):
    assert client.get("/api/plans").json() == []


def test_new_plan_gets_default_bucket_and_color(client):
    response = client.post("/api/plans", json={"name": "  Haushalt "})
    assert response.status_code == 201
    plan = response.json()
    assert plan["name"] == "Haushalt"
    assert plan["color"] == "blau"
    assert plan["archived"] is False
    assert [(b["name"], b["sort_order"]) for b in plan["buckets"]] == [("Zu erledigen", 0)]
    assert plan["labels"] == []


def test_new_plan_with_color(make_plan):
    assert make_plan("Garten", color="gruen")["color"] == "gruen"


def test_invalid_input_gives_german_message(client):
    response = client.post("/api/plans", json={"name": " "})
    assert response.status_code == 422
    assert "darf nicht leer sein" in detail(response)[0]["msg"]


def test_unknown_color_is_rejected(client):
    assert client.post("/api/plans", json={"name": "A", "color": "red"}).status_code == 422


def test_get_plan(client, make_plan):
    plan = make_plan()
    assert client.get(f"/api/plans/{plan['id']}").json() == plan


def test_unknown_plan(client):
    response = client.get("/api/plans/999")
    assert response.status_code == 404
    assert detail(response) == {"code": "not_found", "message": "Plan 999 wurde nicht gefunden."}


def test_huge_id_gives_clear_error(client):
    response = client.get("/api/plans/99999999999999999999")
    assert response.status_code == 422
    assert detail(response)["code"] == "number_too_large"


def test_rename_and_recolor(client, make_plan):
    plan = make_plan()
    response = client.patch(f"/api/plans/{plan['id']}", json={"name": "Wohnung", "color": "rot"})
    assert response.status_code == 200
    assert (response.json()["name"], response.json()["color"]) == ("Wohnung", "rot")


def test_empty_patch_changes_nothing(client, make_plan):
    plan = make_plan()
    assert client.patch(f"/api/plans/{plan['id']}", json={}).json() == plan


def test_archived_plans_come_last(client, make_plan):
    first = make_plan("A")
    make_plan("B")
    make_plan("C")
    client.patch(f"/api/plans/{first['id']}", json={"archived": True})
    assert names(client) == ["B", "C", "A"]


def test_delete_plan(client, make_plan):
    plan = make_plan()
    client.post(f"/api/plans/{plan['id']}/labels", json={"name": "Steuer", "color": "rot"})
    assert client.delete(f"/api/plans/{plan['id']}").status_code == 204
    assert client.get(f"/api/plans/{plan['id']}").status_code == 404
    assert names(client) == []
