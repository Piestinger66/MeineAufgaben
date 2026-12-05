# Plan 2 – Pläne, Buckets, Bezeichnungen: Umsetzungsplan

> **Für ausführende Agenten:** Mit superpowers:executing-plans Schritt für Schritt abarbeiten.
> Commits nur nach Freigabe des Nutzers; Push nur auf ausdrückliche Anfrage.

**Ziel:** In der Seitenleiste Pläne anlegen und wechseln. Jeder Plan zeigt seine Buckets als
Spalten. Pläne, Buckets und Bezeichnungen lassen sich umbenennen, einfärben, sortieren,
archivieren und löschen. Der zuletzt geöffnete Plan wird gemerkt und steht im Fenstertitel.

**Architektur:** Backend nach dem Ahnengrün-Muster `api/` (dünne Router) → `services/`
(Logik, wirft `NotFoundError`/`DomainError`) → `db/models.py`. Eingaben prüft Pydantic mit
deutschen Meldungen, Farben stammen aus einer festen Palette (Positivliste). Das Frontend lädt
nach jeder Änderung den betroffenen Plan neu: einfach und bei den Datenmengen einer Person
schnell genug. Optimistische Aktualisierung kommt erst in Plan 3, bei Drag & Drop.

**Tech-Stack:** wie Plan 1. Es kommen keine neuen Pakete dazu.

## Entscheidungen (mit dem Nutzer abgestimmt vor Umsetzung)

| Frage | Entscheidung |
|---|---|
| Neuer Plan | bekommt automatisch einen Bucket „Zu erledigen“ (wie Planner) und die Farbe Blau |
| Farbpalette | 10 feste Farben (Blau, Grün, Türkis, Lila, Pink, Rot, Orange, Gelb, Braun, Grau), je mit heller und dunkler Variante; Kontrast ≥ 3:1 zur Fläche per Test |
| Buckets sortieren | im Bucket-Menü „Nach links“/„Nach rechts“; Drag & Drop folgt mit Plan 3 |
| Archivierte Pläne | eingeklappt unten in der Seitenleiste, voll bearbeitbar, Plan-Menü bietet „Wiederherstellen“ |
| Löschen | Plan, Bucket und Bezeichnung mit Rückfrage. Automatische Sicherung vor dem Löschen kommt mit Plan 5 |
| Zuletzt geöffneter Plan | in `app_setting` (`current_plan_id`); Fenstertitel „<Plan> – MeineAufgaben“ |
| Grenzen | höchstens 50 Buckets und 50 Bezeichnungen je Plan; Namen 100, Bezeichnungen 50 Zeichen |

## API

| Methode | Pfad | Antwort |
|---|---|---|
| GET | `/api/plans` | `PlanSummary[]` – aktive zuerst, dann archivierte |
| POST | `/api/plans` | 201 `PlanDetail` |
| GET / PATCH / DELETE | `/api/plans/{id}` | `PlanDetail` / `PlanDetail` / 204 |
| POST | `/api/plans/{id}/buckets` | 201 `BucketOut` |
| PUT | `/api/plans/{id}/bucket-order` | `BucketOut[]` |
| PATCH / DELETE | `/api/buckets/{id}` | `BucketOut` / 204 |
| POST | `/api/plans/{id}/labels` | 201 `LabelOut` |
| PATCH / DELETE | `/api/labels/{id}` | `LabelOut` / 204 |
| GET / PUT | `/api/settings/current-plan` | `{ plan_id: number \| null }` |

Fehler: 404 `not_found`, 422 mit `code` (`invalid_order`, `too_many_buckets`,
`too_many_labels`, `number_too_large`) oder Pydantic-Liste mit deutschen Meldungen.

---

## Chunk 1: Backend

### Aufgabe 1: Fehler, Grenzen, Palette

**Dateien:**
- Neu: `backend/meineaufgaben/errors.py`, `backend/meineaufgaben/domain/__init__.py` (leer),
  `backend/meineaufgaben/domain/colors.py`, `backend/meineaufgaben/domain/limits.py`
- Ändern: `backend/meineaufgaben/db/models.py` (`Plan.labels` mit `order_by="Label.id"`, keine
  Schemaänderung)
- Neu: `backend/tests/test_palette.py`

- [ ] **Schritt 1: Fehlschlagender Test** – `backend/tests/test_palette.py`

```python
"""Palette und Grenzen sind im Backend und im Frontend identisch."""

import re

from meineaufgaben.config import PROJECT_ROOT
from meineaufgaben.db.models import LABEL_NAME_MAX, NAME_MAX
from meineaufgaben.domain.colors import COLORS, DEFAULT_COLOR

FRONTEND_LIB = PROJECT_ROOT / "frontend" / "src" / "lib"


def test_palette_matches_frontend():
    source = (FRONTEND_LIB / "colors.ts").read_text(encoding="utf-8")
    keys = re.search(r"COLOR_KEYS = \[(.*?)\]", source, re.S).group(1)
    assert tuple(re.findall(r"'([a-z]+)'", keys)) == COLORS


def test_default_color_is_in_palette():
    assert DEFAULT_COLOR in COLORS


def test_name_limits_match_frontend():
    source = (FRONTEND_LIB / "limits.ts").read_text(encoding="utf-8")
    assert f"NAME_MAX = {NAME_MAX};" in source
    assert f"LABEL_NAME_MAX = {LABEL_NAME_MAX};" in source


def test_contrast_surfaces_match_app_css():
    """colors.test.ts prüft den Kontrast gegen SURFACES – das muss --panel aus app.css sein.
    (Hier statt in vitest: vitest liefert CSS-Importe standardmäßig leer, auch mit ?raw.)"""
    colors = (FRONTEND_LIB / "colors.ts").read_text(encoding="utf-8")
    light, dark = re.search(
        r"SURFACES = \{ light: '(#[0-9a-f]{6})', dark: '(#[0-9a-f]{6})' \}", colors
    ).groups()
    css = (FRONTEND_LIB.parent / "app.css").read_text(encoding="utf-8")
    assert f"--panel: light-dark({light}, {dark});" in css
```

- [ ] **Schritt 2: Implementierung**

`backend/meineaufgaben/errors.py`:
```python
"""Fachliche Fehler – werden in main.py auf HTTP-Statuscodes abgebildet."""


class NotFoundError(Exception):
    def __init__(self, entity: str, entity_id: int | str) -> None:
        super().__init__(f"{entity} {entity_id} wurde nicht gefunden.")


class DomainError(Exception):
    """Fachlich unmögliche Eingabe, z. B. eine unvollständige Reihenfolge."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
```

`backend/meineaufgaben/domain/colors.py`:
```python
"""Feste Farbpalette für Pläne und Bezeichnungen (Positivliste).

Gespeichert wird nur der Schlüssel; die Farbwerte für hell und dunkel stehen im Frontend
(frontend/src/lib/colors.ts). test_palette.py hält beide Listen gleich.
"""

COLORS = (
    "blau",
    "gruen",
    "tuerkis",
    "lila",
    "pink",
    "rot",
    "orange",
    "gelb",
    "braun",
    "grau",
)
DEFAULT_COLOR = "blau"
```

`backend/meineaufgaben/domain/limits.py`:
```python
"""Obergrenzen gegen versehentliche oder bösartige Massendaten. Als Modulattribute, damit
Tests sie per monkeypatch verkleinern können."""

MAX_BUCKETS = 50
MAX_LABELS = 50
```

In `db/models.py` bei `Plan.labels` ergänzen: `order_by="Label.id"`.

Frontend-Dateien, auf die der Test schaut, anlegen:

`frontend/src/lib/limits.ts`:
```ts
// Längengrenzen – identisch mit backend/meineaufgaben/db/models.py (test_palette.py prüft das).
export const NAME_MAX = 100;
export const LABEL_NAME_MAX = 50;
```

`frontend/src/lib/colors.ts` – siehe Chunk 2, Aufgabe 6 (dort mit Tests). Für diesen Schritt
schon vollständig anlegen.

- [ ] **Schritt 3: Tests** – Run: `cd backend; uv run pytest tests/test_palette.py -q` → grün
  (nachdem `colors.ts` angelegt ist).

### Aufgabe 2: Schemas

**Dateien:** Neu: `backend/meineaufgaben/schemas.py`, `backend/tests/test_schemas.py`

- [ ] **Schritt 1: Fehlschlagende Tests** – `backend/tests/test_schemas.py`

