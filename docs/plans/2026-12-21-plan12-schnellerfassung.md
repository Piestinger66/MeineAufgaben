# Plan 12 – Schnellerfassung

> **Für KI-Werkzeuge:** Mit dem Skill `executing-plans` Schritt für Schritt abarbeiten, testgetrieben
> (`test-driven-development`). Schritte sind Checkboxen (`- [ ]`). Commits nur nach Freigabe durch
> den Nutzer.

**Ziel:** Neue Aufgaben direkt in der Übersicht und am Kalendertag anlegen, mit Wahl des Plans,
ohne erst in den Plan zu wechseln.

**Aufbau:** Ein neuer Endpunkt `POST /api/plans/{plan_id}/tasks` legt die Aufgabe in einem Schritt
an: erster Bucket (notfalls neu „Zu erledigen“), ganz oben, mit optionaler Fälligkeit, und merkt den
Plan als Vorauswahl (`quick_add_plan_id`). `GET /api/settings/quick-add-plan` liefert die aufgelöste
Vorauswahl. Im Frontend legt `OpenTasks.create` an; `QuickAdd.svelte` (Zeile der Übersicht) und
`CalendarQuickAdd.svelte` (Aufklappfeld am Tag) teilen sich `PlanSelect.svelte`. Keine neue
Abhängigkeit, keine Migration.

Entwurf: [design.md](../design.md), Abschnitt „Erweiterung: Schnellerfassung (Plan 12)“.

**Stand des Codes hier:** geschrieben am 2026-12-22 auf Basis von `cd8bfcd` (Release 1.5.0); noch
nicht erprobt. Zeilen- und Namensangaben vor dem Ändern kurz gegenprüfen.

## Dateien

| Datei | Aufgabe |
|---|---|
| `backend/meineaufgaben/schemas.py` | `QuickTaskCreate` |
| `backend/meineaufgaben/services/tasks.py` | `create_task_in_plan` |
| `backend/meineaufgaben/services/settings.py` | Schlüssel `quick_add_plan_id`, `quick_add_plan`, `remember_quick_add_plan` |
| `backend/meineaufgaben/api/tasks.py`, `api/settings.py` | Endpunkte |
| `backend/tests/test_api_quick_add.py` (neu) | Anlegen, Vorauswahl, Schutz |
| `frontend/src/lib/quickAdd.ts` (neu) + `quickAdd.test.ts` | `pickPlan`, `tomorrow` |
| `frontend/src/lib/api/tasks.ts`, `lib/api/settings.ts` (+ Tests) | `createTaskInPlan`, `getQuickAddPlan` |
| `frontend/src/lib/openTasks.svelte.ts` (+ Test) | `create`, `added`, `fresh`, `preferredPlanId` |
| `frontend/src/components/PlanSelect.svelte` (neu) | Auswahl mit Farbpunkt |
| `frontend/src/components/QuickAdd.svelte` (neu) | Eingabezeile der Übersicht |
| `frontend/src/components/CalendarQuickAdd.svelte` (neu) | Aufklappfeld am Kalendertag |
| `MyTasks.svelte`, `MyTaskRow.svelte`, `Calendar.svelte`, `CalendarDay.svelte`, `TaskChip.svelte`, `App.svelte`, `lib/labels.de.ts`, `app.css` | Einbindung, Taste `N`, Aufleuchten |
| `docs/anleitung.md`, `CHANGELOG.md`, `ROADMAP.md` | Doku |

## Entscheidungen

- **Eigener Endpunkt statt drei Anfragen.** Anlegen, Fälligkeit setzen und Vorauswahl merken in
  einem Commit: Es gibt keine halb angelegte Aufgabe ohne Datum (im Kalender unsichtbar), und das
  Frontend muss die Buckets fremder Pläne nicht kennen.
- **Vorauswahl wird beim Anlegen gemerkt, nicht per PUT.** Kein zusätzlicher Endpunkt, und gemerkt
  wird nur, was wirklich benutzt wurde. Den Rückfall (gemerkter Plan weg/archiviert → zuletzt
  geöffneter → erster aktiver) löst der Server auf; der Kalender filtert danach im Frontend
  zusätzlich ausgeblendete Pläne heraus (`pickPlan`).
