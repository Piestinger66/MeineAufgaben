# Plan 3 – Aufgaben und Board: Umsetzungsplan

> **Für ausführende Agenten:** Mit superpowers:executing-plans Schritt für Schritt abarbeiten.
> Commits nur nach Freigabe des Nutzers; Push nur auf ausdrückliche Anfrage.

**Ziel:** Das Board wird benutzbar wie im Planner. Aufgaben anlegen, als Karten sehen, per
Drag & Drop innerhalb und zwischen Buckets verschieben, direkt auf der Karte abhaken und im
Seitenpanel bearbeiten (Autospeichern). Zum Bearbeiten gehören Titel, Notizen, Fortschritt,
Priorität, Daten, Bezeichnungen und Checkliste. Erledigte Aufgaben liegen eingeklappt unten im
Bucket. Löschen lässt sich einige Sekunden lang rückgängig machen.

**Architektur:** Backend wie in Plan 2: `api/tasks.py` (dünner Router) → `services/tasks.py`
und `services/checklist.py` → `db/models.py`. Das Schema steht seit Plan 1, es gibt **keine
Migration**. Das Frontend lädt beim Öffnen eines Plans alle Aufgaben des Plans
(`GET /api/plans/{id}/tasks`). Danach ersetzt es nach jeder Änderung nur die geänderte Aufgabe
aus der Server-Antwort. Drag & Drop und Abhaken aktualisieren sofort (optimistisch); bei
einem Fehler lädt die App die Aufgaben neu und zeigt die Meldung. Verschieben läuft über einen
einzigen Endpunkt: Die App schickt die vollständige neue Reihenfolge des Ziel-Buckets, der
Server übernimmt dabei auch Aufgaben aus anderen Buckets desselben Plans.

**Tech-Stack:** wie Plan 2, neu ist **svelte-dnd-action** (MIT, ohne weitere Abhängigkeiten,
vom Nutzer am 2026-12-05 gewählt).

## Entscheidungen (vor Umsetzung mit dem Nutzer abstimmen)

| Frage | Vorschlag |
|---|---|
| Neue Aufgabe | „+ Aufgabe hinzufügen“ oben im Bucket, nur Titel; landet ganz oben (wie Planner). Details danach im Panel |
| Karte | Bezeichnungen als farbige Chips, Titel, Priorität (‼ dringend, ! wichtig, ↓ niedrig; mittel ohne Symbol), ◐ in Arbeit, Fälligkeit (rot bei überfällig, hervorgehoben bei heute), Checklistenstand ☑ 2/5 |
| Abhaken | Kreis auf der Karte: erledigt ↔ nicht begonnen. Sofort sichtbar |
| Erledigte | je Bucket unten „Erledigt (n)“, standardmäßig eingeklappt, nicht ziehbar. Der Zustand wird nicht gespeichert |
| Drag & Drop | offene Aufgaben innerhalb eines Buckets und zwischen Buckets. Tastatur: Leertaste/Enter auf einer Karte, Pfeiltasten, Leertaste (bringt die Bibliothek mit). Bucket-Spalten bleiben über das Bucket-Menü sortierbar |
| Seitenpanel | rechts, Board bleibt sichtbar. Texte speichern beim Verlassen des Feldes, Auswahlfelder und Daten sofort. Esc oder ✕ schließt. Bucket wechseln im Panel legt die Aufgabe oben in den neuen Bucket |
| Daten | Start- und Fälligkeitsdatum ohne Uhrzeit, beide leerbar. Start nach Fälligkeit lehnt der Server mit Meldung ab |
| Löschen | im Panel. Die Aufgabe verschwindet sofort, unten erscheint 5 s lang „Rückgängig“. Erst danach wird wirklich gelöscht. Wird das Programm in diesen 5 s geschlossen, bleibt die Aufgabe erhalten |
| Checkliste | Einträge abhaken, Text ändern, löschen, hinzufügen. Höchstens 20 Einträge (wie Planner). Sortieren der Checkliste nicht im MVP |
| Grenzen | 5000 Aufgaben je Plan, Titel und Checklisten-Einträge 255 Zeichen, Notizen 10 000 Zeichen |
| Tastenkürzel `N`, `/` | kommen mit Plan 4; hier nur Esc für das Panel |

## API

| Methode | Pfad | Antwort |
|---|---|---|
| GET | `/api/plans/{id}/tasks` | `TaskOut[]` – alle Aufgaben des Plans |
| POST | `/api/buckets/{id}/tasks` | 201 `TaskOut` – neue Aufgabe oben im Bucket |
| PUT | `/api/buckets/{id}/task-order` | `TaskOut[]` – neue Reihenfolge, holt Aufgaben aus anderen Buckets herein |
| PATCH / DELETE | `/api/tasks/{id}` | `TaskOut` / 204 |
| POST | `/api/tasks/{id}/checklist` | 201 `TaskOut` |
| PATCH / DELETE | `/api/checklist/{id}` | `TaskOut` / `TaskOut` |

`TaskOut`: `id, uid, plan_id, bucket_id, title, notes, progress, priority, start_date,
due_date, sort_order, completed_at, label_ids, checklist_items[{id, text, done}]`.
Checklisten-Endpunkte antworten mit der ganzen Aufgabe, damit Karte und Panel mit einer
Antwort aktuell sind.

Neue Fehlercodes (422): `too_many_tasks`, `too_many_checklist_items`, `invalid_dates`,
`invalid_label`; `invalid_order` gilt jetzt auch für Aufgaben.

---

## Chunk 1: Backend

### Aufgabe 1: Grenzen und Schemas

**Dateien:**
- Ändern: `backend/meineaufgaben/domain/limits.py`, `backend/meineaufgaben/db/models.py`
  (Konstante `NOTES_MAX`, Eigenschaft `Task.label_ids` – keine Schemaänderung),
  `backend/meineaufgaben/schemas.py`
- Ändern: `backend/tests/test_schemas.py`, `backend/tests/test_palette.py`

- [ ] **Schritt 1: Fehlschlagende Tests** – an `backend/tests/test_schemas.py` anhängen
  (Import oben um `TaskCreate, TaskUpdate` erweitern):

```python
def test_task_title_is_trimmed_and_limited():
    assert TaskCreate(title="  Steuer  ").title == "Steuer"
    with pytest.raises(ValidationError) as info:
        TaskCreate(title="x" * 256)
    assert "höchstens 255 Zeichen" in message(info.value)


def test_notes_are_limited():
    assert TaskUpdate(notes="x" * 10_000).notes == "x" * 10_000
    with pytest.raises(ValidationError) as info:
        TaskUpdate(notes="x" * 10_001)
    assert "höchstens 10000 Zeichen" in message(info.value)


def test_dates_may_be_cleared():
    assert TaskUpdate(due_date=None).model_dump(exclude_unset=True) == {"due_date": None}


@pytest.mark.parametrize("field", ["title", "notes", "progress", "priority", "label_ids"])
def test_required_task_fields_cannot_be_null(field):
    with pytest.raises(ValidationError) as info:
        TaskUpdate(**{field: None})
    assert "darf nicht leer sein" in message(info.value)


def test_unknown_progress_is_rejected():
    with pytest.raises(ValidationError):
        TaskUpdate(progress="fertig")
```

An `backend/tests/test_palette.py` anhängen (Import um `NOTES_MAX, TITLE_MAX` und
`from meineaufgaben.domain.limits import MAX_CHECKLIST_ITEMS` erweitern):

```python
def test_task_limits_match_frontend():
    source = (FRONTEND_LIB / "limits.ts").read_text(encoding="utf-8")
    assert f"TITLE_MAX = {TITLE_MAX};" in source
    assert f"NOTES_MAX = {NOTES_MAX};" in source
    assert f"MAX_CHECKLIST_ITEMS = {MAX_CHECKLIST_ITEMS};" in source
```

- [ ] **Schritt 2: Tests laufen lassen** – `cd backend; uv run pytest tests/test_schemas.py tests/test_palette.py -q`
  Erwartet: ImportError (`TaskCreate`, `NOTES_MAX` fehlen).

- [ ] **Schritt 3: Umsetzung**

`backend/meineaufgaben/domain/limits.py` – anhängen:

```python
MAX_TASKS = 5000  # je Plan
MAX_CHECKLIST_ITEMS = 20  # je Aufgabe, wie im Planner
```

`backend/meineaufgaben/db/models.py` – unter `COLOR_MAX = 20` ergänzen:

```python
NOTES_MAX = 10_000  # Notizen sind Text; die Grenze prüft schemas.py
```

und in `class Task` nach den Relationships:

```python
    @property
    def label_ids(self) -> list[int]:
        """Für die API: Bezeichnungen nur als IDs, sortiert."""
        return sorted(label.id for label in self.labels)
```

`backend/meineaufgaben/schemas.py`:
- Importe ergänzen:

```python
from datetime import date, datetime

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from meineaufgaben.db.models import (
    LABEL_NAME_MAX,
    NAME_MAX,
    NOTES_MAX,
    TITLE_MAX,
    Priority,
    Progress,
)
from meineaufgaben.domain.limits import MAX_BUCKETS, MAX_LABELS, MAX_TASKS
```

- nach `_known_color` ergänzen:

```python
def _notes(value: str) -> str:
    # Notizen bleiben wie eingegeben (Zeilenumbrüche, Leerzeichen); nur die Länge zählt.
    if len(value) > NOTES_MAX:
        raise ValueError(f"Die Notizen dürfen höchstens {NOTES_MAX} Zeichen lang sein.")
    return value
```

- bei den Typen ergänzen:

```python
Title = Annotated[str, AfterValidator(_text(TITLE_MAX, "Der Titel"))]
ChecklistText = Annotated[str, AfterValidator(_text(TITLE_MAX, "Der Eintrag"))]
Notes = Annotated[str, AfterValidator(_notes)]
```

- nach `CurrentPlan` ergänzen:

```python
class TaskCreate(Input):
    title: Title


class TaskUpdate(Input):
    """Nur mitgeschickte Felder werden geändert. Die Datumsfelder dürfen null sein (= leeren),
    alle anderen nicht."""

    title: Title | None = None
    notes: Notes | None = None
    progress: Progress | None = None
    priority: Priority | None = None
    start_date: date | None = None
    due_date: date | None = None
    label_ids: list[int] | None = Field(default=None, max_length=MAX_LABELS)

    @model_validator(mode="after")
    def _required_fields_not_null(self) -> "TaskUpdate":
        for field in ("title", "notes", "progress", "priority", "label_ids"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Das Feld „{field}“ darf nicht leer sein.")
        return self


class TaskOrder(Input):
    ids: list[int] = Field(max_length=MAX_TASKS)


class ChecklistCreate(Input):
    text: ChecklistText


class ChecklistUpdate(Input):
    text: ChecklistText | None = None
    done: bool | None = None
```