```python
"""Eingaben werden geprüft und mit deutschen Meldungen abgelehnt."""

import pytest
from pydantic import ValidationError

from meineaufgaben.schemas import LabelCreate, PlanCreate, PlanUpdate


def message(error: ValidationError) -> str:
    return error.errors()[0]["msg"]


def test_name_is_trimmed():
    assert PlanCreate(name="  Haushalt  ").name == "Haushalt"


def test_default_color():
    assert PlanCreate(name="Haushalt").color == "blau"


@pytest.mark.parametrize("name", ["", "   "])
def test_empty_name_is_rejected(name):
    with pytest.raises(ValidationError) as info:
        PlanCreate(name=name)
    assert "darf nicht leer sein" in message(info.value)


def test_long_name_is_rejected():
    with pytest.raises(ValidationError) as info:
        PlanCreate(name="x" * 101)
    assert "höchstens 100 Zeichen" in message(info.value)


def test_unknown_color_is_rejected():
    with pytest.raises(ValidationError) as info:
        PlanCreate(name="Haushalt", color="#ff0000")
    assert "Unbekannte Farbe" in message(info.value)


def test_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        PlanCreate(name="Haushalt", sort_order=5)


def test_update_without_fields_changes_nothing():
    assert PlanUpdate().model_dump(exclude_none=True) == {}


def test_label_name_limit():
    with pytest.raises(ValidationError) as info:
        LabelCreate(name="x" * 51, color="rot")
    assert "höchstens 50 Zeichen" in message(info.value)
```

- [ ] **Schritt 2: Implementierung** – `backend/meineaufgaben/schemas.py`

```python
"""Ein- und Ausgabeformate der API.

Eingaben: unbekannte Felder werden abgelehnt (extra="forbid"), Texte getrimmt und auf Länge
geprüft – mit deutschen Meldungen, weil die Oberfläche sie direkt anzeigt.
"""

from collections.abc import Callable
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from meineaufgaben.db.models import LABEL_NAME_MAX, NAME_MAX
from meineaufgaben.domain.colors import COLORS, DEFAULT_COLOR
from meineaufgaben.domain.limits import MAX_BUCKETS


def _text(max_length: int, what: str) -> Callable[[str], str]:
    def check(value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError(f"{what} darf nicht leer sein.")
        if len(value) > max_length:
            raise ValueError(f"{what} darf höchstens {max_length} Zeichen lang sein.")
        return value

    return check


def _known_color(value: str) -> str:
    if value not in COLORS:
        raise ValueError("Unbekannte Farbe.")
    return value


Name = Annotated[str, AfterValidator(_text(NAME_MAX, "Der Name"))]
LabelName = Annotated[str, AfterValidator(_text(LABEL_NAME_MAX, "Die Bezeichnung"))]
Color = Annotated[str, AfterValidator(_known_color)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Eingaben ----------------------------------------------------------------------------


class PlanCreate(Input):
    name: Name
    color: Color = DEFAULT_COLOR


class PlanUpdate(Input):
    """Nur gesetzte Felder werden geändert (None = unverändert)."""

    name: Name | None = None
    color: Color | None = None
    archived: bool | None = None


class BucketCreate(Input):
    name: Name


class BucketUpdate(Input):
    name: Name


class BucketOrder(Input):
    ids: list[int] = Field(max_length=MAX_BUCKETS)


class LabelCreate(Input):
    name: LabelName
    color: Color


class LabelUpdate(Input):
    name: LabelName | None = None
    color: Color | None = None


class CurrentPlan(Input):
    plan_id: int | None


# --- Ausgaben ----------------------------------------------------------------------------


class BucketOut(Output):
    id: int
    name: str
    sort_order: int


class LabelOut(Output):
    id: int
    name: str
    color: str


class PlanSummary(Output):
    id: int
    name: str
    color: str
    archived: bool


class PlanDetail(PlanSummary):
    buckets: list[BucketOut]
    labels: list[LabelOut]
```

- [ ] **Schritt 3: Tests** – Run: `uv run pytest tests/test_schemas.py -q` → grün.

### Aufgabe 3: Services

**Dateien:** Neu: `backend/meineaufgaben/services/__init__.py` (leer),
`services/plans.py`, `services/buckets.py`, `services/labels.py`, `services/settings.py`.
Getestet wird über die API (Aufgabe 4). Die Services enthalten keine HTTP-Details.

`backend/meineaufgaben/services/plans.py`:
```python
"""Pläne anlegen, lesen, ändern, löschen."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from meineaufgaben.db.models import Bucket, Plan
from meineaufgaben.errors import NotFoundError
from meineaufgaben.schemas import PlanCreate, PlanUpdate

DEFAULT_BUCKET_NAME = "Zu erledigen"


def list_plans(session: Session) -> list[Plan]:
    """Aktive Pläne zuerst, dann archivierte – jeweils in Anlage-Reihenfolge."""
    return list(session.scalars(select(Plan).order_by(Plan.archived, Plan.sort_order, Plan.id)))


def get_plan(session: Session, plan_id: int) -> Plan:
    plan = session.get(Plan, plan_id)
    if plan is None:
        raise NotFoundError("Plan", plan_id)
    return plan


def create_plan(session: Session, data: PlanCreate) -> Plan:
    last = session.scalar(select(func.max(Plan.sort_order)))
    plan = Plan(name=data.name, color=data.color, sort_order=(last or 0) + 1)
    # Wie im Planner: Ein neuer Plan ist sofort benutzbar.
    plan.buckets.append(Bucket(name=DEFAULT_BUCKET_NAME, sort_order=0))
    session.add(plan)
    session.commit()
    return plan


def update_plan(session: Session, plan_id: int, data: PlanUpdate) -> Plan:
    plan = get_plan(session, plan_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(plan, field, value)
    session.commit()
    return plan


def delete_plan(session: Session, plan_id: int) -> None:
    """Löscht den Plan samt Buckets, Bezeichnungen und Aufgaben (ON DELETE CASCADE)."""
    session.delete(get_plan(session, plan_id))
    session.commit()
```

`backend/meineaufgaben/services/buckets.py`:
```python
"""Buckets: die Spalten eines Plans."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from meineaufgaben.db.models import Bucket
from meineaufgaben.domain import limits
from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import BucketCreate, BucketUpdate
from meineaufgaben.services.plans import get_plan


def get_bucket(session: Session, bucket_id: int) -> Bucket:
    bucket = session.get(Bucket, bucket_id)
    if bucket is None:
        raise NotFoundError("Bucket", bucket_id)
    return bucket


def create_bucket(session: Session, plan_id: int, data: BucketCreate) -> Bucket:
    """Neuer Bucket ganz rechts."""
    plan = get_plan(session, plan_id)
    if len(plan.buckets) >= limits.MAX_BUCKETS:
        raise DomainError(
            "too_many_buckets", f"Ein Plan kann höchstens {limits.MAX_BUCKETS} Buckets haben."
        )
    last = session.scalar(select(func.max(Bucket.sort_order)).where(Bucket.plan_id == plan.id))
    bucket = Bucket(name=data.name, sort_order=0 if last is None else last + 1)
    plan.buckets.append(bucket)
    session.commit()
    return bucket


def rename_bucket(session: Session, bucket_id: int, data: BucketUpdate) -> Bucket:
    bucket = get_bucket(session, bucket_id)
    bucket.name = data.name
    session.commit()
    return bucket


def delete_bucket(session: Session, bucket_id: int) -> None:
    """Löscht den Bucket samt seinen Aufgaben (ON DELETE CASCADE)."""
    session.delete(get_bucket(session, bucket_id))
    session.commit()


def reorder_buckets(session: Session, plan_id: int, ids: list[int]) -> list[Bucket]:
    """ids: alle Bucket-IDs des Plans in der neuen Reihenfolge – jede genau einmal."""
    plan = get_plan(session, plan_id)
    buckets = {bucket.id: bucket for bucket in plan.buckets}
    if len(ids) != len(buckets) or set(ids) != set(buckets):
        raise DomainError(
            "invalid_order", "Die Reihenfolge passt nicht zu den Buckets des Plans."
        )
    for position, bucket_id in enumerate(ids):
        buckets[bucket_id].sort_order = position
    session.commit()
    return [buckets[bucket_id] for bucket_id in ids]
```

`backend/meineaufgaben/services/labels.py`:
```python
"""Bezeichnungen (farbige Etiketten) eines Plans."""

from sqlalchemy.orm import Session

from meineaufgaben.db.models import Label
from meineaufgaben.domain import limits
from meineaufgaben.errors import DomainError, NotFoundError
from meineaufgaben.schemas import LabelCreate, LabelUpdate
from meineaufgaben.services.plans import get_plan


def get_label(session: Session, label_id: int) -> Label:
    label = session.get(Label, label_id)
    if label is None:
        raise NotFoundError("Bezeichnung", label_id)
    return label


def create_label(session: Session, plan_id: int, data: LabelCreate) -> Label:
    plan = get_plan(session, plan_id)
    if len(plan.labels) >= limits.MAX_LABELS:
        raise DomainError(
            "too_many_labels", f"Ein Plan kann höchstens {limits.MAX_LABELS} Bezeichnungen haben."
        )
    label = Label(name=data.name, color=data.color)
    plan.labels.append(label)
    session.commit()
    return label


def update_label(session: Session, label_id: int, data: LabelUpdate) -> Label:
    label = get_label(session, label_id)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(label, field, value)
    session.commit()
    return label


def delete_label(session: Session, label_id: int) -> None:
    """Entfernt die Bezeichnung auch von allen Aufgaben (ON DELETE CASCADE in task_label)."""
    session.delete(get_label(session, label_id))
    session.commit()
```

