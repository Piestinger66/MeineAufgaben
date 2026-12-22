# Plan 13 – Verschieben und Kopieren

> **Für KI-Werkzeuge:** Mit dem Skill `executing-plans` Schritt für Schritt abarbeiten, testgetrieben
> (`test-driven-development`). Schritte sind Checkboxen (`- [ ]`). Commits nur nach Freigabe durch
> den Nutzer.

**Ziel:** Eine Aufgabe aus dem Seitenpanel in einen anderen Plan verschieben oder als Kopie anlegen.

**Aufbau:** Zwei Endpunkte `POST /api/tasks/{id}/move` und `/copy` erledigen alles in einem Commit:
Ziel prüfen, Bezeichnungen zuordnen oder anlegen, Aufgabe ganz oben einsortieren. Im Frontend zeigt
`TaskPanel` den neuen `TransferDialog`; `App` und `OpenTasks` führen aus und passen ihre Listen an.
Der Hinweis unten bekommt einen Knopf „Anzeigen“. Keine neue Abhängigkeit, keine Migration.

Entwurf: [design.md](../design.md), Abschnitt „Erweiterung: Verschieben und Kopieren (Plan 13)“.

**Stand des Codes hier:** geschrieben am 2026-12-22 auf Basis von `8cd1f4a` (Release 1.6.0). Die
Codeblöcke liefen in einer Wegwerfkopie: pytest, ruff, vitest, svelte-check und Build grün. Umgesetzt
und im Browser abgenommen am 2026-12-22.

## Dateien

| Datei | Aufgabe |
|---|---|
| `backend/meineaufgaben/schemas.py` | `TaskTarget` |
| `backend/meineaufgaben/services/tasks.py` | `move_task`, `copy_task`, Helfer |
| `backend/meineaufgaben/api/tasks.py` | Endpunkte |
| `backend/meineaufgaben/db/models.py` | nur Kommentar an `Task.plan_id` |
| `backend/tests/test_api_transfer.py` (neu) | Verschieben, Kopieren, Grenzen, Schutz |
| `frontend/src/lib/types.ts`, `lib/api/tasks.ts` (+ Test) | `TransferTarget`, `moveTask`, `copyTask` |
| `frontend/src/lib/transfer.ts` (neu) + `transfer.test.ts` | `pickTarget`, `sendTransfer`, `planIsGone` |
| `frontend/src/lib/notice.svelte.ts` (+ Test), `components/InfoBar.svelte` | Hinweis mit Knopf |
| `frontend/src/lib/openTasks.svelte.ts` (+ Test) | `transfer` |
| `frontend/src/components/TransferDialog.svelte` (neu) | Dialog |
| `PlanSelect.svelte`, `TaskPanel.svelte`, `OpenTaskPanel.svelte`, `MyTasks.svelte`, `Calendar.svelte`, `App.svelte`, `lib/labels.de.ts` | Einbindung |
| `docs/anleitung.md`, `CHANGELOG.md`, `ROADMAP.md` | Doku |

## Entscheidungen

- **Fehler erscheinen im Dialog**, nicht in der Hinweisleiste: Die läge hinter dem modalen Dialog.
  Darum wirft `transfer` den Fehler, statt ihn über `attempt` zu melden.
- **Erst prüfen, dann ändern.** Scheitert etwas nach einem `flush` (neuer Bucket), verwirft die
  Sitzung alles, weil kein Commit folgt. Dafür gibt es Tests.
- **`untouched = False` beim Verschieben**, `previous_task_id` bleibt stehen. Sonst löschte das
  Zurücknehmen der Vorgängerin die Aufgabe im anderen Plan.
- **Zwischengespeicherte Plandetails** (`OpenTasks.details`) des Zielplans verwerfen, denn dort können
  Buckets und Bezeichnungen neu sein. Ausnahme: der Plan der noch offenen Aufgabe, sonst
  verschwände beim Kopieren im eigenen Plan das Panel.
- **Zuletzt gewählter Zielplan** nur im Speicher (Modulvariable), keine neue Einstellung.

## Sicherheit

| Gefahr | Abwehr |
|---|---|
| Zugriff anderer Programme/Webseiten | Sitzung, Pflicht-Header, Origin (Tests: 401, 403, 403) |
| Unsinnige Eingaben | nur `int` von 1 bis 2^63−1 (größere Werte brächten SQLite zum Absturz der Anfrage); unbekannte Felder → 422 |
| Bucket eines fremden Plans | Zugehörigkeit geprüft → 422 `invalid_bucket` |
| Massenhaftes Anlegen | `MAX_TASKS` und `MAX_LABELS` im Zielplan |
| SQL-Injection, XSS | nur ORM; Namen nur als Text, kein `{@html}` |
| Gefährliche Linkziele | unverändert übernommen, `open_link` prüft vor jedem Öffnen erneut |
| Abhängigkeiten, Dateien, Shell | keine neuen |

