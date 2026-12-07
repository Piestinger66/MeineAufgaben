# Plan 7 – Meine Aufgaben: Umsetzungsplan

> **Für ausführende Agenten:** Mit superpowers:executing-plans Schritt für Schritt abarbeiten.
> Commits nur nach Freigabe des Nutzers; Push nur auf ausdrückliche Anfrage.

**Ziel:** Eine Ansicht „Meine Aufgaben“ zeigt die offenen Aufgaben aller nicht archivierten
Pläne als Tagesblick, gruppiert nach Fälligkeit (Überfällig, Heute, Diese Woche, Später,
Ohne Datum). Man kann dort suchen, abhaken und das bekannte Seitenpanel öffnen. Das Programm
merkt sich, ob zuletzt ein Plan oder „Meine Aufgaben“ offen war.

**Architektur:** Das Backend liefert die offenen Aufgaben über einen neuen lesenden Endpunkt
`GET /api/my-tasks` (bestehendes `TaskOut`, kein neues Schema, **keine Migration**). Gruppieren
und Sortieren laufen im Frontend in der reinen Funktion `groupByDue` (`lib/myTasks.ts`). Sie nutzt
`weekRange` aus `lib/view.ts`, damit „Diese Woche“ genau dem Filter entspricht. Die Ansicht ist die
eigene Komponente `MyTasks.svelte`, `App.svelte` schaltet nur zwischen Plan und „Meine Aufgaben“
um. Das Löschen mit Rückgängig wird aus `App.svelte` in den Baustein `PendingDelete` gezogen,
den beide Ansichten nutzen. So gibt es weiterhin genau **eine** wartende Löschung im Programm.

**Tech-Stack:** wie bisher (FastAPI, SQLAlchemy, Svelte 5, vitest, pytest), keine neue Bibliothek.

Entwurf: [docs/design.md](../design.md), Abschnitt „Erweiterung: Meine Aufgaben (Plan 7)“.

## Entscheidungen (mit dem Nutzer abgestimmt am 2026-12-07)

| Frage | Entscheidung |
|---|---|
| Zweck | Tagesblick „Was steht an?“ über alle aktiven Pläne, gruppiert nach Fälligkeit |
| Bedienung | Abhaken und Seitenpanel. Neue Aufgaben nur im Plan, `N` ist hier ohne Wirkung |
| Umfang | offene Aufgaben (nicht begonnen und in Arbeit), archivierte Pläne nie; „Ohne Datum“ eingeklappt |
| Abhaken | Die Aufgabe bleibt durchgestrichen stehen, bis man die Ansicht verlässt, und ein zweiter Klick nimmt es zurück. Das ersetzt ein Rückgängig, das es beim Abhaken nicht gibt |
| Gruppen | Überfällig (vor heute) · Heute · Diese Woche (nach heute bis Sonntag) · Später · Ohne Datum; leere Gruppen ausgeblendet |
| Sortierung in der Gruppe | Fälligkeit, dann Priorität (dringend zuerst), dann Titel |
| Datum im offenen Panel ändern | Die Zeile wechselt die Gruppe erst nach dem Schließen des Panels |
| Kopfzeile | Titel und Suche (`/`), kein Filtermenü, kein Board/Liste-Umschalter |
| Zeile | Abhak-Kreis, Titel, Farbpunkt + Planname, Priorität (nur dringend/wichtig), Fälligkeit, Checklistenstand |
| Gemerkte Ansicht | neue Einstellung `current_view` (`plan` \| `my_tasks`). `PUT current-plan` setzt sie auf `plan`, damit beim Öffnen eines Plans eine Anfrage genügt |
| Fenstertitel | „Meine Aufgaben – MeineAufgaben“ |

## API

| Methode | Pfad | Inhalt |
|---|---|---|
| GET | `/api/my-tasks` | `TaskOut[]`: offene Aufgaben nicht archivierter Pläne, sortiert nach Fälligkeit (ohne Datum zuletzt), dann ID |
| GET / PUT | `/api/settings/current-view` | `{ "view": "plan" \| "my_tasks" }`, Standard `plan`. Andere Werte ergeben 422. PUT setzt den Fenstertitel |

`app_setting.key = "current_view"`. Ist der gespeicherte Wert kaputt, liefert GET `plan`.

## Dateien

| Datei | Aufgabe |
|---|---|
| `backend/meineaufgaben/services/tasks.py` | + `list_open_tasks` |
| `backend/meineaufgaben/api/tasks.py` | + `GET /api/my-tasks` |
| `backend/meineaufgaben/schemas.py` | + `ViewMode`, `CurrentView` |
| `backend/meineaufgaben/services/settings.py` | + `current_view`, `set_current_view`; `set_current_plan` setzt `plan` |
| `backend/meineaufgaben/api/settings.py` | + `GET/PUT /current-view` |
| `backend/tests/test_api_my_tasks.py` | neu |
| `backend/tests/test_api_settings.py` | + Tests für `current-view` |
| `frontend/src/lib/types.ts` | + `ViewMode` |
| `frontend/src/lib/labels.de.ts` | + Texte |
| `frontend/src/lib/api/myTasks.ts` (+ Test) | neu: `listMyTasks` |
| `frontend/src/lib/api/settings.ts` (+ Test) | + `getCurrentView`, `setCurrentView` |
| `frontend/src/lib/myTasks.ts` (+ Test) | neu: `dueGroup`, `groupByDue` |
| `frontend/src/lib/pendingDelete.svelte.ts` (+ Test) | neu: Löschen mit Rückgängig, eine wartende Löschung |
| `frontend/src/lib/leave.ts` | Parametertyp auf `{ flush(): unknown }` lockern |
| `frontend/src/components/MyTaskRow.svelte` | neu: eine Zeile |
| `frontend/src/components/MyTasks.svelte` | neu: die Ansicht |
| `frontend/src/components/Sidebar.svelte` | + Eintrag „Meine Aufgaben“ |
| `frontend/src/App.svelte` | `PendingDelete` nutzen, Modus Plan/Meine Aufgaben, Start, Tastenkürzel |
| `docs/anleitung.md`, `ROADMAP.md`, `CHANGELOG.md` | Doku |

Befehle (aus dem Projektordner):
- Backend: `cd backend; uv run pytest -q` und `uv run ruff check .`
- Frontend: `cd frontend; npm test`, `npm run check`, `npm run build`

---

## Chunk 1: Backend

### Aufgabe 1: Offene Aufgaben aller aktiven Pläne

**Dateien:** Test `backend/tests/test_api_my_tasks.py` (neu); `services/tasks.py`; `api/tasks.py`

- [ ] **Schritt 1: Fehlschlagende Tests schreiben**

