# Plan 4 – Liste, Filter, Suche, Einstellungen: Umsetzungsplan

> **Für ausführende Agenten:** Mit superpowers:executing-plans Schritt für Schritt abarbeiten.
> Commits nur nach Freigabe des Nutzers; Push nur auf ausdrückliche Anfrage.

**Ziel:** Alle MVP-Ansichten sind da. Jeder Plan lässt sich als Board oder als sortierbare
Liste ansehen. Filter (Fälligkeit, Priorität, Fortschritt, Bezeichnung) und eine Suche in
Titel und Notizen blenden Aufgaben aus, ein deutlicher Hinweis zeigt „Filter aktiv“.
Ansicht, Filter und Sortierung merkt sich das Programm je Plan, die Darstellung
(Wie Windows / Hell / Dunkel) für alle Pläne. Tastenkürzel: `N` neue Aufgabe, `/` Suche.

**Architektur:** Filtern, Suchen und Sortieren laufen **im Frontend**. Alle Aufgaben des
Plans (höchstens 5000) sind ohnehin geladen; so wirkt alles sofort, und der Server bekommt
keinen neuen Abfrageweg. Die reine Logik liegt in `lib/view.ts` (gut testbar), die
Oberfläche in neuen Komponenten (`Toolbar`, `FilterMenu`, `FilterNotice`, `TaskList`,
`AppearanceMenu`). Der Server speichert nur die Einstellungen in `app_setting` (gibt es
seit Plan 1, **keine Migration**) und prüft sie streng mit Pydantic.

**Tech-Stack:** wie Plan 3, keine neue Bibliothek.

## Entscheidungen (mit dem Nutzer abgestimmt am 2026-12-05)

| Frage | Entscheidung |
|---|---|
| Ziehen bei aktivem Filter/Suche | **aus**, mit Hinweis. Abhaken, Öffnen und Bucket im Panel ändern gehen weiter |
| Was je Plan gemerkt wird | **Ansicht, Filter, Sortierung**; der Suchtext nicht |
| Wo Hell/Dunkel | **unten in der Seitenleiste**, Eintrag „Darstellung“; dort kommen in Plan 5 die Sicherungen dazu |
| Fälligkeitsfilter | **Überfällig, Heute, Diese Woche (Mo–So), Ohne Datum** |
| Filterlogik (Vorschlag, wie Planner) | innerhalb einer Gruppe „oder“, zwischen Gruppen „und“. Beispiel: Priorität dringend **oder** wichtig, **und** Bezeichnung „Steuer“ |
| Suche (Vorschlag) | Groß/Klein egal, mehrere Wörter müssen alle vorkommen (in Titel oder Notizen). Kein Regex, kein Hervorheben |
| Liste (Vorschlag) | Spalten ○, Titel, Bucket, Fortschritt, Priorität, Beginnt, Fällig, Bezeichnungen. Sortieren per Klick auf den Spaltenkopf (zweiter Klick dreht um), leere Daten immer unten. Zeigt auch erledigte Aufgaben (durchgestrichen); Klick auf den Titel öffnet das Panel |
| Neue Aufgabe trotz Filter | bleibt sichtbar, bis Filter oder Suche sich ändern – sonst „verschwindet“ sie beim Anlegen. Ebenso die gerade im Panel geöffnete |
| `N` | öffnet „Aufgabe hinzufügen“ im ersten Bucket (Board) bzw. über der Tabelle (Liste); nicht, solange ein Eingabefeld den Fokus hat oder ein Dialog offen ist |
| `/` | setzt den Fokus in die Suche. Esc im Suchfeld leert es (schließt dann nicht das Panel) |
| Fenstertitelleiste | folgt weiter der Windows-Einstellung (pywebview bietet dafür nichts); nur der Inhalt richtet sich nach „Darstellung“ |

## API

| Methode | Pfad | Inhalt |
|---|---|---|
| GET / PUT | `/api/settings/theme` | `{ "theme": "system" \| "light" \| "dark" }`, Standard `system` |
| GET / PUT | `/api/settings/plans/{id}/view` | `PlanView` (unten); unbekannter Plan → 404 |

```json
{
  "view": "board",
  "sort": { "column": "bucket", "direction": "asc" },
  "filter": { "due": ["overdue"], "priority": [], "progress": [], "label_ids": [3] }
}
```

- `view`: `board` | `list`
- `sort.column`: `bucket` | `title` | `progress` | `priority` | `start_date` | `due_date`;
  `sort.direction`: `asc` | `desc`
- `filter.due`: `overdue` | `today` | `this_week` | `no_date`; `priority` und `progress` wie
  bei Aufgaben; `label_ids` höchstens 50 Ganzzahlen. Doppelte Einträge werden entfernt.
- Gespeichert unter `app_setting.key = "plan_view:<id>"`. Ist der gespeicherte Wert kaputt
  oder veraltet, liefert GET den Standard. Beim Löschen eines Plans wird sein Eintrag
  gelöscht (SQLite kann IDs nach dem Löschen wiederverwenden).

---

## Chunk 1: Backend

### Aufgabe 1: Schemas für Einstellungen

**Dateien:** `backend/meineaufgaben/schemas.py`, Test `backend/tests/test_schemas.py`

- [ ] **Schritt 1: Tests ergänzen** (ans Ende von `test_schemas.py`):

```python
from meineaufgaben.schemas import PlanView, ThemeSetting  # zu den Importen oben


def test_plan_view_defaults():
    view = PlanView()
    assert view.model_dump() == {
        "view": "board",
        "sort": {"column": "bucket", "direction": "asc"},
        "filter": {"due": [], "priority": [], "progress": [], "label_ids": []},
    }


def test_plan_view_removes_duplicates():
    view = PlanView.model_validate(
        {"filter": {"due": ["today", "today"], "label_ids": [3, 3, 1]}}
    )
    assert view.filter.due == ["today"]
    assert view.filter.label_ids == [3, 1]


@pytest.mark.parametrize(
    "data",
    [
        {"view": "kalender"},
        {"sort": {"column": "notes"}},
        {"sort": {"direction": "up"}},
        {"filter": {"due": ["tomorrow"]}},
        {"filter": {"priority": ["sehr"]}},
        {"filter": {"label_ids": list(range(51))}},
        {"filter": {"label_ids": ["x"]}},
        {"extra": 1},
    ],
)
def test_plan_view_rejects_unknown_values(data):
    with pytest.raises(ValidationError):
        PlanView.model_validate(data)


@pytest.mark.parametrize("theme", ["system", "light", "dark"])
def test_theme_values(theme):
    assert ThemeSetting(theme=theme).theme == theme


def test_theme_rejects_unknown():
    with pytest.raises(ValidationError):
        ThemeSetting(theme="blau")
```

(Falls `pytest`/`ValidationError` dort noch nicht importiert sind: `import pytest`,
`from pydantic import ValidationError`.)

- [ ] **Schritt 2:** `uv run pytest tests/test_schemas.py -q` → scheitert (Import).
- [ ] **Schritt 3: Schemas** – in `schemas.py` `Literal` importieren
  (`from typing import Annotated, Literal`) und nach `CurrentPlan` einfügen:

```python
def _unique(values: list) -> list:
    """Doppelte Einträge entfernen, Reihenfolge behalten."""
    return list(dict.fromkeys(values))


Theme = Literal["system", "light", "dark"]
DueFilter = Literal["overdue", "today", "this_week", "no_date"]
SortColumn = Literal["bucket", "title", "progress", "priority", "start_date", "due_date"]


class ThemeSetting(Input):
    theme: Theme


class TaskFilter(Input):
    due: Annotated[list[DueFilter], AfterValidator(_unique)] = Field(
        default_factory=list, max_length=4
    )
    priority: Annotated[list[Priority], AfterValidator(_unique)] = Field(
        default_factory=list, max_length=4
    )
    progress: Annotated[list[Progress], AfterValidator(_unique)] = Field(
        default_factory=list, max_length=3
    )
    label_ids: Annotated[list[int], AfterValidator(_unique)] = Field(
        default_factory=list, max_length=MAX_LABELS
    )


class TaskSort(Input):
    column: SortColumn = "bucket"
    direction: Literal["asc", "desc"] = "asc"


class PlanView(Input):
    """Ansicht eines Plans, wie sie sich das Programm merkt (ohne Suchtext)."""

    view: Literal["board", "list"] = "board"
    sort: TaskSort = Field(default_factory=TaskSort)
    filter: TaskFilter = Field(default_factory=TaskFilter)
```

  Hinweis: `max_length` prüft Pydantic vor dem `AfterValidator` – 5 gleiche Fälligkeiten
  werden also abgelehnt, nicht gekürzt. Das ist gewollt (die Oberfläche schickt nie Doppelte).