- am Ende ergänzen:

```python
class ChecklistItemOut(Output):
    id: int
    text: str
    done: bool


class TaskOut(Output):
    id: int
    uid: str
    plan_id: int
    bucket_id: int
    title: str
    notes: str
    progress: Progress
    priority: Priority
    start_date: date | None
    due_date: date | None
    sort_order: int
    completed_at: datetime | None
    label_ids: list[int]
    checklist_items: list[ChecklistItemOut]
```

- [ ] **Schritt 4: Tests grün** – `uv run pytest -q`, `uv run ruff format .` und
  `uv run ruff check .` (gilt so auch für alle weiteren Backend-Aufgaben).
  `test_task_limits_match_frontend` bleibt rot, bis Aufgabe 5 `limits.ts` erweitert – das ist
  erwartet.

### Aufgabe 2: Aufgaben anlegen, lesen, ändern, löschen

**Dateien:**
- Neu: `backend/meineaufgaben/services/tasks.py`, `backend/meineaufgaben/api/tasks.py`
- Ändern: `backend/meineaufgaben/main.py` (Router einbinden), `backend/tests/conftest.py`
  (Fixture `make_task`)
- Neu: `backend/tests/test_api_tasks.py`

- [ ] **Schritt 1: Fixture** – an `backend/tests/conftest.py` anhängen:

```python
@pytest.fixture
def make_task(client):
    """Legt eine Aufgabe über die API an und gibt sie (TaskOut) zurück."""

    def _make(bucket_id, title="Aufgabe"):
        response = client.post(f"/api/buckets/{bucket_id}/tasks", json={"title": title})
        assert response.status_code == 201, response.text
        return response.json()

    return _make
```

- [ ] **Schritt 2: Fehlschlagende Tests** – `backend/tests/test_api_tasks.py`:

```python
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
```

- [ ] **Schritt 3: Tests laufen lassen** – `uv run pytest tests/test_api_tasks.py -q`
  Erwartet: 404/405 bei allen Aufgaben-Endpunkten.

- [ ] **Schritt 4: Service** – `backend/meineaufgaben/services/tasks.py`:

```python
"""Aufgaben: anlegen, lesen, ändern, verschieben, löschen."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from meineaufgaben.db.models import Label, Progress, Task, utcnow
from meineaufgaben.domain import limits
from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import TaskCreate, TaskUpdate
from meineaufgaben.services.buckets import get_bucket
from meineaufgaben.services.plans import get_plan


def list_tasks(session: Session, plan_id: int) -> list[Task]:
    get_plan(session, plan_id)  # unbekannter Plan → 404 statt leerer Liste
    query = (
        select(Task)
        .where(Task.plan_id == plan_id)
        .options(selectinload(Task.labels), selectinload(Task.checklist_items))
        .order_by(Task.bucket_id, Task.sort_order, Task.id)
    )
    return list(session.scalars(query))


def get_task(session: Session, task_id: int) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise NotFoundError("Aufgabe", task_id)
    return task


def create_task(session: Session, bucket_id: int, data: TaskCreate) -> Task:
    """Neue Aufgabe ganz oben im Bucket (wie im Planner)."""
    bucket = get_bucket(session, bucket_id)
    count = session.scalar(
        select(func.count()).select_from(Task).where(Task.plan_id == bucket.plan_id)
    )
    if count >= limits.MAX_TASKS:
        raise DomainError(
            "too_many_tasks", f"Ein Plan kann höchstens {limits.MAX_TASKS} Aufgaben haben."
        )
    first = session.scalar(select(func.min(Task.sort_order)).where(Task.bucket_id == bucket.id))
    task = Task(
        plan_id=bucket.plan_id,
        bucket=bucket,
        title=data.title,
        sort_order=0 if first is None else first - 1,
    )
    session.add(task)
    session.commit()
    return task


def update_task(session: Session, task_id: int, data: TaskUpdate) -> Task:
    """Erst alles prüfen, dann ändern – ein Fehler lässt die Aufgabe unverändert."""
    task = get_task(session, task_id)
    changes = data.model_dump(exclude_unset=True)
    start = changes.get("start_date", task.start_date)
    due = changes.get("due_date", task.due_date)
    if start is not None and due is not None and start > due:
        raise DomainError("invalid_dates", "Das Startdatum liegt nach dem Fälligkeitsdatum.")
    if "label_ids" in changes:
        task.labels = _labels_of_plan(session, task.plan_id, changes.pop("label_ids"))
    if "progress" in changes and changes["progress"] != task.progress:
        task.completed_at = utcnow() if changes["progress"] == Progress.COMPLETED else None
    for field, value in changes.items():
        setattr(task, field, value)
    session.commit()
    return task


def _labels_of_plan(session: Session, plan_id: int, ids: list[int]) -> list[Label]:
    wanted = set(ids)
    labels = list(
        session.scalars(select(Label).where(Label.id.in_(wanted), Label.plan_id == plan_id))
    )
    if len(labels) != len(wanted):
        raise DomainError("invalid_label", "Eine Bezeichnung gehört nicht zu diesem Plan.")
    return labels


def delete_task(session: Session, task_id: int) -> None:
    """Löscht die Aufgabe samt Checkliste und Bezeichnungs-Zuordnungen (CASCADE)."""
    session.delete(get_task(session, task_id))
    session.commit()
```

- [ ] **Schritt 5: Router** – `backend/meineaufgaben/api/tasks.py`:

```python
"""Aufgaben und ihre Checklisten."""

from fastapi import APIRouter

from meineaufgaben.api.deps import SessionDep
from meineaufgaben.schemas import TaskCreate, TaskOut, TaskUpdate
from meineaufgaben.services import tasks as task_service

router = APIRouter(prefix="/api", tags=["Aufgaben"])


@router.get("/plans/{plan_id}/tasks")
def list_tasks(plan_id: int, session: SessionDep) -> list[TaskOut]:
    return [TaskOut.model_validate(task) for task in task_service.list_tasks(session, plan_id)]


@router.post("/buckets/{bucket_id}/tasks", status_code=201)
def create_task(bucket_id: int, data: TaskCreate, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(task_service.create_task(session, bucket_id, data))


@router.patch("/tasks/{task_id}")
def update_task(task_id: int, data: TaskUpdate, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(task_service.update_task(session, task_id, data))


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, session: SessionDep) -> None:
    task_service.delete_task(session, task_id)
```

`backend/meineaufgaben/main.py`: Import auf
`from meineaufgaben.api import buckets, labels, plans, tasks` ändern und die Router-Schleife auf
`(plans.router, buckets.router, labels.router, tasks.router, settings_api.router)` erweitern.

- [ ] **Schritt 6: Tests grün** – `uv run pytest -q`, `uv run ruff check .`, `uv run ruff format --check .`

### Aufgabe 3: Reihenfolge und Verschieben

**Dateien:**
- Ändern: `backend/meineaufgaben/services/tasks.py`, `backend/meineaufgaben/api/tasks.py`
- Neu: `backend/tests/test_api_task_order.py`

- [ ] **Schritt 1: Fehlschlagende Tests** – `backend/tests/test_api_task_order.py`:

```python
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
```

- [ ] **Schritt 2: Tests laufen lassen** – erwartet: 405/404 (Endpunkt fehlt).

- [ ] **Schritt 3: Service** – an `services/tasks.py` anhängen:

```python
def order_bucket(session: Session, bucket_id: int, ids: list[int]) -> list[Task]:
    """ids: alle Aufgaben, die danach im Bucket liegen, in der neuen Reihenfolge – die
    bisherigen vollständig, dazu Aufgaben, die aus anderen Buckets desselben Plans
    hierher wandern. Der Herkunfts-Bucket behält seine Reihenfolge (mit Lücke)."""
    bucket = get_bucket(session, bucket_id)
    current = {task.id for task in bucket.tasks}
    wanted = set(ids)
    if len(wanted) != len(ids) or not current <= wanted:
        raise _invalid_order()
    tasks = {
        task.id: task
        for task in session.scalars(
            select(Task).where(Task.id.in_(wanted), Task.plan_id == bucket.plan_id)
        )
    }
    if len(tasks) != len(wanted):
        raise _invalid_order()
    for position, task_id in enumerate(ids):
        tasks[task_id].bucket = bucket
        tasks[task_id].sort_order = position
    session.commit()
    return [tasks[task_id] for task_id in ids]


def _invalid_order() -> DomainError:
    return DomainError("invalid_order", "Die Reihenfolge passt nicht zu den Aufgaben des Buckets.")
```

- [ ] **Schritt 4: Router** – in `api/tasks.py` Import um `TaskOrder` erweitern und ergänzen:

```python
@router.put("/buckets/{bucket_id}/task-order")
def order_bucket(bucket_id: int, data: TaskOrder, session: SessionDep) -> list[TaskOut]:
    tasks = task_service.order_bucket(session, bucket_id, data.ids)
    return [TaskOut.model_validate(task) for task in tasks]
```

- [ ] **Schritt 5: Tests grün** – `uv run pytest -q`, ruff wie oben.

### Aufgabe 4: Checkliste

**Dateien:**
- Neu: `backend/meineaufgaben/services/checklist.py`, `backend/tests/test_api_checklist.py`
- Ändern: `backend/meineaufgaben/api/tasks.py`

- [ ] **Schritt 1: Fehlschlagende Tests** – `backend/tests/test_api_checklist.py`:

```python
"""Checkliste einer Aufgabe."""

import pytest

from meineaufgaben.domain import limits


@pytest.fixture
def task(make_plan, make_task):
    return make_task(make_plan()["buckets"][0]["id"])


def add_item(client, task_id, text):
    return client.post(f"/api/tasks/{task_id}/checklist", json={"text": text})


def test_add_items_in_order(client, task):
    add_item(client, task["id"], "Belege sammeln")
    response = add_item(client, task["id"], "Formular ausfüllen")
    assert response.status_code == 201, response.text
    items = response.json()["checklist_items"]
    assert [i["text"] for i in items] == ["Belege sammeln", "Formular ausfüllen"]
    assert [i["done"] for i in items] == [False, False]


def test_tick_and_rename_item(client, task):
    item = add_item(client, task["id"], "Belege").json()["checklist_items"][0]
    body = client.patch(f"/api/checklist/{item['id']}", json={"done": True}).json()
    assert body["checklist_items"][0]["done"] is True
    body = client.patch(f"/api/checklist/{item['id']}", json={"text": "Alle Belege"}).json()
    assert body["checklist_items"][0] == {"id": item["id"], "text": "Alle Belege", "done": True}


def test_delete_item(client, task):
    item = add_item(client, task["id"], "Weg").json()["checklist_items"][0]
    response = client.delete(f"/api/checklist/{item['id']}")
    assert response.status_code == 200
    assert response.json()["checklist_items"] == []


def test_empty_item_is_rejected(client, task):
    assert add_item(client, task["id"], "  ").status_code == 422


def test_unknown_item_and_task(client):
    assert client.patch("/api/checklist/999", json={"done": True}).status_code == 404
    assert client.delete("/api/checklist/999").status_code == 404
    assert add_item(client, 999, "X").status_code == 404


def test_checklist_limit(client, task, monkeypatch):
    monkeypatch.setattr(limits, "MAX_CHECKLIST_ITEMS", 1)
    add_item(client, task["id"], "Eins")
    response = add_item(client, task["id"], "Zwei")
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "too_many_checklist_items"
```