```python
"""Ansicht „Meine Aufgaben“: offene Aufgaben aller nicht archivierten Pläne."""

import time
from datetime import date

from apiclient import anonymous_client
from sqlalchemy.orm import Session

from meineaufgaben.db.models import Task

URL = "/api/my-tasks"


def ids(response) -> list[int]:
    assert response.status_code == 200, response.text
    return [task["id"] for task in response.json()]


def first_bucket(plan) -> int:
    return plan["buckets"][0]["id"]


def test_open_tasks_of_all_active_plans(client, make_plan, make_task):
    home, job = make_plan("Haushalt"), make_plan("Job")
    window = make_task(first_bucket(home), "Fenster")
    report = make_task(first_bucket(job), "Bericht")
    assert sorted(ids(client.get(URL))) == sorted([window["id"], report["id"]])


def test_completed_tasks_are_left_out(client, make_plan, make_task):
    bucket = first_bucket(make_plan())
    done = make_task(bucket, "Fertig")
    started = make_task(bucket, "Begonnen")
    client.patch(f"/api/tasks/{done['id']}", json={"progress": "completed"})
    client.patch(f"/api/tasks/{started['id']}", json={"progress": "in_progress"})
    assert ids(client.get(URL)) == [started["id"]]


def test_archived_plans_are_left_out(client, make_plan, make_task):
    active, archived = make_plan("Aktiv"), make_plan("Alt")
    kept = make_task(first_bucket(active))
    make_task(first_bucket(archived))
    client.patch(f"/api/plans/{archived['id']}", json={"archived": True})
    assert ids(client.get(URL)) == [kept["id"]]


def test_sorted_by_due_date_without_date_last(client, make_plan, make_task):
    bucket = first_bucket(make_plan())
    later, none, soon = (make_task(bucket, title) for title in ("Später", "Ohne", "Bald"))
    client.patch(f"/api/tasks/{later['id']}", json={"due_date": "2027-01-10"})
    client.patch(f"/api/tasks/{soon['id']}", json={"due_date": "2026-12-24"})
    assert ids(client.get(URL)) == [soon["id"], later["id"], none["id"]]


def test_labels_and_checklist_are_included(client, make_plan, make_task):
    plan = make_plan()
    task = make_task(first_bucket(plan))
    label = client.post(
        f"/api/plans/{plan['id']}/labels", json={"name": "Steuer", "color": "rot"}
    ).json()
    client.patch(f"/api/tasks/{task['id']}", json={"label_ids": [label["id"]]})
    client.post(f"/api/tasks/{task['id']}/checklist", json={"text": "Belege"})
    (body,) = client.get(URL).json()
    assert body["label_ids"] == [label["id"]]
    assert [item["text"] for item in body["checklist_items"]] == ["Belege"]


def test_no_plans_gives_empty_list(client):
    assert ids(client.get(URL)) == []


def test_needs_session(app):
    assert anonymous_client(app).get(URL).status_code == 401


def test_many_tasks_answer_quickly(client, make_plan, engine):
    """Lasttest: 5.000 offene Aufgaben (Höchstzahl eines Plans) über zwei Pläne."""
    plans = [make_plan("Eins"), make_plan("Zwei")]
    with Session(engine) as session:
        session.add_all(
            Task(
                plan_id=plan["id"],
                bucket_id=first_bucket(plan),
                title=f"Aufgabe {i}",
                due_date=date(2027, 1, 1 + i % 28) if i % 3 else None,
                sort_order=i,
            )
            for i in range(2500)
            for plan in plans
        )
        session.commit()
    start = time.perf_counter()
    assert len(ids(client.get(URL))) == 5000
    assert time.perf_counter() - start < 3.0  # großzügig, CI-Rechner sind langsamer
```

- [ ] **Schritt 2: Tests laufen lassen – müssen fehlschlagen**

Run: `cd backend; uv run pytest tests/test_api_my_tasks.py -q`
Erwartet: FAIL (404 für `/api/my-tasks`). Ausnahme: `test_needs_session` ist schon grün, weil die
Sitzungsprüfung vor dem Routing greift. Das ist in Ordnung, der Test sichert die Prüfung ab.

- [ ] **Schritt 3: Service umsetzen** – in `backend/meineaufgaben/services/tasks.py`, Import
`Plan` ergänzen (`from meineaufgaben.db.models import Label, Plan, Progress, Task, utcnow`):

```python
def list_open_tasks(session: Session) -> list[Task]:
    """Offene Aufgaben aller nicht archivierten Pläne – Ansicht „Meine Aufgaben“.
    Nach Fälligkeit sortiert, ohne Datum zuletzt; die Feinsortierung macht das Frontend."""
    query = (
        select(Task)
        .join(Plan, Task.plan_id == Plan.id)
        .where(Plan.archived.is_(False), Task.progress != Progress.COMPLETED)
        .options(selectinload(Task.labels), selectinload(Task.checklist_items))
        .order_by(Task.due_date.is_(None), Task.due_date, Task.id)
    )
    return list(session.scalars(query))
```

- [ ] **Schritt 4: Endpunkt** – in `backend/meineaufgaben/api/tasks.py` nach `list_tasks`:

```python
@router.get("/my-tasks")
def list_my_tasks(session: SessionDep) -> list[TaskOut]:
    """Offene Aufgaben aller aktiven Pläne (Ansicht „Meine Aufgaben“)."""
    return [TaskOut.model_validate(task) for task in task_service.list_open_tasks(session)]
```

- [ ] **Schritt 5: Tests laufen lassen – müssen grün sein**

Run: `uv run pytest tests/test_api_my_tasks.py -q` → alle PASS; dann `uv run pytest -q` (alles grün).

### Aufgabe 2: Gemerkte Ansicht `current_view`

**Dateien:** `schemas.py`, `services/settings.py`, `api/settings.py`; Test `tests/test_api_settings.py`

- [ ] **Schritt 1: Fehlschlagende Tests** – am Ende von `backend/tests/test_api_settings.py`
anhängen (nutzt die dortigen Fixtures `client` und `titles`):