- [ ] **Schritt 4:** Tests grün, `uv run ruff check . && uv run ruff format --check .`.

### Aufgabe 2: Einstellungen speichern und lesen

**Dateien:** `backend/meineaufgaben/services/settings.py`, `backend/meineaufgaben/api/settings.py`,
`backend/meineaufgaben/api/plans.py`, Test `backend/tests/test_api_settings.py`

- [ ] **Schritt 1: Tests** ans Ende von `test_api_settings.py`:

```python
THEME_URL = "/api/settings/theme"


def view_url(plan_id):
    return f"/api/settings/plans/{plan_id}/view"


def test_theme_defaults_to_system(client):
    assert client.get(THEME_URL).json() == {"theme": "system"}


def test_theme_is_remembered(client):
    assert client.put(THEME_URL, json={"theme": "dark"}).json() == {"theme": "dark"}
    assert client.get(THEME_URL).json() == {"theme": "dark"}


def test_theme_rejects_unknown_value(client):
    assert client.put(THEME_URL, json={"theme": "blau"}).status_code == 422
    assert client.get(THEME_URL).json() == {"theme": "system"}


VIEW = {
    "view": "list",
    "sort": {"column": "due_date", "direction": "desc"},
    "filter": {"due": ["overdue", "today"], "priority": ["urgent"], "progress": [], "label_ids": []},
}


def test_plan_view_defaults(client, make_plan):
    plan = make_plan()
    assert client.get(view_url(plan["id"])).json()["view"] == "board"


def test_plan_view_is_remembered_per_plan(client, make_plan):
    plan, other = make_plan(), make_plan("Garten")
    assert client.put(view_url(plan["id"]), json=VIEW).json() == VIEW
    assert client.get(view_url(plan["id"])).json() == VIEW
    assert client.get(view_url(other["id"])).json()["view"] == "board"


def test_plan_view_unknown_plan(client):
    assert client.get(view_url(999)).status_code == 404
    assert client.put(view_url(999), json=VIEW).status_code == 404


def test_plan_view_rejects_invalid(client, make_plan):
    plan = make_plan()
    bad = {**VIEW, "sort": {"column": "notes; DROP TABLE task", "direction": "asc"}}
    assert client.put(view_url(plan["id"]), json=bad).status_code == 422


def test_plan_view_is_deleted_with_plan(client, make_plan, session):
    plan = make_plan()
    client.put(view_url(plan["id"]), json=VIEW)
    client.delete(f"/api/plans/{plan['id']}")
    assert session.get(AppSetting, f"plan_view:{plan['id']}") is None


def test_broken_stored_view_falls_back_to_default(client, make_plan, session):
    plan = make_plan()
    session.add(AppSetting(key=f"plan_view:{plan['id']}", value='{"view": "kalender"}'))
    session.commit()
    assert client.get(view_url(plan["id"])).json()["view"] == "board"
```

  Oben ergänzen: `from meineaufgaben.db.models import AppSetting`. Die Fixture `session`
  aus `conftest.py` nutzt dieselbe Datenbankdatei wie `client` (beide über
  `settings.db_url`, geprüft).

- [ ] **Schritt 2:** Tests scheitern (404 für die neuen Pfade).
- [ ] **Schritt 3: Dienst** – `services/settings.py` ersetzen durch:

```python
"""Einstellungen in app_setting: Schlüssel nur aus fester Liste (bzw. aus einer Plan-ID
gebaut), Werte als JSON.

Serverseitig statt localStorage, weil das Fenster bei jedem Start einen anderen Port (und
damit einen anderen Ursprung) hat.
"""

import json

from pydantic import ValidationError
from sqlalchemy import delete
from sqlalchemy.orm import Session

from meineaufgaben.db.models import AppSetting, Plan
from meineaufgaben.schemas import PlanView, Theme, ThemeSetting
from meineaufgaben.services.plans import get_plan

CURRENT_PLAN = "current_plan_id"
THEME = "theme"
KNOWN_KEYS = frozenset({CURRENT_PLAN, THEME})
PLAN_VIEW_PREFIX = "plan_view:"


def _plan_view_key(plan_id: int) -> str:
    return f"{PLAN_VIEW_PREFIX}{int(plan_id)}"


def _check_key(key: str) -> None:
    if key in KNOWN_KEYS:
        return
    suffix = key.removeprefix(PLAN_VIEW_PREFIX)
    if suffix == key or not suffix.isdigit():
        raise KeyError(key)


def _read(session: Session, key: str) -> object:
    _check_key(key)
    row = session.get(AppSetting, key)
    if row is None:
        return None
    try:
        return json.loads(row.value)
    except ValueError:
        return None  # kaputter Wert: wie „nicht gesetzt“


def _write(session: Session, key: str, value: object) -> None:
    _check_key(key)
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
    """Merkt den geöffneten Plan. Unbekannte ID: NotFoundError, nichts wird geändert."""
    plan = None if plan_id is None else get_plan(session, plan_id)
    _write(session, CURRENT_PLAN, plan_id)
    return plan


def theme(session: Session) -> Theme:
    try:
        return ThemeSetting(theme=_read(session, THEME)).theme
    except ValidationError:
        return "system"


def set_theme(session: Session, value: Theme) -> Theme:
    _write(session, THEME, value)
    return value


def plan_view(session: Session, plan_id: int) -> PlanView:
    """Gemerkte Ansicht des Plans; Standard, wenn keine (gültige) gespeichert ist."""
    get_plan(session, plan_id)  # 404 für unbekannte Pläne
    stored = _read(session, _plan_view_key(plan_id))
    if stored is None:
        return PlanView()
    try:
        return PlanView.model_validate(stored)
    except ValidationError:
        return PlanView()


def set_plan_view(session: Session, plan_id: int, view: PlanView) -> PlanView:
    get_plan(session, plan_id)
    _write(session, _plan_view_key(plan_id), view.model_dump(mode="json"))
    return view


def forget_plan(session: Session, plan_id: int) -> None:
    """Nach dem Löschen eines Plans: seine gemerkte Ansicht entfernen."""
    session.execute(delete(AppSetting).where(AppSetting.key == _plan_view_key(plan_id)))
    session.commit()
```

- [ ] **Schritt 4: Router** – in `api/settings.py` ergänzen (Importe `PlanView`,
  `ThemeSetting` aus `meineaufgaben.schemas`):

```python
@router.get("/theme")
def read_theme(session: SessionDep) -> ThemeSetting:
    return ThemeSetting(theme=settings_service.theme(session))


@router.put("/theme")
def set_theme(data: ThemeSetting, session: SessionDep) -> ThemeSetting:
    return ThemeSetting(theme=settings_service.set_theme(session, data.theme))


@router.get("/plans/{plan_id}/view")
def read_plan_view(plan_id: int, session: SessionDep) -> PlanView:
    return settings_service.plan_view(session, plan_id)


@router.put("/plans/{plan_id}/view")
def set_plan_view(plan_id: int, data: PlanView, session: SessionDep) -> PlanView:
    return settings_service.set_plan_view(session, plan_id, data)
```

  Den Kommentar oben in der Datei auf „Einstellungen: zuletzt geöffneter Plan
  (Fenstertitel), Darstellung, Ansicht je Plan.“ ändern.

- [ ] **Schritt 5:** In `api/plans.py` im Lösch-Endpunkt nach `plan_service.delete_plan(...)`:
  `settings_service.forget_plan(session, plan_id)` (der Import ist schon da).
- [ ] **Schritt 6:** `uv run pytest -q` und ruff grün.

---

## Chunk 2: Frontend-Logik

### Aufgabe 3: Typen, Texte, API

**Dateien:** `frontend/src/lib/types.ts`, `frontend/src/lib/labels.de.ts`,
`frontend/src/lib/api/settings.ts` (neu), Test `frontend/src/lib/api/settings.test.ts` (neu)

- [ ] **Schritt 1: Typen** ans Ende von `types.ts`:

```ts
export type Theme = 'system' | 'light' | 'dark';
export type ViewKind = 'board' | 'list';
export type DueFilter = 'overdue' | 'today' | 'this_week' | 'no_date';
export type SortColumn = 'bucket' | 'title' | 'progress' | 'priority' | 'start_date' | 'due_date';

export interface TaskFilter {
  due: DueFilter[];
  priority: Priority[];
  progress: Progress[];
  label_ids: number[];
}

export interface TaskSort {
  column: SortColumn;
  direction: 'asc' | 'desc';
}

/** Je Plan gemerkt (backend: schemas.PlanView). Der Suchtext gehört nicht dazu. */
export interface PlanView {
  view: ViewKind;
  sort: TaskSort;
  filter: TaskFilter;
}
```

- [ ] **Schritt 2: Texte** in `labels.de.ts` vor `// Ansagen beim Ziehen …` einfügen:

```ts
  viewLabel: 'Ansicht',
  viewLabels: { board: 'Board', list: 'Liste' },
  search: 'Suchen',
  searchHint: 'Suchen in Titel und Notizen (Taste /)',
  filter: 'Filter',
  filterWithCount: (count: number) => `Filter (${count})`,
  filterDue: 'Fälligkeit',
  dueLabels: {
    overdue: 'Überfällig',
    today: 'Heute',
    this_week: 'Diese Woche',
    no_date: 'Ohne Datum',
  },
  clearFilter: 'Filter und Suche löschen',
  filterActive: (shown: number, total: number) => `Filter aktiv: ${shown} von ${total} Aufgaben.`,
  dragOff: 'Ziehen ist aus, solange Filter oder Suche aktiv sind.',
  noMatches: 'Keine Treffer.',
  columns: {
    title: 'Titel',
    bucket: 'Bucket',
    progress: 'Fortschritt',
    priority: 'Priorität',
    start_date: 'Beginnt',
    due_date: 'Fällig',
    labels: 'Bezeichnungen',
  },
  appearance: 'Darstellung',
  themeLabels: { system: 'Wie Windows', light: 'Hell', dark: 'Dunkel' },
```

- [ ] **Schritt 3: Test** `lib/api/settings.test.ts` (Muster wie `tasks.test.ts`):

```ts
import { afterEach, describe, expect, it, vi } from 'vitest';
import * as api from './settings';
import { DEFAULT_VIEW } from '../view';

describe('API für Einstellungen', () => {
  afterEach(() => vi.unstubAllGlobals());

  it.each([
    ['getTheme', () => api.getTheme(), 'GET', '/api/settings/theme', undefined],
    ['setTheme', () => api.setTheme('dark'), 'PUT', '/api/settings/theme', { theme: 'dark' }],
    ['getPlanView', () => api.getPlanView(4), 'GET', '/api/settings/plans/4/view', undefined],
    [
      'setPlanView',
      () => api.setPlanView(4, DEFAULT_VIEW),
      'PUT',
      '/api/settings/plans/4/view',
      DEFAULT_VIEW,
    ],
  ] as const)('%s', async (_name, call, method, url, body) => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{}', { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
    await call();
    const [calledUrl, init] = fetchMock.mock.calls[0];
    expect(calledUrl).toBe(url);
    expect(init.method).toBe(method);
    expect(init.body === undefined ? undefined : JSON.parse(init.body)).toEqual(body);
  });
});
```

- [ ] **Schritt 4: API** `lib/api/settings.ts`:

```ts
// API für Einstellungen: Darstellung und gemerkte Ansicht je Plan.
import type { PlanView, Theme } from '../types';
import { request } from './client';

export const getTheme = (): Promise<{ theme: Theme }> => request('GET', '/settings/theme');
export const setTheme = (theme: Theme): Promise<{ theme: Theme }> =>
  request('PUT', '/settings/theme', { theme });
export const getPlanView = (planId: number): Promise<PlanView> =>
  request('GET', `/settings/plans/${planId}/view`);
export const setPlanView = (planId: number, view: PlanView): Promise<PlanView> =>
  request('PUT', `/settings/plans/${planId}/view`, view);
```

  (Der Test braucht `DEFAULT_VIEW` aus Aufgabe 4 – erst danach laufen lassen.)

### Aufgabe 4: Filtern, Suchen, Sortieren

**Dateien:** `frontend/src/lib/view.ts` (neu), Test `frontend/src/lib/view.test.ts` (neu)

- [ ] **Schritt 1: Tests** `lib/view.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import type { Bucket, Label, Task, TaskFilter } from './types';
import {
  DEFAULT_VIEW,
  activeFilter,
  filterCount,
  filterTasks,
  isFiltering,
  matchesFilter,
  matchesSearch,
  sortTasks,
  toggled,
  weekRange,
} from './view';

const TODAY = '2026-12-05'; // Samstag

function task(fields: Partial<Task> = {}): Task {
  return {
    id: 1, uid: 'u', plan_id: 1, bucket_id: 1, title: 'Aufgabe', notes: '',
    progress: 'not_started', priority: 'medium', start_date: null, due_date: null,
    sort_order: 0, completed_at: null, label_ids: [], checklist_items: [],
    ...fields,
  };
}
const filter = (fields: Partial<TaskFilter> = {}): TaskFilter => ({
  ...DEFAULT_VIEW.filter,
  ...fields,
});

describe('weekRange', () => {
  it.each([
    ['2026-12-05', '2026-11-30', '2026-12-06'], // Samstag
    ['2026-12-06', '2026-11-30', '2026-12-06'], // Sonntag gehört noch dazu
    ['2026-12-07', '2026-12-07', '2026-12-13'], // Montag beginnt neu
    ['2027-01-01', '2026-12-28', '2027-01-03'], // über den Jahreswechsel
  ])('%s', (today, start, end) => {
    expect(weekRange(today)).toEqual({ start, end });
  });
});

describe('matchesFilter', () => {
  it('ohne Filter passt alles', () => {
    expect(matchesFilter(task(), filter(), TODAY)).toBe(true);
  });

  it.each([
    ['overdue', '2026-12-04', true],
    ['overdue', TODAY, false],
    ['today', TODAY, true],
    ['this_week', '2026-11-30', true],
    ['this_week', '2026-12-07', false],
    ['no_date', null, true],
    ['no_date', TODAY, false],
  ] as const)('Fälligkeit %s bei %s → %s', (due, date, expected) => {
    expect(matchesFilter(task({ due_date: date }), filter({ due: [due] }), TODAY)).toBe(expected);
  });

  it('erledigte sind nie überfällig', () => {
    const done = task({ due_date: '2026-12-01', progress: 'completed' });
    expect(matchesFilter(done, filter({ due: ['overdue'] }), TODAY)).toBe(false);
  });

  it('innerhalb einer Gruppe „oder“, zwischen Gruppen „und“', () => {
    const f = filter({ priority: ['urgent', 'important'], label_ids: [7] });
    expect(matchesFilter(task({ priority: 'important', label_ids: [7] }), f, TODAY)).toBe(true);
    expect(matchesFilter(task({ priority: 'important', label_ids: [8] }), f, TODAY)).toBe(false);
    expect(matchesFilter(task({ priority: 'low', label_ids: [7] }), f, TODAY)).toBe(false);
  });

  it('Fortschritt', () => {
    const f = filter({ progress: ['in_progress'] });
    expect(matchesFilter(task({ progress: 'in_progress' }), f, TODAY)).toBe(true);
    expect(matchesFilter(task(), f, TODAY)).toBe(false);
  });
});

describe('matchesSearch', () => {
  it('leer passt immer', () => {
    expect(matchesSearch(task(), '   ')).toBe(true);
  });
  it('Groß/Klein egal, Titel oder Notizen', () => {
    expect(matchesSearch(task({ title: 'Steuer' }), 'steu')).toBe(true);
    expect(matchesSearch(task({ notes: 'Beleg ÄRZTIN' }), 'ärztin')).toBe(true);
  });
  it('alle Wörter müssen vorkommen', () => {
    const t = task({ title: 'Auto Pickerl', notes: 'Werkstatt anrufen' });
    expect(matchesSearch(t, 'pickerl werkstatt')).toBe(true);
    expect(matchesSearch(t, 'pickerl reifen')).toBe(false);
  });
  it('Sonderzeichen sind normale Zeichen (kein Regex)', () => {
    expect(matchesSearch(task({ title: 'a.*b' }), '.*')).toBe(true);
    expect(matchesSearch(task({ title: 'ab' }), '.*')).toBe(false);
  });
});

describe('filterTasks', () => {
  const tasks = [task({ id: 1, title: 'Steuer' }), task({ id: 2, title: 'Garten' })];

  it('ohne Filter und Suche unverändert', () => {
    expect(filterTasks(tasks, filter(), '', TODAY)).toBe(tasks);
  });
  it('Suche blendet aus', () => {
    expect(filterTasks(tasks, filter(), 'steu', TODAY).map((t) => t.id)).toEqual([1]);
  });
  it('gemerkte Aufgaben bleiben sichtbar', () => {
    expect(filterTasks(tasks, filter(), 'steu', TODAY, [2]).map((t) => t.id)).toEqual([1, 2]);
  });
});

describe('Hilfen', () => {
  it('activeFilter wirft unbekannte Bezeichnungen hinaus', () => {
    const labels = [{ id: 3, name: 'A', color: 'blau' }] as Label[];
    expect(activeFilter(filter({ label_ids: [3, 9] }), labels).label_ids).toEqual([3]);
  });
  it('filterCount und isFiltering', () => {
    expect(filterCount(filter({ due: ['today'], priority: ['low', 'urgent'] }))).toBe(3);
    expect(isFiltering(filter(), '  ')).toBe(false);
    expect(isFiltering(filter(), 'x')).toBe(true);
    expect(isFiltering(filter({ progress: ['completed'] }), '')).toBe(true);
  });
  it('toggled', () => {
    expect(toggled([1, 2], 2)).toEqual([1]);
    expect(toggled([1], 2)).toEqual([1, 2]);
  });
});

describe('sortTasks', () => {
  const buckets: Bucket[] = [
    { id: 10, name: 'B1', sort_order: 0 },
    { id: 20, name: 'B2', sort_order: 1 },
  ];
  const tasks = [
    task({ id: 1, bucket_id: 20, sort_order: 0, title: 'b', priority: 'low', due_date: '2026-12-10' }),
    task({ id: 2, bucket_id: 10, sort_order: 1, title: 'Ä', priority: 'urgent', due_date: null }),
    task({ id: 3, bucket_id: 10, sort_order: 0, title: 'c', priority: 'medium', due_date: '2026-12-01' }),
  ];
  const ids = (column: Parameters<typeof sortTasks>[1]['column'], direction: 'asc' | 'desc') =>
    sortTasks(tasks, { column, direction }, buckets).map((t) => t.id);

  it('nach Bucket: Bucket-Reihenfolge, darin wie im Board', () => {
    expect(ids('bucket', 'asc')).toEqual([3, 2, 1]);
    expect(ids('bucket', 'desc')).toEqual([1, 3, 2]);
  });
  it('nach Titel deutsch (Ä bei A)', () => {
    expect(ids('title', 'asc')).toEqual([2, 1, 3]);
  });
  it('nach Priorität: dringend zuerst', () => {
    expect(ids('priority', 'asc')).toEqual([2, 3, 1]);
  });
  it('leere Daten immer unten, auch absteigend', () => {
    expect(ids('due_date', 'asc')).toEqual([3, 1, 2]);
    expect(ids('due_date', 'desc')).toEqual([1, 3, 2]);
  });
  it('ändert die Eingabe nicht', () => {
    const before = tasks.map((t) => t.id);
    sortTasks(tasks, { column: 'title', direction: 'asc' }, buckets);
    expect(tasks.map((t) => t.id)).toEqual(before);
  });
});
```