- [ ] **Schritt 2: Tests laufen lassen** – erwartet: 404/405.

- [ ] **Schritt 3: Service** – `backend/meineaufgaben/services/checklist.py`:

```python
"""Checklisten-Einträge. Jede Änderung gibt die ganze Aufgabe zurück – Karte (☑ 2/5) und
Panel sind damit mit einer Antwort aktuell."""

from sqlalchemy.orm import Session

from meineaufgaben.db.models import ChecklistItem, Task
from meineaufgaben.domain import limits
from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import ChecklistCreate, ChecklistUpdate
from meineaufgaben.services.tasks import get_task


def get_item(session: Session, item_id: int) -> ChecklistItem:
    item = session.get(ChecklistItem, item_id)
    if item is None:
        raise NotFoundError("Checklisten-Eintrag", item_id)
    return item


def add_item(session: Session, task_id: int, data: ChecklistCreate) -> Task:
    task = get_task(session, task_id)
    if len(task.checklist_items) >= limits.MAX_CHECKLIST_ITEMS:
        raise DomainError(
            "too_many_checklist_items",
            f"Eine Checkliste kann höchstens {limits.MAX_CHECKLIST_ITEMS} Einträge haben.",
        )
    last = max((item.sort_order for item in task.checklist_items), default=-1)
    task.checklist_items.append(ChecklistItem(text=data.text, sort_order=last + 1))
    session.commit()
    return task


def update_item(session: Session, item_id: int, data: ChecklistUpdate) -> Task:
    item = get_item(session, item_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(item, field, value)
    session.commit()
    return item.task


def delete_item(session: Session, item_id: int) -> Task:
    item = get_item(session, item_id)
    task = item.task
    task.checklist_items.remove(item)  # delete-orphan löscht die Zeile
    session.commit()
    return task
```

- [ ] **Schritt 4: Router** – in `api/tasks.py` ergänzen (Importe um `ChecklistCreate,
  ChecklistUpdate` und `from meineaufgaben.services import checklist as checklist_service`):

```python
@router.post("/tasks/{task_id}/checklist", status_code=201)
def add_checklist_item(task_id: int, data: ChecklistCreate, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(checklist_service.add_item(session, task_id, data))


@router.patch("/checklist/{item_id}")
def update_checklist_item(item_id: int, data: ChecklistUpdate, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(checklist_service.update_item(session, item_id, data))


@router.delete("/checklist/{item_id}")
def delete_checklist_item(item_id: int, session: SessionDep) -> TaskOut:
    return TaskOut.model_validate(checklist_service.delete_item(session, item_id))
```

- [ ] **Schritt 5: Tests grün** – `uv run pytest -q`, ruff wie oben.

---

## Chunk 2: Frontend-Logik

### Aufgabe 5: Typen, Grenzen, Texte

**Dateien:** Ändern: `frontend/src/lib/types.ts`, `frontend/src/lib/limits.ts`,
`frontend/src/lib/labels.de.ts`

- [ ] **Schritt 1:** An `types.ts` anhängen:

```ts
export type Progress = 'not_started' | 'in_progress' | 'completed';
export type Priority = 'urgent' | 'important' | 'medium' | 'low';

export interface ChecklistItem {
  id: number;
  text: string;
  done: boolean;
}

export interface Task {
  id: number;
  uid: string;
  plan_id: number;
  bucket_id: number;
  title: string;
  notes: string;
  progress: Progress;
  priority: Priority;
  /** JJJJ-MM-TT oder null */
  start_date: string | null;
  due_date: string | null;
  sort_order: number;
  completed_at: string | null;
  label_ids: number[];
  checklist_items: ChecklistItem[];
}

export interface TaskChanges {
  title?: string;
  notes?: string;
  progress?: Progress;
  priority?: Priority;
  start_date?: string | null;
  due_date?: string | null;
  label_ids?: number[];
}

export interface ChecklistChanges {
  text?: string;
  done?: boolean;
}
```

- [ ] **Schritt 2:** An `limits.ts` anhängen (test_palette.py prüft die Werte):

```ts
export const TITLE_MAX = 255;
export const NOTES_MAX = 10000;
export const MAX_CHECKLIST_ITEMS = 20;
```

- [ ] **Schritt 3:** In `labels.de.ts` vor `add: 'Hinzufügen',` einfügen:

```ts
  addTask: 'Aufgabe hinzufügen',
  taskTitle: 'Titel der Aufgabe',
  completedTasks: (count: number) => `Erledigt (${count})`,
  markDone: (title: string) => `„${title}“ als erledigt markieren`,
  markOpen: (title: string) => `„${title}“ wieder öffnen`,
  progress: 'Fortschritt',
  progressLabels: { not_started: 'Nicht begonnen', in_progress: 'In Arbeit', completed: 'Erledigt' },
  priority: 'Priorität',
  priorityLabels: { urgent: 'Dringend', important: 'Wichtig', medium: 'Mittel', low: 'Niedrig' },
  bucket: 'Bucket',
  startDate: 'Beginnt am',
  dueDate: 'Fällig am',
  dueOn: (date: string) => `Fällig am ${date}`,
  overdue: (date: string) => `Überfällig seit ${date}`,
  dueToday: 'Heute fällig',
  notes: 'Notizen',
  noLabelsHint: 'Bezeichnungen legst du im Planmenü an.',
  checklist: 'Checkliste',
  checklistItem: 'Eintrag der Checkliste',
  newChecklistItem: 'Eintrag hinzufügen',
  checklistFull: (max: number) => `Höchstens ${max} Einträge.`,
  checklistCount: (done: number, total: number) => `${done} von ${total} erledigt`,
  deleteChecklistItem: (text: string) => `Eintrag „${text}“ löschen`,
  taskDetails: 'Aufgabendetails',
  closePanel: 'Details schließen',
  deleteTask: 'Aufgabe löschen',
  taskDeleted: (title: string) => `Aufgabe „${title}“ gelöscht.`,
  undo: 'Rückgängig',
```

- [ ] **Schritt 4:** `npm run check` – 0 Fehler; `cd ../backend; uv run pytest tests/test_palette.py -q` grün.

### Aufgabe 6: Aufgaben-Logik

**Dateien:** Neu: `frontend/src/lib/tasks.ts`, `frontend/src/lib/tasks.test.ts`

- [ ] **Schritt 1: Fehlschlagender Test** – `tasks.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import {
  applyBucketOrder,
  checklistCount,
  dueState,
  formatDate,
  formatShortDate,
  orderAfterDrop,
  orderWithTaskOnTop,
  tasksOfBucket,
  todayIso,
  toggleCompleted,
} from './tasks';
import type { Task } from './types';

function task(id: number, fields: Partial<Task> = {}): Task {
  return {
    id,
    uid: `uid-${id}`,
    plan_id: 1,
    bucket_id: 1,
    title: `T${id}`,
    notes: '',
    progress: 'not_started',
    priority: 'medium',
    start_date: null,
    due_date: null,
    sort_order: id,
    completed_at: null,
    label_ids: [],
    checklist_items: [],
    ...fields,
  };
}

describe('tasksOfBucket', () => {
  it('trennt offene und erledigte und sortiert nach Reihenfolge', () => {
    const tasks = [
      task(1, { sort_order: 2 }),
      task(2, { sort_order: 1 }),
      task(3, { progress: 'completed', sort_order: 0 }),
      task(4, { bucket_id: 2 }),
    ];
    const { open, done } = tasksOfBucket(tasks, 1);
    expect(open.map((t) => t.id)).toEqual([2, 1]);
    expect(done.map((t) => t.id)).toEqual([3]);
  });
});

describe('Reihenfolge', () => {
  it('applyBucketOrder setzt Bucket und Position, andere bleiben dieselben Objekte', () => {
    const tasks = [task(1), task(2), task(3, { bucket_id: 2 })];
    const result = applyBucketOrder(tasks, 2, [1, 3]);
    expect(result.find((t) => t.id === 1)).toMatchObject({ bucket_id: 2, sort_order: 0 });
    expect(result.find((t) => t.id === 3)).toMatchObject({ bucket_id: 2, sort_order: 1 });
    expect(result[1]).toBe(tasks[1]);
  });

  it('orderWithTaskOnTop legt die Aufgabe oben in den Ziel-Bucket', () => {
    const tasks = [
      task(1),
      task(2, { bucket_id: 2, sort_order: 0 }),
      task(3, { bucket_id: 2, sort_order: 1, progress: 'completed' }),
    ];
    expect(orderWithTaskOnTop(tasks, 2, 1)).toEqual([1, 2, 3]);
  });

  it('orderWithTaskOnTop im selben Bucket ohne Doppelung', () => {
    expect(orderWithTaskOnTop([task(1), task(2)], 1, 2)).toEqual([2, 1]);
  });

  it('orderAfterDrop hängt erledigte hinter die offenen', () => {
    expect(orderAfterDrop([5, 4], [task(9, { progress: 'completed' })])).toEqual([5, 4, 9]);
  });
});

describe('Datum', () => {
  it('todayIso nimmt die Ortszeit, nicht UTC', () => {
    expect(todayIso(new Date(2026, 0, 5, 23, 30))).toBe('2026-01-05');
  });

  it('formatiert deutsch', () => {
    expect(formatDate('2026-12-24')).toBe('24.12.2026');
    expect(formatShortDate('2026-12-24')).toBe('24.12.');
  });

  it.each([
    ['2026-12-04', 'not_started', 'overdue'],
    ['2026-12-05', 'in_progress', 'today'],
    ['2026-12-06', 'not_started', null],
    ['2026-12-04', 'completed', null],
    [null, 'not_started', null],
  ] as const)('dueState(%s, %s) = %s', (due, progress, expected) => {
    expect(dueState({ due_date: due, progress }, '2026-12-05')).toBe(expected);
  });
});

describe('Kleinkram', () => {
  it('zählt die Checkliste', () => {
    const t = task(1, {
      checklist_items: [
        { id: 1, text: 'a', done: true },
        { id: 2, text: 'b', done: false },
      ],
    });
    expect(checklistCount(t)).toEqual({ done: 1, total: 2 });
  });

  it('schaltet erledigt um', () => {
    expect(toggleCompleted('in_progress')).toBe('completed');
    expect(toggleCompleted('completed')).toBe('not_started');
  });
});
```