```python
VIEW_URL = "/api/settings/current-view"


def test_current_view_is_plan_at_start(client):
    assert client.get(VIEW_URL).json() == {"view": "plan"}


def test_my_tasks_view_is_remembered_and_shown_in_title(client, titles):
    assert client.put(VIEW_URL, json={"view": "my_tasks"}).json() == {"view": "my_tasks"}
    assert client.get(VIEW_URL).json() == {"view": "my_tasks"}
    assert titles[-1] == "Meine Aufgaben – MeineAufgaben"


def test_back_to_plan_view_shows_current_plan_in_title(client, make_plan, titles):
    plan = make_plan()
    client.put(URL, json={"plan_id": plan["id"]})
    client.put(VIEW_URL, json={"view": "my_tasks"})
    assert titles[-1] == "Meine Aufgaben – MeineAufgaben"
    client.put(VIEW_URL, json={"view": "plan"})
    assert titles[-1] == "Haushalt – MeineAufgaben"


def test_opening_a_plan_switches_view_to_plan(client, make_plan):
    plan = make_plan()
    client.put(VIEW_URL, json={"view": "my_tasks"})
    client.put(URL, json={"plan_id": plan["id"]})
    assert client.get(VIEW_URL).json() == {"view": "plan"}


def test_unknown_view_is_rejected(client):
    assert client.put(VIEW_URL, json={"view": "kalender"}).status_code == 422
    assert client.get(VIEW_URL).json() == {"view": "plan"}


def test_broken_stored_view_reads_as_plan(client, engine):
    with Session(engine) as session:
        session.add(AppSetting(key="current_view", value='"unsinn"'))
        session.commit()
    assert client.get(VIEW_URL).json() == {"view": "plan"}
```

Import oben ergänzen: `from sqlalchemy.orm import Session`. `AppSetting` ist schon importiert.

- [ ] **Schritt 2: Tests laufen lassen – müssen fehlschlagen**

Run: `uv run pytest tests/test_api_settings.py -q` → die neuen Tests FAIL (404/405).

- [ ] **Schritt 3: Schema** – in `schemas.py` bei `CurrentPlan`:

```python
ViewMode = Literal["plan", "my_tasks"]


class CurrentView(Input):
    view: ViewMode
```

- [ ] **Schritt 4: Service** – in `services/settings.py`:

```python
CURRENT_VIEW = "current_view"
KNOWN_KEYS = frozenset({CURRENT_PLAN, CURRENT_VIEW, THEME})
```

```python
def set_current_plan(session: Session, plan_id: int | None) -> Plan | None:
    """Merkt den geöffneten Plan (und damit die Ansicht „Plan“). Unbekannte ID:
    NotFoundError, nichts wird geändert."""
    plan = None if plan_id is None else get_plan(session, plan_id)
    _write(session, CURRENT_PLAN, plan_id)
    _write(session, CURRENT_VIEW, "plan")
    return plan


def current_view(session: Session) -> ViewMode:
    """Zuletzt offene Ansicht; ohne (gültigen) gespeicherten Wert „plan“."""
    try:
        return CurrentView(view=_read(session, CURRENT_VIEW)).view
    except ValidationError:
        return "plan"


def set_current_view(session: Session, view: ViewMode) -> ViewMode:
    _write(session, CURRENT_VIEW, view)
    return view
```

Import ergänzen: `from meineaufgaben.schemas import CurrentView, PlanView, Theme, ThemeSetting, ViewMode`.

- [ ] **Schritt 5: API** – in `api/settings.py`:

```python
MY_TASKS_TITLE = "Meine Aufgaben"


@router.get("/current-view")
def read_current_view(session: SessionDep) -> CurrentView:
    return CurrentView(view=settings_service.current_view(session))


@router.put("/current-view")
def set_current_view(data: CurrentView, session: SessionDep, request: Request) -> CurrentView:
    view = settings_service.set_current_view(session, data.view)
    if view == "my_tasks":
        show_plan_in_title(request, MY_TASKS_TITLE)
    else:
        plan = settings_service.current_plan(session)
        show_plan_in_title(request, None if plan is None else plan.name)
    return CurrentView(view=view)
```

Import: `from meineaufgaben.schemas import CurrentPlan, CurrentView, PlanView, ThemeSetting`.

- [ ] **Schritt 6: Tests grün, alles grün, ruff**

Run: `uv run pytest -q` und `uv run ruff check .` → grün, keine Befunde.

---

## Chunk 2: Frontend-Logik

### Aufgabe 3: Typen, Texte, API

**Dateien:** `lib/types.ts`, `lib/labels.de.ts`, `lib/api/myTasks.ts` (+ `.test.ts`), `lib/api/settings.ts` (+ Test)

- [ ] **Schritt 1: Fehlschlagende Tests**

`frontend/src/lib/api/myTasks.test.ts` (neu, Muster wie `settings.test.ts`):

```ts
import { afterEach, describe, expect, it, vi } from 'vitest';
import { listMyTasks } from './myTasks';

describe('API für Meine Aufgaben', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('listMyTasks', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('[]', { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    expect(await listMyTasks()).toEqual([]);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/my-tasks');
    expect(init.method).toBe('GET');
  });
});
```

In `settings.test.ts` die `it.each`-Tabelle ergänzen:

```ts
    ['getCurrentView', () => api.getCurrentView(), 'GET', '/api/settings/current-view', undefined],
    [
      'setCurrentView',
      () => api.setCurrentView('my_tasks'),
      'PUT',
      '/api/settings/current-view',
      { view: 'my_tasks' },
    ],
```

- [ ] **Schritt 2:** `cd frontend; npm test` → FAIL (Module/Funktionen fehlen).

- [ ] **Schritt 3: Umsetzen**

`lib/types.ts`: `export type ViewMode = 'plan' | 'my_tasks';`

`lib/api/myTasks.ts`:

```ts
// API für die Ansicht „Meine Aufgaben“: offene Aufgaben aller aktiven Pläne.
import type { Task } from '../types';
import { request } from './client';

export const listMyTasks = (): Promise<Task[]> => request('GET', '/my-tasks');
```

`lib/api/settings.ts` (Kopfkommentar um „zuletzt offene Ansicht“ ergänzen):

```ts
export const getCurrentView = (): Promise<{ view: ViewMode }> =>
  request('GET', '/settings/current-view');
export const setCurrentView = (view: ViewMode): Promise<{ view: ViewMode }> =>
  request('PUT', '/settings/current-view', { view });
```

`lib/labels.de.ts` im Objekt `L`:

```ts
  myTasks: 'Meine Aufgaben',
  dueGroups: {
    overdue: 'Überfällig',
    today: 'Heute',
    this_week: 'Diese Woche',
    later: 'Später',
    no_date: 'Ohne Datum',
  },
  groupWithCount: (name: string, count: number) => `${name} (${count})`,
  noOpenTasks: 'Keine offenen Aufgaben.',
  noSearchMatches: 'Keine offene Aufgabe passt zur Suche.',
```

- [ ] **Schritt 4:** `npm test` → grün.

### Aufgabe 4: Gruppieren nach Fälligkeit

**Dateien:** `lib/myTasks.ts` (neu), Test `lib/myTasks.test.ts` (neu)

- [ ] **Schritt 1: Fehlschlagende Tests**