- [ ] **Schritt 2:** `npm test` → scheitert (Modul fehlt).
- [ ] **Schritt 3:** `lib/view.ts`:

```ts
// Filtern, Suchen und Sortieren der Aufgaben eines Plans – reine Logik, ohne Oberfläche.
// Läuft im Frontend: Alle Aufgaben des Plans sind ohnehin geladen.
import { dueState, PRIORITY_ORDER, PROGRESS_ORDER, todayIso } from './tasks';
import type { Bucket, DueFilter, Label, PlanView, Task, TaskFilter, TaskSort } from './types';

export const DUE_FILTERS: readonly DueFilter[] = ['overdue', 'today', 'this_week', 'no_date'];

export const DEFAULT_VIEW: PlanView = {
  view: 'board',
  sort: { column: 'bucket', direction: 'asc' },
  filter: { due: [], priority: [], progress: [], label_ids: [] },
};

/** Montag bis Sonntag der Woche von `today` (JJJJ-MM-TT, Ortszeit). */
export function weekRange(today: string): { start: string; end: string } {
  const [year, month, day] = today.split('-').map(Number);
  const sinceMonday = (new Date(year, month - 1, day).getDay() + 6) % 7;
  return {
    start: todayIso(new Date(year, month - 1, day - sinceMonday)),
    end: todayIso(new Date(year, month - 1, day - sinceMonday + 6)),
  };
}

function matchesDue(task: Task, due: DueFilter, today: string): boolean {
  switch (due) {
    case 'overdue':
      return dueState(task, today) === 'overdue';
    case 'today':
      return task.due_date === today;
    case 'this_week': {
      const { start, end } = weekRange(today);
      return task.due_date !== null && task.due_date >= start && task.due_date <= end;
    }
    case 'no_date':
      return task.due_date === null;
  }
}

/** Innerhalb einer Gruppe „oder“, zwischen den Gruppen „und“; leere Gruppe = egal. */
export function matchesFilter(task: Task, filter: TaskFilter, today: string): boolean {
  return (
    (filter.due.length === 0 || filter.due.some((due) => matchesDue(task, due, today))) &&
    (filter.priority.length === 0 || filter.priority.includes(task.priority)) &&
    (filter.progress.length === 0 || filter.progress.includes(task.progress)) &&
    (filter.label_ids.length === 0 || filter.label_ids.some((id) => task.label_ids.includes(id)))
  );
}

const normalize = (text: string) => text.toLocaleLowerCase('de-DE');

/** Alle Wörter der Suche müssen in Titel oder Notizen vorkommen. Kein Regex. */
export function matchesSearch(task: Task, query: string): boolean {
  const words = normalize(query).split(/\s+/).filter(Boolean);
  if (words.length === 0) return true;
  const text = normalize(`${task.title}\n${task.notes}`);
  return words.every((word) => text.includes(word));
}

export function filterCount(filter: TaskFilter): number {
  return filter.due.length + filter.priority.length + filter.progress.length + filter.label_ids.length;
}

export function isFiltering(filter: TaskFilter, query: string): boolean {
  return filterCount(filter) > 0 || query.trim() !== '';
}

/** Gemerkte Bezeichnungen, die es im Plan nicht mehr gibt, zählen nicht. */
export function activeFilter(filter: TaskFilter, labels: Label[]): TaskFilter {
  const known = new Set(labels.map((label) => label.id));
  return { ...filter, label_ids: filter.label_ids.filter((id) => known.has(id)) };
}

/** Sichtbare Aufgaben; `keep` bleibt trotz Filter sichtbar (neu angelegt, gerade geöffnet). */
export function filterTasks(
  tasks: Task[],
  filter: TaskFilter,
  query: string,
  today: string,
  keep: readonly number[] = [],
): Task[] {
  if (!isFiltering(filter, query)) return tasks;
  return tasks.filter(
    (task) =>
      keep.includes(task.id) || (matchesFilter(task, filter, today) && matchesSearch(task, query)),
  );
}

export function toggled<T>(list: readonly T[], value: T): T[] {
  return list.includes(value) ? list.filter((item) => item !== value) : [...list, value];
}

const collator = new Intl.Collator('de', { sensitivity: 'base', numeric: true });

/** Sortierte Kopie. Gleichstand und leere Daten: Reihenfolge wie im Board. */
export function sortTasks(tasks: Task[], sort: TaskSort, buckets: Bucket[]): Task[] {
  const bucketIndex = new Map(buckets.map((bucket, index) => [bucket.id, index]));
  const bucketOf = (task: Task) => bucketIndex.get(task.bucket_id) ?? buckets.length;
  const boardOrder = (a: Task, b: Task) =>
    bucketOf(a) - bucketOf(b) || a.sort_order - b.sort_order || a.id - b.id;
  const sign = sort.direction === 'asc' ? 1 : -1;
  const { column } = sort;

  const compare = (a: Task, b: Task): number => {
    switch (column) {
      case 'bucket':
        return sign * (bucketOf(a) - bucketOf(b));
      case 'title':
        return sign * collator.compare(a.title, b.title);
      case 'progress':
        return sign * (PROGRESS_ORDER.indexOf(a.progress) - PROGRESS_ORDER.indexOf(b.progress));
      case 'priority':
        return sign * (PRIORITY_ORDER.indexOf(a.priority) - PRIORITY_ORDER.indexOf(b.priority));
      case 'start_date':
      case 'due_date': {
        const x = a[column];
        const y = b[column];
        if (x === y) return 0;
        if (x === null) return 1; // leere Daten immer unten
        if (y === null) return -1;
        return sign * (x < y ? -1 : 1);
      }
    }
  };
  return [...tasks].sort((a, b) => compare(a, b) || boardOrder(a, b));
}
```