Security-Scan der Änderungen seit `7d3c6ea` vor dem Release (Aufgabe 8, Start nach Bestätigung).

---

## Aufgabe 1: Backend – Verschieben

**Dateien:** `schemas.py`, `services/tasks.py`, `api/tasks.py`, `db/models.py`,
`backend/tests/test_api_transfer.py`

- [x] **Schritt 1: Tests schreiben** (`backend/tests/test_api_transfer.py`)

```python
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
```

- [x] **Schritt 2: Tests laufen lassen** – `uv run --project backend pytest backend/tests/test_api_transfer.py -q`
  (bzw. im Ordner `backend`). Erwartet: rot (404/405, Endpunkte fehlen).

- [x] **Schritt 3: Schema** in `schemas.py` nach `TaskOrder`:

```python
RowId = Annotated[int, Field(ge=1, le=2**63 - 1)]  # mehr kann SQLite nicht speichern


class TaskTarget(Input):
    """Ziel beim Verschieben und Kopieren; ohne Bucket gilt der erste (notfalls ein neuer)."""

    plan_id: RowId
    bucket_id: RowId | None = None
```

- [x] **Schritt 4: Dienst.** In `services/tasks.py` aus `create_task_in_plan` zwei Helfer
  herausziehen und dort selbst verwenden (Verhalten unverändert, `test_api_quick_add.py` bleibt grün):

```python
def _active_plan(session: Session, plan_id: int) -> Plan:
    plan = get_plan(session, plan_id)
    if plan.archived:
        raise DomainError(
            "plan_archived", "Der Plan ist archiviert. Bitte einen anderen Plan wählen."
        )
    return plan


def _first_bucket(session: Session, plan: Plan) -> Bucket:
    """Erster Bucket des Plans, notfalls ein neuer „Zu erledigen“ (noch ohne Commit)."""
    bucket = session.scalar(
        select(Bucket)
        .where(Bucket.plan_id == plan.id)
        .order_by(Bucket.sort_order, Bucket.id)
        .limit(1)
    )
    if bucket is None:
        bucket = Bucket(plan_id=plan.id, name=DEFAULT_BUCKET_NAME, sort_order=0)
        session.add(bucket)
        session.flush()
    return bucket
```

  Dazu das Verschieben (Import `TaskTarget`):

```python
def move_task(session: Session, task_id: int, data: TaskTarget) -> Task:
    """In einen anderen Plan verschieben, ganz oben in den Ziel-Bucket – ein Commit.

    Gilt als Bearbeitung (untouched): Das Zurücknehmen einer erledigten Vorgängerin löscht die
    verschobene Aufgabe nicht mehr."""
    task = get_task(session, task_id)
    if data.plan_id == task.plan_id:
        raise DomainError("same_plan", "Die Aufgabe ist schon in diesem Plan.")
    bucket, labels = _prepare_target(session, task, data)
    sort_order = _top_of(session, bucket.id)
    task.plan_id = bucket.plan_id
    task.bucket = bucket
    task.sort_order = sort_order
    task.labels = labels
    task.untouched = False
    session.commit()
    return task


def _prepare_target(session: Session, task: Task, data: TaskTarget) -> tuple[Bucket, list[Label]]:
    """Ziel prüfen, fehlenden Bucket und fehlende Bezeichnungen anlegen (ohne Commit)."""
    plan = _active_plan(session, data.plan_id)
    _require_room(session, plan.id)
    if data.bucket_id is None:
        bucket = _first_bucket(session, plan)
    else:
        bucket = session.get(Bucket, data.bucket_id)
        if bucket is None or bucket.plan_id != plan.id:
            raise DomainError("invalid_bucket", "Der Bucket gehört nicht zum gewählten Plan.")
    return bucket, _labels_in(task, plan)


def _labels_in(task: Task, plan: Plan) -> list[Label]:
    """Bezeichnungen der Aufgabe im Zielplan: genau gleicher Name, sonst ohne Rücksicht auf
    Groß-/Kleinschreibung, sonst neu mit derselben Farbe."""
    if plan.id == task.plan_id:
        return list(task.labels)
    exact: dict[str, Label] = {}
    folded: dict[str, Label] = {}
    for label in plan.labels:
        exact.setdefault(label.name, label)
        folded.setdefault(label.name.casefold(), label)
    result: list[Label] = []
    for label in sorted(task.labels, key=lambda item: item.id):
        key = label.name.casefold()
        match = exact.get(label.name) or folded.get(key)
        if match is None:
            if len(plan.labels) >= limits.MAX_LABELS:
                raise DomainError(
                    "too_many_labels",
                    f"Der Zielplan hat schon {limits.MAX_LABELS} Bezeichnungen; "
                    f"„{label.name}“ kann dort nicht angelegt werden.",
                )
            match = folded[key] = Label(name=label.name, color=label.color)
            plan.labels.append(match)
        if match not in result:
            result.append(match)
    return result
```

- [x] **Schritt 5: Endpunkt** in `api/tasks.py` nach `delete_task` (Import `TaskTarget`):