```ts
import { describe, expect, it } from 'vitest';
import { dueGroup, groupByDue } from './myTasks';
import type { Task } from './types';

const WED = '2026-12-09'; // Mittwoch; Woche Mo 07.12. – So 13.12.

function task(fields: Partial<Task> = {}): Task {
  return {
    id: 1, uid: 'u', plan_id: 1, bucket_id: 1, title: 'Aufgabe', notes: '',
    progress: 'not_started', priority: 'medium', start_date: null, due_date: null,
    sort_order: 0, completed_at: null, label_ids: [], checklist_items: [],
    ...fields,
  };
}
const summary = (groups: ReturnType<typeof groupByDue>) =>
  groups.map((g) => [g.group, g.tasks.map((t) => t.id)]);

describe('dueGroup', () => {
  it.each([
    ['2026-12-08', 'overdue'],
    [WED, 'today'],
    ['2026-12-10', 'this_week'],
    ['2026-12-13', 'this_week'], // Sonntag gehört noch dazu
    ['2026-12-14', 'later'], // nächster Montag
    [null, 'no_date'],
  ] as const)('%s → %s', (due, group) => {
    expect(dueGroup(due, WED)).toBe(group);
  });

  it('am Sonntag ist „Diese Woche“ leer, Montag ist „Später“', () => {
    expect(dueGroup('2026-12-14', '2026-12-13')).toBe('later');
  });

  it('über den Jahreswechsel', () => {
    // Mi 30.12.2026 → Woche bis So 03.01.2027
    expect(dueGroup('2027-01-03', '2026-12-30')).toBe('this_week');
    expect(dueGroup('2027-01-04', '2026-12-30')).toBe('later');
  });

  it('über den Monatswechsel', () => {
    // Mo 30.11.2026 → Woche bis So 06.12.2026
    expect(dueGroup('2026-12-06', '2026-11-30')).toBe('this_week');
  });
});

describe('groupByDue', () => {
  it('feste Reihenfolge der Gruppen, leere fehlen', () => {
    const groups = groupByDue(
      [
        task({ id: 1, due_date: null }),
        task({ id: 2, due_date: '2026-12-01' }),
        task({ id: 3, due_date: '2027-02-01' }),
      ],
      WED,
    );
    expect(summary(groups)).toEqual([
      ['overdue', [2]],
      ['later', [3]],
      ['no_date', [1]],
    ]);
  });

  it('sortiert nach Fälligkeit, Priorität, Titel', () => {
    const groups = groupByDue(
      [
        task({ id: 1, due_date: '2027-03-01', priority: 'low', title: 'A' }),
        task({ id: 2, due_date: '2027-02-01', priority: 'low', title: 'Z' }),
        task({ id: 3, due_date: '2027-03-01', priority: 'urgent', title: 'Z' }),
        task({ id: 4, due_date: '2027-03-01', priority: 'low', title: 'Ä' }),
      ],
      WED,
    );
    expect(summary(groups)).toEqual([['later', [2, 3, 1, 4]]]);
  });

  it('erledigte fehlen, außer sie wurden hier abgehakt (keep)', () => {
    const tasks = [
      task({ id: 1, progress: 'completed' }),
      task({ id: 2, progress: 'completed' }),
      task({ id: 3, progress: 'in_progress' }),
    ];
    expect(summary(groupByDue(tasks, WED, { keep: [2] }))).toEqual([['no_date', [2, 3]]]);
  });

  it('abgehakte bleiben in ihrer Gruppe, auch wenn überfällig', () => {
    const tasks = [task({ id: 1, progress: 'completed', due_date: '2026-12-01' })];
    expect(summary(groupByDue(tasks, WED, { keep: [1] }))).toEqual([['overdue', [1]]]);
  });

  it('die Aufgabe im offenen Panel bleibt in der Gruppe ihres alten Datums', () => {
    const tasks = [task({ id: 1, due_date: '2027-05-01' }), task({ id: 2, due_date: WED })];
    const frozen = { id: 1, due: WED };
    expect(summary(groupByDue(tasks, WED, { frozen }))).toEqual([['today', [1, 2]]]);
  });
});
```

Bei Titelgleichstand entscheidet die ID. Titel werden deutsch verglichen (`localeCompare` mit
`de-DE`): `A` vor `Ä`, Umlaute nicht hinter `Z` wie beim Codepunkt-Vergleich.

- [ ] **Schritt 2:** `npm test -- myTasks` → FAIL (Modul fehlt).

- [ ] **Schritt 3: Umsetzen** – `frontend/src/lib/myTasks.ts`:

```ts
// Ansicht „Meine Aufgaben“: offene Aufgaben aller Pläne nach Fälligkeit gruppieren – reine Logik.
import { PRIORITY_ORDER } from './tasks';
import type { Task } from './types';
import { weekRange } from './view';

export type DueGroup = 'overdue' | 'today' | 'this_week' | 'later' | 'no_date';
export const DUE_GROUPS: readonly DueGroup[] = ['overdue', 'today', 'this_week', 'later', 'no_date'];

export interface TaskGroup {
  group: DueGroup;
  tasks: Task[];
}

export interface GroupOptions {
  /** Hier abgehakt: bleiben (durchgestrichen) stehen, bis man die Ansicht verlässt. */
  keep?: readonly number[];
  /** Aufgabe im offenen Panel: zählt mit ihrem Datum beim Öffnen, damit sie beim Tippen
   *  nicht in eine andere Gruppe springt. */
  frozen?: { id: number; due: string | null } | null;
}

/** „Diese Woche“ heißt wie beim Filter: nach heute bis einschließlich Sonntag. ISO-Daten
 *  lassen sich als Text vergleichen. */
export function dueGroup(due: string | null, today: string): DueGroup {
  if (due === null) return 'no_date';
  if (due < today) return 'overdue';
  if (due === today) return 'today';
  return due <= weekRange(today).end ? 'this_week' : 'later';
}

function compareDue(a: string | null, b: string | null): number {
  if (a === b) return 0;
  if (a === null) return 1;
  if (b === null) return -1;
  return a < b ? -1 : 1;
}

export function groupByDue(
  tasks: readonly Task[],
  today: string,
  { keep = [], frozen = null }: GroupOptions = {},
): TaskGroup[] {
  const due = (task: Task) => (frozen?.id === task.id ? frozen.due : task.due_date);
  const compare = (a: Task, b: Task) =>
    compareDue(due(a), due(b)) ||
    PRIORITY_ORDER.indexOf(a.priority) - PRIORITY_ORDER.indexOf(b.priority) ||
    a.title.localeCompare(b.title, 'de-DE') ||
    a.id - b.id;

  const byGroup = new Map<DueGroup, Task[]>(DUE_GROUPS.map((group) => [group, []]));
  for (const task of tasks) {
    const shown = task.progress !== 'completed' || keep.includes(task.id) || frozen?.id === task.id;
    if (shown) byGroup.get(dueGroup(due(task), today))!.push(task);
  }
  return DUE_GROUPS.map((group) => ({ group, tasks: byGroup.get(group)!.sort(compare) })).filter(
    (entry) => entry.tasks.length > 0,
  );
}
```