- [ ] **Schritt 2:** `npm test` – erwartet: Modul `./tasks` fehlt.

- [ ] **Schritt 3: Umsetzung** – `frontend/src/lib/tasks.ts`:

```ts
// Reine Logik rund um Aufgaben – ohne Oberfläche, gut testbar.
import type { Priority, Progress, Task } from './types';

export const PROGRESS_ORDER: readonly Progress[] = ['not_started', 'in_progress', 'completed'];
export const PRIORITY_ORDER: readonly Priority[] = ['urgent', 'important', 'medium', 'low'];

const byOrder = (a: Task, b: Task) => a.sort_order - b.sort_order || a.id - b.id;

/** Aufgaben eines Buckets: offene (ziehbar) und erledigte (eingeklappt), je sortiert. */
export function tasksOfBucket(tasks: Task[], bucketId: number): { open: Task[]; done: Task[] } {
  const inBucket = tasks.filter((t) => t.bucket_id === bucketId).sort(byOrder);
  return {
    open: inBucket.filter((t) => t.progress !== 'completed'),
    done: inBucket.filter((t) => t.progress === 'completed'),
  };
}

/** Vorwegnahme von PUT /buckets/{id}/task-order (optimistische Aktualisierung). */
export function applyBucketOrder(tasks: Task[], bucketId: number, ids: number[]): Task[] {
  const position = new Map(ids.map((id, index) => [id, index]));
  return tasks.map((t) => {
    const index = position.get(t.id);
    return index === undefined ? t : { ...t, bucket_id: bucketId, sort_order: index };
  });
}

/** Neue Reihenfolge des Ziel-Buckets, wenn eine Aufgabe oben hineinwandert (Panel). */
export function orderWithTaskOnTop(tasks: Task[], bucketId: number, taskId: number): number[] {
  const { open, done } = tasksOfBucket(tasks, bucketId);
  return [taskId, ...[...open, ...done].map((t) => t.id).filter((id) => id !== taskId)];
}

/** Reihenfolge nach Drag & Drop: neue Folge der offenen, die erledigten dahinter. */
export function orderAfterDrop(openIds: number[], done: Task[]): number[] {
  return [...openIds, ...done.map((t) => t.id).filter((id) => !openIds.includes(id))];
}

/** Heute als JJJJ-MM-TT in Ortszeit (toISOString wäre UTC und kippt nachts). */
export function todayIso(now = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

export type DueState = 'overdue' | 'today' | null;

/** ISO-Daten lassen sich als Text vergleichen. Erledigte sind nie überfällig. */
export function dueState(task: Pick<Task, 'due_date' | 'progress'>, today: string): DueState {
  if (!task.due_date || task.progress === 'completed') return null;
  if (task.due_date < today) return 'overdue';
  return task.due_date === today ? 'today' : null;
}

/** „2026-12-24“ → „24.12.2026“ */
export function formatDate(iso: string): string {
  const [year, month, day] = iso.split('-');
  return `${day}.${month}.${year}`;
}

/** „2026-12-24“ → „24.12.“ (Karte) */
export function formatShortDate(iso: string): string {
  const [, month, day] = iso.split('-');
  return `${day}.${month}.`;
}

export function checklistCount(task: Pick<Task, 'checklist_items'>): { done: number; total: number } {
  return {
    done: task.checklist_items.filter((item) => item.done).length,
    total: task.checklist_items.length,
  };
}

/** Kreis auf der Karte: erledigt ↔ nicht begonnen. */
export function toggleCompleted(progress: Progress): Progress {
  return progress === 'completed' ? 'not_started' : 'completed';
}
```

- [ ] **Schritt 4:** `npm test` grün.

### Aufgabe 7: Verzögertes Löschen

**Dateien:** Neu: `frontend/src/lib/delayed.ts`, `frontend/src/lib/delayed.test.ts`

- [ ] **Schritt 1: Fehlschlagender Test** – `delayed.test.ts`:

```ts
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { DelayedAction } from './delayed';

describe('DelayedAction', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('führt erst nach der Wartezeit aus', () => {
    const run = vi.fn();
    const action = new DelayedAction(5000);
    action.schedule(run);
    vi.advanceTimersByTime(4999);
    expect(run).not.toHaveBeenCalled();
    expect(action.waiting).toBe(true);
    vi.advanceTimersByTime(1);
    expect(run).toHaveBeenCalledOnce();
    expect(action.waiting).toBe(false);
  });

  it('cancel verhindert die Ausführung', () => {
    const run = vi.fn();
    const action = new DelayedAction(5000);
    action.schedule(run);
    action.cancel();
    vi.advanceTimersByTime(5000);
    expect(run).not.toHaveBeenCalled();
  });

  it('eine neue Aktion führt die wartende sofort aus', () => {
    const first = vi.fn();
    const second = vi.fn();
    const action = new DelayedAction(5000);
    action.schedule(first);
    action.schedule(second);
    expect(first).toHaveBeenCalledOnce();
    expect(second).not.toHaveBeenCalled();
    vi.advanceTimersByTime(5000);
    expect(second).toHaveBeenCalledOnce();
    expect(first).toHaveBeenCalledOnce();
  });

  it('flush führt sofort und nur einmal aus', () => {
    const run = vi.fn();
    const action = new DelayedAction(5000);
    action.schedule(run);
    action.flush();
    action.flush();
    vi.advanceTimersByTime(5000);
    expect(run).toHaveBeenCalledOnce();
  });
});
```

- [ ] **Schritt 2:** `npm test` – erwartet: Modul fehlt.

- [ ] **Schritt 3: Umsetzung** – `delayed.ts`:

```ts
/** Aktion, die erst nach einer Wartezeit läuft und bis dahin abgebrochen werden kann
 *  (Aufgabe löschen mit „Rückgängig“). Es wartet höchstens eine: Eine neue führt die
 *  wartende sofort aus. */
export class DelayedAction {
  private readonly ms: number;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private pending: (() => void) | null = null;

  constructor(ms: number) {
    this.ms = ms;
  }

  get waiting(): boolean {
    return this.pending !== null;
  }

  schedule(run: () => void): void {
    this.flush();
    this.pending = run;
    this.timer = setTimeout(() => this.flush(), this.ms);
  }

  /** Wartende Aktion sofort ausführen. */
  flush(): void {
    const run = this.pending;
    this.clear();
    run?.();
  }

  cancel(): void {
    this.clear();
  }

  private clear(): void {
    if (this.timer !== null) clearTimeout(this.timer);
    this.timer = null;
    this.pending = null;
  }
}
```

- [ ] **Schritt 4:** `npm test` grün.

### Aufgabe 8: API-Funktionen

**Dateien:** Neu: `frontend/src/lib/api/tasks.ts`, `frontend/src/lib/api/tasks.test.ts`

- [ ] **Schritt 1: Fehlschlagender Test** – `tasks.test.ts`:

```ts
import { afterEach, describe, expect, it, vi } from 'vitest';
import * as api from './tasks';

describe('API für Aufgaben', () => {
  afterEach(() => vi.unstubAllGlobals());

  it.each([
    ['listTasks', () => api.listTasks(3), 'GET', '/api/plans/3/tasks', undefined],
    ['createTask', () => api.createTask(5, 'A'), 'POST', '/api/buckets/5/tasks', { title: 'A' }],
    [
      'updateTask',
      () => api.updateTask(7, { due_date: null }),
      'PATCH',
      '/api/tasks/7',
      { due_date: null },
    ],
    ['deleteTask', () => api.deleteTask(7), 'DELETE', '/api/tasks/7', undefined],
    [
      'orderBucket',
      () => api.orderBucket(5, [2, 1]),
      'PUT',
      '/api/buckets/5/task-order',
      { ids: [2, 1] },
    ],
    [
      'addChecklistItem',
      () => api.addChecklistItem(7, 'X'),
      'POST',
      '/api/tasks/7/checklist',
      { text: 'X' },
    ],
    [
      'updateChecklistItem',
      () => api.updateChecklistItem(9, { done: true }),
      'PATCH',
      '/api/checklist/9',
      { done: true },
    ],
    ['deleteChecklistItem', () => api.deleteChecklistItem(9), 'DELETE', '/api/checklist/9', undefined],
  ] as const)('%s', async (_name, call, method, url, body) => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{}', { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    await call();
    const [calledUrl, init] = fetchMock.mock.calls[0];
    expect(calledUrl).toBe(url);
    expect(init.method).toBe(method);
    expect(init.body === undefined ? undefined : JSON.parse(init.body)).toEqual(body);
    expect(init.headers['X-MeineAufgaben']).toBe('1');
  });
});
```

- [ ] **Schritt 2:** `npm test` – erwartet: Modul fehlt.

- [ ] **Schritt 3: Umsetzung** – `frontend/src/lib/api/tasks.ts`:

```ts
// API für Aufgaben und Checklisten.
import type { ChecklistChanges, Task, TaskChanges } from '../types';
import { request } from './client';

export const listTasks = (planId: number): Promise<Task[]> =>
  request('GET', `/plans/${planId}/tasks`);
export const createTask = (bucketId: number, title: string): Promise<Task> =>
  request('POST', `/buckets/${bucketId}/tasks`, { title });
export const updateTask = (id: number, changes: TaskChanges): Promise<Task> =>
  request('PATCH', `/tasks/${id}`, changes);
export const deleteTask = (id: number): Promise<void> => request('DELETE', `/tasks/${id}`);
/** ids: vollständige neue Reihenfolge des Buckets, auch Aufgaben aus anderen Buckets. */
export const orderBucket = (bucketId: number, ids: number[]): Promise<Task[]> =>
  request('PUT', `/buckets/${bucketId}/task-order`, { ids });

export const addChecklistItem = (taskId: number, text: string): Promise<Task> =>
  request('POST', `/tasks/${taskId}/checklist`, { text });
export const updateChecklistItem = (id: number, changes: ChecklistChanges): Promise<Task> =>
  request('PATCH', `/checklist/${id}`, changes);
export const deleteChecklistItem = (id: number): Promise<Task> =>
  request('DELETE', `/checklist/${id}`);
```

- [ ] **Schritt 4:** `npm test` grün, `npm run check` 0/0.

---

## Chunk 3: Oberfläche

Komponenten haben keine eigenen Unit-Tests (Logik liegt in `lib/`, siehe Plan 2). Die
Bedienung wird in Aufgabe 13 im Browser abgenommen. `npm run check` muss nach jeder Aufgabe
0 Fehler und 0 Warnungen melden.

### Aufgabe 9: svelte-dnd-action installieren