`backend/meineaufgaben/services/settings.py`:
```python
"""Einstellungen in app_setting: Schlüssel nur aus fester Liste, Werte als JSON.

Serverseitig statt localStorage, weil das Fenster bei jedem Start einen anderen Port (und
damit einen anderen Ursprung) hat.
"""

import json

from sqlalchemy.orm import Session

from meineaufgaben.db.models import AppSetting, Plan
from meineaufgaben.services.plans import get_plan

CURRENT_PLAN = "current_plan_id"
KNOWN_KEYS = frozenset({CURRENT_PLAN})


def _read(session: Session, key: str) -> object:
    if key not in KNOWN_KEYS:
        raise KeyError(key)
    row = session.get(AppSetting, key)
    return None if row is None else json.loads(row.value)


def _write(session: Session, key: str, value: object) -> None:
    if key not in KNOWN_KEYS:
        raise KeyError(key)
    row = session.get(AppSetting, key)
    if row is None:
        session.add(AppSetting(key=key, value=json.dumps(value)))
    else:
        row.value = json.dumps(value)
    session.commit()


def current_plan(session: Session) -> Plan | None:
    """Zuletzt geöffneter Plan – None, wenn keiner gemerkt ist oder er gelöscht wurde."""
    plan_id = _read(session, CURRENT_PLAN)
    if type(plan_id) is not int:  # bool ist auch int – bewusst ausschließen
        return None
    return session.get(Plan, plan_id)


def set_current_plan(session: Session, plan_id: int | None) -> Plan | None:
    """Merkt den geöffneten Plan; NotFoundError bei unbekannter ID (dann bleibt alles, wie es war)."""
    plan = None if plan_id is None else get_plan(session, plan_id)
    _write(session, CURRENT_PLAN, plan_id)
    return plan
```

### Aufgabe 4: API und App-Fabrik

**Dateien:**
- Neu: `backend/meineaufgaben/api/__init__.py` (leer), `api/deps.py`, `api/plans.py`,
  `api/buckets.py`, `api/labels.py`, `api/settings.py`
- Ändern: `backend/meineaufgaben/main.py`, `backend/meineaufgaben/window.py`,
  `backend/tests/conftest.py`
- Neu: `backend/tests/test_api_plans.py`, `test_api_buckets.py`, `test_api_labels.py`,
  `test_api_settings.py`

- [ ] **Schritt 1: Fixture** – in `backend/tests/conftest.py` ergänzen:

```python


@pytest.fixture
def make_plan(client):
    """Legt einen Plan über die API an und gibt ihn (PlanDetail) zurück."""

    def _make(name="Haushalt", **fields):
        response = client.post("/api/plans", json={"name": name, **fields})
        assert response.status_code == 201, response.text
        return response.json()

    return _make
```

- [ ] **Schritt 2: Fehlschlagende Tests**

`backend/tests/test_api_plans.py`:
```python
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
```

`backend/tests/test_api_buckets.py`:
```python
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
```

`backend/tests/test_api_labels.py`:
```python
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
```

`backend/tests/test_api_settings.py`:
```python
"""Zuletzt geöffneter Plan und Fenstertitel."""

import pytest
from apiclient import api_client

from meineaufgaben.main import create_app

URL = "/api/settings/current-plan"


@pytest.fixture
def titles():
    return []


@pytest.fixture
def client(settings, titles):
    """Wie das Programmfenster: create_app bekommt eine Funktion zum Setzen des Titels."""
    app = create_app(settings, set_window_title=titles.append)
    with api_client(app) as test_client:
        yield test_client


def test_no_current_plan_at_start(client):
    assert client.get(URL).json() == {"plan_id": None}


def test_current_plan_is_remembered_and_shown_in_title(client, make_plan, titles):
    plan = make_plan()
    assert client.put(URL, json={"plan_id": plan["id"]}).json() == {"plan_id": plan["id"]}
    assert client.get(URL).json() == {"plan_id": plan["id"]}
    assert titles[-1] == "Haushalt – MeineAufgaben"


def test_unknown_plan_is_not_remembered(client, make_plan):
    plan = make_plan()
    client.put(URL, json={"plan_id": plan["id"]})
    assert client.put(URL, json={"plan_id": 999}).status_code == 404
    assert client.get(URL).json() == {"plan_id": plan["id"]}


def test_no_plan_resets_title(client, titles):
    client.put(URL, json={"plan_id": None})
    assert titles[-1] == "MeineAufgaben"


def test_deleted_plan_is_forgotten(client, make_plan):
    plan = make_plan()
    client.put(URL, json={"plan_id": plan["id"]})
    client.delete(f"/api/plans/{plan['id']}")
    assert client.get(URL).json() == {"plan_id": None}


def test_renaming_current_plan_updates_title(client, make_plan, titles):
    plan = make_plan()
    other = make_plan("Garten")
    client.put(URL, json={"plan_id": plan["id"]})
    client.patch(f"/api/plans/{other['id']}", json={"name": "Balkon"})
    assert titles[-1] == "Haushalt – MeineAufgaben"
    client.patch(f"/api/plans/{plan['id']}", json={"name": "Wohnung"})
    assert titles[-1] == "Wohnung – MeineAufgaben"
```

Run: `uv run pytest -q` → FAIL (Router fehlen).

- [ ] **Schritt 3: Implementierung**

`backend/meineaufgaben/api/deps.py`:
```python
"""Gemeinsame Abhängigkeiten der Router."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

APP_NAME = "MeineAufgaben"


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.sessionmaker() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def window_title(plan_name: str | None) -> str:
    return f"{plan_name} – {APP_NAME}" if plan_name else APP_NAME


def show_plan_in_title(request: Request, plan_name: str | None) -> None:
    """Fenstertitel setzen – im Browserbetrieb ohne Wirkung."""
    request.app.state.set_window_title(window_title(plan_name))
```

`backend/meineaufgaben/api/plans.py`:
```python
"""Pläne und was direkt an einem Plan hängt (neue Buckets, Reihenfolge, Bezeichnungen)."""

from fastapi import APIRouter, Request

from meineaufgaben.api.deps import SessionDep, show_plan_in_title
from meineaufgaben.schemas import (
    BucketCreate,
    BucketOrder,
    BucketOut,
    LabelCreate,
    LabelOut,
    PlanCreate,
    PlanDetail,
    PlanSummary,
    PlanUpdate,
)
from meineaufgaben.services import buckets as bucket_service
from meineaufgaben.services import labels as label_service
from meineaufgaben.services import plans as plan_service
from meineaufgaben.services import settings as settings_service

router = APIRouter(prefix="/api/plans", tags=["Pläne"])

# Antworten werden noch im Endpunkt in Schemas umgewandelt – solange die Datenbank-Session
# offen ist (Buckets und Bezeichnungen werden dabei nachgeladen).


@router.get("")
def list_plans(session: SessionDep) -> list[PlanSummary]:
    return [PlanSummary.model_validate(plan) for plan in plan_service.list_plans(session)]


@router.post("", status_code=201)
def create_plan(data: PlanCreate, session: SessionDep) -> PlanDetail:
    return PlanDetail.model_validate(plan_service.create_plan(session, data))


@router.get("/{plan_id}")
def read_plan(plan_id: int, session: SessionDep) -> PlanDetail:
    return PlanDetail.model_validate(plan_service.get_plan(session, plan_id))


@router.patch("/{plan_id}")
def update_plan(plan_id: int, data: PlanUpdate, session: SessionDep, request: Request) -> PlanDetail:
    plan = plan_service.update_plan(session, plan_id, data)
    current = settings_service.current_plan(session)
    if data.name is not None and current is not None and current.id == plan.id:
        show_plan_in_title(request, plan.name)
    return PlanDetail.model_validate(plan)


@router.delete("/{plan_id}", status_code=204)
def delete_plan(plan_id: int, session: SessionDep) -> None:
    plan_service.delete_plan(session, plan_id)


@router.post("/{plan_id}/buckets", status_code=201)
def create_bucket(plan_id: int, data: BucketCreate, session: SessionDep) -> BucketOut:
    return BucketOut.model_validate(bucket_service.create_bucket(session, plan_id, data))


@router.put("/{plan_id}/bucket-order")
def reorder_buckets(plan_id: int, data: BucketOrder, session: SessionDep) -> list[BucketOut]:
    buckets = bucket_service.reorder_buckets(session, plan_id, data.ids)
    return [BucketOut.model_validate(bucket) for bucket in buckets]


@router.post("/{plan_id}/labels", status_code=201)
def create_label(plan_id: int, data: LabelCreate, session: SessionDep) -> LabelOut:
    return LabelOut.model_validate(label_service.create_label(session, plan_id, data))
```