```python
@router.post("/tasks/{task_id}/move")
def move_task(task_id: int, data: TaskTarget, session: SessionDep) -> TaskOut:
    """In einen anderen Plan verschieben."""
    return TaskOut.model_validate(task_service.move_task(session, task_id, data))
```

- [x] **Schritt 6:** Kommentar an `Task.plan_id` in `db/models.py` berichtigen: „Die Services halten
  beide stimmig (auch beim Verschieben in einen anderen Plan).“ Nur Kommentar, keine Migration.

- [x] **Schritt 7:** Tests laufen lassen. Erwartet: alle ohne `copy` grün, die `copy`-Fälle rot.

---

## Aufgabe 2: Backend – Kopieren, Grenzen, Schutz

- [x] **Schritt 1: Tests ergänzen**

```python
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
```

- [x] **Schritt 2:** Laufen lassen. Erwartet: `copy`-Fälle rot.

- [x] **Schritt 3: Gemeinsame Kopierfunktion.** In `_spawn_successor` den Block `successor = Task(…)`
  ersetzen:

```python
    successor = _duplicate(
        task,
        plan_id=task.plan_id,
        bucket_id=task.bucket_id,
        start_date=start,
        due_date=due,
        sort_order=_top_of(session, task.bucket_id),
        previous_task_id=task.id,
        untouched=True,
        labels=list(task.labels),
    )
```

  und ergänzen:

```python
def _duplicate(task: Task, **fields) -> Task:
    """Neue offene Aufgabe mit dem Inhalt von task; Ort, Termine und Bezeichnungen in fields.
    Gemeinsam für die Nachfolgerin einer Serie und für Kopien."""
    return Task(
        title=task.title,
        notes=task.notes,
        priority=task.priority,
        recur_unit=task.recur_unit,
        recur_interval=task.recur_interval,
        recur_weekdays=task.recur_weekdays,
        recur_month_day=task.recur_month_day,
        recur_until=task.recur_until,
        checklist_items=[
            ChecklistItem(text=item.text, sort_order=item.sort_order)
            for item in task.checklist_items
        ],
        links=[
            TaskLink(name=link.name, target=link.target, sort_order=link.sort_order)
            for link in task.links
        ],
        **fields,
    )


def copy_task(session: Session, task_id: int, data: TaskTarget) -> Task:
    """Offene Kopie ganz oben im Ziel-Bucket, auch im selben Plan; eigene Serie – ein Commit."""
    task = get_task(session, task_id)
    bucket, labels = _prepare_target(session, task, data)
    copy = _duplicate(
        task,
        plan_id=bucket.plan_id,
        bucket_id=bucket.id,
        start_date=task.start_date,
        due_date=task.due_date,
        sort_order=_top_of(session, bucket.id),
        labels=labels,
    )
    session.add(copy)
    session.commit()
    return copy
```

- [x] **Schritt 4: Endpunkt**

```python
@router.post("/tasks/{task_id}/copy", status_code=201)
def copy_task(task_id: int, data: TaskTarget, session: SessionDep) -> TaskOut:
    """Offene Kopie in einem Plan anlegen, auch im eigenen."""
    return TaskOut.model_validate(task_service.copy_task(session, task_id, data))
```

- [x] **Schritt 5:** Ganze Backend-Prüfung: `uv run pytest -q`,
  `uv run ruff check meineaufgaben tests`, `uv run ruff format meineaufgaben tests`. Erwartet: grün,
  besonders `test_api_recurrence.py` und `test_api_quick_add.py`.

---

## Aufgabe 3: Frontend – API und Logik

**Dateien:** `lib/types.ts`, `lib/api/tasks.ts`, `lib/transfer.ts` (neu), Tests

- [x] **Schritt 1: Tests.** In `lib/api/tasks.test.ts` in die Tabelle:

```ts
    [
      'moveTask',
      () => api.moveTask(7, { plan_id: 3, bucket_id: 5 }),
      'POST',
      '/api/tasks/7/move',
      { plan_id: 3, bucket_id: 5 },
    ],
    [
      'copyTask',
      () => api.copyTask(7, { plan_id: 3, bucket_id: null }),
      'POST',
      '/api/tasks/7/copy',
      { plan_id: 3, bucket_id: null },
    ],
```

  `lib/transfer.test.ts` (neu):