- [ ] **Schritt 4:** `npm test` → grün.

### Aufgabe 5: Baustein „Löschen mit Rückgängig“ (Umbau ohne Verhaltensänderung)

**Dateien:** `lib/pendingDelete.svelte.ts` (neu, Runen für den reaktiven Zustand), Test
`lib/pendingDelete.test.ts` (neu), `lib/leave.ts`, `App.svelte`

- [ ] **Schritt 1: Fehlschlagende Tests** – `frontend/src/lib/pendingDelete.test.ts`:

```ts
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { PendingDelete } from './pendingDelete.svelte';

describe('PendingDelete', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('blendet sofort aus, löscht nach der Frist und räumt auf', () => {
    const run = vi.fn();
    const pending = new PendingDelete(5000);
    pending.schedule(7, 'gelöscht', run);
    expect([pending.hiddenId, pending.message]).toEqual([7, 'gelöscht']);
    vi.advanceTimersByTime(5000);
    expect(run).toHaveBeenCalledOnce();
    expect([pending.hiddenId, pending.message]).toEqual([null, null]);
  });

  it('undo verhindert das Löschen und blendet wieder ein', () => {
    const run = vi.fn();
    const pending = new PendingDelete(5000);
    pending.schedule(7, 'gelöscht', run);
    pending.undo();
    vi.advanceTimersByTime(5000);
    expect(run).not.toHaveBeenCalled();
    expect([pending.hiddenId, pending.message]).toEqual([null, null]);
  });

  it('eine zweite Löschung führt die erste sofort aus – es wartet immer nur eine', () => {
    const first = vi.fn();
    const second = vi.fn();
    const pending = new PendingDelete(5000);
    pending.schedule(1, 'eins', first);
    pending.schedule(2, 'zwei', second);
    expect(first).toHaveBeenCalledOnce();
    expect([pending.hiddenId, pending.message]).toEqual([2, 'zwei']);
  });

  it('flush führt sofort aus und gibt das Ergebnis zurück (Schließen des Fensters)', async () => {
    const pending = new PendingDelete(5000);
    pending.schedule(1, 'eins', () => Promise.resolve('fertig'));
    await expect(pending.flush()).resolves.toBe('fertig');
    expect(pending.flush()).toBeUndefined();
    expect(pending.hiddenId).toBeNull();
  });
});
```

- [ ] **Schritt 2:** `npm test -- pendingDelete` → FAIL (Modul fehlt).

- [ ] **Schritt 3: Umsetzen** – `frontend/src/lib/pendingDelete.svelte.ts`:

```ts
// Aufgabe löschen mit „Rückgängig“ – gemeinsam für Plan und „Meine Aufgaben“. Es wartet im
// ganzen Programm höchstens eine Löschung; flushOnLeave leert genau diese eine Stelle.
import { DelayedAction } from './delayed';

export class PendingDelete {
  /** Gerade gelöschte (noch nicht abgeschickte) Aufgabe – die Ansichten blenden sie aus. */
  hiddenId = $state<number | null>(null);
  /** Text der Rückgängig-Leiste; null = keine Leiste. */
  message = $state<string | null>(null);
  private readonly action: DelayedAction;

  constructor(ms: number) {
    this.action = new DelayedAction(ms);
  }

  /** run löscht wirklich (API) – erst nach der Frist oder bei flush. */
  schedule(taskId: number, message: string, run: () => unknown): void {
    // DelayedAction führt eine noch wartende Löschung vorher aus (die räumt ihren Zustand ab).
    this.action.schedule(() => {
      this.reset();
      return run();
    });
    this.hiddenId = taskId;
    this.message = message;
  }

  flush(): unknown {
    return this.action.flush();
  }

  undo(): void {
    this.action.cancel();
    this.reset();
  }

  private reset(): void {
    this.hiddenId = null;
    this.message = null;
  }
}
```

**Hinweis:** Vitest kompiliert `.svelte.ts` über das Svelte-Plugin in `vite.config.ts`, deshalb
funktioniert der Import `./pendingDelete.svelte`. Löst ihn `svelte-check` nicht auf, importiert
man ihn als `./pendingDelete.svelte.js`.

- [ ] **Schritt 4: `leave.ts` lockern** – Parametertyp von `DelayedAction` auf das, was gebraucht
wird, ändern (der Import von `DelayedAction` entfällt):

```ts
/** Alles mit flush(): DelayedAction oder PendingDelete. */
export interface Flushable {
  flush(): unknown;
}

export function flushOnLeave(action: Flushable, target: LeaveTarget): () => void {
```

- [ ] **Schritt 5: `App.svelte` umstellen** (Verhalten bleibt gleich):
  - `import { PendingDelete } from './lib/pendingDelete.svelte';` statt `DelayedAction`
  - `const deletion = new PendingDelete(UNDO_MS);` Die Zustände `hiddenTaskId` und `undoMessage`
    entfallen, stattdessen gelten `deletion.hiddenId` und `deletion.message`.
  - `visibleTasks = $derived(tasks.filter((t) => t.id !== deletion.hiddenId))`, und in `reorderBucket`
    ebenfalls `deletion.hiddenId`
  - Löschen:

```ts
  function deleteTask(task: Task) {
    openTaskId = null;
    deletion.schedule(task.id, L.taskDeleted(task.title), () => finishDelete(task));
  }

  function finishDelete(task: Task): Promise<void> {
    tasks = tasks.filter((t) => t.id !== task.id);
    return attempt(() => orReload(() => taskApi.deleteTask(task.id)));
  }
```

  - `undoDelete` entfällt. Unten steht dann:
    `{#if deletion.message}<UndoBar message={deletion.message} onundo={() => deletion.undo()} />{/if}`
  - `flushOnLeave(deletion, window)` und `deletion.flush()` bleiben so stehen.

- [ ] **Schritt 6:** `npm test`, `npm run check` → grün. Danach eine Stichprobe im Browser:
Aufgabe löschen, Rückgängig, erneut löschen, Frist abwarten. Sie bleibt weg.

---

## Chunk 3: Oberfläche

Vor dieser Arbeit die Komponenten `TaskCard.svelte` (Kreis, Fälligkeit, Priorität) und
`Toolbar.svelte` (Suchfeld) lesen. Die Zeile übernimmt deren Darstellung und CSS-Variablen.
Farben nur über Variablen, kein `{@html}`.

### Aufgabe 6: Zeile `MyTaskRow.svelte`

**Datei:** `frontend/src/components/MyTaskRow.svelte` (neu)

- [ ] **Schritt 1: Umsetzen**