- [ ] **Schritt 1:** `cd frontend; npm install svelte-dnd-action@^0.9.81` (Nutzer hat die
  Bibliothek gewählt; Lockfile wird mit eingecheckt). Danach `npm audit` – keine Befunde
  erwartet; sonst dem Nutzer vorlegen.
- [ ] **Schritt 2:** `frontend/src/dnd.d.ts` – Svelte-5-Ereignisattribute der Bibliothek
  für TypeScript bekannt machen:

```ts
// svelte-dnd-action meldet „consider“ und „finalize“ als eigene DOM-Ereignisse. In Svelte 5
// heißen die Attribute onconsider/onfinalize – hier für svelte-check deklariert.
import type { DndEvent, Item } from 'svelte-dnd-action';

declare module 'svelte/elements' {
  interface HTMLAttributes<T extends EventTarget> {
    onconsider?: (event: CustomEvent<DndEvent<Item>> & { target: EventTarget & T }) => void;
    onfinalize?: (event: CustomEvent<DndEvent<Item>> & { target: EventTarget & T }) => void;
  }
}

export {};
```

  Meldet `svelte-check` doppelte Deklarationen (weil das Paket sie inzwischen selbst
  mitbringt), die Datei wieder entfernen.
- [ ] **Schritt 3:** `npm run check` 0/0.

### Aufgabe 10: Karte, Bucket-Spalte, Board

**Dateien:** Neu: `frontend/src/components/TaskCard.svelte`,
`frontend/src/components/BucketColumn.svelte`; Ersetzen: `frontend/src/components/Board.svelte`

`frontend/src/components/TaskCard.svelte`:

```svelte
<script lang="ts">
  // Karte im Board. Der Kreis hakt ab, der Titel öffnet die Details.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { checklistCount, dueState, formatDate, formatShortDate } from '../lib/tasks';
  import type { Label, Task } from '../lib/types';

  interface Props {
    task: Task;
    labels: Label[];
    today: string;
    ontoggle: () => void;
    onopen: () => void;
  }
  let { task, labels, today, ontoggle, onopen }: Props = $props();

  const done = $derived(task.progress === 'completed');
  const taskLabels = $derived(labels.filter((label) => task.label_ids.includes(label.id)));
  const due = $derived(dueState(task, today));
  const checklist = $derived(checklistCount(task));
  const dueText = $derived(
    !task.due_date
      ? ''
      : due === 'overdue'
        ? L.overdue(formatDate(task.due_date))
        : due === 'today'
          ? L.dueToday
          : L.dueOn(formatDate(task.due_date)),
  );
  const priorityIcon = { urgent: '‼', important: '!', medium: '', low: '↓' } as const;
</script>

<article class="card" class:done>
  {#if taskLabels.length}
    <ul class="labels">
      {#each taskLabels as label (label.id)}
        <li style:--label={colorCss(label.color)}>{label.name}</li>
      {/each}
    </ul>
  {/if}
  <div class="row">
    <button
      class="check"
      aria-pressed={done}
      aria-label={done ? L.markOpen(task.title) : L.markDone(task.title)}
      title={done ? L.markOpen(task.title) : L.markDone(task.title)}
      onclick={ontoggle}
    >
      <span aria-hidden="true">{done ? '✓' : ''}</span>
    </button>
    <button class="title" onclick={onopen}>{task.title}</button>
  </div>
  {#if priorityIcon[task.priority] || task.progress === 'in_progress' || task.due_date || checklist.total}
    <div class="meta">
      {#if priorityIcon[task.priority]}
        <span
          class="priority {task.priority}"
          role="img"
          aria-label={L.priorityLabels[task.priority]}
          title={L.priorityLabels[task.priority]}>{priorityIcon[task.priority]}</span
        >
      {/if}
      {#if task.progress === 'in_progress'}
        <span role="img" aria-label={L.progressLabels.in_progress} title={L.progressLabels.in_progress}
          >◐</span
        >
      {/if}
      {#if task.due_date}
        <span class="due {due ?? ''}" title={dueText}>
          <span class="sr-only">{dueText}</span><span aria-hidden="true"
            >{formatShortDate(task.due_date)}</span
          >
        </span>
      {/if}
      {#if checklist.total}
        <span title={L.checklistCount(checklist.done, checklist.total)}>
          <span class="sr-only">{L.checklistCount(checklist.done, checklist.total)}</span><span
            aria-hidden="true">☑ {checklist.done}/{checklist.total}</span
          >
        </span>
      {/if}
    </div>
  {/if}
</article>

<style>
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.5rem 0.6rem;
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
  }
  .labels { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0.25rem; }
  .labels li {
    font-size: 0.75rem;
    padding: 0.05rem 0.4rem;
    border-radius: 4px;
    border-left: 3px solid var(--label);
    background: color-mix(in srgb, var(--label) 18%, transparent);
  }
  .row { display: flex; align-items: flex-start; gap: 0.45rem; }
  .check {
    flex: 0 0 auto;
    width: 1.1rem;
    height: 1.1rem;
    margin-top: 0.15rem;
    padding: 0;
    border-radius: 50%;
    border: 1.5px solid var(--muted);
    background: transparent;
    font-size: 0.7rem;
    line-height: 1;
    display: grid;
    place-items: center;
  }
  .check:hover { border-color: var(--accent); }
  .done .check { background: var(--accent); border-color: var(--accent); color: var(--panel); }
  .title {
    flex: 1;
    min-width: 0;
    padding: 0;
    border: none;
    background: none;
    text-align: left;
    overflow-wrap: anywhere;
  }
  .done .title { color: var(--muted); text-decoration: line-through; }
  .meta { display: flex; flex-wrap: wrap; gap: 0.6rem; font-size: 0.8rem; color: var(--muted); }
  .priority.urgent { color: var(--danger); font-weight: 700; }
  .priority.important { color: var(--warning); font-weight: 700; }
  .due.overdue { color: var(--danger); font-weight: 600; }
  .due.today { color: var(--warning); font-weight: 600; }
</style>
```

Hinweis: `.sr-only` kommt in Aufgabe 12 global nach `app.css`.

`frontend/src/components/BucketColumn.svelte`:

```svelte
<script lang="ts">
  // Ein Bucket: Kopf mit Menü, neue Aufgabe, offene Aufgaben (Drag & Drop) und darunter die
  // erledigten, eingeklappt.
  import { dndzone, TRIGGERS, type DndEvent, type Item } from 'svelte-dnd-action';
  import { flip } from 'svelte/animate';
  import { L } from '../lib/labels.de';
  import { NAME_MAX, TITLE_MAX } from '../lib/limits';
  import { orderAfterDrop, tasksOfBucket } from '../lib/tasks';
  import type { Bucket, Label, Task } from '../lib/types';
  import InlineEdit from './InlineEdit.svelte';
  import Menu from './Menu.svelte';
  import TaskCard from './TaskCard.svelte';

  interface Props {
    bucket: Bucket;
    first: boolean;
    last: boolean;
    tasks: Task[];
    labels: Label[];
    today: string;
    onrename: (name: string) => void;
    onmove: (direction: -1 | 1) => void;
    ondelete: () => void;
    onaddtask: (title: string) => void;
    onreorder: (ids: number[]) => void;
    ontoggle: (task: Task) => void;
    onopen: (task: Task) => void;
  }
  let {
    bucket, first, last, tasks, labels, today,
    onrename, onmove, ondelete, onaddtask, onreorder, ontoggle, onopen,
  }: Props = $props();

  const groups = $derived(tasksOfBucket(tasks, bucket.id));
  // Während des Ziehens führt svelte-dnd-action die Liste; jede neue Liste aus App
  // (Server-Stand) überschreibt sie wieder (beschreibbares $derived, Svelte ≥ 5.25).
  let items = $derived(groups.open);

  let renaming = $state(false);
  let adding = $state(false);
  let showDone = $state(false);

  const flipDurationMs =
    typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
      ? 0
      : 150;

  function consider(e: CustomEvent<DndEvent<Item>>) {
    items = e.detail.items as Task[];
  }

  function finalize(e: CustomEvent<DndEvent<Item>>) {
    items = e.detail.items as Task[];
    // Beim Ziehen zwischen Buckets melden beide Zonen „finalize“ – speichern nur im Ziel.
    if (e.detail.info.trigger === TRIGGERS.DROPPED_INTO_ZONE) {
      onreorder(orderAfterDrop(items.map((t) => t.id), groups.done));
    }
  }
</script>

<section class="bucket" aria-label={bucket.name}>
  <header>
    {#if renaming}
      <InlineEdit
        value={bucket.name}
        label={L.bucketName}
        maxlength={NAME_MAX}
        onsave={(name) => {
          renaming = false;
          onrename(name);
        }}
        oncancel={() => (renaming = false)}
      />
    {:else}
      <h2>{bucket.name}</h2>
      <Menu label={L.bucketMenu(bucket.name)} align="right" plain>
        {#snippet button()}<span aria-hidden="true">⋯</span>{/snippet}
        {#snippet children(close)}
          <button role="menuitem" onclick={() => { close(); renaming = true; }}>{L.rename}</button>
          <button role="menuitem" disabled={first} onclick={() => { close(); onmove(-1); }}>
            {L.moveLeft}
          </button>
          <button role="menuitem" disabled={last} onclick={() => { close(); onmove(1); }}>
            {L.moveRight}
          </button>
          <hr />
          <button role="menuitem" class="danger" onclick={() => { close(); ondelete(); }}>
            {L.deleteBucket}
          </button>
        {/snippet}
      </Menu>
    {/if}
  </header>

  {#if adding}
    <InlineEdit
      label={L.taskTitle}
      maxlength={TITLE_MAX}
      onsave={(title) => {
        adding = false;
        onaddtask(title);
      }}
      oncancel={() => (adding = false)}
    />
  {:else}
    <button class="add" onclick={() => (adding = true)}>+ {L.addTask}</button>
  {/if}

  <div
    class="tasks"
    use:dndzone={{
      items,
      flipDurationMs,
      type: 'task',
      dropTargetStyle: { outline: '2px dashed var(--accent)', outlineOffset: '2px' },
    }}
    onconsider={consider}
    onfinalize={finalize}
  >
    {#each items as task (task.id)}
      <div animate:flip={{ duration: flipDurationMs }}>
        <TaskCard {task} {labels} {today} ontoggle={() => ontoggle(task)} onopen={() => onopen(task)} />
      </div>
    {/each}
  </div>
  {#if items.length === 0 && groups.done.length === 0}
    <p class="muted empty">{L.noTasks}</p>
  {/if}

  {#if groups.done.length}
    <button class="done-toggle" aria-expanded={showDone} onclick={() => (showDone = !showDone)}>
      <span aria-hidden="true">{showDone ? '▾' : '▸'}</span>
      {L.completedTasks(groups.done.length)}
    </button>
    {#if showDone}
      <div class="tasks">
        {#each groups.done as task (task.id)}
          <TaskCard {task} {labels} {today} ontoggle={() => ontoggle(task)} onopen={() => onopen(task)} />
        {/each}
      </div>
    {/if}
  {/if}
</section>

<style>
  .bucket {
    flex: 0 0 17rem;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    background: var(--sidebar);
    border-radius: 8px;
    padding: 0.6rem;
  }
  header { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }
  h2 { font-size: 1rem; margin: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tasks { display: flex; flex-direction: column; gap: 0.4rem; min-height: 2.5rem; border-radius: 6px; }
  .empty { font-size: 0.9rem; margin: -2.25rem 0 0; padding: 0.5rem 0; pointer-events: none; }
  .add, .done-toggle {
    align-self: flex-start;
    background: none;
    border-color: transparent;
    padding-left: 0.2rem;
  }
  .add { color: var(--accent); }
  .done-toggle { color: var(--muted); font-size: 0.9rem; }
</style>
```