- **Archivierter Plan → 422 `plan_archived`.** `DomainError` wird im Projekt einheitlich auf 422
  abgebildet (`main.py`); kein Sonderfall 409.
- **Neue Aufgaben umgehen die Suche** (`added`), bis man die Ansicht verlässt – sonst verschwände
  eine gerade erfasste Aufgabe, deren Titel nicht zum Suchtext passt, wortlos.
- **Aufleuchten** über `fresh` (ID der zuletzt angelegten Aufgabe), CSS-Animation 1,5 s, ohne
  Timer im Code: Die Klasse bleibt, die Animation läuft einmal. Bei `prefers-reduced-motion` nur ein
  statischer Rahmen.
- **„Ohne Datum“ aufklappen:** `<details>` bekommt `open={noDateOpen}`; `noDateOpen` wird `true`,
  wenn eine neue Aufgabe ohne Datum angelegt wird, und folgt sonst dem Nutzer (`ontoggle`).
- **Taste `N`:** In Übersicht und Kalender ruft `App.svelte` `overall?.quickAdd()` auf. Die Übersicht
  fokussiert die Zeile, der Kalender springt zu heute und öffnet das Feld am heutigen Tag.

## Sicherheit

| Gefahr | Abwehr |
|---|---|
| Zugriff anderer Programme/Webseiten auf die neuen Endpunkte | Sitzung, Pflicht-Header `X-MeineAufgaben: 1` und Origin wie überall (Tests: 401 ohne Sitzung, 403 ohne Header) |
| Unsinnige Eingaben | `plan_id: int` im Pfad; `title` über `Title` (getrimmt, Länge begrenzt, nicht leer); `due_date` strenges `date`; unbekannte Felder → 422 (`Input` mit `extra="forbid"`) |
| SQL-Injection | nur ORM; Einstellungsschlüssel fest in `KNOWN_KEYS` |
| Kaputter oder veralteter gespeicherter Wert | `quick_add_plan_id` nur als echtes `int` (kein `bool`), Plan muss existieren und aktiv sein, sonst Rückfall |
| Massenhaftes Anlegen | Aufgabengrenze `limits.MAX_TASKS` je Plan wie bei `create_task`; Bucket nur, wenn keiner da ist |
| XSS | Titel und Plannamen nur als Text, kein `{@html}`, CSP unverändert |
| Abhängigkeiten, Dateien, Shell | keine neuen Pakete, keine Datei- oder Shell-Zugriffe |

Security-Scan der Änderungen vor dem Release (Aufgabe 8, Start nach Bestätigung).

---

## Aufgabe 1: Backend – Aufgabe im Plan anlegen

**Dateien:** `schemas.py`, `services/tasks.py`, `services/settings.py`, `api/tasks.py`,
neu `backend/tests/test_api_quick_add.py`

- [x] **Schritt 1: Tests schreiben** – `backend/tests/test_api_quick_add.py`

```python
"""Schnellerfassung: Aufgabe direkt im Plan anlegen (Übersicht, Kalender)."""

from apiclient import anonymous_client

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
    assert anonymous_client(app).post(
        f"/api/plans/{plan_id}/tasks", json={"title": "X"}
    ).status_code == 401
    response = client.post(
        f"/api/plans/{plan_id}/tasks", json={"title": "X"}, headers={APP_HEADER: "0"}
    )
    assert response.status_code == 403
    assert tasks_of(client, plan_id) == []
```

Vorher prüfen: Pfad und Body von Bucket-Anlage und Bucket-Reihenfolge in `api/buckets.py`
(`POST /api/plans/{id}/buckets`, `PUT …/bucket-order`) und ggf. anpassen; `TITLE_MAX` statt `1000`
verwenden, falls die Grenze höher liegt.

- [x] **Schritt 2: Tests laufen lassen, Fehlschlag sehen** –
  `uv run --project backend pytest backend/tests/test_api_quick_add.py -q` → 404/405 für den
  neuen Pfad.