- [ ] **Schritt 4:** `npm test` grün (auch `settings.test.ts` aus Aufgabe 3).

### Aufgabe 5: Darstellung und Tastenkürzel

**Dateien:** `frontend/src/lib/theme.ts`, `frontend/src/lib/shortcuts.ts` (beide neu), Tests
`theme.test.ts`, `shortcuts.test.ts`

- [ ] **Schritt 1: Tests**

`lib/theme.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import { applyTheme } from './theme';

describe('applyTheme', () => {
  it('setzt data-theme für hell und dunkel, entfernt es für „Wie Windows“', () => {
    const root = { dataset: {} as DOMStringMap } as HTMLElement;
    applyTheme('dark', root);
    expect(root.dataset.theme).toBe('dark');
    applyTheme('system', root);
    expect(root.dataset.theme).toBeUndefined();
  });
});
```

`lib/shortcuts.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import { shortcutFor } from './shortcuts';

const key = (k: string, fields: Record<string, unknown> = {}) => ({
  key: k, ctrlKey: false, altKey: false, metaKey: false, defaultPrevented: false,
  target: { tagName: 'BODY' }, ...fields,
}) as unknown as KeyboardEvent;

describe('shortcutFor', () => {
  it('N und /', () => {
    expect(shortcutFor(key('n'), false)).toBe('new-task');
    expect(shortcutFor(key('N'), false)).toBe('new-task');
    expect(shortcutFor(key('/'), false)).toBe('search');
    expect(shortcutFor(key('x'), false)).toBeNull();
  });
  it('nicht beim Tippen', () => {
    for (const tagName of ['INPUT', 'TEXTAREA', 'SELECT']) {
      expect(shortcutFor(key('n', { target: { tagName } }), false)).toBeNull();
    }
    expect(shortcutFor(key('n', { target: { tagName: 'DIV', isContentEditable: true } }), false))
      .toBeNull();
  });
  it('nicht mit Strg/Alt, bei offenem Dialog oder schon behandelt', () => {
    expect(shortcutFor(key('n', { ctrlKey: true }), false)).toBeNull();
    expect(shortcutFor(key('n', { altKey: true }), false)).toBeNull();
    expect(shortcutFor(key('n', { defaultPrevented: true }), false)).toBeNull();
    expect(shortcutFor(key('n'), true)).toBeNull();
  });
});
```

- [ ] **Schritt 2:** Tests scheitern.
- [ ] **Schritt 3:** `lib/theme.ts`:

```ts
// Darstellung: „Wie Windows“ = kein data-theme (app.css folgt dann color-scheme).
import { getTheme } from './api/settings';
import type { Theme } from './types';

export const THEMES: readonly Theme[] = ['system', 'light', 'dark'];

export function applyTheme(theme: Theme, root: HTMLElement = document.documentElement): void {
  if (theme === 'system') delete root.dataset.theme;
  else root.dataset.theme = theme;
}

/** Vor dem ersten Zeichnen aufrufen; ohne Verbindung bleibt es bei „Wie Windows“. */
export async function loadTheme(): Promise<Theme> {
  try {
    const { theme } = await getTheme();
    applyTheme(theme);
    return theme;
  } catch {
    return 'system';
  }
}
```

  `lib/shortcuts.ts`:

```ts
// Tastenkürzel des Boards: N = neue Aufgabe, / = Suche. Nie beim Tippen, nie mit Strg/Alt,
// nicht bei offenem Dialog.
export type Shortcut = 'new-task' | 'search';

function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as { tagName?: string; isContentEditable?: boolean } | null;
  if (!el?.tagName) return false;
  return el.isContentEditable === true || ['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName);
}

export function shortcutFor(e: KeyboardEvent, dialogOpen: boolean): Shortcut | null {
  if (e.defaultPrevented || e.ctrlKey || e.altKey || e.metaKey || dialogOpen) return null;
  if (isTypingTarget(e.target)) return null;
  if (e.key === 'n' || e.key === 'N') return 'new-task';
  if (e.key === '/') return 'search';
  return null;
}
```

- [ ] **Schritt 4:** `npm test`, `npm run check` (0/0).

---

## Chunk 3: Oberfläche

> Vor den Komponenten den Skill **frontend-design** aufrufen (größere UI-Arbeit). Bestehende
> Gestaltung beibehalten (Farbvariablen, Knöpfe, Menüs); nichts Neues erfinden, was nicht
> zur bisherigen ruhigen Oberfläche passt.

### Aufgabe 6: Menü erweitern

**Dateien:** `frontend/src/components/Menu.svelte`, `frontend/src/app.css`

Das Filtermenü enthält Kontrollkästchen und ist darum kein `role="menu"`, sondern ein
kleines Aufklappfeld (`role="dialog"`). Das Darstellungsmenü sitzt unten in der Seitenleiste
und muss nach oben aufgehen.

- [ ] **Schritt 1:** In `Menu.svelte` zwei Props ergänzen und nutzen:

```ts
    /** menu: Einträge sind Knöpfe; dialog: beliebiger Inhalt (z. B. Kontrollkästchen). */
    kind?: 'menu' | 'dialog';
    /** nach oben aufklappen (unten in der Seitenleiste) */
    up?: boolean;
```

  `let { label, align = 'left', plain = false, kind = 'menu', up = false, button, children }`;
  am Knopf `aria-haspopup={kind}`; das Aufklappfeld:

```svelte
    <div class="menu" class:right={align === 'right'} class:up role={kind} aria-label={label}>
      {@render children(close)}
    </div>
```

  Esc soll nur das Menü schließen, nicht auch das Aufgabenpanel:

```ts
  function onwindowkey(e: KeyboardEvent) {
    if (open && e.key === 'Escape') {
      open = false;
      e.preventDefault(); // TaskPanel ignoriert behandelte Esc-Tasten
    }
  }
```

  Stil: `.up { top: auto; bottom: calc(100% + 0.25rem); }`
- [ ] **Schritt 2:** In `app.css` die globalen Menü-Regeln von `[role='menu']` auf `.menu`
  umstellen (`.menu`, `.menu > button`, `.menu > button:hover:not(:disabled)`, `.menu hr`).
  Der Kommentar darüber bleibt.
- [ ] **Schritt 3:** `npm run check`, Board im Browser: Plan- und Bucket-Menü sehen aus wie
  vorher.

### Aufgabe 7: Werkzeugleiste, Filtermenü, Filterhinweis

**Dateien (neu):** `components/Toolbar.svelte`, `components/FilterMenu.svelte`,
`components/FilterNotice.svelte`

- [ ] **Schritt 1:** `FilterMenu.svelte`:

```svelte
<script lang="ts">
  // Filter des Plans: vier Gruppen Kontrollkästchen. Jede Änderung geht sofort an die App.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { PRIORITY_ORDER, PROGRESS_ORDER } from '../lib/tasks';
  import type { Label, TaskFilter } from '../lib/types';
  import { DUE_FILTERS, filterCount, toggled } from '../lib/view';
  import Menu from './Menu.svelte';

  interface Props {
    filter: TaskFilter;
    labels: Label[];
    onchange: (filter: TaskFilter) => void;
  }
  let { filter, labels, onchange }: Props = $props();

  const count = $derived(filterCount(filter));
</script>

<Menu label={L.filter} kind="dialog" align="right">
  {#snippet button()}
    <span class:active={count > 0}>{count ? L.filterWithCount(count) : L.filter}</span>
  {/snippet}
  {#snippet children()}
    <div class="groups">
      <fieldset>
        <legend>{L.filterDue}</legend>
        {#each DUE_FILTERS as due (due)}
          <label>
            <input
              type="checkbox"
              checked={filter.due.includes(due)}
              onchange={() => onchange({ ...filter, due: toggled(filter.due, due) })}
            />
            {L.dueLabels[due]}
          </label>
        {/each}
      </fieldset>
      <fieldset>
        <legend>{L.priority}</legend>
        {#each PRIORITY_ORDER as priority (priority)}
          <label>
            <input
              type="checkbox"
              checked={filter.priority.includes(priority)}
              onchange={() => onchange({ ...filter, priority: toggled(filter.priority, priority) })}
            />
            {L.priorityLabels[priority]}
          </label>
        {/each}
      </fieldset>
      <fieldset>
        <legend>{L.progress}</legend>
        {#each PROGRESS_ORDER as progress (progress)}
          <label>
            <input
              type="checkbox"
              checked={filter.progress.includes(progress)}
              onchange={() => onchange({ ...filter, progress: toggled(filter.progress, progress) })}
            />
            {L.progressLabels[progress]}
          </label>
        {/each}
      </fieldset>
      {#if labels.length}
        <fieldset>
          <legend>{L.labelsTitle}</legend>
          {#each labels as label (label.id)}
            <label>
              <input
                type="checkbox"
                checked={filter.label_ids.includes(label.id)}
                onchange={() =>
                  onchange({ ...filter, label_ids: toggled(filter.label_ids, label.id) })}
              />
              <span class="chip" style:--label={colorCss(label.color)}>{label.name}</span>
            </label>
          {/each}
        </fieldset>
      {/if}
    </div>
  {/snippet}
</Menu>

<style>
  .active { color: var(--accent); font-weight: 600; }
  .groups {
    display: grid;
    grid-template-columns: repeat(2, minmax(9rem, 1fr));
    gap: 0.75rem;
    padding: 0.4rem;
  }
  fieldset { border: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.2rem; }
  legend { font-weight: 600; font-size: 0.85rem; margin-bottom: 0.2rem; }
  label { display: flex; align-items: center; gap: 0.4rem; font-size: 0.9rem; }
  .chip {
    padding: 0 0.35rem;
    border-left: 3px solid var(--label);
    border-radius: 4px;
    background: color-mix(in srgb, var(--label) 18%, transparent);
  }
</style>
```

- [ ] **Schritt 2:** `Toolbar.svelte`:

```svelte
<script lang="ts">
  // Rechts im Kopf des Plans: Board/Liste, Suche, Filter.
  import { L } from '../lib/labels.de';
  import type { Label, TaskFilter, ViewKind } from '../lib/types';
  import FilterMenu from './FilterMenu.svelte';

  interface Props {
    view: ViewKind;
    query: string;
    filter: TaskFilter;
    labels: Label[];
    onview: (view: ViewKind) => void;
    onquery: (query: string) => void;
    onfilter: (filter: TaskFilter) => void;
  }
  let { view, query, filter, labels, onview, onquery, onfilter }: Props = $props();

  let searchField = $state<HTMLInputElement>();

  /** Für das Tastenkürzel „/“. */
  export function focusSearch() {
    searchField?.focus();
    searchField?.select();
  }

  function onsearchkey(e: KeyboardEvent) {
    // Esc leert die Suche – und schließt dann nicht zusätzlich das Aufgabenpanel.
    if (e.key === 'Escape' && query) {
      e.preventDefault();
      onquery('');
    }
  }
</script>

<div class="toolbar">
  <div class="switch" role="group" aria-label={L.viewLabel}>
    {#each ['board', 'list'] as const as kind (kind)}
      <button aria-pressed={view === kind} onclick={() => onview(kind)}>{L.viewLabels[kind]}</button>
    {/each}
  </div>
  <input
    bind:this={searchField}
    type="search"
    value={query}
    maxlength="100"
    placeholder={L.search}
    title={L.searchHint}
    aria-label={L.searchHint}
    oninput={(e) => onquery(e.currentTarget.value)}
    onkeydown={onsearchkey}
  />
  <FilterMenu {filter} {labels} onchange={onfilter} />
</div>

<style>
  .toolbar { display: flex; align-items: center; gap: 0.6rem; margin-left: auto; }
  .switch { display: flex; }
  .switch button { border-radius: 0; }
  .switch button:first-child { border-radius: 6px 0 0 6px; }
  .switch button:last-child { border-radius: 0 6px 6px 0; border-left: none; }
  .switch button[aria-pressed='true'] { background: var(--accent); border-color: var(--accent); color: var(--panel); }
  input[type='search'] { width: 14rem; }
</style>
```

- [ ] **Schritt 3:** `FilterNotice.svelte`:

```svelte
<script lang="ts">
  // Deutlicher Hinweis, solange Filter oder Suche Aufgaben ausblenden.
  import { L } from '../lib/labels.de';

  interface Props {
    shown: number;
    total: number;
    board: boolean;
    onclear: () => void;
  }
  let { shown, total, board, onclear }: Props = $props();
</script>

<div class="notice" role="status">
  <span>{L.filterActive(shown, total)}{#if board} {L.dragOff}{/if}</span>
  <button onclick={onclear}>{L.clearFilter}</button>
</div>

<style>
  .notice {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.4rem 0.75rem;
    border: 1px solid var(--accent);
    border-radius: 6px;
    background: color-mix(in srgb, var(--accent) 10%, transparent);
  }
</style>
```

- [ ] **Schritt 4:** `npm run check` 0/0 (a11y-Warnungen beheben, nicht unterdrücken).

### Aufgabe 8: Board bei Filter, Tastenkürzel N

**Dateien:** `components/Board.svelte`, `components/BucketColumn.svelte`

- [ ] **Schritt 1:** `BucketColumn.svelte` bekommt drei Props:

```ts
    /** Filter/Suche aktiv: Ziehen aus, leerer Bucket zeigt „Keine Treffer.“ */
    filtered: boolean;
    /** Zählt hoch, wenn „Aufgabe hinzufügen“ per Taste N aufgehen soll. */
    addRequest: number;
```

  und `untrack` aus `svelte`. Nach den `$state`-Zeilen:

```ts
  // Taste N: Jede neue Anfrage öffnet das Eingabefeld. Der Wert beim Erzeugen zählt nicht.
  let handledRequest = untrack(() => addRequest);
  $effect(() => {
    if (addRequest !== handledRequest) {
      handledRequest = addRequest;
      adding = true;
    }
  });
```

  In den `dndzone`-Optionen `dragDisabled: filtered` ergänzen. Der Leer-Hinweis:

```svelte
  {#if items.length === 0 && groups.done.length === 0}
    <p class="muted empty">{filtered ? L.noMatches : L.noTasks}</p>
  {/if}
```

  `InlineEdit` setzt beim Öffnen selbst den Fokus (geprüft), N führt also direkt ins Feld.
- [ ] **Schritt 2:** `Board.svelte`: Props `filtered: boolean` und `addRequest: number`
  annehmen und an jede Spalte geben: `{filtered}` und
  `addRequest={index === 0 ? addRequest : 0}`.
- [ ] **Schritt 3:** `npm run check`.

### Aufgabe 9: Listenansicht

**Dateien:** `components/TaskList.svelte` (neu)

- [ ] **Schritt 1:**