```svelte
<script lang="ts">
  // Zeile in „Meine Aufgaben“. Der Kreis hakt ab, der Titel öffnet die Details.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { checklistCount, dueState, formatDate } from '../lib/tasks';
  import type { PlanSummary, Task } from '../lib/types';

  interface Props {
    task: Task;
    plan: PlanSummary | undefined;
    today: string;
    open: boolean;
    ontoggle: () => void;
    onopen: () => void;
  }
  let { task, plan, today, open, ontoggle, onopen }: Props = $props();

  const done = $derived(task.progress === 'completed');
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
  const important = $derived(task.priority === 'urgent' || task.priority === 'important');
</script>

<li class="row" class:done class:open>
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
  <span class="meta">
    {#if plan}
      <span class="plan"><span class="dot" style:background={colorCss(plan.color)}></span>{plan.name}</span>
    {/if}
    {#if important}
      <span class="priority {task.priority}">{L.priorityLabels[task.priority]}</span>
    {/if}
    {#if dueText}<span class:overdue={due === 'overdue'}>{dueText}</span>{/if}
    {#if checklist.total}<span>{L.checklistCount(checklist.done, checklist.total)}</span>{/if}
  </span>
</li>
```

**Befund der Sichtprüfung:** Mit offenem Panel quetschte die Infozeile den Titel → `.row` mit `flex-wrap`, Titel `flex: 1 1 12rem`, Infozeile `margin-left: auto` und umbrechend.

Das Styling übernimmt der Ausführende von `TaskCard` (`.check`, `.overdue`, `.priority.*`, `.done`
durchgestrichen). Die Zeile ist ein Flex-Container, Titel mit `flex: 1` und Ellipse, `.open`
hinterlegt mit `var(--hover)`. **Vorher prüfen**, ob `colorCss` für Planfarben passt, wie es die
Seitenleiste schon für den Farbpunkt nutzt.

- [ ] **Schritt 2:** `npm run check` → 0 Fehler.

### Aufgabe 7: Ansicht `MyTasks.svelte`

**Datei:** `frontend/src/components/MyTasks.svelte` (neu)

- [ ] **Schritt 1: Umsetzen**

```svelte
<script lang="ts">
  // Ansicht „Meine Aufgaben“: offene Aufgaben aller aktiven Pläne nach Fälligkeit.
  // Eigener Zustand; Löschen läuft über den gemeinsamen PendingDelete der App.
  import { onMount } from 'svelte';
  import MyTaskRow from './MyTaskRow.svelte';
  import TaskPanel from './TaskPanel.svelte';
  import * as myTasksApi from '../lib/api/myTasks';
  import * as plansApi from '../lib/api/plans';
  import * as taskApi from '../lib/api/tasks';
  import { L } from '../lib/labels.de';
  import { groupByDue } from '../lib/myTasks';
  import type { PendingDelete } from '../lib/pendingDelete.svelte';
  import { orderWithTaskOnTop, toggleCompleted } from '../lib/tasks';
  import type { ChecklistChanges, PlanDetail, PlanSummary, Task, TaskChanges } from '../lib/types';
  import { matchesSearch } from '../lib/view';

  interface Props {
    plans: PlanSummary[];
    today: string;
    deletion: PendingDelete;
    attempt: (action: () => Promise<void>) => Promise<void>;
  }
  let { plans, today, deletion, attempt }: Props = $props();

  let tasks = $state<Task[]>([]);
  let loaded = $state(false);
  let query = $state('');
  let keep = $state<number[]>([]); // hier abgehakt – bleiben bis zum Verlassen stehen
  let openTaskId = $state<number | null>(null);
  let frozen = $state<{ id: number; due: string | null } | null>(null);
  let panelKey = $state(0);
  let details = $state<Record<number, PlanDetail>>({}); // Buckets/Bezeichnungen fürs Panel
  let searchField = $state<HTMLInputElement>();

  const planById = $derived(new Map(plans.map((plan) => [plan.id, plan])));
  const visible = $derived(
    tasks.filter((t) => t.id !== deletion.hiddenId && matchesSearch(t, query)),
  );
  const groups = $derived(groupByDue(visible, today, { keep, frozen }));
  const openTask = $derived(tasks.find((t) => t.id === openTaskId) ?? null);
  const openPlan = $derived(openTask ? (details[openTask.plan_id] ?? null) : null);

  export function focusSearch() {
    searchField?.focus();
    searchField?.select();
  }

  async function reload() {
    tasks = await myTasksApi.listMyTasks();
    loaded = true;
  }

  onMount(() => {
    attempt(reload);
  });

  /** Bei Fehler: Server-Stand neu laden, Panel zurücksetzen, Fehler weiterreichen. */
  async function orReload(action: () => Promise<void>) {
    try {
      await action();
    } catch (e) {
      await reload().catch(() => {});
      panelKey += 1;
      throw e;
    }
  }

  function replaceTask(updated: Task) {
    tasks = tasks.map((t) => (t.id === updated.id ? updated : t));
    // Auch im Panel auf „Erledigt“ gesetzt: bleibt stehen wie beim Abhaken.
    if (updated.progress === 'completed' && !keep.includes(updated.id)) keep = [...keep, updated.id];
  }

  const changeTask = (id: number, changes: TaskChanges) =>
    attempt(() => orReload(async () => replaceTask(await taskApi.updateTask(id, changes))));

  function toggleTask(task: Task) {
    const progress = toggleCompleted(task.progress);
    replaceTask({ ...task, progress }); // sofort sichtbar
    changeTask(task.id, { progress });
  }

  const openDetails = (task: Task) =>
    attempt(() =>
      orReload(async () => {
        if (!details[task.plan_id]) {
          details = { ...details, [task.plan_id]: await plansApi.getPlan(task.plan_id) };
        }
        frozen = { id: task.id, due: task.due_date };
        openTaskId = task.id;
      }),
    );

  function closeDetails() {
    openTaskId = null;
    frozen = null;
  }

  // Die vollständige Reihenfolge des Ziel-Buckets kennt nur der Server: frisch laden.
  const moveToBucket = (task: Task, bucketId: number) =>
    attempt(() =>
      orReload(async () => {
        const all = await taskApi.listTasks(task.plan_id);
        const moved = await taskApi.orderBucket(bucketId, orderWithTaskOnTop(all, bucketId, task.id));
        const updated = moved.find((t) => t.id === task.id);
        if (updated) replaceTask(updated);
      }),
    );

  const checklistAdd = (taskId: number, text: string) =>
    attempt(async () => replaceTask(await taskApi.addChecklistItem(taskId, text)));
  const checklistUpdate = (itemId: number, changes: ChecklistChanges) =>
    attempt(() =>
      orReload(async () => replaceTask(await taskApi.updateChecklistItem(itemId, changes))),
    );
  const checklistDelete = (itemId: number) =>
    attempt(async () => replaceTask(await taskApi.deleteChecklistItem(itemId)));

  function deleteTask(task: Task) {
    closeDetails();
    deletion.schedule(task.id, L.taskDeleted(task.title), () => {
      tasks = tasks.filter((t) => t.id !== task.id);
      return attempt(() => orReload(() => taskApi.deleteTask(task.id)));
    });
  }

  function onsearchkey(e: KeyboardEvent) {
    if (e.key === 'Escape' && query) {
      e.preventDefault(); // TaskPanel ignoriert behandelte Esc – leert nur die Suche
      query = '';
    }
  }
</script>

<div class="topbar">
  <h1>{L.myTasks}</h1>
  <input
    bind:this={searchField}
    bind:value={query}
    type="search"
    placeholder={L.search}
    title={L.searchHint}
    aria-label={L.searchHint}
    onkeydown={onsearchkey}
  />
</div>

<div class="workspace">
  <div class="groups">
    {#if loaded && groups.length === 0}
      <p class="muted">{query.trim() ? L.noSearchMatches : L.noOpenTasks}</p>
    {/if}
    {#each groups as { group, tasks: groupTasks } (group)}
      {#snippet rows()}
        <ul>
          {#each groupTasks as task (task.id)}
            <MyTaskRow
              {task}
              plan={planById.get(task.plan_id)}
              {today}
              open={task.id === openTaskId}
              ontoggle={() => toggleTask(task)}
              onopen={() => openDetails(task)}
            />
          {/each}
        </ul>
      {/snippet}
      <section aria-label={L.dueGroups[group]}>
        {#if group === 'no_date'}
          <details>
            <summary>{L.groupWithCount(L.dueGroups[group], groupTasks.length)}</summary>
            {@render rows()}
          </details>
        {:else}
          <h2 class:overdue={group === 'overdue'}>
            {L.groupWithCount(L.dueGroups[group], groupTasks.length)}
          </h2>
          {@render rows()}
        {/if}
      </section>
    {/each}
  </div>
  {#if openTask && openPlan}
    {#key `${openTask.id}-${panelKey}`}
      <TaskPanel
        task={openTask}
        buckets={openPlan.buckets}
        labels={openPlan.labels}
        onchange={(changes) => openTask && changeTask(openTask.id, changes)}
        onbucket={(bucketId) => openTask && moveToBucket(openTask, bucketId)}
        onchecklistadd={(text) => openTask && checklistAdd(openTask.id, text)}
        onchecklistupdate={checklistUpdate}
        onchecklistdelete={checklistDelete}
        ondelete={() => openTask && deleteTask(openTask)}
        onclose={closeDetails}
      />
    {/key}
  {/if}
</div>
```