- [x] **Schritt 3: Schema** – in `schemas.py` unter `TaskCreate`:

```python
class QuickTaskCreate(Input):
    """Schnellerfassung in Übersicht und Kalender: Plan statt Bucket, Fälligkeit optional."""

    title: Title
    due_date: date | None = None
```

(`date` ist in `schemas.py` vermutlich schon importiert – prüfen.)

- [x] **Schritt 4: Einstellung** – in `services/settings.py`:

```python
QUICK_ADD_PLAN = "quick_add_plan_id"
```

in `KNOWN_KEYS` aufnehmen und

```python
def remember_quick_add_plan(session: Session, plan_id: int) -> None:
    """Ohne Commit: wird mit der neuen Aufgabe zusammen gespeichert."""
    _check_key(QUICK_ADD_PLAN)
    row = session.get(AppSetting, QUICK_ADD_PLAN)
    if row is None:
        session.add(AppSetting(key=QUICK_ADD_PLAN, value=json.dumps(plan_id)))
    else:
        row.value = json.dumps(plan_id)
```

`_write` committet selbst; deshalb hier eine Variante ohne Commit. Lieber `_write` um einen
Parameter `commit: bool = True` erweitern, als den Code zu verdoppeln – dann
`_write(session, QUICK_ADD_PLAN, plan_id, commit=False)`.

- [x] **Schritt 5: Dienst** – in `services/tasks.py`:

```python
def create_task_in_plan(session: Session, plan_id: int, data: QuickTaskCreate) -> Task:
    """Schnellerfassung: ganz oben in den ersten Bucket, notfalls in einen neuen
    „Zu erledigen“. Merkt den Plan als Vorauswahl – alles in einem Commit."""
    plan = get_plan(session, plan_id)
    if plan.archived:
        raise DomainError("plan_archived", "In einem archivierten Plan kann man nichts anlegen.")
    if not _has_room(session, plan.id):
        raise DomainError(
            "too_many_tasks", f"Ein Plan kann höchstens {limits.MAX_TASKS} Aufgaben haben."
        )
    bucket = session.scalar(
        select(Bucket).where(Bucket.plan_id == plan.id).order_by(Bucket.sort_order, Bucket.id)
    )
    if bucket is None:
        bucket = Bucket(plan_id=plan.id, name=DEFAULT_BUCKET_NAME, sort_order=0)
        session.add(bucket)
        session.flush()
    task = Task(
        plan_id=plan.id,
        bucket=bucket,
        title=data.title,
        due_date=data.due_date,
        sort_order=_top_of(session, bucket.id),
    )
    session.add(task)
    settings_service.remember_quick_add_plan(session, plan.id)
    session.commit()
    return task
```

Importe: `Bucket` aus `db.models`, `DEFAULT_BUCKET_NAME` aus `services.plans`, `QuickTaskCreate`,
`from meineaufgaben.services import settings as settings_service`. Auf Zirkelimport prüfen
(`settings` importiert `services.plans`, nicht `services.tasks` – sollte gehen). Falls `TaskOut`
`labels`/`checklist_items`/`links` nachlädt: wie bei `create_task` nichts weiter nötig.

- [x] **Schritt 6: Endpunkt** – in `api/tasks.py` neben `create_task`:

```python
@router.post("/plans/{plan_id}/tasks", status_code=201)
def create_task_in_plan(plan_id: int, data: QuickTaskCreate, session: SessionDep) -> TaskOut:
    """Schnellerfassung aus Übersicht und Kalender."""
    task = task_service.create_task_in_plan(session, plan_id, data)
    return TaskOut.model_validate(task)
```

- [x] **Schritt 7: Tests grün** – Datei aus Schritt 1, dann `uv run --project backend pytest -q`,
  `uv run ruff check meineaufgaben tests`, `uv run ruff format meineaufgaben tests` (im Ordner
  `backend`).

---

## Aufgabe 2: Backend – Vorauswahl lesen