```svelte
<script lang="ts">
  // Ansicht Liste: eine Zeile je Aufgabe, sortierbar per Spaltenkopf. Die Aufgaben kommen
  // schon gefiltert und sortiert aus der App.
  import { untrack } from 'svelte';
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { TITLE_MAX } from '../lib/limits';
  import { dueState, formatDate } from '../lib/tasks';
  import type { Bucket, Label, SortColumn, Task, TaskSort } from '../lib/types';
  import InlineEdit from './InlineEdit.svelte';

  interface Props {
    tasks: Task[];
    buckets: Bucket[];
    labels: Label[];
    today: string;
    sort: TaskSort;
    filtered: boolean;
    addRequest: number;
    onsort: (sort: TaskSort) => void;
    onaddtask: (title: string) => void;
    ontoggle: (task: Task) => void;
    onopen: (task: Task) => void;
  }
  let {
    tasks, buckets, labels, today, sort, filtered, addRequest, onsort, onaddtask, ontoggle, onopen,
  }: Props = $props();

  const COLUMNS: SortColumn[] = ['title', 'bucket', 'progress', 'priority', 'start_date', 'due_date'];
  const bucketName = $derived(new Map(buckets.map((b) => [b.id, b.name])));
  const labelById = $derived(new Map(labels.map((l) => [l.id, l])));

  let adding = $state(false);
  let handledRequest = untrack(() => addRequest);
  $effect(() => {
    if (addRequest !== handledRequest) {
      handledRequest = addRequest;
      adding = true;
    }
  });

  function sortBy(column: SortColumn) {
    const direction = sort.column === column && sort.direction === 'asc' ? 'desc' : 'asc';
    onsort({ column, direction });
  }

  const ariaSort = (column: SortColumn) =>
    sort.column !== column ? 'none' : sort.direction === 'asc' ? 'ascending' : 'descending';
</script>

<div class="list">
  {#if buckets.length}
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
  {/if}

  <table>
    <thead>
      <tr>
        <th class="check-col"><span class="sr-only">{L.progress}</span></th>
        {#each COLUMNS as column (column)}
          <th aria-sort={ariaSort(column)}>
            <button class="sort" onclick={() => sortBy(column)}>
              {L.columns[column]}
              <span aria-hidden="true">
                {sort.column === column ? (sort.direction === 'asc' ? '▲' : '▼') : ''}
              </span>
            </button>
          </th>
        {/each}
        <th>{L.columns.labels}</th>
      </tr>
    </thead>
    <tbody>
      {#each tasks as task (task.id)}
        {@const done = task.progress === 'completed'}
        {@const due = dueState(task, today)}
        <tr class:done>
          <td>
            <button
              class="check"
              aria-pressed={done}
              aria-label={done ? L.markOpen(task.title) : L.markDone(task.title)}
              title={done ? L.markOpen(task.title) : L.markDone(task.title)}
              onclick={() => ontoggle(task)}
            ><span aria-hidden="true">{done ? '✓' : ''}</span></button>
          </td>
          <td><button class="title" onclick={() => onopen(task)}>{task.title}</button></td>
          <td>{bucketName.get(task.bucket_id) ?? ''}</td>
          <td>{L.progressLabels[task.progress]}</td>
          <td>{L.priorityLabels[task.priority]}</td>
          <td>{task.start_date ? formatDate(task.start_date) : ''}</td>
          <td class="due {due ?? ''}">{task.due_date ? formatDate(task.due_date) : ''}</td>
          <td>
            <span class="labels">
              {#each task.label_ids as id (id)}
                {@const label = labelById.get(id)}
                {#if label}
                  <span class="chip" style:--label={colorCss(label.color)}>{label.name}</span>
                {/if}
              {/each}
            </span>
          </td>
        </tr>
      {:else}
        <tr><td colspan="8" class="muted">{filtered ? L.noMatches : L.noTasks}</td></tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  .list { flex: 1; min-width: 0; overflow: auto; display: flex; flex-direction: column; gap: 0.5rem; }
  .add { align-self: flex-start; background: none; border-color: transparent; color: var(--accent); }
  table { border-collapse: collapse; width: 100%; background: var(--panel); border-radius: 8px; }
  th, td { text-align: left; padding: 0.35rem 0.6rem; border-bottom: 1px solid var(--border); }
  th { position: sticky; top: 0; background: var(--sidebar); font-weight: 600; white-space: nowrap; }
  th .sort { background: none; border: none; padding: 0; font-weight: 600; }
  .check-col { width: 2rem; }
  .check {
    width: 1.1rem; height: 1.1rem; padding: 0; border-radius: 50%;
    border: 1.5px solid var(--muted); background: transparent;
    font-size: 0.7rem; line-height: 1; display: grid; place-items: center;
  }
  .done .check { background: var(--accent); border-color: var(--accent); color: var(--panel); }
  .title { background: none; border: none; padding: 0; text-align: left; }
  .done .title { color: var(--muted); text-decoration: line-through; }
  .due.overdue { color: var(--danger); font-weight: 600; }
  .due.today { color: var(--warning); font-weight: 600; }
  .labels { display: flex; flex-wrap: wrap; gap: 0.25rem; }
  .chip {
    font-size: 0.75rem; padding: 0.05rem 0.4rem; border-radius: 4px;
    border-left: 3px solid var(--label);
    background: color-mix(in srgb, var(--label) 18%, transparent);
  }
  tbody tr:hover { background: var(--hover); }
</style>
```

- [ ] **Schritt 2:** `npm run check` 0/0.

### Aufgabe 10: Darstellung in der Seitenleiste

**Dateien:** `components/AppearanceMenu.svelte` (neu), `src/main.ts`

- [ ] **Schritt 1:** `AppearanceMenu.svelte`:

```svelte
<script lang="ts">
  // Unten in der Seitenleiste: Wie Windows / Hell / Dunkel.
  import { L } from '../lib/labels.de';
  import { THEMES } from '../lib/theme';
  import type { Theme } from '../lib/types';
  import Menu from './Menu.svelte';

  interface Props {
    theme: Theme;
    onchange: (theme: Theme) => void;
  }
  let { theme, onchange }: Props = $props();
</script>

<Menu label={L.appearance} plain up>
  {#snippet button()}<span>{L.appearance}: {L.themeLabels[theme]}</span>{/snippet}
  {#snippet children(close)}
    {#each THEMES as option (option)}
      <button
        role="menuitemradio"
        aria-checked={theme === option}
        onclick={() => {
          close();
          onchange(option);
        }}
      >
        <span aria-hidden="true">{theme === option ? '✓' : ''}</span>
        {L.themeLabels[option]}
      </button>
    {/each}
  {/snippet}
</Menu>
```

- [ ] **Schritt 2:** `main.ts`:

```ts
import { mount } from 'svelte';
import './app.css';
import App from './App.svelte';
import { configureDragAndDrop } from './lib/dnd';
import { loadTheme } from './lib/theme';

configureDragAndDrop();

// Darstellung vor dem ersten Zeichnen setzen, sonst blitzt kurz das Windows-Schema auf.
void loadTheme().then((initialTheme) =>
  mount(App, { target: document.getElementById('app')!, props: { initialTheme } }),
);
```

### Aufgabe 11: App zusammensetzen

**Datei:** `frontend/src/App.svelte`

- [ ] **Schritt 1: Script** – Importe ergänzen:

```ts
  import AppearanceMenu from './components/AppearanceMenu.svelte';
  import FilterNotice from './components/FilterNotice.svelte';
  import TaskList from './components/TaskList.svelte';
  import Toolbar from './components/Toolbar.svelte';
  import * as settingsApi from './lib/api/settings';
  import { shortcutFor } from './lib/shortcuts';
  import { applyTheme } from './lib/theme';
  import { activeFilter, DEFAULT_VIEW, filterTasks, isFiltering, sortTasks } from './lib/view';
  import type { PlanView, Theme, TaskFilter } from './lib/types'; // zu den Typen
```

  Props und Zustand (nach `const UNDO_MS`):

```ts
  let { initialTheme }: { initialTheme: Theme } = $props();
  let theme = $state(untrack(() => initialTheme));

  // Ansicht des Plans (gemerkt) und Suche (nicht gemerkt).
  let planView = $state<PlanView>(DEFAULT_VIEW);
  let query = $state('');
  // Trotz Filter sichtbar: neu angelegte Aufgaben, bis Filter oder Suche sich ändern.
  let keep = $state<number[]>([]);
  // Taste N: zählt hoch, die erste Spalte bzw. die Liste öffnet dann „Aufgabe hinzufügen“.
  let addRequest = $state(0);
  let toolbar = $state<ReturnType<typeof Toolbar>>();
```

  (`untrack` zu `import { onMount, untrack } from 'svelte'`.) Nach `visibleTasks`:

```ts
  const filter = $derived(plan ? activeFilter(planView.filter, plan.labels) : planView.filter);
  const filtering = $derived(isFiltering(filter, query));
  const shownTasks = $derived(
    filterTasks(visibleTasks, filter, query, today, openTaskId === null ? keep : [...keep, openTaskId]),
  );
  const listTasks = $derived(plan ? sortTasks(shownTasks, planView.sort, plan.buckets) : []);
```

  `openPlan` lädt die Ansicht mit und setzt Suche/Gemerktes zurück:

```ts
  async function openPlan(id: number | null) {
    deletion.flush(); // ein wartendes Löschen gehört zum bisherigen Plan
    openTaskId = null;
    query = '';
    keep = [];
    plan = id === null ? null : await api.getPlan(id);
    tasks = id === null ? [] : await taskApi.listTasks(id);
    planView = id === null ? DEFAULT_VIEW : await settingsApi.getPlanView(id);
    await api.setCurrentPlan(id);
  }
```

  Neue Funktionen (Abschnitt „Ansicht“ vor „Rückfragen“):

```ts
  // --- Ansicht, Filter, Suche, Darstellung --------------------------------------------

  function changeView(next: PlanView) {
    if (!plan) return;
    const { id } = plan;
    planView = next; // sofort sichtbar; Speichern im Hintergrund
    attempt(async () => {
      await settingsApi.setPlanView(id, next);
    });
  }

  function changeFilter(next: TaskFilter) {
    keep = [];
    changeView({ ...planView, filter: next });
  }

  function changeQuery(next: string) {
    keep = [];
    query = next;
  }

  function clearFilter() {
    query = '';
    changeFilter(DEFAULT_VIEW.filter);
  }

  function changeTheme(next: Theme) {
    theme = next;
    applyTheme(next);
    attempt(async () => {
      await settingsApi.setTheme(next);
    });
  }

  function onshortcut(e: KeyboardEvent) {
    const shortcut = shortcutFor(e, document.querySelector('dialog[open]') !== null);
    if (!shortcut || !plan) return;
    e.preventDefault();
    if (shortcut === 'search') toolbar?.focusSearch();
    else if (plan.buckets.length) addRequest += 1;
  }
```

  `addTask` merkt sich die neue Aufgabe, wenn gefiltert wird:

```ts
  const addTask = (bucketId: number, title: string) =>
    attempt(async () => {
      const created = await taskApi.createTask(bucketId, title);
      tasks = [...tasks, created];
      if (filtering) keep = [...keep, created.id];
    });
```

- [ ] **Schritt 2: Markup** – vor `<div class="layout">`: `<svelte:window onkeydown={onshortcut} />`.
  Seitenleisten-Fuß:

```svelte
    <footer>
      <AppearanceMenu {theme} onchange={changeTheme} />
      <span class="muted">{#if version}{L.version(version)}{/if}</span>
    </footer>
```

  Im `{#if plan}`-Zweig `PlanHeader` in eine Kopfzeile mit der Werkzeugleiste setzen, darunter
  der Hinweis, dann Board **oder** Liste:

```svelte
      <div class="topbar">
        <PlanHeader … wie bisher … />
        <Toolbar
          bind:this={toolbar}
          view={planView.view}
          {query}
          {filter}
          labels={plan.labels}
          onview={(view) => changeView({ ...planView, view })}
          onquery={changeQuery}
          onfilter={changeFilter}
        />
      </div>
      {#if filtering}
        <FilterNotice
          shown={shownTasks.length}
          total={visibleTasks.length}
          board={planView.view === 'board'}
          onclear={clearFilter}
        />
      {/if}
      <div class="workspace">
        {#if planView.view === 'board'}
          <Board
            {plan}
            tasks={shownTasks}
            {today}
            filtered={filtering}
            {addRequest}
            … übrige Props wie bisher …
          />
        {:else}
          <TaskList
            tasks={listTasks}
            buckets={plan.buckets}
            labels={plan.labels}
            {today}
            sort={planView.sort}
            filtered={filtering}
            {addRequest}
            onsort={(sort) => changeView({ ...planView, sort })}
            onaddtask={(title) => plan && plan.buckets[0] && addTask(plan.buckets[0].id, title)}
            ontoggle={toggleTask}
            onopen={(task) => (openTaskId = task.id)}
          />
        {/if}
        {#if openTask} … Panel wie bisher … {/if}
      </div>
```

  Stil: `.topbar { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }`,
  `footer { margin-top: auto; display: flex; flex-direction: column; align-items: flex-start; gap: 0.4rem; font-size: 0.8rem; }`.
- [ ] **Schritt 3:** `npm test`, `npm run check` (0/0), `npm run build`.

---

## Chunk 4: Abnahme

### Aufgabe 12: Ende-zu-Ende im Testordner

- [ ] Alle Prüfungen grün (Backend: ruff, pytest; Frontend: test, check, build).
- [ ] Browserbetrieb mit frischem `C:\Temp\meineaufgaben-test`, Vorschau öffnen. Testdaten:
  Plan mit drei Buckets, rund zehn Aufgaben mit verschiedenen Prioritäten, Fälligkeiten
  (gestern, heute, diese Woche, später, ohne), Bezeichnungen, zwei erledigt, Notizen mit
  Suchwörtern (darf per API angelegt werden).
  1. Umschalter Board/Liste; Liste zeigt alle Spalten, auch erledigte (durchgestrichen)
  2. Liste: Sortieren je Spalte, zweiter Klick dreht um, leere Daten unten; Titel öffnet das
     Panel, Kreis hakt ab
  3. Filter je Gruppe einzeln und kombiniert (oder/und), Zähler am Knopf, Hinweis „Filter
     aktiv: x von y“ mit „Ziehen ist aus“ im Board; Ziehen geht wirklich nicht (Maus und
     Leertaste); „Filter und Suche löschen“ setzt alles zurück
  4. Suche: Teilwort, Groß/Klein, zwei Wörter, Wort nur in den Notizen; `.*` findet nichts
     Falsches; Esc im Suchfeld leert es und lässt ein offenes Panel offen
  5. Bei aktivem Filter neue Aufgabe anlegen → bleibt sichtbar; Filter ändern → verschwindet
     sie, wenn sie nicht passt
  6. Neu laden und Plan wechseln: Ansicht, Filter, Sortierung je Plan gemerkt; Suche leer
  7. Bezeichnung löschen, die im Filter steht → Filter zählt sie nicht mehr
  8. Tasten: `/` springt in die Suche, `N` öffnet „Aufgabe hinzufügen“ (Board: erster Bucket;
     Liste: über der Tabelle); in einem Eingabefeld tippen löst nichts aus
  9. Darstellung: Wie Windows / Hell / Dunkel, nach Neuladen gemerkt, kein Aufblitzen
  10. Plan löschen → `app_setting` enthält keinen `plan_view:`-Eintrag mehr für ihn
  11. Konsole ohne Fehler, hell und dunkel ansehen
- [ ] Programmfenster im Testordner: Darstellung umschalten, Liste und Filter einmal ansehen.
- [ ] `docs/anleitung.md`: Abschnitte „Ansicht Liste“, „Filter und Suche“, „Tastenkürzel“;
  „Hell und dunkel“ auf die neue Einstellung umschreiben.
- [ ] `ROADMAP.md`: Plan 4 mit ✓. Memory `projektstand.md` um einen Eintrag ergänzen.

## Sicherheit in diesem Plan

| Punkt (Checkliste) | Umsetzung |
|---|---|
| Neue Eingabewege | zwei Einstellungs-Endpunkte hinter Sitzungsgeheimnis, Pflicht-Header und strikter Origin (Plan 1). Kein neuer Abfrageweg für Aufgaben |
| Werte prüfen | Pydantic mit `extra="forbid"`, feste Auswahllisten (`Literal`) für Ansicht, Spalte, Richtung, Fälligkeit, Priorität, Fortschritt; Listenlängen begrenzt; IDs nur Ganzzahlen (über 64 Bit → 422 `number_too_large`) |
| Schlüssel in `app_setting` | nur feste Namen oder `plan_view:` + Ganzzahl aus dem Pfad; `_check_key` lehnt alles andere ab |
| Gespeicherte Werte | nur als JSON (`json.dumps`/`json.loads`), beim Lesen erneut geprüft; kaputter Wert → Standard |
| SQL | nur ORM; Sortieren passiert im Frontend auf festen Spalten |
| Suche | reiner Textvergleich (`includes`), kein `RegExp` aus Eingaben → kein ReDoS; Länge auf 100 Zeichen begrenzt |
| XSS | Treffer werden nicht hervorgehoben, kein `{@html}`; alles als Text-Interpolation |
| Aufräumen | gelöschter Plan → seine Ansicht wird mitgelöscht (IDs können wiederkehren) |
| Abhängigkeiten | keine neuen |