Styling nach dem Muster von `App.svelte`: `.topbar` wie dort, `.workspace` mit
`flex: 1; min-height: 0; display: flex; gap: 1rem`, `.groups` mit `flex: 1; overflow-y: auto`,
und `h2`/`summary` klein wie die Überschrift der Seitenleiste. `<details>` ist ohne `open`, also
standardmäßig eingeklappt.

**Hinweise:**
- Esc: `TaskPanel` schließt sich selbst (Fenster-Listener, ignoriert `defaultPrevented` und offene
  Dialoge) – deshalb `preventDefault` im Suchfeld wie in `Toolbar.svelte`.
- `keep` und `frozen` gelten nur, solange die Komponente lebt. Verlässt man die Ansicht, sind beim
  nächsten Öffnen die abgehakten Aufgaben weg. Genau das ist gewollt.
- Ein Plan, der nach dem Laden archiviert wird, ist in dieser Ansicht nicht möglich, weil man dazu
  den Plan öffnen muss und damit die Ansicht verlässt.

- [ ] **Schritt 2:** `npm run check` → 0 Fehler, 0 Warnungen.

### Aufgabe 8: Seitenleiste und App zusammensetzen

**Dateien:** `components/Sidebar.svelte`, `App.svelte`

- [ ] **Schritt 1: Seitenleiste** – neue Props `myTasksOpen: boolean` und `onmytasks: () => void`.
Über `<h2>{L.plans}</h2>` steht ein Knopf mit Klasse `plan` (gleiches Aussehen, ohne Farbpunkt),
`class:current={myTasksOpen}` und `aria-current={myTasksOpen ? 'page' : undefined}`. Er beschriftet
mit `L.myTasks` und ruft `onmytasks` auf. Etwas Abstand nach unten (`margin-bottom: 0.75rem`).

- [ ] **Schritt 2: App** – Zustand und Wechsel:

```ts
  import MyTasks from './components/MyTasks.svelte';
  import type { ViewMode } from './lib/types';

  let mode = $state<ViewMode>('plan');
  let myTasks = $state<ReturnType<typeof MyTasks>>();

  async function openMyTasks() {
    deletion.flush(); // ein wartendes Löschen gehört zur bisherigen Ansicht
    openTaskId = null;
    mode = 'my_tasks';
    await settingsApi.setCurrentView('my_tasks');
  }
```

In `openPlan` am Anfang `mode = 'plan';` setzen. **Beide Wechsel warten das Löschen ab**
(`await deletion.flush()` statt `deletion.flush()`, Befund der Abnahme): Sonst lädt der Plan seine
Aufgaben, bevor das DELETE ankommt, und eine in „Meine Aufgaben“ gelöschte Aufgabe steht im
gerade geöffneten Board noch als Karte – und umgekehrt. `setCurrentPlan` merkt
serverseitig die Ansicht „plan“ mit, ein eigener Aufruf ist also nicht nötig.

Start in `onMount`:

```ts
      const [info, list, current, view] = await Promise.all([
        getInfo(),
        api.listPlans(),
        api.getCurrentPlan(),
        settingsApi.getCurrentView(),
      ]);
      version = info.version;
      plans = list;
      if (view.view === 'my_tasks') await openMyTasks();
      else await openPlan(pickStartPlan(list, current.plan_id));
```

**Wichtig:** Bei `my_tasks` bleibt `plan` null. Alle Plan-Bereiche im Markup hängen schon an
`{#if plan}`. Das Markup gilt deshalb jetzt für `{#if mode === 'my_tasks'} … {:else if plan} …`.
Kehrt man aus „Meine Aufgaben“ zurück, öffnet die Seitenleiste per Klick einen Plan.

- [ ] **Schritt 3: Markup**

```svelte
    <Sidebar
      {plans}
      currentId={mode === 'plan' ? (plan?.id ?? null) : null}
      myTasksOpen={mode === 'my_tasks'}
      onmytasks={() => attempt(openMyTasks)}
      onopen={(id) => attempt(() => openPlan(id))}
      oncreate={createPlan}
    />
```