**Dateien:** `services/settings.py`, `api/settings.py`, `schemas.py`, `tests/test_api_quick_add.py`

- [x] **Schritt 1: Tests ergänzen**

```python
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
    from meineaufgaben.db.models import AppSetting

    first = make_plan("A")
    for raw in ("true", '"1"', "{", "null"):
        session.merge(AppSetting(key="quick_add_plan_id", value=raw))
        session.commit()
        assert preferred(client) == first["id"]


def test_preference_needs_session(app):
    assert anonymous_client(app).get(URL).status_code == 401
```

Hinweis zu `test_broken_stored_value_falls_back`: `session` und `client` müssen dieselbe Datenbank
nutzen (beide aus `settings.data_dir`). Falls die `engine`-Fixture die Datenbank neu migriert,
bevor die App sie anlegt, Reihenfolge prüfen; notfalls den kaputten Wert über
`settings_service._write` in einer eigenen Sitzung auf `app.state.sessionmaker` setzen.

- [x] **Schritt 2: Fehlschlag sehen** (404 für den neuen Pfad)

- [x] **Schritt 3: Dienst** – in `services/settings.py`:

```python
def _active(session: Session, plan_id: object) -> Plan | None:
    if type(plan_id) is not int:  # bool ist auch int – bewusst ausschließen
        return None
    plan = session.get(Plan, plan_id)
    return plan if plan is not None and not plan.archived else None


def quick_add_plan(session: Session) -> Plan | None:
    """Vorauswahl der Schnellerfassung: zuletzt dort benutzter Plan, sonst der zuletzt
    geöffnete, sonst der erste aktive – jeweils nur, wenn er noch aktiv ist."""
    for candidate in (_read(session, QUICK_ADD_PLAN), _read(session, CURRENT_PLAN)):
        plan = _active(session, candidate)
        if plan is not None:
            return plan
    return session.scalar(
        select(Plan).where(Plan.archived.is_(False)).order_by(Plan.sort_order, Plan.id)
    )
```

(`select` aus `sqlalchemy` importieren.) `current_plan` kann bleiben wie es ist.

- [x] **Schritt 4: Schema und Endpunkt** – `schemas.py`:

```python
class QuickAddPlan(Output):
    plan_id: int | None
```

`api/settings.py`:

```python
@router.get("/quick-add-plan")
def read_quick_add_plan(session: SessionDep) -> QuickAddPlan:
    plan = settings_service.quick_add_plan(session)
    return QuickAddPlan(plan_id=None if plan is None else plan.id)
```

- [x] **Schritt 5: Grün** – pytest, ruff check, ruff format.

---

## Aufgabe 3: Frontend – Logik und API

**Dateien:** neu `lib/quickAdd.ts`, `lib/quickAdd.test.ts`; `lib/api/tasks.ts`,
`lib/api/settings.ts` (+ deren Tests); `lib/openTasks.svelte.ts`, `lib/openTasks.test.ts`;
`lib/labels.de.ts`

- [x] **Schritt 1: Tests** – `lib/quickAdd.test.ts`

```ts
import { describe, expect, it } from 'vitest';
import { pickPlan, tomorrow } from './quickAdd';
import type { PlanSummary } from './types';

const plan = (id: number): PlanSummary => ({ id, name: `P${id}`, color: 'blau', archived: false });

describe('pickPlan', () => {
  it('nimmt den bevorzugten Plan, wenn er angeboten wird', () => {
    expect(pickPlan([plan(1), plan(2)], 2)).toBe(2);
  });
  it('fällt auf den ersten angebotenen Plan zurück (z. B. im Kalender ausgeblendet)', () => {
    expect(pickPlan([plan(1), plan(3)], 2)).toBe(1);
    expect(pickPlan([plan(4)], null)).toBe(4);
  });
  it('liefert null ohne angebotene Pläne', () => {
    expect(pickPlan([], 2)).toBeNull();
  });
});

describe('tomorrow', () => {
  it('über Monats- und Jahreswechsel', () => {
    expect(tomorrow('2026-12-31')).toBe('2027-01-01');
    expect(tomorrow('2028-02-28')).toBe('2028-02-29');
  });
});
```