```ts
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError } from './api/client';
import * as taskApi from './api/tasks';
import { lastTarget, pickTarget, sendTransfer } from './transfer';
import type { PlanSummary, Task } from './types';

vi.mock('./api/tasks');

const plan = (id: number, archived = false): PlanSummary => ({
  id, name: `Plan ${id}`, color: 'blau', archived,
});

describe('pickTarget', () => {
  const plans = [plan(1), plan(2, true), plan(3), plan(4)];

  it.each([
    ['zuletzt gewählter Plan', plans, 1, 4, 4],
    ['ohne Vorgeschichte der erste andere aktive', plans, 1, null, 3],
    ['zuletzt gewählter ist archiviert', plans, 1, 2, 3],
    ['zuletzt gewählter ist der eigene', plans, 3, 3, 1],
    ['nur der eigene Plan', [plan(1)], 1, null, 1],
    ['kein aktiver Plan', [plan(2, true)], 2, null, null],
  ])('%s', (_name, offered, own, last, expected) => {
    expect(pickTarget(offered, own, last)).toBe(expected);
  });
});

describe('sendTransfer', () => {
  const refresh = vi.fn();
  const target = { plan_id: 3, bucket_id: null };

  beforeEach(() => {
    vi.resetAllMocks();
    refresh.mockResolvedValue(undefined);
  });

  it('verschiebt oder kopiert und merkt den Zielplan', async () => {
    vi.mocked(taskApi.moveTask).mockResolvedValue({ id: 7 } as Task);
    vi.mocked(taskApi.copyTask).mockResolvedValue({ id: 8 } as Task);
    expect((await sendTransfer('move', 7, target, refresh)).id).toBe(7);
    expect((await sendTransfer('copy', 7, target, refresh)).id).toBe(8);
    expect(lastTarget()).toBe(3);
    expect(refresh).not.toHaveBeenCalled();
  });

  it.each([
    [new ApiError(404, 'not_found', 'weg'), 1],
    [new ApiError(422, 'plan_archived', 'archiviert'), 1],
    [new ApiError(422, 'too_many_tasks', 'voll'), 0],
  ])('reicht Fehler weiter und lädt nur bei veralteter Planliste neu', async (error, times) => {
    vi.mocked(taskApi.moveTask).mockRejectedValue(error);
    await expect(sendTransfer('move', 7, { plan_id: 9, bucket_id: null }, refresh)).rejects.toBe(error);
    expect(refresh).toHaveBeenCalledTimes(times);
    expect(lastTarget()).not.toBe(9);
  });
});
```

- [x] **Schritt 2:** `npx vitest run src/lib/transfer.test.ts src/lib/api/tasks.test.ts`
  (Ordner `frontend`). Erwartet: rot.

- [x] **Schritt 3: Umsetzung.** `lib/types.ts`:

```ts
export type TransferKind = 'move' | 'copy';

/** Ziel beim Verschieben und Kopieren; ohne Bucket nimmt der Server den ersten. */
export interface TransferTarget {
  plan_id: number;
  bucket_id: number | null;
}
```

  `lib/api/tasks.ts`:

```ts
export const moveTask = (id: number, target: TransferTarget): Promise<Task> =>
  request('POST', `/tasks/${id}/move`, target);
/** Offene Kopie; antwortet mit der neuen Aufgabe. */
export const copyTask = (id: number, target: TransferTarget): Promise<Task> =>
  request('POST', `/tasks/${id}/copy`, target);
```

  `lib/transfer.ts` (neu; `planIsGone` aus `openTasks.svelte.ts` hierher verschieben und dort
  importieren):

```ts
// Aufgaben in einen anderen Plan verschieben oder kopieren: Vorauswahl und Aufruf.
import { ApiError } from './api/client';
import * as taskApi from './api/tasks';
import type { PlanSummary, Task, TransferKind, TransferTarget } from './types';

/** Der gewählte Plan wurde inzwischen gelöscht oder archiviert: Die Planliste ist veraltet. */
export const planIsGone = (e: unknown): boolean =>
  e instanceof ApiError && (e.status === 404 || e.code === 'plan_archived');

// Nur solange das Programm läuft; eine Einstellung lohnt dafür nicht.
let last: number | null = null;
export const lastTarget = (): number | null => last;

/** Vorschlag für den Zielplan: zuletzt gewählter, sonst erster anderer, sonst der eigene. */
export function pickTarget(
  plans: readonly PlanSummary[],
  ownId: number,
  lastId: number | null,
): number | null {
  const active = plans.filter((plan) => !plan.archived);
  const others = active.filter((plan) => plan.id !== ownId);
  return (others.find((plan) => plan.id === lastId) ?? others[0] ?? active[0])?.id ?? null;
}

/** Führt aus und merkt den Zielplan. Wirft Fehler weiter – der Dialog zeigt sie an. */
export async function sendTransfer(
  kind: TransferKind,
  taskId: number,
  target: TransferTarget,
  refreshPlans: () => Promise<void>,
): Promise<Task> {
  try {
    const task = await (kind === 'move' ? taskApi.moveTask : taskApi.copyTask)(taskId, target);
    last = target.plan_id;
    return task;
  } catch (e) {
    if (planIsGone(e)) await refreshPlans().catch(() => {});
    throw e;
  }
}
```

- [x] **Schritt 4:** Tests laufen lassen. Erwartet: grün.

---

## Aufgabe 4: Hinweis mit Knopf

**Dateien:** `lib/notice.svelte.ts` (+ Test), `components/InfoBar.svelte`, `App.svelte`, `lib/labels.de.ts`