`backend/meineaufgaben/api/buckets.py`:
```python
"""Einzelne Buckets ändern und löschen."""

from fastapi import APIRouter

from meineaufgaben.api.deps import SessionDep
from meineaufgaben.schemas import BucketOut, BucketUpdate
from meineaufgaben.services import buckets as bucket_service

router = APIRouter(prefix="/api/buckets", tags=["Buckets"])


@router.patch("/{bucket_id}")
def rename_bucket(bucket_id: int, data: BucketUpdate, session: SessionDep) -> BucketOut:
    return BucketOut.model_validate(bucket_service.rename_bucket(session, bucket_id, data))


@router.delete("/{bucket_id}", status_code=204)
def delete_bucket(bucket_id: int, session: SessionDep) -> None:
    bucket_service.delete_bucket(session, bucket_id)
```

`backend/meineaufgaben/api/labels.py`:
```python
"""Einzelne Bezeichnungen ändern und löschen."""

from fastapi import APIRouter

from meineaufgaben.api.deps import SessionDep
from meineaufgaben.schemas import LabelOut, LabelUpdate
from meineaufgaben.services import labels as label_service

router = APIRouter(prefix="/api/labels", tags=["Bezeichnungen"])


@router.patch("/{label_id}")
def update_label(label_id: int, data: LabelUpdate, session: SessionDep) -> LabelOut:
    return LabelOut.model_validate(label_service.update_label(session, label_id, data))


@router.delete("/{label_id}", status_code=204)
def delete_label(label_id: int, session: SessionDep) -> None:
    label_service.delete_label(session, label_id)
```

`backend/meineaufgaben/api/settings.py`:
```python
"""Einstellungen: zuletzt geöffneter Plan (bestimmt auch den Fenstertitel)."""

from fastapi import APIRouter, Request

from meineaufgaben.api.deps import SessionDep, show_plan_in_title
from meineaufgaben.schemas import CurrentPlan
from meineaufgaben.services import settings as settings_service

router = APIRouter(prefix="/api/settings", tags=["Einstellungen"])


@router.get("/current-plan")
def read_current_plan(session: SessionDep) -> CurrentPlan:
    plan = settings_service.current_plan(session)
    return CurrentPlan(plan_id=None if plan is None else plan.id)


@router.put("/current-plan")
def set_current_plan(data: CurrentPlan, session: SessionDep, request: Request) -> CurrentPlan:
    plan = settings_service.set_current_plan(session, data.plan_id)
    show_plan_in_title(request, None if plan is None else plan.name)
    return CurrentPlan(plan_id=data.plan_id)
```

**`main.py` ändern:**
1. Importe ergänzen:
   ```python
   from collections.abc import AsyncIterator, Callable

   from fastapi import FastAPI, Request

   from meineaufgaben.api import buckets, labels, plans
   from meineaufgaben.api import settings as settings_api
   from meineaufgaben.errors import DomainError, NotFoundError
   ```
2. Signatur: neuer Schlüsselwort-Parameter `set_window_title: Callable[[str], None] | None = None`
   und im Docstring: „set_window_title: Fenstertitel setzen – nur im pywebview-Fenster.“
3. Nach `app.state.sessions = SessionStore()`:
   ```python
   app.state.set_window_title = set_window_title or (lambda _title: None)
   ```
4. Vor den Routen die Fehlerbehandlung (aus Ahnengrün):
   ```python
   @app.exception_handler(NotFoundError)
   async def _not_found(_request: Request, exc: NotFoundError) -> JSONResponse:
       return JSONResponse(
           status_code=404, content={"detail": {"code": "not_found", "message": str(exc)}}
       )

   @app.exception_handler(DomainError)
   async def _domain_error(_request: Request, exc: DomainError) -> JSONResponse:
       return JSONResponse(
           status_code=422, content={"detail": {"code": exc.code, "message": exc.message}}
       )

   @app.exception_handler(OverflowError)
   async def _too_large(_request: Request, _exc: OverflowError) -> JSONResponse:
       # SQLite kennt nur 64-Bit-Ganzzahlen; eine größere ID bricht im Treiber ab, bevor
       # etwas gespeichert ist – klare Meldung statt Fehler 500.
       return JSONResponse(
           status_code=422,
           content={"detail": {"code": "number_too_large", "message": "Eine Zahl ist zu groß."}},
       )
   ```
5. Vor dem Einbinden des Frontends:
   ```python
   for router in (plans.router, buckets.router, labels.router, settings_api.router):
       app.include_router(router)
   ```

**`window.py` ändern:** in `run_window`
```python
app = create_app(
    load_settings(), port=port, session_token=token, set_window_title=title_setter(window)
)
```

- [ ] **Schritt 4: Tests** – Run: `uv run pytest -q` → alle grün; dann
  `uv run ruff check meineaufgaben tests; uv run ruff format meineaufgaben tests`.
- [ ] **Schritt 5: Commit** (nach Freigabe) – `git commit -m "API für Pläne, Buckets, Bezeichnungen und zuletzt geöffneten Plan"`

---

## Chunk 2: Frontend-Logik

### Aufgabe 5: Typen und Texte

**Dateien:** Neu: `frontend/src/lib/types.ts`; Ändern: `frontend/src/lib/labels.de.ts` (vollständig ersetzen)

`frontend/src/lib/types.ts`:
```ts
// Datenformen der API (backend/meineaufgaben/schemas.py).
import type { ColorKey } from './colors';

export interface Bucket {
  id: number;
  name: string;
  sort_order: number;
}

export interface Label {
  id: number;
  name: string;
  color: ColorKey;
}

export interface PlanSummary {
  id: number;
  name: string;
  color: ColorKey;
  archived: boolean;
}

export interface PlanDetail extends PlanSummary {
  buckets: Bucket[];
  labels: Label[];
}

export interface PlanChanges {
  name?: string;
  color?: ColorKey;
  archived?: boolean;
}

export interface LabelChanges {
  name?: string;
  color?: ColorKey;
}
```

`frontend/src/lib/labels.de.ts`:
```ts
// Alle Oberflächentexte an einer Stelle (docs/design.md, Abschnitt „Oberfläche“).
import type { ColorKey } from './colors';

export const COLOR_LABELS: Record<ColorKey, string> = {
  blau: 'Blau',
  gruen: 'Grün',
  tuerkis: 'Türkis',
  lila: 'Lila',
  pink: 'Pink',
  rot: 'Rot',
  orange: 'Orange',
  gelb: 'Gelb',
  braun: 'Braun',
  grau: 'Grau',
};

export const L = {
  appName: 'MeineAufgaben',
  version: (version: string) => `Version ${version}`,

  plans: 'Pläne',
  noPlans: 'Noch keine Pläne.',
  newPlan: 'Neuer Plan',
  newPlanName: 'Name des neuen Plans',
  archivedPlans: (count: number) => `Archiviert (${count})`,
  noPlanSelected: 'Lege links einen Plan an oder wähle einen aus.',

  planMenu: 'Planmenü',
  planName: 'Name des Plans',
  rename: 'Umbenennen',
  color: 'Farbe',
  manageLabels: 'Bezeichnungen …',
  archive: 'Archivieren',
  unarchive: 'Wiederherstellen',
  archivedBadge: 'Archiviert',
  deletePlan: 'Plan löschen',
  confirmDeletePlan: (name: string) =>
    `Plan „${name}“ mit allen Buckets, Bezeichnungen und Aufgaben endgültig löschen?`,

  bucketName: 'Name des Buckets',
  addBucket: 'Bucket hinzufügen',
  bucketMenu: (name: string) => `Menü für Bucket „${name}“`,
  moveLeft: 'Nach links',
  moveRight: 'Nach rechts',
  deleteBucket: 'Bucket löschen',
  confirmDeleteBucket: (name: string) =>
    `Bucket „${name}“ mit allen Aufgaben darin endgültig löschen?`,
  noTasks: 'Noch keine Aufgaben.',

  labelsTitle: 'Bezeichnungen',
  noLabels: 'Noch keine Bezeichnungen.',
  labelName: 'Name der Bezeichnung',
  newLabel: 'Neue Bezeichnung',
  deleteLabel: (name: string) => `Bezeichnung „${name}“ löschen`,
  confirmDeleteLabel: (name: string) =>
    `Bezeichnung „${name}“ löschen? Sie verschwindet auch von allen Aufgaben.`,

  add: 'Hinzufügen',
  cancel: 'Abbrechen',
  close: 'Schließen',
  delete: 'Löschen',

  errors: {
    unknown: 'Unbekannter Fehler.',
    network: 'Keine Verbindung zum Programm – bitte MeineAufgaben neu starten.',
    status: (status: number) => `Fehler ${status} vom Programm.`,
  },
} as const;
```

### Aufgabe 6: Farbpalette mit Kontrasttest

**Dateien:** Neu: `frontend/src/lib/colors.ts`, `frontend/src/lib/colors.test.ts`

- [ ] **Schritt 1: Fehlschlagende Tests** – `frontend/src/lib/colors.test.ts`