(Farbschlüssel `'blau'` an `ColorKey` anpassen.)

- [x] **Schritt 2: Umsetzung** – `lib/quickAdd.ts`

```ts
// Schnellerfassung: Vorauswahl des Plans und Datums-Abkürzungen.
import { addDays } from './calendar';
import type { PlanSummary } from './types';

/** Bevorzugter Plan, wenn er unter den angebotenen ist, sonst der erste angebotene. */
export function pickPlan(offered: PlanSummary[], preferred: number | null): number | null {
  if (offered.some((p) => p.id === preferred)) return preferred;
  return offered[0]?.id ?? null;
}

export const tomorrow = (today: string): string => addDays(today, 1);
```

- [x] **Schritt 3: API** – `lib/api/tasks.ts`:

```ts
/** Schnellerfassung: erster Bucket des Plans, ganz oben; merkt den Plan als Vorauswahl. */
export const createTaskInPlan = (
  planId: number,
  title: string,
  dueDate: string | null,
): Promise<Task> => request('POST', `/plans/${planId}/tasks`, { title, due_date: dueDate });
```

`lib/api/settings.ts`:

```ts
export const getQuickAddPlan = (): Promise<{ plan_id: number | null }> =>
  request('GET', '/settings/quick-add-plan');
```

Tests in `lib/api/tasks.test.ts` / `settings.test.ts` im vorhandenen Stil (Methode, Pfad, Body).

- [x] **Schritt 4: Store-Tests** – in `lib/openTasks.test.ts` (`vi.mock('./api/settings')` ergänzen):

```ts
  it('legt an, fügt ein, merkt den Plan und lässt die Aufgabe trotz Suche sichtbar', async () => {
    vi.mocked(taskApi.createTaskInPlan).mockResolvedValue(
      task({ id: 7, title: 'Zahnarzt', plan_id: 3, due_date: null }),
    );
    store.query = 'Müll';
    const ok = await store.create(3, 'Zahnarzt', null);
    expect(ok).toBe(true);
    expect(taskApi.createTaskInPlan).toHaveBeenCalledExactlyOnceWith(3, 'Zahnarzt', null);
    expect(store.visible.map((t) => t.id)).toEqual([2, 7]);
    expect(store.fresh).toBe(7);
    expect(store.preferredPlanId).toBe(3);
  });

  it('lässt bei Fehler alles, wie es war', async () => {
    vi.mocked(taskApi.createTaskInPlan).mockRejectedValue(new Error('voll'));
    const ok = await store.create(3, 'Zahnarzt', null);
    expect(ok).toBe(false);
    expect(store.tasks).toHaveLength(2);
    expect(errors).toHaveLength(1);
  });

  it('lädt die Vorauswahl', async () => {
    vi.mocked(settingsApi.getQuickAddPlan).mockResolvedValue({ plan_id: 5 });
    await store.loadPreferred();
    expect(store.preferredPlanId).toBe(5);
  });
```

- [x] **Schritt 5: Store** – in `OpenTasks`:

```ts
  /** hier neu angelegt – erscheinen auch bei laufender Suche, bis man die Ansicht verlässt */
  added = $state<number[]>([]);
  /** zuletzt angelegte Aufgabe – leuchtet kurz auf */
  fresh = $state<number | null>(null);
  /** Vorauswahl der Planwahl (Server löst den Rückfall auf) */
  preferredPlanId = $state<number | null>(null);

  get visible(): Task[] {
    const hidden = this.deps.deletion.hiddenId;
    return this.tasks.filter(
      (t) => t.id !== hidden && (this.added.includes(t.id) || matchesSearch(t, this.query)),
    );
  }

  loadPreferred = async () => {
    this.preferredPlanId = (await settingsApi.getQuickAddPlan()).plan_id;
  };

  /** true, wenn angelegt – sonst behält das Eingabefeld den Titel. */
  create = async (planId: number, title: string, due: string | null) => {
    let created = false;
    await this.deps.attempt(async () => {
      const task = await taskApi.createTaskInPlan(planId, title, due);
      this.tasks = [...this.tasks, task];
      this.added = [...this.added, task.id];
      this.fresh = task.id;
      this.preferredPlanId = planId;
      created = true;
    });
    return created;
  };
```