- [x] **Schritt 1: Test** in `notice.test.ts`:

```ts
  it('mit Knopf bleibt sie länger, der Knopf blendet sie aus und führt aus', () => {
    const notice = new Notice(4000, 8000);
    const run = vi.fn();
    notice.show('verschoben', { label: 'Anzeigen', run });
    vi.advanceTimersByTime(7999);
    expect(notice.message).toBe('verschoben');
    notice.act();
    expect(run).toHaveBeenCalledOnce();
    expect([notice.message, notice.action]).toEqual([null, null]);
  });

  it('eine Meldung ohne Knopf entfernt den Knopf der vorigen', () => {
    const notice = new Notice(4000, 8000);
    notice.show('verschoben', { label: 'Anzeigen', run: vi.fn() });
    notice.show('angelegt');
    expect(notice.action).toBeNull();
    vi.advanceTimersByTime(4000);
    expect(notice.message).toBeNull();
  });
```

- [x] **Schritt 2:** `npx vitest run src/lib/notice.test.ts`. Erwartet: rot.

- [x] **Schritt 3: Umsetzung** `notice.svelte.ts`:

```ts
// Kurze Meldung unten (z. B. „Nächste Aufgabe am … angelegt“), verschwindet von selbst.
// Auf Wunsch mit einem Knopf (z. B. „Anzeigen“), dann bleibt sie länger stehen.
export const NOTICE_MS = 4000;
export const ACTION_NOTICE_MS = 8000;

export interface NoticeAction {
  label: string;
  run: () => void;
}

export class Notice {
  /** Text der Meldungsleiste; null = keine Leiste. */
  message = $state<string | null>(null);
  action = $state.raw<NoticeAction | null>(null);
  private readonly ms: number;
  private readonly actionMs: number;
  private timer: ReturnType<typeof setTimeout> | undefined;

  constructor(ms = NOTICE_MS, actionMs = ACTION_NOTICE_MS) {
    this.ms = ms;
    this.actionMs = actionMs;
  }

  /** Zeigt die Meldung; eine neue ersetzt die alte und startet die Frist neu. */
  show(message: string, action: NoticeAction | null = null): void {
    clearTimeout(this.timer);
    this.message = message;
    this.action = action;
    this.timer = setTimeout(() => this.hide(), action ? this.actionMs : this.ms);
  }

  /** Knopf gedrückt: Meldung weg, dann ausführen. */
  act(): void {
    const action = this.action;
    this.hide();
    action?.run();
  }

  private hide(): void {
    clearTimeout(this.timer);
    this.message = null;
    this.action = null;
  }
}
```

  `InfoBar.svelte`: Props `action?: NoticeAction | null` und `onaction?: () => void`; Kopfkommentar
  anpassen („auf Wunsch mit Knopf“):

```svelte
<div class="info" role="status">
  <span>{message}</span>
  {#if action}<button onclick={onaction}>{action.label}</button>{/if}
</div>
```

  Stil `.info` um `display: flex; align-items: center; gap: 1rem;` ergänzen. In `App.svelte`:

```svelte
  <InfoBar message={notice.message} action={notice.action} onaction={() => notice.act()} />
```

- [x] **Schritt 4:** Test und `npm run check`. Erwartet: grün.

---

## Aufgabe 5: `OpenTasks.transfer`

**Dateien:** `lib/openTasks.svelte.ts` (+ Test)

- [x] **Schritt 1: Tests.** In `openTasks.test.ts` `const announceTransfer = vi.fn();` anlegen und an
  `new OpenTasks({ … })` übergeben, `import * as plansApi from './api/plans';` ergänzen, dazu:

```ts
  describe('Verschieben und Kopieren', () => {
    const detail = (id: number) => ({
      id, name: `Plan ${id}`, color: 'blau' as const, archived: false, buckets: [], labels: [],
    });
    const target = { plan_id: 3, bucket_id: null };

    beforeEach(async () => {
      refreshPlans.mockResolvedValue(undefined);
      vi.mocked(plansApi.getPlan).mockImplementation(async (id) => detail(id));
      await store.open(store.tasks[0]);
    });

    it('Verschieben: Aufgabe wechselt den Plan, das Panel schließt', async () => {
      const moved = task({ plan_id: 3 });
      vi.mocked(taskApi.moveTask).mockResolvedValue(moved);
      await store.transfer('move', target);
      expect(taskApi.moveTask).toHaveBeenCalledExactlyOnceWith(1, target);
      expect(store.tasks.map((t) => [t.id, t.plan_id])).toEqual([[1, 3], [2, 1]]);
      expect(store.openTaskId).toBeNull();
      expect(announceTransfer).toHaveBeenCalledExactlyOnceWith('move', moved);
    });

    it('Kopieren: Kopie erscheint trotz Suche, das Original bleibt offen', async () => {
      vi.mocked(taskApi.copyTask).mockResolvedValue(task({ id: 7, plan_id: 3 }));
      store.query = 'Müll';
      await store.transfer('copy', target);
      expect(store.visible.map((t) => t.id)).toEqual([2, 7]);
      expect(store.openTaskId).toBe(1);
      expect(store.fresh).toBe(7);
    });

    it('Kopieren im eigenen Plan lässt das Panel stehen', async () => {
      vi.mocked(taskApi.copyTask).mockResolvedValue(task({ id: 7 }));
      await store.transfer('copy', { plan_id: 1, bucket_id: null });
      expect(store.openPlan?.id).toBe(1);
    });

    it('lädt den Zielplan danach frisch (neue Bezeichnungen, neuer Bucket)', async () => {
      vi.mocked(taskApi.moveTask).mockResolvedValue(task({ plan_id: 3 }));
      await store.transfer('move', target);
      await store.open(store.tasks[0]);
      vi.mocked(taskApi.copyTask).mockResolvedValue(task({ id: 7, plan_id: 1 }));
      vi.mocked(plansApi.getPlan).mockClear();
      await store.transfer('copy', { plan_id: 1, bucket_id: null });
      await store.open(store.tasks[1]);
      expect(plansApi.getPlan).toHaveBeenCalledExactlyOnceWith(1);
    });

    it('Fehler: alles bleibt, der Dialog bekommt ihn', async () => {
      const error = new ApiError(422, 'too_many_tasks', 'voll');
      vi.mocked(taskApi.moveTask).mockRejectedValue(error);
      await expect(store.transfer('move', target)).rejects.toBe(error);
      expect(store.tasks[0].plan_id).toBe(1);
      expect(store.openTaskId).toBe(1);
      expect([errors, announceTransfer.mock.calls]).toEqual([[], []]);
    });
  });
```

- [x] **Schritt 2:** Laufen lassen. Erwartet: rot.

- [x] **Schritt 3: Umsetzung.** `OpenTasksDeps` ergänzen:

```ts
  /** Hinweis „Nach … verschoben“ mit „Anzeigen“ */
  announceTransfer: (kind: TransferKind, task: Task) => void;
```

  und in der Klasse (`sendTransfer`, `planIsGone` aus `./transfer`):

```ts
  /** Geöffnete Aufgabe verschieben oder kopieren. Wirft Fehler – der Dialog zeigt sie an. */
  transfer = async (kind: TransferKind, target: TransferTarget) => {
    const source = this.openTask;
    if (!source) return;
    const result = await sendTransfer(kind, source.id, target, this.deps.refreshPlans);
    if (kind === 'move') {
      this.replace(result);
      if (this.openTaskId === source.id) this.close();
    } else {
      this.tasks = [...this.tasks.filter((t) => t.id !== result.id), result];
      this.added = [...this.added, result.id];
      this.fresh = result.id;
    }
    // Im Zielplan können Bucket und Bezeichnungen neu sein: beim nächsten Öffnen frisch laden.
    // Nicht beim Plan der offenen Aufgabe – ohne seine Details verschwände das Panel.
    if (result.plan_id !== this.openTask?.plan_id) {
      const { [result.plan_id]: _stale, ...rest } = this.details;
      this.details = rest;
    }
    this.deps.announceTransfer(kind, result);
  };
```

- [x] **Schritt 4:** Tests laufen lassen. Erwartet: grün.

---

## Aufgabe 6: Dialog und Panel

**Dateien:** `TransferDialog.svelte` (neu), `PlanSelect.svelte`, `TaskPanel.svelte`, `lib/labels.de.ts`

- [x] **Schritt 1: Texte** in `labels.de.ts` bei `deleteTask`:

```ts
  transfer: 'Verschieben / Kopieren …',
  transferTitle: 'Verschieben oder kopieren',
  transferPlan: 'Zielplan',
  transferNewBucket: 'Zu erledigen (neu)',
  transferSamePlan: 'Innerhalb des Plans verschiebst du die Aufgabe über das Feld „Bucket“.',
  transferActions: { move: 'Verschieben', copy: 'Kopieren' },
  transferred: {
    move: (plan: string) => `Nach „${plan}“ verschoben.`,
    copy: (plan: string) => `In „${plan}“ kopiert.`,
  },
  showTask: 'Anzeigen',
```

- [x] **Schritt 2: `PlanSelect.svelte`** bekommt `label?: string` (Standard `L.quickAddPlan`) für
  `aria-label` und `title`. Kopfkommentar: „Auswahl eines Plans (Schnellerfassung, Verschieben)“.

- [x] **Schritt 3: `TransferDialog.svelte`**