```svelte
    {#if mode === 'my_tasks'}
      <MyTasks bind:this={myTasks} {plans} {today} {deletion} {attempt} />
    {:else if plan}
      … bisheriger Inhalt …
    {:else}
      <p class="muted">{L.noPlanSelected}</p>
    {/if}
```

- [ ] **Schritt 4: Tastenkürzel** – in `onshortcut`:

```ts
    const shortcut = shortcutFor(e, document.querySelector('dialog[open]') !== null);
    if (!shortcut) return;
    if (mode === 'my_tasks') {
      if (shortcut !== 'search') return; // N: neue Aufgaben nur im Plan
      e.preventDefault();
      myTasks?.focusSearch();
      return;
    }
    if (!plan) return;
    … wie bisher …
```

- [ ] **Schritt 5: Neuer Plan aus „Meine Aufgaben“** – `createPlan` ruft schon `openPlan(created.id)`
auf und wechselt damit in den Modus „plan“. Nichts weiter zu tun, beim Test aber prüfen.

- [ ] **Schritt 6: Prüfen** – `npm test`, `npm run check`, `npm run build` → grün;
`cd backend; uv run pytest -q` → grün.

---

## Chunk 4: Doku und Abnahme

### Aufgabe 9: Doku

- [ ] `docs/anleitung.md`: neuer Abschnitt „Meine Aufgaben“. Er beschreibt, was die Ansicht
  zeigt (offene Aufgaben aktiver Pläne) und welche Gruppen es gibt, dass Abgehakte bis zum
  Verlassen stehen bleiben, dass man neue Aufgaben im Plan anlegt und dass die Ansicht beim Start
  wieder geöffnet wird.
- [ ] `ROADMAP.md`: Abschnitt „Nach 1.0“ mit Zeile „7 – Meine Aufgaben ✓“ (nach Abnahme). Den
  Eintrag aus „Später“ entfernen.
- [ ] `CHANGELOG.md`: `## [Unreleased]` → `### Neu`: Ansicht „Meine Aufgaben“. Die Versionsnummer
  (1.1.0) erst beim Release, auf Anfrage.
- [ ] `docs/design.md` ist schon nachgetragen (Abschnitt „Erweiterung: Meine Aufgaben (Plan 7)“).

### Aufgabe 10: Abnahme im Testordner

Testordner `C:\Temp\meineaufgaben-test-p7`. Der Eintrag in `.claude/launch.json` (gitignored)
folgt dem Muster der bisherigen Konfigurationen mit `MEINEAUFGABEN_DATA_DIR`. Darin liegen der
Beispielplan (`python -m meineaufgaben.beispiel`) und ein zweiter Plan „Job“ mit Aufgaben in
allen Gruppen sowie ein archivierter dritter Plan mit einer fälligen Aufgabe.

Im Browserbetrieb jeweils hell und dunkel prüfen:
1. Seitenleiste zeigt „Meine Aufgaben“, ein Klick öffnet die Ansicht. Fenstertitel lautet
   „Meine Aufgaben – MeineAufgaben“ (im Browserbetrieb über `preview_logs` bzw. nur im
   Programmfenster sichtbar).
2. Die Gruppen erscheinen in der richtigen Reihenfolge, leere fehlen, „Ohne Datum“ ist eingeklappt
   und zeigt die Anzahl. Der archivierte Plan fehlt, erledigte Aufgaben fehlen.
3. Die Sortierung in der Gruppe stimmt, Planpunkt und -name stimmen.
4. Abhaken: Die Aufgabe bleibt durchgestrichen, ein zweiter Klick öffnet sie wieder. Nach einem
   Plan und zurück ist sie weg.
5. Panel: Datum ändern lässt die Zeile stehen, nach dem Schließen wechselt sie die Gruppe. Bucket
   wechseln (im eigenen Plan) prüfen, danach im Plan-Board kontrollieren. Checkliste und
   Bezeichnungen ändern.
6. Löschen mit Rückgängig, dann erneut löschen und sofort einen Plan öffnen. Die Aufgabe ist
   gelöscht.
7. Suche (`/`, Esc leert), `N` ohne Wirkung, ein Hinweis erscheint, wenn nichts passt.
8. Neu laden: „Meine Aufgaben“ ist wieder offen. Einen Plan öffnen und neu laden: Der Plan ist
   wieder offen.
9. Konsole ohne Fehler, Netzwerk ohne 4xx/5xx.
10. Gegenprobe Plan-Board: Löschen mit Rückgängig funktioniert unverändert (Umbau aus Aufgabe 5).

**Programmfenster (Nutzer):** In „Meine Aufgaben“ eine Aufgabe löschen und das Fenster sofort
schließen. Nach dem Neustart bleibt die Aufgabe gelöscht, und „Meine Aufgaben“ ist offen.

Danach: alle Prüfungen (pytest, ruff, vitest, check, build) grün. Commit nach Freigabe, Push nur
auf Anfrage.

---

## Sicherheit in diesem Plan

Nach `~/.claude/memory/domain/sicheres-programmieren.md`:

- **Lokale API:** Beide neuen Endpunkte liegen hinter der vorhandenen Middleware (Host-Prüfung,
  Sitzung, strikte Origin, Pflicht-Header für `PUT`). `test_needs_session` sichert den lesenden
  Endpunkt ab, der Fall `PUT` ist durch die allgemeinen Tests in `test_security.py` abgedeckt.
- **Eingaben:** `current_view` nur aus der Positivliste (`Literal`), sonst 422. Ein kaputter
  gespeicherter Wert wird als `plan` gelesen. Einstellungsschlüssel kommen weiterhin nur aus
  `KNOWN_KEYS`.
- **Injection:** nur ORM, keine Parameter im neuen GET, kein freies SQL.
- **XSS:** Titel, Notizen und Plannamen nur als Text (Svelte escapt), kein `{@html}`. Die
  Planfarbe kommt aus der festen Palette (`colorCss`), nie als freier CSS-Wert. CSP unverändert.
- **Fremddaten/Dateien/Shell:** keine.
- **Last:** Die Liste ist durch `MAX_TASKS` je Plan begrenzt, aber nicht über alle Pläne. Für eine
  Person ist das unkritisch. Der Lasttest mit 5.000 Aufgaben sichert die Antwortzeit ab. Werden
  es real viel mehr, kommt eine Grenze dazu.
- **Datenverlust:** Der Umbau des Löschens hält genau eine wartende Löschung, die beim
  Ansichtswechsel und beim Schließen ausgeführt wird (Test in Aufgabe 5, Abnahme 6 und
  Programmfenster). So kann der behobene Fehler „gelöschte Aufgabe nach Neustart wieder da“
  nicht über die neue Ansicht zurückkommen.