Bei 404 (Plan inzwischen gelöscht) zeigt `attempt` den Hinweis; zusätzlich im `catch` nichts tun –
das Neuladen der Planliste übernimmt `App.svelte` ohnehin bei 404? **Prüfen**; falls nicht, in
`create` bei `ApiError` mit Status 404 `this.loadPreferred()` aufrufen und die Ansicht über einen
neuen Rückruf `onplansgone` in `App.svelte` die Pläne neu laden lassen.

- [x] **Schritt 6: Texte** – `lib/labels.de.ts`:

```ts
  quickAddPlaceholder: 'Neue Aufgabe…',
  quickAddPlan: 'Plan für die neue Aufgabe',
  quickAddDue: 'Fällig am',
  quickAddToday: 'Heute',
  quickAddTomorrow: 'Morgen',
  quickAddDay: (day: string) => `Neue Aufgabe am ${day}`,
  quickAddNoPlan: 'Zuerst einen Plan anlegen',
```

(`L.today` gibt es schon – wiederverwenden, falls gleich.)

- [x] **Schritt 7: Prüfen** – `npx vitest run`, `npm run check` (im Ordner `frontend`).

---

## Aufgabe 4: Planwahl und Zeile der Übersicht

**Dateien:** neu `components/PlanSelect.svelte`, `components/QuickAdd.svelte`;
`components/MyTasks.svelte`, `components/MyTaskRow.svelte`, `app.css`

- [x] **Schritt 1: `PlanSelect.svelte`** – natives `<select>` (Tastatur, Barrierefreiheit gratis),
  davor ein Farbpunkt der gewählten Planfarbe (`colorCss(plan.color)`):

```svelte
<script lang="ts">
  // Auswahl des Plans für die Schnellerfassung; Farbpunkt zeigt die gewählte Planfarbe.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import type { PlanSummary } from '../lib/types';

  interface Props {
    plans: PlanSummary[];
    value: number | null;
  }
  let { plans, value = $bindable() }: Props = $props();
  const current = $derived(plans.find((p) => p.id === value));
</script>

<span class="plan-select">
  <span class="dot" style:background={current ? colorCss(current.color) : 'transparent'}></span>
  <select bind:value aria-label={L.quickAddPlan} title={L.quickAddPlan}>
    {#each plans as plan (plan.id)}
      <option value={plan.id}>{plan.name}</option>
    {/each}
  </select>
</span>
```

- [x] **Schritt 2: `QuickAdd.svelte`** – Zeile mit Titel, `PlanSelect`, `<input type="date">`,
  Knöpfe Heute/Morgen; Props `plans` (aktive), `preferred`, `today`,
  `oncreate(planId, title, due) => Promise<boolean>`. Verhalten:
  - `planId = $state(...)`, beim ersten Laden und wenn sich `plans`/`preferred` ändern und die
    aktuelle Wahl nicht mehr angeboten wird: `pickPlan(plans, preferred)`.
  - Enter im Titel: getrimmt leer → nichts; sonst `oncreate`, bei `true` Titel leeren und Fokus
    behalten (Plan und Datum bleiben).
  - Esc im Titel: Zeile leeren (Titel und Datum) und `e.preventDefault()` (wie die Suche, damit
    TaskPanel die Taste nicht auch nimmt).
  - Ohne Pläne: alle Felder `disabled`, Platzhalter `L.quickAddNoPlan`.
  - `export function focus()` für Taste `N`.
  - `maxlength` des Titels = Titelgrenze aus `lib/limits.ts`.