```svelte
<script lang="ts">
  // Aufgabe in einen anderen Plan verschieben oder kopieren. Fehler erscheinen hier im Dialog:
  // Die Hinweisleiste der App läge dahinter. Wird vom Aufrufer per {#if} eingeblendet.
  import { untrack } from 'svelte';
  import PlanSelect from './PlanSelect.svelte';
  import { ApiError } from '../lib/api/client';
  import { getPlan } from '../lib/api/plans';
  import { L } from '../lib/labels.de';
  import { lastTarget, pickTarget } from '../lib/transfer';
  import type { Bucket, PlanSummary, Task, TransferKind, TransferTarget } from '../lib/types';

  interface Props {
    task: Task;
    plans: PlanSummary[];
    /** führt aus; wirft bei Fehlern */
    ontransfer: (kind: TransferKind, target: TransferTarget) => Promise<void>;
    onclose: () => void;
  }
  let { task, plans, ontransfer, onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let planId = $state<number | null>(
    untrack(() => pickTarget(plans, task.plan_id, lastTarget())),
  );
  let buckets = $state<Bucket[] | null>(null); // null = noch nicht geladen
  let bucketId = $state<number | null>(null);
  let reloads = $state(0);
  let busy = $state(false);
  let error = $state<string | null>(null);
  let loadError = $state<string | null>(null);

  const offered = $derived(plans.filter((plan) => !plan.archived));
  const samePlan = $derived(planId === task.plan_id);
  const ready = $derived(planId !== null && buckets !== null && !busy);

  const textOf = (e: unknown) => (e instanceof ApiError ? e.message : L.errors.unknown);

  $effect(() => {
    dialog?.showModal();
  });

  // Buckets des gewählten Plans; eine verspätete Antwort für einen anderen Plan zählt nicht.
  $effect(() => {
    void reloads;
    const id = planId;
    let stale = false;
    buckets = null;
    bucketId = null;
    loadError = null;
    if (id !== null) {
      getPlan(id).then(
        (plan) => {
          if (stale) return;
          buckets = plan.buckets;
          bucketId = plan.buckets[0]?.id ?? null;
        },
        (e) => {
          if (!stale) loadError = textOf(e);
        },
      );
    }
    return () => {
      stale = true;
    };
  });

  async function submit(kind: TransferKind) {
    if (!ready || planId === null) return;
    busy = true;
    error = null;
    try {
      await ontransfer(kind, { plan_id: planId, bucket_id: bucketId });
      onclose();
    } catch (e) {
      error = textOf(e);
      // Pläne und Buckets können sich geändert haben: Auswahl auf den neuen Stand bringen.
      if (!offered.some((plan) => plan.id === planId)) {
        planId = pickTarget(plans, task.plan_id, lastTarget());
      }
      reloads += 1;
    } finally {
      busy = false;
    }
  }
</script>

<dialog
  bind:this={dialog}
  aria-label={L.transferTitle}
  oncancel={(e) => {
    e.preventDefault();
    if (!busy) onclose();
  }}
  {onclose}
>
  <h2>{L.transferTitle}</h2>
  <div class="field">
    <span>{L.transferPlan}</span>
    <PlanSelect plans={offered} bind:value={planId} label={L.transferPlan} />
  </div>
  <label class="field">
    <span>{L.bucket}</span>
    <select bind:value={bucketId} disabled={!buckets?.length}>
      {#each buckets ?? [] as bucket (bucket.id)}
        <option value={bucket.id}>{bucket.name}</option>
      {:else}
        <option value={null}>{buckets ? L.transferNewBucket : ''}</option>
      {/each}
    </select>
  </label>
  {#if samePlan}<p class="muted">{L.transferSamePlan}</p>{/if}
  {#if error ?? loadError}<p class="error" role="alert">{error ?? loadError}</p>{/if}
  <div class="actions">
    <button onclick={onclose} disabled={busy}>{L.cancel}</button>
    <button onclick={() => submit('copy')} disabled={!ready}>{L.transferActions.copy}</button>
    <button onclick={() => submit('move')} disabled={!ready || samePlan}>
      {L.transferActions.move}
    </button>
  </div>
</dialog>

<style>
  h2 { margin: 0 0 1rem; font-size: 1.1rem; }
  .field { display: grid; grid-template-columns: 5rem 1fr; align-items: center; gap: 0.6rem; margin-bottom: 0.6rem; }
  select { min-width: 0; }
  p { margin: 0.5rem 0 0; }
  .error { color: var(--danger); }
</style>
```

  Prüfen: `PlanSelect` ist bei leerer Liste gesperrt; ohne aktiven Plan bleiben beide Knöpfe aus.

- [x] **Schritt 4: `TaskPanel.svelte`.** Props `plans: PlanSummary[]` und
  `ontransfer: (kind: TransferKind, target: TransferTarget) => Promise<void>`; Zustand
  `let showTransfer = $state(false);` und `let transferButton = $state<HTMLButtonElement>();`.
  Offene Eingaben speichert schon `onblur`, sobald der Knopf den Fokus bekommt. Fußzeile:

```svelte
  <footer>
    <button bind:this={transferButton} onclick={() => (showTransfer = true)}>{L.transfer}</button>
    <button class="danger" onclick={ondelete}>{L.deleteTask}</button>
  </footer>
</aside>

{#if showTransfer}
  <TransferDialog
    {task}
    {plans}
    {ontransfer}
    onclose={closeTransfer}  <!-- showTransfer = false; await tick(); transferButton?.focus() -->
  />
{/if}
```

  Stil: `footer { margin-top: auto; display: flex; flex-wrap: wrap; gap: 0.5rem; }`

