"""Reihenfolge und Verschieben von Aufgaben (Drag & Drop, Bucket im Panel wechseln)."""


def order(client, bucket_id, ids):
    return client.put(f"/api/buckets/{bucket_id}/task-order", json={"ids": ids})


def titles_in(client, plan_id, bucket_id):
    tasks = client.get(f"/api/plans/{plan_id}/tasks").json()
    in_bucket = [t for t in tasks if t["bucket_id"] == bucket_id]
    return [t["title"] for t in sorted(in_bucket, key=lambda t: t["sort_order"])]


def add_bucket(client, plan_id, name="In Arbeit"):
    response = client.post(f"/api/plans/{plan_id}/buckets", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_reorder_within_bucket(client, make_plan, make_task):
    plan = make_plan()
    bucket_id = plan["buckets"][0]["id"]
    a = make_task(bucket_id, "A")
    b = make_task(bucket_id, "B")  # neue Aufgaben liegen oben: B, A
    response = order(client, bucket_id, [a["id"], b["id"]])
    assert response.status_code == 200, response.text
    assert [t["title"] for t in response.json()] == ["A", "B"]
    assert titles_in(client, plan["id"], bucket_id) == ["A", "B"]


def test_move_to_other_bucket(client, make_plan, make_task):
    plan = make_plan()
    source = plan["buckets"][0]["id"]
    target = add_bucket(client, plan["id"])
    moved = make_task(source, "Wandert")
    make_task(source, "Bleibt")
    waiting = make_task(target, "Schon da")
    assert order(client, target, [waiting["id"], moved["id"]]).status_code == 200
    assert titles_in(client, plan["id"], target) == ["Schon da", "Wandert"]
    assert titles_in(client, plan["id"], source) == ["Bleibt"]


def test_order_must_contain_all_tasks_of_bucket(client, make_plan, make_task):
    bucket_id = make_plan()["buckets"][0]["id"]
    a = make_task(bucket_id, "A")
    make_task(bucket_id, "B")
    response = order(client, bucket_id, [a["id"]])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_order"


def test_duplicate_ids_are_rejected(client, make_plan, make_task):
    bucket_id = make_plan()["buckets"][0]["id"]
    a = make_task(bucket_id)
    assert order(client, bucket_id, [a["id"], a["id"]]).status_code == 422


def test_task_of_other_plan_cannot_move_in(client, make_plan, make_task):
    plan, other = make_plan("A"), make_plan("B")
    foreign = make_task(other["buckets"][0]["id"])
    response = order(client, plan["buckets"][0]["id"], [foreign["id"]])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_order"


def test_unknown_task_id_is_rejected(client, make_plan):
    assert order(client, make_plan()["buckets"][0]["id"], [999]).status_code == 422


def test_order_for_unknown_bucket(client):
    assert order(client, 999, []).status_code == 404