- [x] **Schritt 3: Einbau in `MyTasks.svelte`**
  - Über `.groups`: `<QuickAdd bind:this={quickAdd} plans={activePlans} preferred={store.preferredPlanId} {today} oncreate={create} />`
    mit `activePlans = $derived(plans.filter((p) => !p.archived))`.
  - `onMount`: zusätzlich `store.loadPreferred()` (im selben `attempt`, parallel zu `reload`).
  - `create`: `const ok = await store.create(...)`; bei `ok && due === null` → `noDateOpen = true`.
  - `<details open={noDateOpen} ontoggle={(e) => (noDateOpen = e.currentTarget.open)}>`.
  - `export function quickAdd() { quickAdd?.focus(); }`.
  - `MyTaskRow` bekommt `fresh={task.id === store.fresh}` → Klasse `fresh` an der Zeile.

- [x] **Schritt 4: Aufleuchten** – in `app.css` (Farben nur über Variablen):

```css
@keyframes fresh-glow {
  from { background: var(--accent-soft); }
  to { background: transparent; }
}
.fresh { animation: fresh-glow 1.5s ease-out; }
@media (prefers-reduced-motion: reduce) {
  .fresh { animation: none; outline: 2px solid var(--accent-soft); }
}
```

`--accent-soft` prüfen; fehlt es, in `app.css` mit `light-dark()` ergänzen.

- [x] **Schritt 5: Prüfen** – `npm run check`, `npx vitest run`.

---

## Aufgabe 5: Kalender

**Dateien:** neu `components/CalendarQuickAdd.svelte`; `components/CalendarDay.svelte`,
`components/Calendar.svelte`, `components/TaskChip.svelte`

- [x] **Schritt 1: `CalendarQuickAdd.svelte`** – Aufklappfeld (absolut positioniert unter der
  Tageszahl, `z-index` über den Chips, `role="dialog"`, `aria-label={L.quickAddDay(dayLabel(day))}`):
  Titel + `PlanSelect`. Props `day`, `plans` (eingeblendete aktive), `preferred`,
  `oncreate(planId, title) => Promise<boolean>`, `onclose()`.
  - Öffnet mit Fokus im Titel (`$effect` → `input.focus()`).
  - Enter: wie in der Übersicht, Feld bleibt offen.
  - Esc: `onclose()` (mit `preventDefault`); Fokus zurück auf das „+“ des Tages.
  - Klick daneben: `pointerdown` auf `window`, außerhalb des Feldes → `onclose()`.
  - Fokus verlässt das Feld (`focusout` mit `relatedTarget` außerhalb) → `onclose()`.

- [x] **Schritt 2: `CalendarDay.svelte`** – neue Props `quickPlans: PlanSummary[]`,
  `preferred: number | null`, `adding: boolean`, `onadd: () => void`, `oncloseadd: () => void`,
  `oncreate: (planId: number, title: string) => Promise<boolean>`, `freshId: number | null`.
  - Neben `.number` ein `<button class="add" aria-label={L.quickAddDay(dayLabel(day))}>+</button>`,
    nur wenn `quickPlans.length > 0`. Sichtbar per CSS bei `.day:hover`, `.day:focus-within` und
    `adding`; sonst `opacity: 0` (bleibt in der Tab-Reihenfolge, wird bei Fokus sichtbar).
  - `{#if adding}<CalendarQuickAdd …/>{/if}`.
  - `TaskChip` bekommt `fresh={task.id === freshId}`.
  - Achtung `dndzone`: Das „+“ und das Feld liegen **außerhalb** von `.tasks`, sonst behandelt
    svelte-dnd-action sie als Ziehobjekte.

- [x] **Schritt 3: `Calendar.svelte`**
  - `let addingDay = $state<string | null>(null)`; nur ein Feld zur Zeit.
  - `quickPlans = $derived(shownPlans)` an jeden Tag.
  - `create(day)` → `store.create(planId, title, day)`.
  - `onMount`: `store.loadPreferred()` mit in `Promise.all`.
  - `export function quickAdd() { show(today); addingDay = today; }`.
  - Beim Wechsel des Zeitraums (`show`) `addingDay = null`.

- [x] **Schritt 4: Prüfen** – `npm run check`, `npx vitest run`.

---

## Aufgabe 6: Taste `N` und Verdrahtung