Hinweis zu `.empty`: Der Hinweis „Noch keine Aufgaben.“ liegt über der leeren Zone (negativer
Abstand), damit die Zone selbst nur Karten enthält – svelte-dnd-action erwartet als Kinder
ausschließlich Einträge. `pointer-events: none` lässt Drops durch.

`frontend/src/components/Board.svelte` (vollständig ersetzen):

```svelte
<script lang="ts">
  // Buckets als Spalten mit ihren Aufgaben; ganz rechts „Bucket hinzufügen“.
  import { L } from '../lib/labels.de';
  import { NAME_MAX } from '../lib/limits';
  import type { Bucket, PlanDetail, Task } from '../lib/types';
  import BucketColumn from './BucketColumn.svelte';
  import InlineEdit from './InlineEdit.svelte';

  interface Props {
    plan: PlanDetail;
    tasks: Task[];
    today: string;
    onadd: (name: string) => void;
    onrename: (id: number, name: string) => void;
    onmove: (id: number, direction: -1 | 1) => void;
    ondelete: (bucket: Bucket) => void;
    onaddtask: (bucketId: number, title: string) => void;
    onreorder: (bucketId: number, ids: number[]) => void;
    ontoggle: (task: Task) => void;
    onopen: (task: Task) => void;
  }
  let {
    plan, tasks, today, onadd, onrename, onmove, ondelete, onaddtask, onreorder, ontoggle, onopen,
  }: Props = $props();

  let adding = $state(false);
</script>

<div class="board">
  {#each plan.buckets as bucket, index (bucket.id)}
    <BucketColumn
      {bucket}
      first={index === 0}
      last={index === plan.buckets.length - 1}
      {tasks}
      labels={plan.labels}
      {today}
      onrename={(name) => onrename(bucket.id, name)}
      onmove={(direction) => onmove(bucket.id, direction)}
      ondelete={() => ondelete(bucket)}
      onaddtask={(title) => onaddtask(bucket.id, title)}
      onreorder={(ids) => onreorder(bucket.id, ids)}
      {ontoggle}
      {onopen}
    />
  {/each}

  <div class="add-bucket">
    {#if adding}
      <InlineEdit
        label={L.bucketName}
        maxlength={NAME_MAX}
        onsave={(name) => {
          adding = false;
          onadd(name);
        }}
        oncancel={() => (adding = false)}
      />
    {:else}
      <button class="add" onclick={() => (adding = true)}>+ {L.addBucket}</button>
    {/if}
  </div>
</div>

<style>
  .board {
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: flex-start;
    gap: 1rem;
    overflow: auto;
    padding-bottom: 1rem;
  }
  .add-bucket { flex: 0 0 17rem; }
  .add { background: none; border-color: transparent; color: var(--accent); }
</style>
```

- [ ] `npm run check` 0/0 (App.svelte ruft Board noch mit alten Props auf – Fehler dort sind
  bis Aufgabe 12 erwartet; Aufgabe 10 und 11 dürfen zusammen mit 12 geprüft werden).

### Aufgabe 11: Seitenpanel, Checkliste, Rückgängig-Leiste

**Dateien:** Neu: `frontend/src/components/TaskPanel.svelte`,
`frontend/src/components/Checklist.svelte`, `frontend/src/components/UndoBar.svelte`

`frontend/src/components/Checklist.svelte`:

```svelte
<script lang="ts">
  // Checkliste einer Aufgabe: abhaken, Text ändern (beim Verlassen), löschen, hinzufügen.
  import { L } from '../lib/labels.de';
  import { MAX_CHECKLIST_ITEMS, TITLE_MAX } from '../lib/limits';
  import type { ChecklistChanges, ChecklistItem } from '../lib/types';

  interface Props {
    items: ChecklistItem[];
    onadd: (text: string) => void;
    onupdate: (id: number, changes: ChecklistChanges) => void;
    ondelete: (id: number) => void;
  }
  let { items, onadd, onupdate, ondelete }: Props = $props();

  let newText = $state('');
  const full = $derived(items.length >= MAX_CHECKLIST_ITEMS);
  const doneCount = $derived(items.filter((item) => item.done).length);

  function add(e: SubmitEvent) {
    e.preventDefault();
    const text = newText.trim();
    if (!text || full) return;
    onadd(text);
    newText = '';
  }

  function rename(item: ChecklistItem, input: HTMLInputElement) {
    const text = input.value.trim();
    if (!text) input.value = item.text; // leer = verwerfen
    else if (text !== item.text) onupdate(item.id, { text });
  }
</script>

<section aria-labelledby="checklist-title">
  <h3 id="checklist-title">
    {L.checklist}
    {#if items.length}<span class="muted">{L.checklistCount(doneCount, items.length)}</span>{/if}
  </h3>
  <ul>
    {#each items as item (item.id)}
      <li>
        <input
          type="checkbox"
          checked={item.done}
          aria-label={item.text}
          onchange={(e) => onupdate(item.id, { done: e.currentTarget.checked })}
        />
        <input
          class="text"
          class:done={item.done}
          value={item.text}
          maxlength={TITLE_MAX}
          aria-label={L.checklistItem}
          onblur={(e) => rename(item, e.currentTarget)}
          onkeydown={(e) => {
            if (e.key === 'Enter') e.currentTarget.blur();
          }}
        />
        <button
          class="remove"
          aria-label={L.deleteChecklistItem(item.text)}
          title={L.deleteChecklistItem(item.text)}
          onclick={() => ondelete(item.id)}>✕</button
        >
      </li>
    {/each}
  </ul>
  <form onsubmit={add}>
    <input
      bind:value={newText}
      maxlength={TITLE_MAX}
      placeholder={L.newChecklistItem}
      aria-label={L.newChecklistItem}
      disabled={full}
    />
    <button type="submit" disabled={full}>{L.add}</button>
  </form>
  {#if full}<p class="muted">{L.checklistFull(MAX_CHECKLIST_ITEMS)}</p>{/if}
</section>

<style>
  h3 { font-size: 0.95rem; margin: 0 0 0.4rem; display: flex; gap: 0.5rem; align-items: baseline; }
  h3 .muted { font-size: 0.85rem; font-weight: normal; }
  ul { list-style: none; margin: 0 0 0.5rem; padding: 0; display: flex; flex-direction: column; gap: 0.25rem; }
  li { display: grid; grid-template-columns: auto 1fr auto; gap: 0.4rem; align-items: center; }
  .text { border-color: transparent; background: none; }
  .text:hover, .text:focus { border-color: var(--border); }
  .text.done { color: var(--muted); text-decoration: line-through; }
  .remove { background: none; border-color: transparent; color: var(--muted); padding: 0.1rem 0.4rem; }
  form { display: grid; grid-template-columns: 1fr auto; gap: 0.4rem; }
</style>
```

`frontend/src/components/TaskPanel.svelte`:

```svelte
<script lang="ts">
  // Details einer Aufgabe rechts neben dem Board. Speichert selbst (Autospeichern): Texte
  // beim Verlassen des Feldes, Auswahl und Datum sofort. Esc und ✕ schließen.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { NOTES_MAX, TITLE_MAX } from '../lib/limits';
  import { PRIORITY_ORDER, PROGRESS_ORDER } from '../lib/tasks';
  import type {
    Bucket,
    ChecklistChanges,
    Label,
    Priority,
    Progress,
    Task,
    TaskChanges,
  } from '../lib/types';
  import Checklist from './Checklist.svelte';

  interface Props {
    task: Task;
    buckets: Bucket[];
    labels: Label[];
    onchange: (changes: TaskChanges) => void;
    onbucket: (bucketId: number) => void;
    onchecklistadd: (text: string) => void;
    onchecklistupdate: (id: number, changes: ChecklistChanges) => void;
    onchecklistdelete: (id: number) => void;
    ondelete: () => void;
    onclose: () => void;
  }
  let {
    task, buckets, labels, onchange, onbucket,
    onchecklistadd, onchecklistupdate, onchecklistdelete, ondelete, onclose,
  }: Props = $props();

  // Eingaben folgen der Aufgabe, bis man tippt; nach dem Speichern kommt der Server-Stand.
  let title = $derived(task.title);
  let notes = $derived(task.notes);

  function saveTitle() {
    const trimmed = title.trim();
    if (!trimmed) title = task.title; // leer = verwerfen
    else if (trimmed !== task.title) onchange({ title: trimmed });
  }

  function saveNotes() {
    if (notes !== task.notes) onchange({ notes });
  }

  function close() {
    // Beim Entfernen des Panels feuert blur nicht zuverlässig – offene Eingaben vorher sichern.
    saveTitle();
    saveNotes();
    onclose();
  }

  function toggleLabel(id: number) {
    const ids = task.label_ids.includes(id)
      ? task.label_ids.filter((labelId) => labelId !== id)
      : [...task.label_ids, id];
    onchange({ label_ids: ids });
  }

  function onwindowkey(e: KeyboardEvent) {
    // Esc in Menüs, Dialogen und Eingabezeilen gehört diesen, nicht dem Panel.
    if (e.key !== 'Escape' || e.defaultPrevented || document.querySelector('dialog[open]')) return;
    close();
  }
</script>

<svelte:window onkeydown={onwindowkey} />

<aside class="panel" aria-label={L.taskDetails}>
  <header>
    <input
      class="title"
      bind:value={title}
      maxlength={TITLE_MAX}
      aria-label={L.taskTitle}
      onblur={saveTitle}
      onkeydown={(e) => {
        if (e.key === 'Enter') e.currentTarget.blur();
      }}
    />
    <button class="close" aria-label={L.closePanel} title={L.closePanel} onclick={close}>✕</button>
  </header>

  <div class="fields">
    <label>
      {L.bucket}
      <select value={task.bucket_id} onchange={(e) => onbucket(Number(e.currentTarget.value))}>
        {#each buckets as bucket (bucket.id)}
          <option value={bucket.id}>{bucket.name}</option>
        {/each}
      </select>
    </label>
    <label>
      {L.progress}
      <select
        value={task.progress}
        onchange={(e) => onchange({ progress: e.currentTarget.value as Progress })}
      >
        {#each PROGRESS_ORDER as progress (progress)}
          <option value={progress}>{L.progressLabels[progress]}</option>
        {/each}
      </select>
    </label>
    <label>
      {L.priority}
      <select
        value={task.priority}
        onchange={(e) => onchange({ priority: e.currentTarget.value as Priority })}
      >
        {#each PRIORITY_ORDER as priority (priority)}
          <option value={priority}>{L.priorityLabels[priority]}</option>
        {/each}
      </select>
    </label>
    <label>
      {L.startDate}
      <input
        type="date"
        value={task.start_date ?? ''}
        max={task.due_date ?? undefined}
        onchange={(e) => onchange({ start_date: e.currentTarget.value || null })}
      />
    </label>
    <label>
      {L.dueDate}
      <input
        type="date"
        value={task.due_date ?? ''}
        min={task.start_date ?? undefined}
        onchange={(e) => onchange({ due_date: e.currentTarget.value || null })}
      />
    </label>
  </div>

  <fieldset class="labels">
    <legend>{L.labelsTitle}</legend>
    {#each labels as label (label.id)}
      <button
        type="button"
        aria-pressed={task.label_ids.includes(label.id)}
        style:--label={colorCss(label.color)}
        onclick={() => toggleLabel(label.id)}>{label.name}</button
      >
    {:else}
      <p class="muted">{L.noLabelsHint}</p>
    {/each}
  </fieldset>

  <label class="notes">
    {L.notes}
    <textarea bind:value={notes} maxlength={NOTES_MAX} rows="6" onblur={saveNotes}></textarea>
  </label>

  <Checklist
    items={task.checklist_items}
    onadd={onchecklistadd}
    onupdate={onchecklistupdate}
    ondelete={onchecklistdelete}
  />

  <footer>
    <button class="danger" onclick={ondelete}>{L.deleteTask}</button>
  </footer>
</aside>

<style>
  .panel {
    flex: 0 0 22rem;
    display: flex;
    flex-direction: column;
    gap: 1rem;
    padding: 1rem;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow-y: auto;
  }
  header { display: flex; gap: 0.5rem; align-items: center; }
  .title { flex: 1; font-size: 1.1rem; font-weight: 600; }
  .close { background: none; border-color: transparent; }
  .fields { display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem; }
  label { display: flex; flex-direction: column; gap: 0.25rem; font-size: 0.85rem; color: var(--muted); }
  label > :global(select), label > :global(input), textarea { color: var(--text); font-size: 0.95rem; }
  .labels { border: none; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: 0.35rem; }
  .labels legend { font-size: 0.85rem; color: var(--muted); margin-bottom: 0.3rem; padding: 0; }
  .labels button {
    font-size: 0.85rem;
    padding: 0.15rem 0.55rem;
    border-left: 3px solid var(--label);
  }
  .labels button[aria-pressed='true'] {
    background: color-mix(in srgb, var(--label) 22%, var(--panel));
    font-weight: 600;
  }
  .notes textarea { resize: vertical; }
  footer { margin-top: auto; }
</style>
```

`frontend/src/components/UndoBar.svelte`:

```svelte
<script lang="ts">
  // Hinweis unten mit „Rückgängig“ – App blendet ihn nach Ablauf der Frist aus.
  import { L } from '../lib/labels.de';

  interface Props {
    message: string;
    onundo: () => void;
  }
  let { message, onundo }: Props = $props();
</script>

<div class="undo" role="status">
  <span>{message}</span>
  <button onclick={onundo}>{L.undo}</button>
</div>

<style>
  .undo {
    position: fixed;
    bottom: 1.25rem;
    left: 50%;
    translate: -50% 0;
    z-index: 30;
    display: flex;
    align-items: center;
    gap: 1rem;
    padding: 0.6rem 0.9rem;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    box-shadow: 0 4px 16px rgb(0 0 0 / 0.25);
  }
</style>
```

### Aufgabe 12: App zusammensetzen

**Dateien:** Ersetzen: `frontend/src/App.svelte`; Ändern: `frontend/src/app.css`

- [ ] **Schritt 1:** An `app.css` anhängen:

```css
/* Nur für Bildschirmleser sichtbar (z. B. ausgeschriebene Fälligkeit auf der Karte). */
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
  border: 0;
}
```

- [ ] **Schritt 2:** `frontend/src/App.svelte` (vollständig):