```ts
import { describe, expect, it } from 'vitest';
import { COLOR_KEYS, PALETTE, SURFACES, colorCss, contrastRatio } from './colors';

describe('contrastRatio', () => {
  it('kennt die Extremwerte', () => {
    expect(contrastRatio('#000000', '#ffffff')).toBeCloseTo(21, 1);
    expect(contrastRatio('#777777', '#777777')).toBeCloseTo(1, 5);
  });
});

describe('Palette', () => {
  it('hat für jede Farbe eine helle und eine dunkle Variante', () => {
    expect(Object.keys(PALETTE)).toEqual([...COLOR_KEYS]);
  });

  // WCAG 1.4.11: Bedienelemente/Grafiken mindestens 3:1 zur Umgebung.
  it.each(COLOR_KEYS)('%s ist auf hellem und dunklem Grund erkennbar', (key) => {
    expect(contrastRatio(PALETTE[key].light, SURFACES.light)).toBeGreaterThanOrEqual(3);
    expect(contrastRatio(PALETTE[key].dark, SURFACES.dark)).toBeGreaterThanOrEqual(3);
  });

  it('nutzt light-dark() für beide Modi', () => {
    expect(colorCss('blau')).toBe(`light-dark(${PALETTE.blau.light}, ${PALETTE.blau.dark})`);
  });
});
```

- [ ] **Schritt 2: Implementierung** – `frontend/src/lib/colors.ts`

```ts
// Feste Farbpalette für Pläne und Bezeichnungen. Die Schlüssel sind identisch mit
// backend/meineaufgaben/domain/colors.py (test_palette.py prüft das).
export const COLOR_KEYS = [
  'blau',
  'gruen',
  'tuerkis',
  'lila',
  'pink',
  'rot',
  'orange',
  'gelb',
  'braun',
  'grau',
] as const;

export type ColorKey = (typeof COLOR_KEYS)[number];

/** Je Farbe eine Variante für hell und dunkel – Kontrast zur Fläche siehe colors.test.ts. */
export const PALETTE: Record<ColorKey, { light: string; dark: string }> = {
  blau: { light: '#2563eb', dark: '#6b9bff' },
  gruen: { light: '#15803d', dark: '#4ade80' },
  tuerkis: { light: '#0e7490', dark: '#22d3ee' },
  lila: { light: '#7c3aed', dark: '#b794f6' },
  pink: { light: '#be185d', dark: '#f472b6' },
  rot: { light: '#dc2626', dark: '#f87171' },
  orange: { light: '#c2410c', dark: '#fb923c' },
  gelb: { light: '#a16207', dark: '#facc15' },
  braun: { light: '#92400e', dark: '#d6a77a' },
  grau: { light: '#4b5563', dark: '#9ca3af' },
};

/** Fläche, auf der die Farben stehen – identisch mit --panel in app.css. */
export const SURFACES = { light: '#ffffff', dark: '#2c2c30' } as const;

/** CSS-Wert, der automatisch zum hellen/dunklen Modus passt. */
export function colorCss(key: ColorKey): string {
  const { light, dark } = PALETTE[key];
  return `light-dark(${light}, ${dark})`;
}

function channel(value: number): number {
  const c = value / 255;
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

function luminance(hex: string): number {
  const n = Number.parseInt(hex.slice(1), 16);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(channel);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** Kontrastverhältnis nach WCAG 2 (1 … 21). */
export function contrastRatio(a: string, b: string): number {
  const [light, dark] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (light + 0.05) / (dark + 0.05);
}
```

- [ ] **Schritt 3: Tests** – Run: `cd frontend; npm test` → grün. Danach Backend-Test
  `test_palette.py` laufen lassen → grün.

### Aufgabe 7: Planlogik und API-Funktionen

**Dateien:** Neu: `frontend/src/lib/plans.ts`, `plans.test.ts`, `frontend/src/lib/api/plans.ts`,
`frontend/src/lib/api/plans.test.ts`

- [ ] **Schritt 1: Fehlschlagende Tests**

`frontend/src/lib/plans.test.ts`:
```ts
import { describe, expect, it } from 'vitest';
import { moveBucket, pickStartPlan, splitPlans } from './plans';
import type { Bucket, PlanSummary } from './types';

const plan = (id: number, archived = false): PlanSummary => ({
  id,
  name: `Plan ${id}`,
  color: 'blau',
  archived,
});
const bucket = (id: number): Bucket => ({ id, name: `B${id}`, sort_order: id });

describe('splitPlans', () => {
  it('trennt aktive und archivierte Pläne', () => {
    const { active, archived } = splitPlans([plan(1), plan(2, true), plan(3)]);
    expect(active.map((p) => p.id)).toEqual([1, 3]);
    expect(archived.map((p) => p.id)).toEqual([2]);
  });
});

describe('pickStartPlan', () => {
  it('öffnet den zuletzt geöffneten Plan – auch wenn er archiviert ist', () => {
    expect(pickStartPlan([plan(1), plan(2, true)], 2)).toBe(2);
  });
  it('nimmt sonst den ersten aktiven Plan', () => {
    expect(pickStartPlan([plan(5, true), plan(7)], null)).toBe(7);
    expect(pickStartPlan([plan(7)], 99)).toBe(7);
  });
  it('liefert null ohne aktive Pläne', () => {
    expect(pickStartPlan([plan(5, true)], null)).toBeNull();
    expect(pickStartPlan([], null)).toBeNull();
  });
});

describe('moveBucket', () => {
  const buckets = [bucket(1), bucket(2), bucket(3)];
  it('tauscht mit dem Nachbarn', () => {
    expect(moveBucket(buckets, 2, -1)).toEqual([2, 1, 3]);
    expect(moveBucket(buckets, 2, 1)).toEqual([1, 3, 2]);
  });
  it('liefert null am Rand oder bei unbekanntem Bucket', () => {
    expect(moveBucket(buckets, 1, -1)).toBeNull();
    expect(moveBucket(buckets, 3, 1)).toBeNull();
    expect(moveBucket(buckets, 9, 1)).toBeNull();
  });
});
```

`frontend/src/lib/api/plans.test.ts`:
```ts
import { afterEach, describe, expect, it, vi } from 'vitest';
import * as api from './plans';

function mockFetch(body: unknown = {}, status = 200) {
  const fetchMock = vi
    .fn()
    .mockResolvedValue(
      status === 204 ? new Response(null, { status }) : new Response(JSON.stringify(body), { status }),
    );
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

describe('API für Pläne', () => {
  afterEach(() => vi.unstubAllGlobals());

  it.each([
    ['listPlans', () => api.listPlans(), 'GET', '/api/plans', undefined],
    ['getPlan', () => api.getPlan(3), 'GET', '/api/plans/3', undefined],
    ['createPlan', () => api.createPlan({ name: 'A' }), 'POST', '/api/plans', { name: 'A' }],
    [
      'updatePlan',
      () => api.updatePlan(3, { archived: true }),
      'PATCH',
      '/api/plans/3',
      { archived: true },
    ],
    ['createBucket', () => api.createBucket(3, 'B'), 'POST', '/api/plans/3/buckets', { name: 'B' }],
    ['renameBucket', () => api.renameBucket(5, 'C'), 'PATCH', '/api/buckets/5', { name: 'C' }],
    [
      'reorderBuckets',
      () => api.reorderBuckets(3, [2, 1]),
      'PUT',
      '/api/plans/3/bucket-order',
      { ids: [2, 1] },
    ],
    [
      'createLabel',
      () => api.createLabel(3, 'Steuer', 'rot'),
      'POST',
      '/api/plans/3/labels',
      { name: 'Steuer', color: 'rot' },
    ],
    ['updateLabel', () => api.updateLabel(4, { color: 'gelb' }), 'PATCH', '/api/labels/4', { color: 'gelb' }],
    ['getCurrentPlan', () => api.getCurrentPlan(), 'GET', '/api/settings/current-plan', undefined],
    [
      'setCurrentPlan',
      () => api.setCurrentPlan(3),
      'PUT',
      '/api/settings/current-plan',
      { plan_id: 3 },
    ],
  ])('%s', async (_name, call, method, url, body) => {
    const fetchMock = mockFetch();
    await call();
    const [calledUrl, init] = fetchMock.mock.calls[0];
    expect(calledUrl).toBe(url);
    expect(init.method).toBe(method);
    expect(init.body).toBe(body === undefined ? undefined : JSON.stringify(body));
  });

  it.each([
    ['deletePlan', () => api.deletePlan(3), '/api/plans/3'],
    ['deleteBucket', () => api.deleteBucket(5), '/api/buckets/5'],
    ['deleteLabel', () => api.deleteLabel(4), '/api/labels/4'],
  ])('%s', async (_name, call, url) => {
    const fetchMock = mockFetch(null, 204);
    expect(await call()).toBeUndefined();
    expect(fetchMock.mock.calls[0][0]).toBe(url);
    expect(fetchMock.mock.calls[0][1].method).toBe('DELETE');
  });
});
```

- [ ] **Schritt 2: Implementierung**