**Dateien:** `App.svelte`

- [x] **Schritt 1:** In `onshortcut` den Zweig für Übersicht/Kalender ändern:

```ts
    if (mode !== 'plan') {
      e.preventDefault();
      if (shortcut === 'search') overall?.focusSearch();
      else overall?.quickAdd();
      return;
    }
```

Typ von `overall` (Vereinigung aus `MyTasks` und `Calendar`) bekommt damit `quickAdd`; beide
Komponenten exportieren die Funktion.

- [x] **Schritt 2:** `lib/shortcuts.ts` prüfen: `N` darf nicht greifen, solange ein Eingabefeld den
  Fokus hat (sonst landet „n“ nicht im Titel). Vermutlich schon so – Test in `shortcuts.test.ts`
  ansehen, sonst ergänzen.

- [x] **Schritt 3:** `npm run check`, `npx vitest run`, `npm run build`.

---

## Aufgabe 7: Abnahme

- [x] **Schritt 1: Gesamtprüfung** – Backend: `uv run --project backend pytest -q`, ruff check/format.
  Frontend: `npx vitest run`, `npm run check`, `npm run build`.

- [x] **Schritt 2: Browserabnahme im Testordner** (nie `data/`):

```powershell
$env:MEINEAUFGABEN_DATA_DIR = "C:\Temp\meineaufgaben-test"
uv run python -m meineaufgaben.beispiel
uv run python -m meineaufgaben
```

  Prüfen, hell und dunkel:
  - Übersicht: anlegen ohne Datum → „Ohne Datum“ klappt auf, Zeile leuchtet; mit Heute/Morgen →
    richtige Gruppe; Plan bleibt gewählt; Enter mit leerem Titel tut nichts; Esc leert.
  - Suche „xyz“, dann anlegen → neue Aufgabe sichtbar; nach Ansichtswechsel weg (passt ja nicht).
  - Taste `N` in Übersicht und Kalender; `N` beim Tippen im Titel schreibt nur „n“.
  - Kalender Monat und Woche: „+“ bei Hover und per Tab, Feld öffnet am Tag, Enter legt an und
    bleibt offen, Esc schließt mit Fokus zurück auf „+“, Klick daneben schließt; Ziehen von
    Aufgaben funktioniert weiterhin.
  - Plan im Kalender ausblenden → nicht in der Planwahl; alle ausgeblendet → kein „+“.
  - Plan archivieren, in dem zuletzt erfasst wurde → Vorauswahl springt um.
  - Ohne Pläne (leerer Testordner) → Zeile gesperrt mit Hinweis.
  - Aufgabengrenze: Fehlermeldung, Titel bleibt stehen (per Test bereits abgedeckt; hier nur Optik
    der Hinweisleiste, falls leicht herstellbar).

- [x] **Schritt 3: Handtest durch den Nutzer im Programmfenster** – Übersicht und Kalender je
  eine Aufgabe anlegen, Neustart: Vorauswahl ist der zuletzt benutzte Plan.

---

## Aufgabe 8: Doku, Security-Scan, Release

- [x] `docs/anleitung.md`: Abschnitt „Schnell erfassen“ in Übersicht und Kalender (Zeile, „+“,
  Taste `N`, Planwahl, erster Bucket)
- [x] `CHANGELOG.md` unter `[Unreleased]` → „Neu: Schnellerfassung in Übersicht und Kalender“
- [x] `ROADMAP.md`: Plan 12 aus „Geplant“ in die Tabelle „Nach 1.0“ mit ✓ und Ergebnis
- [x] `design.md`, Abschnitt Plan 12: Abweichungen vom Entwurf nachtragen
- [x] `docs/sicherheit.md`: neuer Endpunkt erwähnen, falls dort Endpunkte aufgezählt sind
- [ ] Security-Scan der Änderungen seit `8d5fe4f` (nach Bestätigung durch den Nutzer), Befunde beheben
- [ ] Version 1.6.0 an allen drei Stellen, `uv lock`, `npm install --package-lock-only`;
  Commit und Tag nur nach Freigabe