```svelte
<script lang="ts">
  // Hülle: lädt Pläne und Aufgaben, hält den geöffneten Plan und führt Änderungen über die
  // API aus. Pläne/Buckets: nach jeder Änderung neu laden. Aufgaben: die Server-Antwort
  // ersetzt die geänderte Aufgabe; Drag & Drop und Abhaken wirken sofort (optimistisch),
  // bei Fehler werden die Aufgaben neu geladen.
  import { onMount } from 'svelte';
  import Board from './components/Board.svelte';
  import ConfirmDialog from './components/ConfirmDialog.svelte';
  import LabelDialog from './components/LabelDialog.svelte';
  import PlanHeader from './components/PlanHeader.svelte';
  import Sidebar from './components/Sidebar.svelte';
  import TaskPanel from './components/TaskPanel.svelte';
  import UndoBar from './components/UndoBar.svelte';
  import { ApiError, getInfo } from './lib/api/client';
  import * as api from './lib/api/plans';
  import * as taskApi from './lib/api/tasks';
  import { DelayedAction } from './lib/delayed';
  import { L } from './lib/labels.de';
  import { moveBucket, pickStartPlan } from './lib/plans';
  import { applyBucketOrder, orderWithTaskOnTop, todayIso, toggleCompleted } from './lib/tasks';
  import type {
    Bucket,
    ChecklistChanges,
    Label,
    PlanChanges,
    PlanDetail,
    PlanSummary,
    Task,
    TaskChanges,
  } from './lib/types';

  interface Confirmation {
    message: string;
    label: string;
    run: () => Promise<void>;
  }

  const UNDO_MS = 5000;

  let version = $state<string | null>(null);
  let plans = $state<PlanSummary[]>([]);
  let plan = $state<PlanDetail | null>(null);
  let tasks = $state<Task[]>([]);
  let error = $state<string | null>(null);
  let showLabels = $state(false);
  let confirmation = $state<Confirmation | null>(null);
  let today = $state(todayIso());

  let openTaskId = $state<number | null>(null);
  // Erhöht sich, wenn eine Änderung scheitert: Das Panel wird neu aufgebaut und zeigt wieder
  // den Server-Stand statt der abgelehnten Eingabe.
  let panelKey = $state(0);
  const openTask = $derived(tasks.find((t) => t.id === openTaskId) ?? null);

  // Löschen mit Rückgängig: Die Aufgabe ist sofort ausgeblendet, gelöscht wird erst nach UNDO_MS.
  const deletion = new DelayedAction(UNDO_MS);
  let hiddenTaskId = $state<number | null>(null);
  let undoMessage = $state<string | null>(null);
  const visibleTasks = $derived(tasks.filter((t) => t.id !== hiddenTaskId));

  async function attempt(action: () => Promise<void>) {
    error = null;
    try {
      await action();
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
    }
  }

  async function refreshPlans() {
    plans = await api.listPlans();
  }

  async function openPlan(id: number | null) {
    deletion.flush(); // ein wartendes Löschen gehört zum bisherigen Plan
    openTaskId = null;
    plan = id === null ? null : await api.getPlan(id);
    tasks = id === null ? [] : await taskApi.listTasks(id);
    await api.setCurrentPlan(id);
  }

  async function reloadPlan() {
    if (plan) plan = await api.getPlan(plan.id);
  }

  async function reloadTasks() {
    if (plan) tasks = await taskApi.listTasks(plan.id);
  }

  onMount(() => {
    attempt(async () => {
      const [info, list, current] = await Promise.all([
        getInfo(),
        api.listPlans(),
        api.getCurrentPlan(),
      ]);
      version = info.version;
      plans = list;
      await openPlan(pickStartPlan(list, current.plan_id));
    });
    // Über Mitternacht: „überfällig“ und „heute fällig“ aktuell halten.
    const timer = setInterval(() => (today = todayIso()), 60_000);
    return () => clearInterval(timer);
  });

  // --- Pläne ---------------------------------------------------------------------------

  const createPlan = (name: string) =>
    attempt(async () => {
      const created = await api.createPlan({ name });
      await refreshPlans();
      await openPlan(created.id);
    });

  const changePlan = (changes: PlanChanges) =>
    attempt(async () => {
      if (!plan) return;
      plan = await api.updatePlan(plan.id, changes);
      await refreshPlans();
    });

  function askDeletePlan() {
    if (!plan) return;
    const { id, name } = plan;
    confirmation = {
      message: L.confirmDeletePlan(name),
      label: L.deletePlan,
      run: async () => {
        deletion.flush();
        await api.deletePlan(id);
        await refreshPlans();
        await openPlan(pickStartPlan(plans, null));
      },
    };
  }

  // --- Buckets -------------------------------------------------------------------------

  const addBucket = (name: string) =>
    attempt(async () => {
      if (!plan) return;
      await api.createBucket(plan.id, name);
      await reloadPlan();
    });

  const renameBucket = (id: number, name: string) =>
    attempt(async () => {
      await api.renameBucket(id, name);
      await reloadPlan();
    });

  const shiftBucket = (id: number, direction: -1 | 1) =>
    attempt(async () => {
      if (!plan) return;
      const ids = moveBucket(plan.buckets, id, direction);
      if (!ids) return;
      await api.reorderBuckets(plan.id, ids);
      await reloadPlan();
    });

  function askDeleteBucket(bucket: Bucket) {
    confirmation = {
      message: L.confirmDeleteBucket(bucket.name),
      label: L.deleteBucket,
      run: async () => {
        await api.deleteBucket(bucket.id);
        if (openTask?.bucket_id === bucket.id) openTaskId = null;
        await reloadPlan();
        await reloadTasks();
      },
    };
  }

  // --- Bezeichnungen -------------------------------------------------------------------

  function askDeleteLabel(label: Label) {
    confirmation = {
      message: L.confirmDeleteLabel(label.name),
      label: L.delete,
      run: async () => {
        await api.deleteLabel(label.id);
        await reloadPlan();
        await reloadTasks(); // die Bezeichnung verschwindet auch von den Aufgaben
      },
    };
  }

  // --- Aufgaben ------------------------------------------------------------------------

  function replaceTask(updated: Task) {
    tasks = tasks.map((t) => (t.id === updated.id ? updated : t));
  }

  /** Bei Fehler: Server-Stand neu laden, Panel zurücksetzen, Meldung zeigen. */
  async function orReload(action: () => Promise<void>) {
    try {
      await action();
    } catch (e) {
      await reloadTasks().catch(() => {});
      panelKey += 1;
      throw e;
    }
  }

  const addTask = (bucketId: number, title: string) =>
    attempt(async () => {
      const created = await taskApi.createTask(bucketId, title);
      tasks = [...tasks, created];
    });

  const changeTask = (id: number, changes: TaskChanges) =>
    attempt(() => orReload(async () => replaceTask(await taskApi.updateTask(id, changes))));

  function toggleTask(task: Task) {
    const progress = toggleCompleted(task.progress);
    replaceTask({ ...task, progress }); // sofort sichtbar
    changeTask(task.id, { progress });
  }

  const reorderBucket = (bucketId: number, ids: number[]) =>
    attempt(() =>
      orReload(async () => {
        // Eine ausgeblendete (gleich gelöschte) Aufgabe gehört für den Server noch dazu.
        const hidden = tasks.find((t) => t.id === hiddenTaskId && t.bucket_id === bucketId);
        const order = hidden && !ids.includes(hidden.id) ? [...ids, hidden.id] : ids;
        tasks = applyBucketOrder(tasks, bucketId, order); // sofort sichtbar
        await taskApi.orderBucket(bucketId, order);
      }),
    );

  const moveTaskToBucket = (task: Task, bucketId: number) =>
    reorderBucket(bucketId, orderWithTaskOnTop(tasks, bucketId, task.id));

  const checklistAdd = (taskId: number, text: string) =>
    attempt(async () => replaceTask(await taskApi.addChecklistItem(taskId, text)));
  const checklistUpdate = (itemId: number, changes: ChecklistChanges) =>
    attempt(() =>
      orReload(async () => replaceTask(await taskApi.updateChecklistItem(itemId, changes))),
    );
  const checklistDelete = (itemId: number) =>
    attempt(async () => replaceTask(await taskApi.deleteChecklistItem(itemId)));

  function deleteTask(task: Task) {
    openTaskId = null;
    deletion.schedule(() => finishDelete(task)); // führt ein noch wartendes Löschen vorher aus
    hiddenTaskId = task.id;
    undoMessage = L.taskDeleted(task.title);
  }

  function finishDelete(task: Task) {
    hiddenTaskId = null;
    undoMessage = null;
    tasks = tasks.filter((t) => t.id !== task.id);
    attempt(() => orReload(() => taskApi.deleteTask(task.id)));
  }

  function undoDelete() {
    deletion.cancel();
    hiddenTaskId = null;
    undoMessage = null;
  }

  // --- Rückfragen ----------------------------------------------------------------------

  function confirm() {
    const pending = confirmation;
    confirmation = null;
    if (pending) attempt(pending.run);
  }
</script>

<div class="layout">
  <aside class="sidebar">
    <div class="brand">{L.appName}</div>
    <Sidebar
      {plans}
      currentId={plan?.id ?? null}
      onopen={(id) => attempt(() => openPlan(id))}
      oncreate={createPlan}
    />
    <footer class="muted">{#if version}{L.version(version)}{/if}</footer>
  </aside>

  <main>
    {#if error}
      <div class="error-bar" role="alert">
        <span>{error}</span>
        <button aria-label={L.close} title={L.close} onclick={() => (error = null)}>✕</button>
      </div>
    {/if}

    {#if plan}
      <PlanHeader
        {plan}
        onrename={(name) => changePlan({ name })}
        oncolor={(color) => changePlan({ color })}
        onarchive={(archived) => changePlan({ archived })}
        ondelete={askDeletePlan}
        onlabels={() => (showLabels = true)}
      />
      <div class="workspace">
        <Board
          {plan}
          tasks={visibleTasks}
          {today}
          onadd={addBucket}
          onrename={renameBucket}
          onmove={shiftBucket}
          ondelete={askDeleteBucket}
          onaddtask={addTask}
          onreorder={reorderBucket}
          ontoggle={toggleTask}
          onopen={(task) => (openTaskId = task.id)}
        />
        {#if openTask}
          {#key `${openTask.id}-${panelKey}`}
            <TaskPanel
              task={openTask}
              buckets={plan.buckets}
              labels={plan.labels}
              onchange={(changes) => openTask && changeTask(openTask.id, changes)}
              onbucket={(bucketId) => openTask && moveTaskToBucket(openTask, bucketId)}
              onchecklistadd={(text) => openTask && checklistAdd(openTask.id, text)}
              onchecklistupdate={checklistUpdate}
              onchecklistdelete={checklistDelete}
              ondelete={() => openTask && deleteTask(openTask)}
              onclose={() => (openTaskId = null)}
            />
          {/key}
        {/if}
      </div>
    {:else}
      <p class="muted">{L.noPlanSelected}</p>
    {/if}
  </main>
</div>

{#if showLabels && plan}
  <LabelDialog
    labels={plan.labels}
    oncreate={(name, color) =>
      attempt(async () => {
        if (!plan) return;
        await api.createLabel(plan.id, name, color);
        await reloadPlan();
      })}
    onupdate={(id, changes) =>
      attempt(async () => {
        await api.updateLabel(id, changes);
        await reloadPlan();
      })}
    ondelete={askDeleteLabel}
    onclose={() => (showLabels = false)}
  />
{/if}

{#if confirmation}
  <ConfirmDialog
    message={confirmation.message}
    confirmLabel={confirmation.label}
    onconfirm={confirm}
    oncancel={() => (confirmation = null)}
  />
{/if}

{#if undoMessage}
  <UndoBar message={undoMessage} onundo={undoDelete} />
{/if}

<style>
  .layout { display: grid; grid-template-columns: 240px 1fr; height: 100%; }
  .sidebar {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    padding: 1rem;
    background: var(--sidebar);
    border-right: 1px solid var(--border);
    overflow-y: auto;
  }
  .brand { font-size: 1.2rem; font-weight: 600; }
  footer { margin-top: auto; font-size: 0.8rem; }
  main {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    padding: 1rem 1.5rem;
    overflow: hidden;
    min-width: 0;
  }
  .workspace { flex: 1; min-height: 0; display: flex; gap: 1rem; }
  .error-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.5rem 0.75rem;
    border: 1px solid var(--danger);
    border-radius: 6px;
    color: var(--danger);
  }
  .error-bar button { background: none; border: none; color: inherit; }
</style>
```

Hinweis zum `{#key}`: Der Schlüssel wechselt nur beim Öffnen einer anderen Aufgabe und nach
einem Fehler – nicht bei jedem erfolgreichen Speichern, sonst ginge beim Tabben durch die
Felder der Fokus verloren.

- [ ] **Schritt 3:** `npm test`, `npm run check` (0 Fehler, 0 Warnungen), `npm run build`.
  a11y-Warnungen von svelte-check beheben, nicht unterdrücken.

---

## Chunk 4: Abnahme

### Aufgabe 13: Ende-zu-Ende im Testordner

- [ ] Alle Prüfungen (Backend: ruff, pytest; Frontend: test, check, build) grün.
- [ ] Browserbetrieb mit `C:\Temp\meineaufgaben-test` (frischer Ordner), Vorschau öffnen:
  1. Plan mit Buckets „Zu erledigen“, „In Arbeit“, „Warten auf“; je Bucket zwei bis drei
     Aufgaben anlegen → neue Aufgabe erscheint oben
  2. Karte öffnen: Titel, Notizen (mehrzeilig), Fortschritt, Priorität, Start und Fällig,
     zwei Bezeichnungen, drei Checklisten-Einträge – nach Neuladen der Seite alles noch da;
     Karte zeigt Chips, Symbole, Datum und ☑ 1/3
  3. Fälligkeit gestern → Datum rot; heute → hervorgehoben; Start nach Fällig eintippen →
     Meldung, Panel zeigt wieder den alten Wert
  4. Drag & Drop: innerhalb eines Buckets, in einen anderen Bucket, in einen leeren Bucket;
     nach Neuladen gleiche Reihenfolge. Per Tastatur (Tab auf Karte, Leertaste, Pfeil,
     Leertaste) einmal verschieben
  5. Kreis abhaken → Karte wandert unter „Erledigt (1)“, aufklappen, wieder öffnen
  6. Bucket im Panel wechseln → Aufgabe steht oben im neuen Bucket
  7. Aufgabe löschen → verschwindet, „Rückgängig“ holt sie zurück; erneut löschen und 5 s
     warten → nach Neuladen weg. Zwei Aufgaben kurz hintereinander löschen → beide weg
  8. Bezeichnung im Planmenü löschen → verschwindet von den Karten
  9. Esc schließt das Panel; ein Esc in einer Rückfrage schließt nur die Rückfrage
  10. Hell und dunkel ansehen, Konsole ohne Fehler (auch keine CSP-Meldung durch
      svelte-dnd-action)
- [ ] Programmfenster im Testordner: Drag & Drop funktioniert auch in WebView2.
- [ ] `docs/anleitung.md` um „Aufgaben“ ergänzen (Anlegen, Karte lesen, Abhaken,
  Verschieben auch per Tastatur, Details/Autospeichern, Checkliste, Löschen mit Rückgängig).
- [ ] `ROADMAP.md`: Plan 3 mit ✓ markieren. Memory `projektstand.md` um einen Eintrag ergänzen.

## Sicherheit in diesem Plan

| Punkt (Checkliste) | Umsetzung |
|---|---|
| Neue Eingabewege | nur die bekannte lokale API mit Sitzungsgeheimnis, Pflicht-Header und strikter Origin (Plan 1); keine Dateien, keine Importe |
| XSS | Titel, Notizen und Checklisten-Texte nur als Text-Interpolation bzw. in `value` – kein `{@html}`, kein `innerHTML`. CSP bleibt unverändert |
| Massendaten | Grenzen je Feld (Titel 255, Notizen 10 000, Einträge 255), Anzahl (5000 Aufgaben je Plan, 20 Einträge je Checkliste, 50 Bezeichnungen je Aufgabe), Reihenfolge-Liste höchstens 5000 IDs |
| Fremde Objekte | Bezeichnungen und Aufgaben werden nur innerhalb desselben Plans verknüpft bzw. verschoben (`invalid_label`, `invalid_order`); Verschieben prüft Vollständigkeit und Doppelungen |
| SQL | nur ORM und Platzhalter; Sortierung fest im Code |
| Riesige Zahlen | IDs über 64 Bit → 422 `number_too_large` (Plan 2) |
| Abhängigkeit | svelte-dnd-action (MIT, keine Unterabhängigkeiten), Lockfile eingecheckt, Dependabot überwacht npm bereits; `npm audit` nach der Installation |