`frontend/src/lib/plans.ts`:
```ts
// Reine Logik rund um Pläne und Buckets – ohne Oberfläche, gut testbar.
import type { Bucket, PlanSummary } from './types';

export function splitPlans(plans: PlanSummary[]): {
  active: PlanSummary[];
  archived: PlanSummary[];
} {
  return {
    active: plans.filter((plan) => !plan.archived),
    archived: plans.filter((plan) => plan.archived),
  };
}

/** Plan beim Start: der zuletzt geöffnete, sonst der erste aktive, sonst keiner. */
export function pickStartPlan(plans: PlanSummary[], currentId: number | null): number | null {
  if (currentId !== null && plans.some((plan) => plan.id === currentId)) return currentId;
  return plans.find((plan) => !plan.archived)?.id ?? null;
}

/** Neue Reihenfolge (IDs), wenn ein Bucket mit dem Nachbarn tauscht; null am Rand. */
export function moveBucket(buckets: Bucket[], id: number, direction: -1 | 1): number[] | null {
  const ids = buckets.map((bucket) => bucket.id);
  const from = ids.indexOf(id);
  const to = from + direction;
  if (from < 0 || to < 0 || to >= ids.length) return null;
  [ids[from], ids[to]] = [ids[to], ids[from]];
  return ids;
}
```

`frontend/src/lib/api/plans.ts`:
```ts
// API für Pläne, Buckets, Bezeichnungen und den zuletzt geöffneten Plan.
import type { ColorKey } from '../colors';
import type {
  Bucket,
  Label,
  LabelChanges,
  PlanChanges,
  PlanDetail,
  PlanSummary,
} from '../types';
import { request } from './client';

export const listPlans = (): Promise<PlanSummary[]> => request('GET', '/plans');
export const getPlan = (id: number): Promise<PlanDetail> => request('GET', `/plans/${id}`);
export const createPlan = (data: { name: string; color?: ColorKey }): Promise<PlanDetail> =>
  request('POST', '/plans', data);
export const updatePlan = (id: number, changes: PlanChanges): Promise<PlanDetail> =>
  request('PATCH', `/plans/${id}`, changes);
export const deletePlan = (id: number): Promise<void> => request('DELETE', `/plans/${id}`);

export const createBucket = (planId: number, name: string): Promise<Bucket> =>
  request('POST', `/plans/${planId}/buckets`, { name });
export const renameBucket = (id: number, name: string): Promise<Bucket> =>
  request('PATCH', `/buckets/${id}`, { name });
export const deleteBucket = (id: number): Promise<void> => request('DELETE', `/buckets/${id}`);
export const reorderBuckets = (planId: number, ids: number[]): Promise<Bucket[]> =>
  request('PUT', `/plans/${planId}/bucket-order`, { ids });

export const createLabel = (planId: number, name: string, color: ColorKey): Promise<Label> =>
  request('POST', `/plans/${planId}/labels`, { name, color });
export const updateLabel = (id: number, changes: LabelChanges): Promise<Label> =>
  request('PATCH', `/labels/${id}`, changes);
export const deleteLabel = (id: number): Promise<void> => request('DELETE', `/labels/${id}`);

export const getCurrentPlan = (): Promise<{ plan_id: number | null }> =>
  request('GET', '/settings/current-plan');
export const setCurrentPlan = (planId: number | null): Promise<{ plan_id: number | null }> =>
  request('PUT', '/settings/current-plan', { plan_id: planId });
```

- [ ] **Schritt 3: Tests** – Run: `npm test` → grün.

---

## Chunk 3: Oberfläche

Komponenten werden nicht per Unit-Test geprüft (wie in Ahnengrün). Ihre Logik liegt in
`lib/`, die Bedienung wird in Aufgabe 10 im Browser abgenommen. `npm run check` muss
**0 Fehler und 0 Warnungen** melden, inklusive der a11y-Warnungen.

### Aufgabe 8: Bausteine

**Dateien:** Neu: `frontend/src/components/Menu.svelte`, `ColorPicker.svelte`,
`InlineEdit.svelte`, `ConfirmDialog.svelte`; Ändern: `frontend/src/app.css`

`app.css` – ergänzen in `:root`: `--hover: light-dark(#e7e7e5, #3a3a3f);` und am Ende:
```css
/* Menüs (Menu.svelte): Einträge kommen aus dem Aufrufer, daher globale Regeln. */
[role='menu'] {
  position: absolute;
  top: calc(100% + 0.25rem);
  left: 0;
  z-index: 20;
  min-width: 14rem;
  display: flex;
  flex-direction: column;
  padding: 0.3rem;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 6px;
  box-shadow: 0 4px 16px rgb(0 0 0 / 0.2);
}
[role='menu'] > button {
  text-align: left;
  background: none;
  border: none;
  padding: 0.35rem 0.5rem;
}
[role='menu'] > button:hover:not(:disabled) { background: var(--hover); }
[role='menu'] hr { width: 100%; border: none; border-top: 1px solid var(--border); margin: 0.3rem 0; }
.danger { color: var(--danger); }

dialog {
  color: var(--text);
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 1.25rem;
  min-width: 22rem;
  max-width: 36rem;
}
dialog::backdrop { background: rgb(0 0 0 / 0.35); }
.actions { display: flex; justify-content: flex-end; gap: 0.5rem; margin-top: 1rem; }
```

`frontend/src/components/Menu.svelte`:
```svelte
<script lang="ts">
  // Aufklappmenü: Knopf + Liste von Einträgen. Schließt bei Klick daneben und mit Escape.
  // Einträge liefert der Aufrufer als Snippet; es bekommt close() zum Schließen.
  import type { Snippet } from 'svelte';

  interface Props {
    label: string;
    align?: 'left' | 'right';
    plain?: boolean;
    button: Snippet;
    children: Snippet<[() => void]>;
  }
  let { label, align = 'left', plain = false, button, children }: Props = $props();

  let open = $state(false);
  let root = $state<HTMLElement>();
  const close = () => (open = false);

  function onwindowclick(e: MouseEvent) {
    if (open && root && !root.contains(e.target as Node)) open = false;
  }
  function onwindowkey(e: KeyboardEvent) {
    if (open && e.key === 'Escape') open = false;
  }
</script>

<svelte:window onclick={onwindowclick} onkeydown={onwindowkey} />

<div class="menu-root" bind:this={root}>
  <button
    class="trigger"
    class:plain
    aria-haspopup="menu"
    aria-expanded={open}
    aria-label={label}
    title={label}
    onclick={() => (open = !open)}
  >
    {@render button()}
  </button>
  {#if open}
    <div class="menu" class:right={align === 'right'} role="menu">{@render children(close)}</div>
  {/if}
</div>

<style>
  .menu-root { position: relative; }
  .trigger { display: flex; align-items: center; gap: 0.35rem; }
  .plain { background: none; border-color: transparent; }
  .plain:hover { border-color: var(--border); }
  .right { left: auto; right: 0; }
</style>
```

`frontend/src/components/ColorPicker.svelte`:
```svelte
<script lang="ts">
  // Auswahl aus der festen Palette als Radiogruppe (per Tastatur und Screenreader bedienbar).
  import { COLOR_KEYS, colorCss, type ColorKey } from '../lib/colors';
  import { COLOR_LABELS, L } from '../lib/labels.de';

  interface Props {
    value: ColorKey;
    onchange: (color: ColorKey) => void;
  }
  let { value, onchange }: Props = $props();
</script>

<div class="swatches" role="radiogroup" aria-label={L.color}>
  {#each COLOR_KEYS as key (key)}
    <button
      type="button"
      role="radio"
      aria-checked={key === value}
      aria-label={COLOR_LABELS[key]}
      title={COLOR_LABELS[key]}
      class="swatch"
      class:selected={key === value}
      style:background={colorCss(key)}
      onclick={() => onchange(key)}
    ></button>
  {/each}
</div>

<style>
  .swatches { display: flex; flex-wrap: wrap; gap: 0.3rem; }
  .swatch {
    width: 1.4rem;
    height: 1.4rem;
    padding: 0;
    border-radius: 50%;
    border: 2px solid transparent;
  }
  .selected { border-color: var(--text); box-shadow: inset 0 0 0 2px var(--panel); }
</style>
```

`frontend/src/components/InlineEdit.svelte`:
```svelte
<script lang="ts">
  // Eingabefeld für Namen: Enter oder Verlassen speichert, Escape bricht ab.
  // Leere Eingabe = Abbrechen (der Server würde sie ohnehin ablehnen).
  import { untrack } from 'svelte';

  interface Props {
    value?: string;
    label: string;
    maxlength: number;
    onsave: (value: string) => void;
    oncancel: () => void;
  }
  let { value = '', label, maxlength, onsave, oncancel }: Props = $props();

  let text = $state(untrack(() => value));
  let input = $state<HTMLInputElement>();
  let done = false; // Enter und das folgende blur dürfen nicht doppelt speichern

  $effect(() => {
    input?.focus();
    input?.select();
  });

  function finish(save: boolean) {
    if (done) return;
    done = true;
    const trimmed = text.trim();
    if (save && trimmed && trimmed !== value) onsave(trimmed);
    else oncancel();
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Enter') {
      e.preventDefault();
      finish(true);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      finish(false);
    }
  }
</script>

<input
  bind:this={input}
  bind:value={text}
  {maxlength}
  aria-label={label}
  placeholder={label}
  {onkeydown}
  onblur={() => finish(true)}
/>

<style>
  input { width: 100%; }
</style>
```