---

## Aufgabe 7: Verdrahtung

**Dateien:** `App.svelte`, `OpenTaskPanel.svelte`, `MyTasks.svelte`, `Calendar.svelte`

- [x] **Schritt 1: `App.svelte`**, bei den Aufgaben:

```ts
  /** Aus dem Hinweis: Zielplan mit der Aufgabe öffnen. */
  const showTask = (task: Task) =>
    attempt(async () => {
      await openPlan(task.plan_id);
      openTaskId = task.id;
    });

  function announceTransfer(kind: TransferKind, task: Task) {
    const name = plans.find((p) => p.id === task.plan_id)?.name ?? '';
    notice.show(L.transferred[kind](name), { label: L.showTask, run: () => showTask(task) });
  }

  /** Geöffnete Aufgabe verschieben oder kopieren. Wirft Fehler – der Dialog zeigt sie an. */
  async function transferTask(kind: TransferKind, target: TransferTarget) {
    const source = openTask;
    if (!source) return;
    const result = await sendTransfer(kind, source.id, target, refreshPlans);
    if (kind === 'move') {
      tasks = tasks.filter((t) => t.id !== source.id);
      if (openTaskId === source.id) openTaskId = null;
    } else if (result.plan_id === plan?.id) {
      tasks = [...tasks.filter((t) => t.id !== result.id), result];
      if (filtering) keep = [...keep, result.id];
    }
    announceTransfer(kind, result);
  }
```

  `<TaskPanel … {plans} ontransfer={transferTask} />`; an `MyTasks` und `Calendar` je
  `{announceTransfer}`.

- [x] **Schritt 2:** `MyTasks.svelte` und `Calendar.svelte`: `announceTransfer` aus den Props nehmen und
  an `new OpenTasks(…)` geben; `<OpenTaskPanel {store} {plans} />`.

- [x] **Schritt 3:** `OpenTaskPanel.svelte`: Prop `plans: PlanSummary[]`, an `TaskPanel` weiterreichen,
  dazu `ontransfer={store.transfer}`.

- [x] **Schritt 4:** `npm run check` (0/0), `npx vitest run`, `npm run build`.

---

## Aufgabe 8: Abnahme, Doku, Release

- [x] **Schritt 1: Gesamtprüfung** – Backend: pytest, ruff check, ruff format; Frontend: vitest, check, build.

- [x] **Schritt 2: Browserabnahme im Testordner** (`MEINEAUFGABEN_DATA_DIR`, nie `data/`), hell und dunkel:
  - Board, Liste, Übersicht, Kalender: je verschieben und kopieren; Panel, Karten und Hinweis stimmen.
  - **Anzeigen** öffnet Zielplan und Aufgabe, auch wenn dort ein Filter aktiv ist.
  - Fehlende Bezeichnung: nach dem Verschieben sofort im Panel des Zielplans sichtbar (auch wenn der
    Plan in der Übersicht vorher schon geöffnet war).
  - Eigener Plan: Verschieben gesperrt mit Hinweis; Kopie erscheint oben, das Panel bleibt.
  - Titel oder Datum ändern und direkt den Knopf drücken: Änderung ist in der Kopie enthalten.
  - Fehler: Zielplan in einem zweiten Tab archivieren, dann verschieben → Meldung im Dialog,
    Auswahl springt um. Bucket im zweiten Tab löschen → Meldung, Bucket-Liste frisch.
  - Tastatur: Tab-Reihenfolge, Esc schließt nur den Dialog, Fokus zurück auf den Knopf.
  - Rückgängig-Leiste und Hinweis gleichzeitig sichtbar; Fenster 900 px breit; nur ein Plan vorhanden.

- [x] **Schritt 3: Handtest durch den Nutzer** im Programmfenster: eine Aufgabe verschieben, eine kopieren.

- [x] **Schritt 4: Doku** – `docs/anleitung.md` (Abschnitt „Aufgaben“: „In einen anderen Plan verschieben
  oder kopieren“), `CHANGELOG.md` unter `[Unreleased]`, `ROADMAP.md` (Plan 13 nach „Nach 1.0“ mit ✓),
  `design.md` (Abweichungen nachtragen), `docs/sicherheit.md` nur, falls dort Endpunkte aufgezählt sind.

- [ ] **Schritt 5: Security-Scan** der Änderungen seit `7d3c6ea`, nach Bestätigung durch den Nutzer.
  Der Änderungs-Scan liest nur Committetes, also vorher Commit mit Freigabe. Befunde beheben.

- [ ] **Schritt 6: Release 1.7.0** – Version an allen drei Stellen, `uv lock`,
  `npm install --package-lock-only`; Commit, Tag und Push nur nach Freigabe.