`frontend/src/components/ConfirmDialog.svelte`:
```svelte
<script lang="ts">
  // Rückfrage vor endgültigen Aktionen. Wird vom Aufrufer per {#if} ein- und ausgeblendet.
  import { L } from '../lib/labels.de';

  interface Props {
    message: string;
    confirmLabel: string;
    onconfirm: () => void;
    oncancel: () => void;
  }
  let { message, confirmLabel, onconfirm, oncancel }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  $effect(() => {
    dialog?.showModal();
  });
</script>

<dialog
  bind:this={dialog}
  aria-label={confirmLabel}
  oncancel={(e) => {
    e.preventDefault();
    oncancel();
  }}
>
  <p>{message}</p>
  <div class="actions">
    <button onclick={oncancel}>{L.cancel}</button>
    <button class="danger" onclick={onconfirm}>{confirmLabel}</button>
  </div>
</dialog>
```

### Aufgabe 9: Seitenleiste, Plankopf, Board, Bezeichnungen, App

**Dateien:** Neu: `frontend/src/components/Sidebar.svelte`, `PlanHeader.svelte`, `Board.svelte`,
`LabelDialog.svelte`; Ändern: `frontend/src/App.svelte` (vollständig ersetzen)

`frontend/src/components/Sidebar.svelte`:
```svelte
<script lang="ts">
  // Liste der Pläne; archivierte eingeklappt unten.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { NAME_MAX } from '../lib/limits';
  import { splitPlans } from '../lib/plans';
  import type { PlanSummary } from '../lib/types';
  import InlineEdit from './InlineEdit.svelte';

  interface Props {
    plans: PlanSummary[];
    currentId: number | null;
    onopen: (id: number) => void;
    oncreate: (name: string) => void;
  }
  let { plans, currentId, onopen, oncreate }: Props = $props();

  let creating = $state(false);
  const groups = $derived(splitPlans(plans));
</script>

{#snippet planList(list: PlanSummary[])}
  <ul>
    {#each list as plan (plan.id)}
      <li>
        <button
          class="plan"
          class:current={plan.id === currentId}
          aria-current={plan.id === currentId ? 'page' : undefined}
          onclick={() => onopen(plan.id)}
        >
          <span class="dot" style:background={colorCss(plan.color)}></span>
          <span class="name">{plan.name}</span>
        </button>
      </li>
    {/each}
  </ul>
{/snippet}

<nav aria-label={L.plans}>
  <h2>{L.plans}</h2>
  {@render planList(groups.active)}
  {#if groups.active.length === 0}<p class="muted">{L.noPlans}</p>{/if}

  {#if creating}
    <InlineEdit
      label={L.newPlanName}
      maxlength={NAME_MAX}
      onsave={(name) => {
        creating = false;
        oncreate(name);
      }}
      oncancel={() => (creating = false)}
    />
  {:else}
    <button class="add" onclick={() => (creating = true)}>+ {L.newPlan}</button>
  {/if}

  {#if groups.archived.length > 0}
    <details>
      <summary>{L.archivedPlans(groups.archived.length)}</summary>
      {@render planList(groups.archived)}
    </details>
  {/if}
</nav>

<style>
  nav { display: flex; flex-direction: column; gap: 0.4rem; }
  h2 { font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; margin: 0; }
  ul { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 2px; }
  .plan {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    width: 100%;
    text-align: left;
    background: none;
    border: none;
    border-radius: 6px;
  }
  .plan:hover { background: var(--hover); }
  .current { background: var(--hover); font-weight: 600; }
  .dot { flex: none; width: 0.7rem; height: 0.7rem; border-radius: 50%; }
  .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .add { align-self: flex-start; background: none; border-color: transparent; color: var(--accent); }
  details { margin-top: 0.75rem; }
  summary { cursor: pointer; color: var(--muted); font-size: 0.9rem; }
</style>
```

`frontend/src/components/PlanHeader.svelte`:
```svelte
<script lang="ts">
  // Kopf des geöffneten Plans: Name mit Planmenü.
  import type { ColorKey } from '../lib/colors';
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { NAME_MAX } from '../lib/limits';
  import type { PlanDetail } from '../lib/types';
  import ColorPicker from './ColorPicker.svelte';
  import InlineEdit from './InlineEdit.svelte';
  import Menu from './Menu.svelte';

  interface Props {
    plan: PlanDetail;
    onrename: (name: string) => void;
    oncolor: (color: ColorKey) => void;
    onarchive: (archived: boolean) => void;
    ondelete: () => void;
    onlabels: () => void;
  }
  let { plan, onrename, oncolor, onarchive, ondelete, onlabels }: Props = $props();

  let renaming = $state(false);
</script>

<header>
  <span class="dot" style:background={colorCss(plan.color)}></span>
  {#if renaming}
    <InlineEdit
      value={plan.name}
      label={L.planName}
      maxlength={NAME_MAX}
      onsave={(name) => {
        renaming = false;
        onrename(name);
      }}
      oncancel={() => (renaming = false)}
    />
  {:else}
    <Menu label={L.planMenu} plain>
      {#snippet button()}
        <h1>{plan.name}</h1>
        <span aria-hidden="true">▾</span>
      {/snippet}
      {#snippet children(close)}
        <button role="menuitem" onclick={() => { close(); renaming = true; }}>{L.rename}</button>
        <button role="menuitem" onclick={() => { close(); onlabels(); }}>{L.manageLabels}</button>
        <div class="colors">
          <span class="muted">{L.color}</span>
          <ColorPicker value={plan.color} onchange={(color) => { close(); oncolor(color); }} />
        </div>
        <hr />
        <button role="menuitem" onclick={() => { close(); onarchive(!plan.archived); }}>
          {plan.archived ? L.unarchive : L.archive}
        </button>
        <button role="menuitem" class="danger" onclick={() => { close(); ondelete(); }}>
          {L.deletePlan}
        </button>
      {/snippet}
    </Menu>
  {/if}
  {#if plan.archived}<span class="badge">{L.archivedBadge}</span>{/if}
</header>

<style>
  header { display: flex; align-items: center; gap: 0.5rem; }
  .dot { flex: none; width: 1rem; height: 1rem; border-radius: 50%; }
  h1 { font-size: 1.4rem; margin: 0; }
  .colors { display: flex; flex-direction: column; gap: 0.3rem; padding: 0.35rem 0.5rem; }
  .badge {
    font-size: 0.8rem;
    padding: 0.1rem 0.5rem;
    border: 1px solid var(--border);
    border-radius: 999px;
    color: var(--muted);
  }
</style>
```

`frontend/src/components/Board.svelte`:
```svelte
<script lang="ts">
  // Buckets als Spalten. Aufgaben folgen in Plan 3.
  import { L } from '../lib/labels.de';
  import { NAME_MAX } from '../lib/limits';
  import type { Bucket, PlanDetail } from '../lib/types';
  import InlineEdit from './InlineEdit.svelte';
  import Menu from './Menu.svelte';

  interface Props {
    plan: PlanDetail;
    onadd: (name: string) => void;
    onrename: (id: number, name: string) => void;
    onmove: (id: number, direction: -1 | 1) => void;
    ondelete: (bucket: Bucket) => void;
  }
  let { plan, onadd, onrename, onmove, ondelete }: Props = $props();

  let adding = $state(false);
  let renamingId = $state<number | null>(null);
</script>

<div class="board">
  {#each plan.buckets as bucket, index (bucket.id)}
    <section class="bucket" aria-label={bucket.name}>
      <header>
        {#if renamingId === bucket.id}
          <InlineEdit
            value={bucket.name}
            label={L.bucketName}
            maxlength={NAME_MAX}
            onsave={(name) => {
              renamingId = null;
              onrename(bucket.id, name);
            }}
            oncancel={() => (renamingId = null)}
          />
        {:else}
          <h2>{bucket.name}</h2>
          <Menu label={L.bucketMenu(bucket.name)} align="right" plain>
            {#snippet button()}<span aria-hidden="true">⋯</span>{/snippet}
            {#snippet children(close)}
              <button role="menuitem" onclick={() => { close(); renamingId = bucket.id; }}>
                {L.rename}
              </button>
              <button
                role="menuitem"
                disabled={index === 0}
                onclick={() => { close(); onmove(bucket.id, -1); }}
              >
                {L.moveLeft}
              </button>
              <button
                role="menuitem"
                disabled={index === plan.buckets.length - 1}
                onclick={() => { close(); onmove(bucket.id, 1); }}
              >
                {L.moveRight}
              </button>
              <hr />
              <button role="menuitem" class="danger" onclick={() => { close(); ondelete(bucket); }}>
                {L.deleteBucket}
              </button>
            {/snippet}
          </Menu>
        {/if}
      </header>
      <p class="muted empty">{L.noTasks}</p>
    </section>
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
    display: flex;
    align-items: flex-start;
    gap: 1rem;
    overflow-x: auto;
    padding-bottom: 1rem;
    min-height: 0;
  }
  .bucket, .add-bucket { flex: 0 0 17rem; }
  .bucket { background: var(--sidebar); border-radius: 8px; padding: 0.6rem; }
  header { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }
  h2 { font-size: 1rem; margin: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .empty { font-size: 0.9rem; margin: 0.75rem 0 0.25rem; }
  .add { background: none; border-color: transparent; color: var(--accent); }
</style>
```

`frontend/src/components/LabelDialog.svelte`:
```svelte
<script lang="ts">
  // Bezeichnungen eines Plans verwalten: umbenennen, umfärben, löschen, neu anlegen.
  import type { ColorKey } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { LABEL_NAME_MAX } from '../lib/limits';
  import type { Label, LabelChanges } from '../lib/types';
  import ColorPicker from './ColorPicker.svelte';

  interface Props {
    labels: Label[];
    oncreate: (name: string, color: ColorKey) => void;
    onupdate: (id: number, changes: LabelChanges) => void;
    ondelete: (label: Label) => void;
    onclose: () => void;
  }
  let { labels, oncreate, onupdate, ondelete, onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let newName = $state('');
  let newColor = $state<ColorKey>('blau');

  $effect(() => {
    dialog?.showModal();
  });

  function rename(label: Label, input: HTMLInputElement) {
    const name = input.value.trim();
    if (name && name !== label.name) onupdate(label.id, { name });
    else input.value = label.name;
  }

  function submit(e: SubmitEvent) {
    e.preventDefault();
    const name = newName.trim();
    if (!name) return;
    oncreate(name, newColor);
    newName = '';
  }
</script>

<dialog
  bind:this={dialog}
  aria-labelledby="labels-title"
  oncancel={(e) => {
    e.preventDefault();
    onclose();
  }}
>
  <h2 id="labels-title">{L.labelsTitle}</h2>
  {#if labels.length === 0}<p class="muted">{L.noLabels}</p>{/if}
  <ul>
    {#each labels as label (label.id)}
      <li>
        <input
          value={label.name}
          maxlength={LABEL_NAME_MAX}
          aria-label={L.labelName}
          onchange={(e) => rename(label, e.currentTarget)}
        />
        <ColorPicker value={label.color} onchange={(color) => onupdate(label.id, { color })} />
        <button
          class="danger"
          aria-label={L.deleteLabel(label.name)}
          title={L.deleteLabel(label.name)}
          onclick={() => ondelete(label)}>✕</button
        >
      </li>
    {/each}
  </ul>
  <form onsubmit={submit}>
    <input bind:value={newName} maxlength={LABEL_NAME_MAX} placeholder={L.newLabel} aria-label={L.newLabel} />
    <ColorPicker value={newColor} onchange={(color) => (newColor = color)} />
    <button type="submit">{L.add}</button>
  </form>
  <div class="actions"><button onclick={onclose}>{L.close}</button></div>
</dialog>

<style>
  h2 { margin-top: 0; }
  ul { list-style: none; padding: 0; margin: 0 0 1rem; display: flex; flex-direction: column; gap: 0.75rem; }
  li, form { display: grid; grid-template-columns: 1fr auto; gap: 0.4rem; align-items: center; }
  li :global(.swatches), form :global(.swatches) { grid-column: 1 / -1; grid-row: 2; }
  /* Knopf neben das Namensfeld, Farben darunter – unabhängig von der Reihenfolge im Markup. */
  li > button, form > button { grid-column: 2; grid-row: 1; }
  form { border-top: 1px solid var(--border); padding-top: 1rem; }
</style>
```

`frontend/src/App.svelte` (vollständig):
```svelte
<script lang="ts">
  // Hülle: lädt Pläne, hält den geöffneten Plan und führt Änderungen über die API aus.
  // Nach jeder Änderung wird neu geladen – einfach und bei den Datenmengen schnell genug.
  import { onMount } from 'svelte';
  import Board from './components/Board.svelte';
  import ConfirmDialog from './components/ConfirmDialog.svelte';
  import LabelDialog from './components/LabelDialog.svelte';
  import PlanHeader from './components/PlanHeader.svelte';
  import Sidebar from './components/Sidebar.svelte';
  import { ApiError, getInfo } from './lib/api/client';
  import * as api from './lib/api/plans';
  import { L } from './lib/labels.de';
  import { moveBucket, pickStartPlan } from './lib/plans';
  import type { Bucket, Label, PlanChanges, PlanDetail, PlanSummary } from './lib/types';

  interface Confirmation {
    message: string;
    label: string;
    run: () => Promise<void>;
  }

  let version = $state<string | null>(null);
  let plans = $state<PlanSummary[]>([]);
  let plan = $state<PlanDetail | null>(null);
  let error = $state<string | null>(null);
  let showLabels = $state(false);
  let confirmation = $state<Confirmation | null>(null);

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
    plan = id === null ? null : await api.getPlan(id);
    await api.setCurrentPlan(id);
  }

  async function reloadPlan() {
    if (plan) plan = await api.getPlan(plan.id);
  }

  onMount(() =>
    attempt(async () => {
      const [info, list, current] = await Promise.all([
        getInfo(),
        api.listPlans(),
        api.getCurrentPlan(),
      ]);
      version = info.version;
      plans = list;
      await openPlan(pickStartPlan(list, current.plan_id));
    }),
  );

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
        await api.deletePlan(id);
        await refreshPlans();
        await openPlan(pickStartPlan(plans, null));
      },
    };
  }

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
        await reloadPlan();
      },
    };
  }

  function askDeleteLabel(label: Label) {
    confirmation = {
      message: L.confirmDeleteLabel(label.name),
      label: L.delete,
      run: async () => {
        await api.deleteLabel(label.id);
        await reloadPlan();
      },
    };
  }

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
      <Board
        {plan}
        onadd={addBucket}
        onrename={renameBucket}
        onmove={shiftBucket}
        ondelete={askDeleteBucket}
      />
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
    overflow: auto;
    min-width: 0;
  }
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

- [ ] **Prüfen:** `npm test; npm run check; npm run build` → 0 Fehler, 0 Warnungen.
  a11y-Warnungen nicht unterdrücken, sondern beheben.
- [ ] **Commit** (nach Freigabe) – `git commit -m "Oberfläche für Pläne, Buckets und Bezeichnungen"`

---

## Chunk 4: Abnahme

### Aufgabe 10: Ende-zu-Ende im Testordner

- [ ] Alle Prüfungen (Backend: ruff, pytest; Frontend: test, check, build) grün.
- [ ] Browserbetrieb mit `C:\Temp\meineaufgaben-test`, Vorschau öffnen und durchklicken:
  1. Plan „Haushalt“ anlegen → erscheint links markiert, Board zeigt „Zu erledigen“
  2. Buckets „In Arbeit“ und „Warten auf“ hinzufügen, „Warten auf“ nach links schieben,
     umbenennen, einen löschen (Rückfrage erscheint, Abbrechen und Löschen testen)
  3. Plan umbenennen, umfärben (Punkt in Seitenleiste und Kopf ändert sich)
  4. Bezeichnungen: zwei anlegen, eine umbenennen und umfärben, eine löschen (Rückfrage)
  5. Zweiten Plan anlegen, wechseln, ersten archivieren → wandert in „Archiviert (1)“,
     Badge „Archiviert“, „Wiederherstellen“ holt ihn zurück
  6. Seite neu laden → zuletzt geöffneter Plan ist wieder offen
  7. Fehlerfall: leeren Namen kann man nicht speichern (InlineEdit bricht ab)
  8. Hell und dunkel ansehen (Farbpunkte gut erkennbar), Konsole ohne Fehler
- [ ] Programmfenster im Testordner: Fenstertitel zeigt „<Plan> – MeineAufgaben“ und
  ändert sich beim Wechseln und Umbenennen.
- [ ] `docs/anleitung.md` um „Pläne“, „Buckets“, „Bezeichnungen“ ergänzen.
- [ ] `ROADMAP.md`: Plan 2 als erledigt markieren. Memory `projektstand.md` aktualisieren.

## Sicherheit in diesem Plan

| Punkt | Umsetzung |
|---|---|
| Eingaben | Pydantic mit `extra="forbid"`, Längen- und Leerprüfung, Farben nur aus Positivliste, Obergrenzen für Buckets/Bezeichnungen, Reihenfolge muss exakt die Bucket-Menge sein |
| SQL | nur ORM; Einstellungen nur mit Schlüsseln aus fester Liste (`KNOWN_KEYS`) |
| XSS | Namen nur als Text gerendert (Svelte escaped), kein `{@html}`; Farben werden nie als freier CSS-Text übernommen, sondern nur über die Palette |
| Große Zahlen | IDs außerhalb 64 Bit → 422 statt 500 |
| Löschen | immer mit Rückfrage; Sicherung vor dem Löschen folgt in Plan 5 |
