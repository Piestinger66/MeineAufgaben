# Plan 10 – Kalender

> **Für KI-Werkzeuge:** Mit dem Skill `executing-plans` Schritt für Schritt abarbeiten. Schritte
> sind Checkboxen (`- [ ]`). Commits nur nach Freigabe durch den Nutzer.

**Ziel:** Ansicht „Kalender“ über alle aktiven Pläne: Monat und Woche, Verschieben durch Ziehen.

**Aufbau:** Die Aufgaben kommen aus dem vorhandenen `GET /api/my-tasks`. Die Logik der Übersicht
(ändern, abhaken, löschen, Panel) wandert in `OpenTasks` und wird von beiden Ansichten benutzt.
Datumslogik steht ohne Oberfläche in `lib/calendar.ts`. Neu am Server ist nur eine Einstellung;
keine Migration, keine neue Abhängigkeit.

Entwurf: [design.md](../design.md), Abschnitt „Erweiterung: Kalender (Plan 10)“.

**Stand des Codes hier:** am 2026-12-20 auf Basis von `a6030fc` in einer Wegwerf-Kopie erprobt
(pytest, vitest, svelte-check, build; Ziehen mit Maus und Tastatur im Browser).

## Dateien

| Datei | Aufgabe |
|---|---|
| `backend/…/schemas.py`, `services/settings.py`, `api/settings.py`, `domain/limits.py` | Ansicht `calendar`, Einstellung `calendar_view` |
| `frontend/src/lib/calendar.ts` (neu) | Tage, Zeiträume, Verteilung, Verschieben |
| `frontend/src/lib/openTasks.svelte.ts` (neu) | gemeinsamer Zustand von Übersicht und Kalender |
| `frontend/src/components/OpenTaskPanel.svelte` (neu) | Seitenpanel dazu |
| `frontend/src/components/TaskChip.svelte`, `CalendarDay.svelte`, `Calendar.svelte` (neu) | Aufgabe, Tag, Ansicht |
| `MyTasks.svelte`, `Sidebar.svelte`, `App.svelte`, `labels.de.ts`, `types.ts`, `api/settings.ts` | anpassen |

## Entscheidungen aus der Erprobung

- **Tastatur-Ziehen speichert erst beim Ablegen.** `svelte-dnd-action` meldet jeden Tab-Schritt als
  „abgelegt“; sonst ginge für jeden überquerten Tag eine Änderung an den Server.
- **Die verschobene Aufgabe steht am Zieltag vorn** (`pinnedId`), sonst verschwände sie auf vollen
  Tagen hinter „+n mehr“.
- **Aufgaben haben eine neutrale Fläche mit Planbalken.** Eine Tönung in Planfarbe drückt das Rot
  für „überfällig“ im Dunkelmodus auf 3,8:1 (nötig: 4,5:1).
- **Mindestbreite 52rem, darunter waagrecht scrollen.** Neben dem offenen Panel wären die Tage sonst
  unlesbar schmal; die geöffnete Aufgabe wird in den sichtbaren Bereich geholt.
- **Gelöschter Plan:** seine ID fliegt aus `hidden_plan_ids`. SQLite vergibt IDs neu, ein neuer Plan
  wäre sonst von Anfang an ausgeblendet.

## Sicherheit

| Gefahr | Abwehr |
|---|---|
| Zugriff anderer Programme auf die neue Einstellung | Sitzung, Pflicht-Header und Origin wie überall (Test: 401 ohne Sitzung) |
| Unsinnige oder riesige Werte | Positivliste für `mode`, höchstens 500 Plan-IDs, unbekannte Felder 422 |
| Kaputter Wert aus einer fremden Sicherung | beim Lesen erneut geprüft, sonst Standard |
| XSS über Titel oder Plannamen | nur Text, kein `{@html}`; CSP unverändert |


## Aufgabe 1: Einstellung am Server

- [x] **Schritt 1: Tests ergänzen** – `test_api_settings.py`, `test_api_recurrence.py`

````diff
diff --git a/backend/tests/test_api_recurrence.py b/backend/tests/test_api_recurrence.py
--- a/backend/tests/test_api_recurrence.py
+++ b/backend/tests/test_api_recurrence.py
@@ -213,3 +213,16 @@ def test_month_day_survives_short_month(client, task, monkeypatch):
     patch(client, feb["id"], title="Miete Februar")  # andere Änderung: Monatstag bleibt
     monkeypatch.setattr(task_service, "local_today", lambda: date(2027, 2, 28))
     assert complete(client, feb["id"])["next_task"]["due_date"] == "2027-03-31"
+
+
+def test_moving_a_recurring_task_keeps_rule_and_shifts_month_day(client, task):
+    """So schreibt der Kalender beim Ziehen: Beginn und Fälligkeit zusammen."""
+    monthly = {"unit": "month", "interval": 1, "weekdays": None, "until": "2026-12-31"}
+    patch(client, task["id"], start_date="2026-12-08", due_date="2026-12-10", recurrence=monthly)
+    moved = patch(client, task["id"], start_date="2026-12-13", due_date="2026-12-15")
+    assert moved.status_code == 200, moved.text
+    assert moved.json()["recurrence"] == {**monthly, "month_day": 15}
+    too_late = patch(client, task["id"], start_date="2026-12-31", due_date="2027-01-02")
+    assert too_late.status_code == 422
+    (current,) = client.get("/api/my-tasks").json()
+    assert (current["start_date"], current["due_date"]) == ("2026-12-13", "2026-12-15")
diff --git a/backend/tests/test_api_settings.py b/backend/tests/test_api_settings.py
--- a/backend/tests/test_api_settings.py
+++ b/backend/tests/test_api_settings.py
@@ -1,7 +1,7 @@
 """Zuletzt geöffneter Plan und Fenstertitel."""
 
 import pytest
-from apiclient import api_client
+from apiclient import anonymous_client, api_client
 from sqlalchemy.orm import Session
 
 from meineaufgaben.db.models import AppSetting
@@ -172,3 +172,56 @@ def test_broken_stored_view_reads_as_plan(client, engine):
         session.add(AppSetting(key="current_view", value='"unsinn"'))
         session.commit()
     assert client.get(VIEW_URL).json() == {"view": "plan"}
+
+
+def test_calendar_is_remembered_and_shown_in_title(client, titles):
+    assert client.put(VIEW_URL, json={"view": "calendar"}).json() == {"view": "calendar"}
+    assert client.get(VIEW_URL).json() == {"view": "calendar"}
+    assert titles[-1] == "Kalender – Meine Aufgaben"
+
+
+CALENDAR_URL = "/api/settings/calendar-view"
+
+
+def test_calendar_view_defaults_to_month(client):
+    assert client.get(CALENDAR_URL).json() == {"mode": "month", "hidden_plan_ids": []}
+
+
+def test_calendar_view_is_remembered_without_duplicates(client):
+    sent = {"mode": "week", "hidden_plan_ids": [3, 1, 3]}
+    saved = {"mode": "week", "hidden_plan_ids": [3, 1]}
+    assert client.put(CALENDAR_URL, json=sent).json() == saved
+    assert client.get(CALENDAR_URL).json() == saved
+
+
+@pytest.mark.parametrize(
+    "bad",
+    [
+        {"mode": "jahr"},
+        {"mode": "week", "hidden_plan_ids": ["x"]},
+        {"mode": "week", "hidden_plan_ids": list(range(501))},
+        {"mode": "week", "unbekannt": 1},
+    ],
+)
+def test_calendar_view_rejects_invalid(client, bad):
+    assert client.put(CALENDAR_URL, json=bad).status_code == 422
+    assert client.get(CALENDAR_URL).json()["mode"] == "month"
+
+
+def test_broken_stored_calendar_view_falls_back_to_default(client, session):
+    session.add(AppSetting(key="calendar_view", value='{"mode": "jahr"}'))
+    session.commit()
+    assert client.get(CALENDAR_URL).json() == {"mode": "month", "hidden_plan_ids": []}
+
+
+def test_deleted_plan_is_no_longer_hidden(client, make_plan):
+    """SQLite vergibt IDs neu: Ein neuer Plan darf nicht unsichtbar starten."""
+    plan = make_plan()
+    client.put(CALENDAR_URL, json={"mode": "week", "hidden_plan_ids": [plan["id"], 77]})
+    client.delete(f"/api/plans/{plan['id']}")
+    assert client.get(CALENDAR_URL).json() == {"mode": "week", "hidden_plan_ids": [77]}
+
+
+def test_calendar_view_needs_session(app):
+    assert anonymous_client(app).get(CALENDAR_URL).status_code == 401
+    assert anonymous_client(app).put(CALENDAR_URL, json={}).status_code == 401
````

- [x] **Schritt 2: Laufen lassen** – `cd backend; uv run pytest tests/test_api_settings.py tests/test_api_recurrence.py -q`
  → die neuen Kalender-Tests schlagen fehl (404/422). Der Wiederholungs-Test ist sofort grün: Er
  sichert nur ab, dass der Server das Verschieben so annimmt.

- [x] **Schritt 3: Umsetzen**

````diff
diff --git a/backend/meineaufgaben/api/settings.py b/backend/meineaufgaben/api/settings.py
--- a/backend/meineaufgaben/api/settings.py
+++ b/backend/meineaufgaben/api/settings.py
@@ -4,12 +4,13 @@ Darstellung, Ansicht je Plan."""
 from fastapi import APIRouter, Request
 
 from meineaufgaben.api.deps import SessionDep, show_plan_in_title
-from meineaufgaben.schemas import CurrentPlan, CurrentView, PlanView, ThemeSetting
+from meineaufgaben.schemas import CalendarView, CurrentPlan, CurrentView, PlanView, ThemeSetting
 from meineaufgaben.services import settings as settings_service
 
 router = APIRouter(prefix="/api/settings", tags=["Einstellungen"])
 
-MY_TASKS_TITLE = "Übersicht"
+# Fenstertitel der plan-übergreifenden Ansichten
+VIEW_TITLES = {"my_tasks": "Übersicht", "calendar": "Kalender"}
 
 
 @router.get("/current-plan")
@@ -33,8 +34,8 @@ def read_current_view(session: SessionDep) -> CurrentView:
 @router.put("/current-view")
 def set_current_view(data: CurrentView, session: SessionDep, request: Request) -> CurrentView:
     view = settings_service.set_current_view(session, data.view)
-    if view == "my_tasks":
-        show_plan_in_title(request, MY_TASKS_TITLE)
+    if view in VIEW_TITLES:
+        show_plan_in_title(request, VIEW_TITLES[view])
     else:
         plan = settings_service.current_plan(session)
         show_plan_in_title(request, None if plan is None else plan.name)
@@ -51,6 +52,16 @@ def set_theme(data: ThemeSetting, session: SessionDep) -> ThemeSetting:
     return ThemeSetting(theme=settings_service.set_theme(session, data.theme))
 
 
+@router.get("/calendar-view")
+def read_calendar_view(session: SessionDep) -> CalendarView:
+    return settings_service.calendar_view(session)
+
+
+@router.put("/calendar-view")
+def set_calendar_view(data: CalendarView, session: SessionDep) -> CalendarView:
+    return settings_service.set_calendar_view(session, data)
+
+
 @router.get("/plans/{plan_id}/view")
 def read_plan_view(plan_id: int, session: SessionDep) -> PlanView:
     return settings_service.plan_view(session, plan_id)
diff --git a/backend/meineaufgaben/domain/limits.py b/backend/meineaufgaben/domain/limits.py
--- a/backend/meineaufgaben/domain/limits.py
+++ b/backend/meineaufgaben/domain/limits.py
@@ -6,3 +6,4 @@ MAX_LABELS = 50
 MAX_TASKS = 5000  # je Plan
 MAX_CHECKLIST_ITEMS = 20  # je Aufgabe, wie im Planner
 MAX_LINKS = 20  # je Aufgabe
+MAX_HIDDEN_PLANS = 500  # im Kalender ausgeblendet
diff --git a/backend/meineaufgaben/schemas.py b/backend/meineaufgaben/schemas.py
--- a/backend/meineaufgaben/schemas.py
+++ b/backend/meineaufgaben/schemas.py
@@ -19,7 +19,7 @@ from meineaufgaben.db.models import (
     Progress,
 )
 from meineaufgaben.domain.colors import COLORS, DEFAULT_COLOR
-from meineaufgaben.domain.limits import MAX_BUCKETS, MAX_LABELS, MAX_TASKS
+from meineaufgaben.domain.limits import MAX_BUCKETS, MAX_HIDDEN_PLANS, MAX_LABELS, MAX_TASKS
 
 
 def _text(max_length: int, what: str) -> Callable[[str], str]:
@@ -113,11 +113,11 @@ class CurrentPlan(Input):
     plan_id: int | None
 
 
-ViewMode = Literal["plan", "my_tasks"]
+ViewMode = Literal["plan", "my_tasks", "calendar"]
 
 
 class CurrentView(Input):
-    """Zuletzt offene Ansicht: ein Plan oder „Übersicht“."""
+    """Zuletzt offene Ansicht: ein Plan, „Übersicht“ oder „Kalender“."""
 
     view: ViewMode
 
@@ -164,6 +164,15 @@ class PlanView(Input):
     filter: TaskFilter = Field(default_factory=TaskFilter)
 
 
+class CalendarView(Input):
+    """Kalender, wie ihn sich das Programm merkt (ohne Zeitraum und Suchtext)."""
+
+    mode: Literal["month", "week"] = "month"
+    hidden_plan_ids: Annotated[list[int], AfterValidator(_unique)] = Field(
+        default_factory=list, max_length=MAX_HIDDEN_PLANS
+    )
+
+
 class TaskCreate(Input):
     title: Title
 
diff --git a/backend/meineaufgaben/services/settings.py b/backend/meineaufgaben/services/settings.py
--- a/backend/meineaufgaben/services/settings.py
+++ b/backend/meineaufgaben/services/settings.py
@@ -12,13 +12,14 @@ from sqlalchemy import delete
 from sqlalchemy.orm import Session
 
 from meineaufgaben.db.models import AppSetting, Plan
-from meineaufgaben.schemas import CurrentView, PlanView, Theme, ThemeSetting, ViewMode
+from meineaufgaben.schemas import CalendarView, CurrentView, PlanView, Theme, ThemeSetting, ViewMode
 from meineaufgaben.services.plans import get_plan
 
 CURRENT_PLAN = "current_plan_id"
 CURRENT_VIEW = "current_view"
 THEME = "theme"
-KNOWN_KEYS = frozenset({CURRENT_PLAN, CURRENT_VIEW, THEME})
+CALENDAR_VIEW = "calendar_view"
+KNOWN_KEYS = frozenset({CURRENT_PLAN, CURRENT_VIEW, THEME, CALENDAR_VIEW})
 PLAN_VIEW_PREFIX = "plan_view:"
 
 
@@ -116,8 +117,28 @@ def set_plan_view(session: Session, plan_id: int, view: PlanView) -> PlanView:
     return view
 
 
+def calendar_view(session: Session) -> CalendarView:
+    """Gemerkter Kalender; Standard, wenn nichts (Gültiges) gespeichert ist."""
+    stored = _read(session, CALENDAR_VIEW)
+    if stored is None:
+        return CalendarView()
+    try:
+        return CalendarView.model_validate(stored)
+    except ValidationError:
+        return CalendarView()
+
+
+def set_calendar_view(session: Session, view: CalendarView) -> CalendarView:
+    _write(session, CALENDAR_VIEW, view.model_dump(mode="json"))
+    return view
+
+
 def forget_plan(session: Session, plan_id: int) -> None:
-    """Nach dem Löschen eines Plans: seine gemerkte Ansicht entfernen (SQLite kann die ID
-    später wieder vergeben)."""
+    """Nach dem Löschen eines Plans: seine gemerkte Ansicht und sein Ausblenden im Kalender
+    entfernen (SQLite kann die ID später wieder vergeben)."""
+    view = calendar_view(session)
+    if plan_id in view.hidden_plan_ids:
+        view.hidden_plan_ids.remove(plan_id)
+        set_calendar_view(session, view)
     session.execute(delete(AppSetting).where(AppSetting.key == _plan_view_key(plan_id)))
     session.commit()
````

- [x] **Schritt 4: Prüfen** – `uv run pytest -q; uv run ruff check meineaufgaben tests; uv run ruff format meineaufgaben tests` → grün

- [x] **Schritt 5: Commit** (nach Freigabe) – „Kalender: Ansicht und Einstellung am Server“

## Aufgabe 2: Typen, API und Datumslogik

- [x] **Schritt 1: Typen und API samt Test**

````diff
diff --git a/frontend/src/lib/api/settings.test.ts b/frontend/src/lib/api/settings.test.ts
--- a/frontend/src/lib/api/settings.test.ts
+++ b/frontend/src/lib/api/settings.test.ts
@@ -24,6 +24,14 @@ describe('API für Einstellungen', () => {
       '/api/settings/current-view',
       { view: 'my_tasks' },
     ],
+    ['getCalendarView', () => api.getCalendarView(), 'GET', '/api/settings/calendar-view', undefined],
+    [
+      'setCalendarView',
+      () => api.setCalendarView({ mode: 'week', hidden_plan_ids: [3] }),
+      'PUT',
+      '/api/settings/calendar-view',
+      { mode: 'week', hidden_plan_ids: [3] },
+    ],
   ] as const)('%s', async (_name, call, method, url, body) => {
     const fetchMock = vi.fn().mockResolvedValue(new Response('{}', { status: 200 }));
     vi.stubGlobal('fetch', fetchMock);
diff --git a/frontend/src/lib/api/settings.ts b/frontend/src/lib/api/settings.ts
--- a/frontend/src/lib/api/settings.ts
+++ b/frontend/src/lib/api/settings.ts
@@ -1,6 +1,6 @@
 // API für Einstellungen: Darstellung, gemerkte Ansicht je Plan und zuletzt offene Ansicht
-// (Plan oder „Übersicht“).
-import type { PlanView, Theme, ViewMode } from '../types';
+// (Plan, „Übersicht“ oder „Kalender“).
+import type { CalendarView, PlanView, Theme, ViewMode } from '../types';
 import { request } from './client';
 
 export const getTheme = (): Promise<{ theme: Theme }> => request('GET', '/settings/theme');
@@ -14,3 +14,7 @@ export const getCurrentView = (): Promise<{ view: ViewMode }> =>
   request('GET', '/settings/current-view');
 export const setCurrentView = (view: ViewMode): Promise<{ view: ViewMode }> =>
   request('PUT', '/settings/current-view', { view });
+export const getCalendarView = (): Promise<CalendarView> =>
+  request('GET', '/settings/calendar-view');
+export const setCalendarView = (view: CalendarView): Promise<CalendarView> =>
+  request('PUT', '/settings/calendar-view', view);
diff --git a/frontend/src/lib/types.ts b/frontend/src/lib/types.ts
--- a/frontend/src/lib/types.ts
+++ b/frontend/src/lib/types.ts
@@ -116,8 +116,16 @@ export interface ChecklistChanges {
 
 export type Theme = 'system' | 'light' | 'dark';
 export type ViewKind = 'board' | 'list';
-/** Zuletzt offene Ansicht: ein Plan oder „Übersicht“. */
-export type ViewMode = 'plan' | 'my_tasks';
+/** Zuletzt offene Ansicht: ein Plan, „Übersicht“ oder „Kalender“. */
+export type ViewMode = 'plan' | 'my_tasks' | 'calendar';
+export type CalendarMode = 'month' | 'week';
+
+/** Gemerkte Kalenderansicht (backend: schemas.CalendarView). */
+export interface CalendarView {
+  mode: CalendarMode;
+  hidden_plan_ids: number[];
+}
+
 export type DueFilter = 'overdue' | 'today' | 'this_week' | 'no_date';
 export type SortColumn = 'bucket' | 'title' | 'progress' | 'priority' | 'start_date' | 'due_date';
````

- [x] **Schritt 2: Test anlegen** – `frontend/src/lib/calendar.test.ts`

````ts
import { describe, expect, it } from 'vitest';
import {
  addDays, chipLimit, dayLabel, daysBetween, monthWeeks, moveChanges, periodTitle, shiftPeriod,
  splitDay, tasksByDay, weekDays,
} from './calendar';
import type { Task } from './types';

function task(fields: Partial<Task> = {}): Task {
  return {
    id: 1, uid: 'u', plan_id: 1, bucket_id: 1, title: 'Aufgabe', notes: '',
    progress: 'not_started', priority: 'medium', start_date: null, due_date: null,
    sort_order: 0, completed_at: null, label_ids: [], checklist_items: [], links: [], recurrence: null,
    ...fields,
  };
}
const ids = (tasks: Task[] | undefined) => tasks?.map((t) => t.id);

describe('Tage', () => {
  it.each([
    ['2026-12-31', 1, '2027-01-01'],
    ['2028-02-28', 1, '2028-02-29'], // Schaltjahr
    ['2027-02-28', 1, '2027-03-01'],
    ['2027-03-27', 2, '2027-03-29'], // Beginn der Sommerzeit am 28.03.
    ['2026-10-26', -2, '2026-10-24'], // Ende der Sommerzeit am 25.10.
    ['0002-01-01', 1, '0002-01-02'], // halb getippte Jahreszahl im Datumsfeld
  ])('%s + %i = %s', (day, days, expected) => {
    expect(addDays(day, days)).toBe(expected);
    expect(daysBetween(day, expected)).toBe(days);
  });

  it('Woche von Montag bis Sonntag, auch am Sonntag', () => {
    const week = weekDays('2026-12-20');
    expect([week[0], week[6], week.length]).toEqual(['2026-12-14', '2026-12-20', 7]);
    expect(weekDays('2026-12-14')).toEqual(week);
  });
});

describe('monthWeeks', () => {
  it.each([
    ['2026-12-20', 5, '2026-11-30', '2027-01-03'], // Jahreswechsel
    ['2027-02-10', 4, '2027-02-01', '2027-02-28'], // genau vier Wochen
    ['2027-05-31', 6, '2027-04-26', '2027-06-06'],
  ])('%s: %i Wochen, %s bis %s', (day, count, first, last) => {
    const weeks = monthWeeks(day);
    expect([weeks.length, weeks[0][0], weeks.at(-1)![6]]).toEqual([count, first, last]);
  });
});

describe('Zeitraum', () => {
  it('blättert monatsweise vom Monatsende, ohne einen Monat zu überspringen', () => {
    expect(shiftPeriod('2027-01-31', 'month', 1)).toBe('2027-02-01');
    expect(shiftPeriod('2027-01-31', 'month', -1)).toBe('2026-12-01');
  });
  it('blättert wochenweise', () => {
    expect(shiftPeriod('2026-12-30', 'week', 1)).toBe('2027-01-06');
  });
  it('benennt Monat, Woche und Tag', () => {
    expect(periodTitle('2026-12-20', 'month')).toBe('Dezember 2026');
    expect(periodTitle('2026-12-30', 'week')).toBe('28. Dez. – 3. Jan. 2027');
    expect(dayLabel('2026-12-20')).toBe('Sonntag, 20. Dezember 2026');
  });
});

describe('tasksByDay', () => {
  it('Fälligkeit vor Beginn; ohne Datum gar nicht', () => {
    const days = tasksByDay([
      task({ id: 1, start_date: '2026-12-01', due_date: '2026-12-05' }),
      task({ id: 2, start_date: '2026-12-01' }),
      task({ id: 3 }),
    ]);
    expect([...days.keys()].sort()).toEqual(['2026-12-01', '2026-12-05']);
    expect(ids(days.get('2026-12-01'))).toEqual([2]);
  });

  it('erledigte nur, wenn sie hier abgehakt wurden', () => {
    const done = { progress: 'completed', due_date: '2026-12-05' } as const;
    const days = tasksByDay([task({ id: 1, ...done }), task({ id: 2, ...done })], [2]);
    expect(ids(days.get('2026-12-05'))).toEqual([2]);
  });

  it('sortiert nach Priorität, dann Titel', () => {
    const due_date = '2026-12-05';
    const days = tasksByDay([
      task({ id: 1, due_date, title: 'B' }),
      task({ id: 2, due_date, title: 'A' }),
      task({ id: 3, due_date, title: 'Z', priority: 'urgent' }),
    ]);
    expect(ids(days.get(due_date))).toEqual([3, 2, 1]);
  });
});

describe('moveChanges', () => {
  it.each([
    ['nur Fälligkeit', { due_date: '2026-12-20' }, { due_date: '2026-12-24' }],
    ['nur Beginn', { start_date: '2026-12-20' }, { start_date: '2026-12-24' }],
    [
      'beides: Beginn rückt mit',
      { start_date: '2026-12-18', due_date: '2026-12-20' },
      { start_date: '2026-12-22', due_date: '2026-12-24' },
    ],
    ['derselbe Tag', { due_date: '2026-12-24' }, null],
  ])('%s', (_name, fields, expected) => {
    expect(moveChanges(task(fields), '2026-12-24')).toEqual(expected);
  });
});

describe('volle Tage', () => {
  it('passt die Anzahl der Höhe an, mindestens eine', () => {
    expect(chipLimit(700, 5)).toBe(3);
    expect(chipLimit(1200, 4)).toBe(9);
    expect(chipLimit(0, 6)).toBe(1);
  });
  it('zählt den Rest und zeigt die verschobene Aufgabe zuerst', () => {
    const tasks = [1, 2, 3, 4].map((id) => task({ id }));
    expect(splitDay(tasks, 4).more).toBe(0);
    const { shown, more } = splitDay(tasks, 2, 4);
    expect([ids(shown), more]).toEqual([[4, 1], 2]);
  });
});
````

- [x] **Schritt 3: Laufen lassen** – `cd frontend; npm test` → FAIL (`./calendar` fehlt)

- [x] **Schritt 4: Umsetzen** – `frontend/src/lib/calendar.ts`

````ts
// Ansicht „Kalender“: Tage, Zeiträume und Verteilung der Aufgaben – reine Logik.
// Tage sind Texte (JJJJ-MM-TT). Gerechnet wird in UTC: Dort hat jeder Tag 24 Stunden, die
// Zeitumstellung kann also keinen Tag verschlucken oder verdoppeln.
import { PRIORITY_ORDER } from './tasks';
import type { CalendarMode, Task, TaskChanges } from './types';

const DAY_MS = 86_400_000;

// Maße des Monatsrasters in px; Calendar.svelte reicht CHIP_PX als CSS-Variable weiter.
export const CHIP_PX = 24;
const CHIP_GAP_PX = 2;
const DAY_HEAD_PX = 26;
const MORE_PX = 22;
/** Niedrigste Wochenzeile: Kopf, eine Aufgabe und „+n mehr“. Darunter scrollt das Raster. */
export const MIN_WEEK_PX = DAY_HEAD_PX + CHIP_PX + CHIP_GAP_PX + MORE_PX;

const toUtc = (iso: string) => new Date(`${iso}T00:00:00Z`);
const toIso = (date: Date) => date.toISOString().slice(0, 10);

export function addDays(iso: string, days: number): string {
  const date = toUtc(iso);
  date.setUTCDate(date.getUTCDate() + days);
  return toIso(date);
}

export function daysBetween(from: string, to: string): number {
  return Math.round((toUtc(to).getTime() - toUtc(from).getTime()) / DAY_MS);
}

/** Montag bis Sonntag der Woche, in der `day` liegt. */
export function weekDays(day: string): string[] {
  const monday = addDays(day, -((toUtc(day).getUTCDay() + 6) % 7));
  return Array.from({ length: 7 }, (_, index) => addDays(monday, index));
}

/** Alle Wochen, die den Monat von `day` berühren (4 bis 6), samt Tagen der Nachbarmonate. */
export function monthWeeks(day: string): string[][] {
  const month = day.slice(0, 7);
  const weeks: string[][] = [];
  for (let week = weekDays(`${month}-01`); ; week = weekDays(addDays(week[0], 7))) {
    if (weeks.length > 0 && week[0].slice(0, 7) !== month) return weeks;
    weeks.push(week);
  }
}

/** Zurück/Weiter: eine Woche bzw. der Erste des Nachbarmonats. */
export function shiftPeriod(day: string, mode: CalendarMode, direction: -1 | 1): string {
  if (mode === 'week') return addDays(day, 7 * direction);
  const date = toUtc(`${day.slice(0, 7)}-01`);
  date.setUTCMonth(date.getUTCMonth() + direction);
  return toIso(date);
}

const monthFormat = new Intl.DateTimeFormat('de-DE', { month: 'long', year: 'numeric', timeZone: 'UTC' });
const shortFormat = new Intl.DateTimeFormat('de-DE', { day: 'numeric', month: 'short', timeZone: 'UTC' });
const longFormat = new Intl.DateTimeFormat('de-DE', {
  weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC',
});

/** „Dezember 2026“ bzw. „14. Dez. – 20. Dez. 2026“ */
export function periodTitle(day: string, mode: CalendarMode): string {
  if (mode === 'month') return monthFormat.format(toUtc(day));
  const days = weekDays(day);
  return `${shortFormat.format(toUtc(days[0]))} – ${shortFormat.format(toUtc(days[6]))} ${days[6].slice(0, 4)}`;
}

/** „Sonntag, 20. Dezember 2026“ (Name der Ablagefläche für Bildschirmleser) */
export const dayLabel = (day: string): string => longFormat.format(toUtc(day));

/** Der Tag, an dem die Aufgabe steht: Fälligkeit, sonst Beginn, sonst gar nicht. */
export const calendarDay = (task: Pick<Task, 'due_date' | 'start_date'>): string | null =>
  task.due_date ?? task.start_date;

/** Offene Aufgaben je Tag; hier abgehakte (`keep`) bleiben stehen. */
export function tasksByDay(
  tasks: readonly Task[],
  keep: readonly number[] = [],
): Map<string, Task[]> {
  const days = new Map<string, Task[]>();
  for (const task of tasks) {
    const day = calendarDay(task);
    if (day === null || (task.progress === 'completed' && !keep.includes(task.id))) continue;
    const list = days.get(day);
    if (list) list.push(task);
    else days.set(day, [task]);
  }
  for (const list of days.values()) {
    list.sort(
      (a, b) =>
        PRIORITY_ORDER.indexOf(a.priority) - PRIORITY_ORDER.indexOf(b.priority) ||
        a.title.localeCompare(b.title, 'de-DE') ||
        a.id - b.id,
    );
  }
  return days;
}

/** Änderung beim Ziehen auf einen anderen Tag; null = bleibt, wo sie ist.
 *  Ein Beginn rückt um denselben Abstand mit (wie bei Wiederholungen). */
export function moveChanges(
  task: Pick<Task, 'due_date' | 'start_date'>,
  day: string,
): TaskChanges | null {
  if (calendarDay(task) === day) return null;
  if (!task.due_date) return { start_date: day };
  if (!task.start_date) return { due_date: day };
  return { due_date: day, start_date: addDays(task.start_date, daysBetween(task.due_date, day)) };
}

/** Wie viele Aufgaben je Tag ins Monatsraster passen (mindestens eine). */
export function chipLimit(gridHeight: number, weeks: number): number {
  const free = Math.max(gridHeight / weeks, MIN_WEEK_PX) - DAY_HEAD_PX - MORE_PX;
  return Math.max(1, Math.floor(free / (CHIP_PX + CHIP_GAP_PX)));
}

/** Sichtbare Aufgaben eines Tages und die Anzahl hinter „+n mehr“. Die zuletzt verschobene
 *  (`pinnedId`) steht vorn, sonst verschwände sie beim Ablegen auf einem vollen Tag. */
export function splitDay(
  tasks: readonly Task[],
  limit: number,
  pinnedId: number | null = null,
): { shown: Task[]; more: number } {
  const ordered = [
    ...tasks.filter((t) => t.id === pinnedId),
    ...tasks.filter((t) => t.id !== pinnedId),
  ];
  const shown = ordered.slice(0, limit);
  return { shown, more: ordered.length - shown.length };
}
````

- [x] **Schritt 5: Prüfen** – `npm test` → grün

- [x] **Schritt 6: Commit** (nach Freigabe) – „Kalender: Datumslogik“

## Aufgabe 3: Gemeinsamer Zustand für Übersicht und Kalender

Umbau ohne sichtbare Änderung an der Übersicht.

- [x] **Schritt 1: Test anlegen** – `frontend/src/lib/openTasks.test.ts`

````ts
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as myTasksApi from './api/myTasks';
import * as taskApi from './api/tasks';
import { OpenTasks } from './openTasks.svelte';
import { PendingDelete } from './pendingDelete.svelte';
import type { Task, TaskUpdateResult } from './types';

vi.mock('./api/myTasks');
vi.mock('./api/plans');
vi.mock('./api/tasks');

function task(fields: Partial<Task> = {}): Task {
  return {
    id: 1, uid: 'u', plan_id: 1, bucket_id: 1, title: 'Aufgabe', notes: '',
    progress: 'not_started', priority: 'medium', start_date: null, due_date: '2026-12-20',
    sort_order: 0, completed_at: null, label_ids: [], checklist_items: [], links: [], recurrence: null,
    ...fields,
  };
}
const answer = (fields: Partial<TaskUpdateResult> = {}): TaskUpdateResult => ({
  ...task(fields),
  next_task: null, removed_task_id: null, series_ended: false, next_task_skipped: false,
  ...fields,
});

describe('OpenTasks', () => {
  const notify = vi.fn();
  let errors: unknown[];
  let store: OpenTasks;

  beforeEach(async () => {
    vi.resetAllMocks();
    errors = [];
    store = new OpenTasks({
      deletion: new PendingDelete(5000),
      attempt: (action) => action().catch((e) => void errors.push(e)),
      notify,
    });
    vi.mocked(myTasksApi.listMyTasks).mockResolvedValue([task(), task({ id: 2, title: 'Müll' })]);
    await store.reload();
  });

  it('verschiebt sofort und speichert dann', async () => {
    vi.mocked(taskApi.updateTask).mockResolvedValue(answer({ due_date: '2026-12-24' }));
    const saving = store.moveToDay(1, '2026-12-24');
    expect(store.openTask).toBeNull();
    expect(store.tasks[0].due_date).toBe('2026-12-24');
    await saving;
    expect(taskApi.updateTask).toHaveBeenCalledExactlyOnceWith(1, { due_date: '2026-12-24' });
  });

  it('fragt den Server nicht, wenn die Aufgabe auf ihrem Tag bleibt', async () => {
    await store.moveToDay(1, '2026-12-20');
    await store.moveToDay(99, '2026-12-24');
    expect(taskApi.updateTask).not.toHaveBeenCalled();
  });

  it('springt zurück, wenn der Server das Verschieben ablehnt', async () => {
    vi.mocked(taskApi.updateTask).mockRejectedValue(new Error('nein'));
    await store.moveToDay(1, '2026-12-24');
    expect(store.tasks[0].due_date).toBe('2026-12-20');
    expect([errors.length, store.panelKey]).toEqual([1, 1]);
  });

  it('Abhaken: bleibt stehen, Nachfolgerin kommt dazu, Meldung erscheint', async () => {
    vi.mocked(taskApi.updateTask).mockResolvedValue(
      answer({ progress: 'completed', next_task: task({ id: 3, due_date: '2026-12-27' }) }),
    );
    await store.toggle(store.tasks[0]);
    expect(store.keep).toEqual([1]);
    expect(store.tasks.map((t) => t.id)).toEqual([1, 2, 3]);
    expect(notify).toHaveBeenCalledOnce();
  });

  it('visible: Suche und gerade gelöschte Aufgabe', () => {
    store.query = 'müll';
    expect(store.visible.map((t) => t.id)).toEqual([2]);
    store.query = '';
    vi.useFakeTimers();
    store.remove(store.tasks[0]);
    expect(store.visible.map((t) => t.id)).toEqual([2]);
    vi.useRealTimers();
  });
});
````

- [x] **Schritt 2: Laufen lassen** – `npm test` → FAIL (`./openTasks.svelte` fehlt)

- [x] **Schritt 3: Umsetzen** – `frontend/src/lib/openTasks.svelte.ts`

````ts
// Offene Aufgaben aller aktiven Pläne mit allem, was man daran ändern kann – gemeinsam für
// „Übersicht“ und „Kalender“. Jede Ansicht hat ihr eigenes Exemplar; gelöscht wird über den
// einen PendingDelete der App.
import * as myTasksApi from './api/myTasks';
import * as plansApi from './api/plans';
import * as taskApi from './api/tasks';
import { moveChanges } from './calendar';
import { L } from './labels.de';
import type { PendingDelete } from './pendingDelete.svelte';
import { applyUpdate, orderWithTaskOnTop, toggleCompleted } from './tasks';
import type { ChecklistChanges, LinkInput, PlanDetail, Task, TaskChanges } from './types';
import { matchesSearch } from './view';

export interface OpenTasksDeps {
  deletion: PendingDelete;
  /** führt aus und zeigt Fehler in der Hinweisleiste der App */
  attempt: (action: () => Promise<void>) => Promise<void>;
  /** kurze Meldung der App (z. B. „Nächste Aufgabe am … angelegt“) */
  notify: (message: string) => void;
}

export class OpenTasks {
  tasks = $state<Task[]>([]);
  loaded = $state(false);
  query = $state('');
  /** hier abgehakt – bleiben bis zum Verlassen der Ansicht stehen */
  keep = $state<number[]>([]);
  openTaskId = $state<number | null>(null);
  /** Fälligkeit beim Öffnen des Panels (die Übersicht gruppiert danach) */
  frozen = $state<{ id: number; due: string | null } | null>(null);
  /** zählt hoch, wenn eine Änderung scheitert: Panel neu aufbauen */
  panelKey = $state(0);
  /** Buckets und Bezeichnungen fürs Panel, je Plan */
  private details = $state<Record<number, PlanDetail>>({});
  private readonly deps: OpenTasksDeps;

  constructor(deps: OpenTasksDeps) {
    this.deps = deps;
  }

  get visible(): Task[] {
    const hidden = this.deps.deletion.hiddenId;
    return this.tasks.filter((t) => t.id !== hidden && matchesSearch(t, this.query));
  }
  get openTask(): Task | null {
    return this.tasks.find((t) => t.id === this.openTaskId) ?? null;
  }
  get openPlan(): PlanDetail | null {
    return this.openTask ? (this.details[this.openTask.plan_id] ?? null) : null;
  }

  reload = async () => {
    this.tasks = await myTasksApi.listMyTasks();
    this.loaded = true;
  };

  /** Bei Fehler: Server-Stand neu laden, Panel zurücksetzen, Fehler weiterreichen. */
  private async orReload(action: () => Promise<void>) {
    try {
      await action();
    } catch (e) {
      await this.reload().catch(() => {});
      this.panelKey += 1;
      throw e;
    }
  }

  private keepIfCompleted(task: Task) {
    // Auch im Panel auf „Erledigt“ gesetzt: bleibt stehen wie beim Abhaken.
    if (task.progress === 'completed' && !this.keep.includes(task.id)) {
      this.keep = [...this.keep, task.id];
    }
  }

  private replace(updated: Task) {
    this.tasks = this.tasks.map((t) => (t.id === updated.id ? updated : t));
    this.keepIfCompleted(updated);
  }

  // Nachfolgerin erscheint an ihrem Termin, eine zurückgenommene verschwindet. tasks erst nach
  // der Antwort lesen (sonst überschriebe sie eine andere Antwort).
  change = (id: number, changes: TaskChanges) =>
    this.deps.attempt(() =>
      this.orReload(async () => {
        const before = this.tasks.find((t) => t.id === id);
        const result = await taskApi.updateTask(id, changes);
        const applied = applyUpdate(this.tasks, result, before);
        this.tasks = applied.tasks;
        this.keepIfCompleted(result);
        if (applied.message) this.deps.notify(applied.message);
      }),
    );

  toggle = (task: Task) => {
    const progress = toggleCompleted(task.progress);
    this.replace({ ...task, progress }); // sofort sichtbar
    return this.change(task.id, { progress });
  };

  /** Im Kalender auf einen anderen Tag gezogen. */
  moveToDay = (id: number, day: string) => {
    const task = this.tasks.find((t) => t.id === id);
    const changes = task && moveChanges(task, day);
    if (!changes) return Promise.resolve();
    this.replace({ ...task, ...changes } as Task); // sofort sichtbar
    return this.change(id, changes);
  };

  open = (task: Task) =>
    this.deps.attempt(() =>
      this.orReload(async () => {
        if (!this.details[task.plan_id]) {
          const plan = await plansApi.getPlan(task.plan_id);
          this.details = { ...this.details, [task.plan_id]: plan };
        }
        this.frozen = { id: task.id, due: task.due_date };
        this.openTaskId = task.id;
      }),
    );

  close = () => {
    this.openTaskId = null;
    this.frozen = null;
  };

  // Die vollständige Reihenfolge des Ziel-Buckets kennt nur der Server: frisch laden.
  moveToBucket = (task: Task, bucketId: number) =>
    this.deps.attempt(() =>
      this.orReload(async () => {
        const all = await taskApi.listTasks(task.plan_id);
        const moved = await taskApi.orderBucket(
          bucketId,
          orderWithTaskOnTop(all, bucketId, task.id),
        );
        const updated = moved.find((t) => t.id === task.id);
        if (updated) this.replace(updated);
      }),
    );

  addChecklistItem = (taskId: number, text: string) =>
    this.deps.attempt(async () => this.replace(await taskApi.addChecklistItem(taskId, text)));
  updateChecklistItem = (itemId: number, changes: ChecklistChanges) =>
    this.deps.attempt(() =>
      this.orReload(async () => this.replace(await taskApi.updateChecklistItem(itemId, changes))),
    );
  deleteChecklistItem = (itemId: number) =>
    this.deps.attempt(async () => this.replace(await taskApi.deleteChecklistItem(itemId)));

  openLink = (linkId: number) => this.deps.attempt(() => taskApi.openLink(linkId));
  /** true, wenn gespeichert – sonst behält das Formular die Eingabe. */
  saveLink = async (taskId: number, linkId: number | null, input: LinkInput) => {
    let saved = false;
    await this.deps.attempt(async () => {
      this.replace(
        linkId === null
          ? await taskApi.addLink(taskId, input)
          : await taskApi.updateLink(linkId, input),
      );
      saved = true;
    });
    return saved;
  };
  deleteLink = (linkId: number) =>
    this.deps.attempt(async () => this.replace(await taskApi.deleteLink(linkId)));

  remove = (task: Task) => {
    this.close();
    this.deps.deletion.schedule(task.id, L.taskDeleted(task.title), () => {
      this.tasks = this.tasks.filter((t) => t.id !== task.id);
      return this.deps.attempt(() => this.orReload(() => taskApi.deleteTask(task.id)));
    });
  };
}
````

- [x] **Schritt 4: Panel** – `frontend/src/components/OpenTaskPanel.svelte`

````svelte
<script lang="ts">
  // Seitenpanel für „Übersicht“ und „Kalender“: verbindet TaskPanel mit dem gemeinsamen Zustand.
  import type { OpenTasks } from '../lib/openTasks.svelte';
  import TaskPanel from './TaskPanel.svelte';

  let { store }: { store: OpenTasks } = $props();

  const task = $derived(store.openTask);
  const plan = $derived(store.openPlan);
</script>

{#if task && plan}
  {#key `${task.id}-${store.panelKey}`}
    <TaskPanel
      {task}
      buckets={plan.buckets}
      labels={plan.labels}
      onchange={(changes) => task && store.change(task.id, changes)}
      onbucket={(bucketId) => task && store.moveToBucket(task, bucketId)}
      onchecklistadd={(text) => task && store.addChecklistItem(task.id, text)}
      onchecklistupdate={store.updateChecklistItem}
      onchecklistdelete={store.deleteChecklistItem}
      onlinkopen={store.openLink}
      onlinksave={async (linkId, input) => (task ? store.saveLink(task.id, linkId, input) : false)}
      onlinkdelete={store.deleteLink}
      ondelete={() => task && store.remove(task)}
      onclose={store.close}
    />
  {/key}
{/if}
````

- [x] **Schritt 5: Übersicht umstellen**

````diff
diff --git a/frontend/src/components/MyTasks.svelte b/frontend/src/components/MyTasks.svelte
--- a/frontend/src/components/MyTasks.svelte
+++ b/frontend/src/components/MyTasks.svelte
@@ -1,167 +1,41 @@
 <script lang="ts">
   // Ansicht „Übersicht“: offene Aufgaben aller aktiven Pläne nach Fälligkeit.
-  // Eigener Zustand; Löschen läuft über den gemeinsamen PendingDelete der App.
-  import { onMount } from 'svelte';
+  // Daten und Änderungen liegen in OpenTasks (gemeinsam mit dem Kalender).
+  import { onMount, untrack } from 'svelte';
   import MyTaskRow from './MyTaskRow.svelte';
-  import TaskPanel from './TaskPanel.svelte';
-  import * as myTasksApi from '../lib/api/myTasks';
-  import * as plansApi from '../lib/api/plans';
-  import * as taskApi from '../lib/api/tasks';
+  import OpenTaskPanel from './OpenTaskPanel.svelte';
   import { L } from '../lib/labels.de';
   import { groupByDue } from '../lib/myTasks';
-  import type { PendingDelete } from '../lib/pendingDelete.svelte';
-  import { applyUpdate, orderWithTaskOnTop, toggleCompleted } from '../lib/tasks';
-  import type { ChecklistChanges, LinkInput, PlanDetail, PlanSummary, Task, TaskChanges } from '../lib/types';
-  import { matchesSearch } from '../lib/view';
+  import { OpenTasks, type OpenTasksDeps } from '../lib/openTasks.svelte';
+  import type { PlanSummary } from '../lib/types';
 
-  interface Props {
+  interface Props extends OpenTasksDeps {
     plans: PlanSummary[];
     today: string;
-    deletion: PendingDelete;
-    attempt: (action: () => Promise<void>) => Promise<void>;
-    /** kurze Meldung der App (z. B. „Nächste Aufgabe am … angelegt“) */
-    notify: (message: string) => void;
   }
   let { plans, today, deletion, attempt, notify }: Props = $props();
 
-  let tasks = $state<Task[]>([]);
-  let loaded = $state(false);
-  let query = $state('');
-  let keep = $state<number[]>([]); // hier abgehakt – bleiben bis zum Verlassen stehen
-  let openTaskId = $state<number | null>(null);
-  let frozen = $state<{ id: number; due: string | null } | null>(null);
-  let panelKey = $state(0);
-  let details = $state<Record<number, PlanDetail>>({}); // Buckets/Bezeichnungen fürs Panel
+  const store = new OpenTasks(untrack(() => ({ deletion, attempt, notify })));
   let searchField = $state<HTMLInputElement>();
 
   const planById = $derived(new Map(plans.map((plan) => [plan.id, plan])));
-  const visible = $derived(
-    tasks.filter((t) => t.id !== deletion.hiddenId && matchesSearch(t, query)),
+  const groups = $derived(
+    groupByDue(store.visible, today, { keep: store.keep, frozen: store.frozen }),
   );
-  const groups = $derived(groupByDue(visible, today, { keep, frozen }));
-  const openTask = $derived(tasks.find((t) => t.id === openTaskId) ?? null);
-  const openPlan = $derived(openTask ? (details[openTask.plan_id] ?? null) : null);
 
   export function focusSearch() {
     searchField?.focus();
     searchField?.select();
   }
 
-  async function reload() {
-    tasks = await myTasksApi.listMyTasks();
-    loaded = true;
-  }
-
   onMount(() => {
-    attempt(reload);
+    attempt(store.reload);
   });
 
-  /** Bei Fehler: Server-Stand neu laden, Panel zurücksetzen, Fehler weiterreichen. */
-  async function orReload(action: () => Promise<void>) {
-    try {
-      await action();
-    } catch (e) {
-      await reload().catch(() => {});
-      panelKey += 1;
-      throw e;
-    }
-  }
-
-  function keepIfCompleted(task: Task) {
-    // Auch im Panel auf „Erledigt“ gesetzt: bleibt stehen wie beim Abhaken.
-    if (task.progress === 'completed' && !keep.includes(task.id)) keep = [...keep, task.id];
-  }
-
-  function replaceTask(updated: Task) {
-    tasks = tasks.map((t) => (t.id === updated.id ? updated : t));
-    keepIfCompleted(updated);
-  }
-
-  // Antwort übernehmen wie in App: Nachfolgerin erscheint in ihrer Gruppe, eine zurückgenommene
-  // verschwindet. tasks erst nach der Antwort lesen (sonst überschriebe sie eine andere Antwort).
-  const changeTask = (id: number, changes: TaskChanges) =>
-    attempt(() =>
-      orReload(async () => {
-        const before = tasks.find((t) => t.id === id);
-        const result = await taskApi.updateTask(id, changes);
-        const applied = applyUpdate(tasks, result, before);
-        tasks = applied.tasks;
-        keepIfCompleted(result);
-        if (applied.message) notify(applied.message);
-      }),
-    );
-
-  function toggleTask(task: Task) {
-    const progress = toggleCompleted(task.progress);
-    replaceTask({ ...task, progress }); // sofort sichtbar
-    changeTask(task.id, { progress });
-  }
-
-  const openDetails = (task: Task) =>
-    attempt(() =>
-      orReload(async () => {
-        if (!details[task.plan_id]) {
-          details = { ...details, [task.plan_id]: await plansApi.getPlan(task.plan_id) };
-        }
-        frozen = { id: task.id, due: task.due_date };
-        openTaskId = task.id;
-      }),
-    );
-
-  function closeDetails() {
-    openTaskId = null;
-    frozen = null;
-  }
-
-  // Die vollständige Reihenfolge des Ziel-Buckets kennt nur der Server: frisch laden.
-  const moveToBucket = (task: Task, bucketId: number) =>
-    attempt(() =>
-      orReload(async () => {
-        const all = await taskApi.listTasks(task.plan_id);
-        const moved = await taskApi.orderBucket(bucketId, orderWithTaskOnTop(all, bucketId, task.id));
-        const updated = moved.find((t) => t.id === task.id);
-        if (updated) replaceTask(updated);
-      }),
-    );
-
-  const checklistAdd = (taskId: number, text: string) =>
-    attempt(async () => replaceTask(await taskApi.addChecklistItem(taskId, text)));
-  const checklistUpdate = (itemId: number, changes: ChecklistChanges) =>
-    attempt(() =>
-      orReload(async () => replaceTask(await taskApi.updateChecklistItem(itemId, changes))),
-    );
-  const checklistDelete = (itemId: number) =>
-    attempt(async () => replaceTask(await taskApi.deleteChecklistItem(itemId)));
-
-  const openLink = (linkId: number) => attempt(() => taskApi.openLink(linkId));
-  /** true, wenn gespeichert – sonst behält das Formular die Eingabe. */
-  async function saveLink(taskId: number, linkId: number | null, input: LinkInput) {
-    let saved = false;
-    await attempt(async () => {
-      replaceTask(
-        linkId === null
-          ? await taskApi.addLink(taskId, input)
-          : await taskApi.updateLink(linkId, input),
-      );
-      saved = true;
-    });
-    return saved;
-  }
-  const deleteLink = (linkId: number) =>
-    attempt(async () => replaceTask(await taskApi.deleteLink(linkId)));
-
-  function deleteTask(task: Task) {
-    closeDetails();
-    deletion.schedule(task.id, L.taskDeleted(task.title), () => {
-      tasks = tasks.filter((t) => t.id !== task.id);
-      return attempt(() => orReload(() => taskApi.deleteTask(task.id)));
-    });
-  }
-
   function onsearchkey(e: KeyboardEvent) {
-    if (e.key === 'Escape' && query) {
+    if (e.key === 'Escape' && store.query) {
       e.preventDefault(); // TaskPanel ignoriert behandelte Esc – leert nur die Suche
-      query = '';
+      store.query = '';
     }
   }
 </script>
@@ -170,7 +44,7 @@
   <h1>{L.myTasks}</h1>
   <input
     bind:this={searchField}
-    bind:value={query}
+    bind:value={store.query}
     type="search"
     placeholder={L.search}
     title={L.searchHint}
@@ -181,8 +55,8 @@
 
 <div class="workspace">
   <div class="groups">
-    {#if loaded && groups.length === 0}
-      <p class="muted">{query.trim() ? L.noSearchMatches : L.noOpenTasks}</p>
+    {#if store.loaded && groups.length === 0}
+      <p class="muted">{store.query.trim() ? L.noSearchMatches : L.noOpenTasks}</p>
     {/if}
     {#each groups as { group, tasks: groupTasks } (group)}
       {#snippet rows()}
@@ -192,9 +66,9 @@
               {task}
               plan={planById.get(task.plan_id)}
               {today}
-              open={task.id === openTaskId}
-              ontoggle={() => toggleTask(task)}
-              onopen={() => openDetails(task)}
+              open={task.id === store.openTaskId}
+              ontoggle={() => store.toggle(task)}
+              onopen={() => store.open(task)}
             />
           {/each}
         </ul>
@@ -214,26 +88,7 @@
       </section>
     {/each}
   </div>
-  {#if openTask && openPlan}
-    {#key `${openTask.id}-${panelKey}`}
-      <TaskPanel
-        task={openTask}
-        buckets={openPlan.buckets}
-        labels={openPlan.labels}
-        onchange={(changes) => openTask && changeTask(openTask.id, changes)}
-        onbucket={(bucketId) => openTask && moveToBucket(openTask, bucketId)}
-        onchecklistadd={(text) => openTask && checklistAdd(openTask.id, text)}
-        onchecklistupdate={checklistUpdate}
-        onchecklistdelete={checklistDelete}
-        onlinkopen={openLink}
-        onlinksave={async (linkId, input) =>
-          openTask ? saveLink(openTask.id, linkId, input) : false}
-        onlinkdelete={deleteLink}
-        ondelete={() => openTask && deleteTask(openTask)}
-        onclose={closeDetails}
-      />
-    {/key}
-  {/if}
+  <OpenTaskPanel {store} />
 </div>
 
 <style>
````

- [x] **Schritt 6: Prüfen** – `npm test; npm run check; npm run build` → grün. Im Browser (Testordner)
  in der Übersicht: abhaken und zurücknehmen, Details ändern, Bucket wechseln, Checkliste, Link,
  löschen mit Rückgängig, Suche mit Esc.

- [x] **Schritt 7: Commit** (nach Freigabe) – „Übersicht: Logik in gemeinsamen Baustein ausgelagert“

## Aufgabe 4: Kalender-Oberfläche

- [x] **Schritt 1: Texte**

````diff
diff --git a/frontend/src/lib/labels.de.ts b/frontend/src/lib/labels.de.ts
--- a/frontend/src/lib/labels.de.ts
+++ b/frontend/src/lib/labels.de.ts
@@ -38,6 +38,18 @@ export const L = {
   noOpenTasks: 'Keine offenen Aufgaben.',
   noSearchMatches: 'Keine offene Aufgabe passt zur Suche.',
 
+  calendar: 'Kalender',
+  calendarModes: { month: 'Monat', week: 'Woche' },
+  previousPeriod: { month: 'Voriger Monat', week: 'Vorige Woche' },
+  nextPeriod: { month: 'Nächster Monat', week: 'Nächste Woche' },
+  today: 'Heute',
+  calendarPlans: 'Pläne im Kalender',
+  plansShown: (shown: number, total: number) => `Pläne (${shown} von ${total})`,
+  moreTasks: (count: number) => `+${count} mehr`,
+  moreTasksOn: (count: number, day: string) => `${count} weitere am ${day} – Woche öffnen`,
+  startsOnly: 'nur Beginn, keine Fälligkeit',
+  noMatchesInPeriod: 'In diesem Zeitraum passt keine offene Aufgabe zur Suche.',
+
   planMenu: 'Planmenü',
   planName: 'Name des Plans',
   rename: 'Umbenennen',
@@ -177,14 +189,14 @@ export const L = {
   // Ansagen beim Ziehen per Tastatur (svelte-dnd-action, siehe lib/dnd.ts).
   dnd: {
     dragStarted: ({ itemLabel, position, count }) =>
-      `${itemLabel} aufgenommen, Position ${position} von ${count}. Pfeiltasten verschieben, Tab wechselt den Bucket, Leertaste legt ab.`,
+      `${itemLabel} aufgenommen, Position ${position} von ${count}. Pfeiltasten verschieben, Tab wechselt zum nächsten Bucket oder Tag, Leertaste legt ab.`,
     movedToPosition: ({ itemLabel, zoneLabel, position, count }) =>
       `${itemLabel} in ${zoneLabel}, Position ${position} von ${count}.`,
     movedToZoneStart: ({ itemLabel, zoneLabel }) => `${itemLabel} an den Anfang von ${zoneLabel}.`,
     movedToZoneEnd: ({ itemLabel, zoneLabel }) => `${itemLabel} ans Ende von ${zoneLabel}.`,
     dropped: ({ itemLabel, zoneLabel, position, count }) =>
       `${itemLabel} abgelegt in ${zoneLabel}, Position ${position} von ${count}.`,
-    zoneActiveInstruction: 'Tab wechselt den Bucket, Leertaste legt die Aufgabe hier ab.',
+    zoneActiveInstruction: 'Tab wechselt zum nächsten Bucket oder Tag, Leertaste legt die Aufgabe hier ab.',
     zoneDragDisabledInstruction: 'Hier kann nichts abgelegt werden.',
   } as AriaStrings,
   // Wiederholung (Plan 8)
````

- [x] **Schritt 2: Aufgabe** – `frontend/src/components/TaskChip.svelte`

````svelte
<script lang="ts">
  // Aufgabe im Kalender: eine Zeile mit Planfarbe. Der Kreis hakt ab, der Titel öffnet die Details.
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { dueState } from '../lib/tasks';
  import type { PlanSummary, Task } from '../lib/types';
  import RecurIcon from './RecurIcon.svelte';

  interface Props {
    task: Task;
    plan: PlanSummary | undefined;
    today: string;
    open: boolean;
    /** Woche: Titel darf umbrechen. */
    wrap: boolean;
    ontoggle: () => void;
    onopen: () => void;
  }
  let { task, plan, today, open, wrap, ontoggle, onopen }: Props = $props();

  let chip = $state<HTMLElement>();
  // Das Panel nimmt dem Kalender Platz weg: die geöffnete Aufgabe im Blick behalten.
  $effect(() => {
    if (open) chip?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  });

  const done = $derived(task.progress === 'completed');
  const overdue = $derived(dueState(task, today) === 'overdue');
  const priorityIcon = { urgent: '‼', important: '!', medium: '', low: '' } as const;
  // Was im Raster nur als Farbe oder Zeichen zu sehen ist, steht im Tooltip in Worten.
  const hint = $derived(
    [
      task.title,
      plan?.name,
      priorityIcon[task.priority] && L.priorityLabels[task.priority],
      overdue && L.dueGroups.overdue,
      !task.due_date && L.startsOnly,
    ]
      .filter(Boolean)
      .join(' · '),
  );
</script>

<div
  bind:this={chip}
  class="chip"
  class:done
  class:open
  class:wrap
  class:overdue
  style:--plan={plan ? colorCss(plan.color) : 'var(--border)'}
>
  <button
    class="check"
    aria-pressed={done}
    aria-label={done ? L.markOpen(task.title) : L.markDone(task.title)}
    title={done ? L.markOpen(task.title) : L.markDone(task.title)}
    onclick={ontoggle}
  >
    <span aria-hidden="true">{done ? '✓' : ''}</span>
  </button>
  <!-- Text im Span: svelte-dnd-action zieht nicht, wenn die Maus direkt auf dem Knopf liegt
       (siehe TaskCard). -->
  <button class="title" title={hint} aria-label={hint} onclick={onopen}><span>{task.title}</span></button>
  {#if priorityIcon[task.priority]}
    <span class="priority {task.priority}" aria-hidden="true">{priorityIcon[task.priority]}</span>
  {/if}
  <RecurIcon {task} />
</div>

<style>
  .chip {
    display: flex;
    align-items: center;
    gap: 0.3rem;
    height: var(--chip);
    padding: 0 0.3rem;
    font-size: 0.8rem;
    /* Fläche neutral statt in Planfarbe getönt: Rot für „überfällig“ wäre sonst kaum lesbar. */
    border: 1px solid var(--border);
    border-left: 4px solid var(--plan);
    border-radius: 4px;
    background: var(--card);
  }
  .wrap { height: auto; min-height: var(--chip); align-items: flex-start; padding-block: 0.25rem; }
  .chip:hover,
  .open { background: var(--hover); }
  .check {
    flex: none;
    width: 0.9rem;
    height: 0.9rem;
    margin-top: 1px;
    padding: 0;
    border-radius: 50%;
    border: 1.5px solid var(--muted);
    background: transparent;
    font-size: 0.6rem;
    line-height: 1;
    display: grid;
    place-items: center;
  }
  .check:hover { border-color: var(--accent); }
  .done .check { background: var(--accent); border-color: var(--accent); color: var(--panel); }
  .title { flex: 1; min-width: 0; padding: 0; border: none; background: none; text-align: left; }
  .title span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .wrap .title span { white-space: normal; overflow-wrap: anywhere; hyphens: auto; }
  .overdue .title { color: var(--danger); }
  .done .title { color: var(--muted); text-decoration: line-through; }
  .priority { font-weight: 700; }
  .urgent { color: var(--danger); }
  .important { color: var(--warning); }
  button:focus-visible { outline-offset: -1px; }
</style>
````

- [x] **Schritt 3: Tag** – `frontend/src/components/CalendarDay.svelte`

````svelte
<script lang="ts">
  // Ein Tag im Kalender: Ablagefläche für Aufgaben, im Monat mit „+n mehr“.
  import { dndzone, SOURCES, TRIGGERS, type DndEvent, type Item } from 'svelte-dnd-action';
  import { dayLabel, splitDay } from '../lib/calendar';
  import { trackKeyboardDrag } from '../lib/dnd';
  import { L } from '../lib/labels.de';
  import type { PlanSummary, Task } from '../lib/types';
  import TaskChip from './TaskChip.svelte';

  interface Props {
    day: string;
    tasks: Task[];
    /** höchstens so viele Aufgaben zeigen; Infinity = alle (Woche) */
    limit: number;
    pinnedId: number | null;
    planById: Map<number, PlanSummary>;
    today: string;
    /** gehört zum Nachbarmonat */
    outside: boolean;
    openTaskId: number | null;
    onmove: (taskId: number) => void;
    ontoggle: (task: Task) => void;
    onopen: (task: Task) => void;
    onmore: () => void;
  }
  let {
    day, tasks, limit, pinnedId, planById, today, outside, openTaskId,
    onmove, ontoggle, onopen, onmore,
  }: Props = $props();

  const split = $derived(splitDay(tasks, limit, pinnedId));
  // Während des Ziehens führt svelte-dnd-action die Liste; jede Änderung der Aufgaben
  // überschreibt sie wieder (beschreibbares $derived, wie in BucketColumn).
  let items = $derived(split.shown);
  const wrap = $derived(limit === Infinity);

  function consider(e: CustomEvent<DndEvent<Item>>) {
    const { info } = e.detail;
    items = e.detail.items as Task[];
    trackKeyboardDrag(info);
    // Tastatur: Jeder Tab-Schritt meldet „abgelegt“. Gespeichert wird erst am Schluss – sonst
    // ginge für jeden überquerten Tag eine Änderung an den Server.
    if (info.source === SOURCES.KEYBOARD && info.trigger === TRIGGERS.DRAG_STOPPED) {
      onmove(Number(info.id));
    }
  }

  function finalize(e: CustomEvent<DndEvent<Item>>) {
    const { info } = e.detail;
    items = e.detail.items as Task[];
    if (info.source === SOURCES.POINTER && info.trigger === TRIGGERS.DROPPED_INTO_ZONE) {
      onmove(Number(info.id));
    }
  }
</script>

<div class="day" class:outside class:today={day === today}>
  <span class="number" aria-hidden="true">{Number(day.slice(8))}</span>
  <div
    class="tasks"
    class:wrap
    aria-label={dayLabel(day)}
    data-dnd-zone
    use:dndzone={{
      items,
      flipDurationMs: 0,
      type: 'calendar-task',
      dropTargetStyle: {},
      dropTargetClasses: ['drop-target'],
    }}
    onconsider={consider}
    onfinalize={finalize}
  >
    {#each items as task (task.id)}
      <div>
        <TaskChip
          {task}
          plan={planById.get(task.plan_id)}
          {today}
          open={task.id === openTaskId}
          {wrap}
          ontoggle={() => ontoggle(task)}
          onopen={() => onopen(task)}
        />
      </div>
    {/each}
  </div>
  {#if split.more}
    <button class="more" aria-label={L.moreTasksOn(split.more, dayLabel(day))} onclick={onmore}>
      {L.moreTasks(split.more)}
    </button>
  {/if}
</div>

<style>
  .day {
    min-width: 0;
    display: flex;
    flex-direction: column;
    padding: 2px 4px 0;
    background: var(--panel);
    border-right: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
  }
  .number {
    flex: none;
    align-self: flex-end;
    min-width: 22px;
    height: 22px;
    margin-bottom: 2px;
    padding: 0 4px;
    border-radius: 11px;
    font-size: 0.8rem;
    line-height: 22px;
    text-align: center;
  }
  .today .number { background: var(--accent); color: var(--panel); font-weight: 700; }
  .outside { background: var(--bg); }
  .outside .number { color: var(--muted); }
  .tasks {
    flex: 1;
    min-height: 0;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    gap: 2px;
    border-radius: 4px;
  }
  .wrap { overflow: visible; min-height: 6rem; }
  .tasks:global(.drop-target) { outline: 1px dashed var(--accent); outline-offset: -1px; }
  .more {
    flex: none;
    height: 20px;
    padding: 0 0.3rem;
    border: none;
    background: none;
    color: var(--muted);
    font-size: 0.75rem;
    text-align: left;
  }
  .more:hover { color: var(--accent); }
</style>
````

- [x] **Schritt 4: Ansicht** – `frontend/src/components/Calendar.svelte`

````svelte
<script lang="ts">
  // Ansicht „Kalender“: offene Aufgaben aller aktiven Pläne als Monat oder Woche.
  // Daten und Änderungen liegen in OpenTasks (gemeinsam mit der Übersicht).
  import { onMount, untrack } from 'svelte';
  import CalendarDay from './CalendarDay.svelte';
  import Menu from './Menu.svelte';
  import OpenTaskPanel from './OpenTaskPanel.svelte';
  import * as settingsApi from '../lib/api/settings';
  import {
    CHIP_PX, chipLimit, MIN_WEEK_PX, monthWeeks, periodTitle, shiftPeriod, tasksByDay, weekDays,
  } from '../lib/calendar';
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import { OpenTasks, type OpenTasksDeps } from '../lib/openTasks.svelte';
  import type { CalendarMode, CalendarView, PlanSummary } from '../lib/types';
  import { toggled } from '../lib/view';

  interface Props extends OpenTasksDeps {
    plans: PlanSummary[];
    today: string;
  }
  let { plans, today, deletion, attempt, notify }: Props = $props();

  const store = new OpenTasks(untrack(() => ({ deletion, attempt, notify })));
  let view = $state<CalendarView | null>(null); // null = noch nicht geladen
  let anchor = $state(untrack(() => today)); // irgendein Tag im gezeigten Zeitraum
  let pinnedId = $state<number | null>(null); // zuletzt verschoben
  let gridHeight = $state(0);
  let searchField = $state<HTMLInputElement>();

  const mode = $derived(view?.mode ?? 'month');
  const hiddenPlans = $derived(view?.hidden_plan_ids ?? []);
  const activePlans = $derived(plans.filter((plan) => !plan.archived));
  const shownPlans = $derived(activePlans.filter((plan) => !hiddenPlans.includes(plan.id)));
  const planById = $derived(new Map(plans.map((plan) => [plan.id, plan])));

  const weeks = $derived(mode === 'month' ? monthWeeks(anchor) : [weekDays(anchor)]);
  const limit = $derived(mode === 'month' ? chipLimit(gridHeight, weeks.length) : Infinity);
  const days = $derived(
    tasksByDay(store.visible.filter((t) => !hiddenPlans.includes(t.plan_id)), store.keep),
  );
  const nothingFound = $derived(
    store.query.trim() !== '' && !weeks.some((week) => week.some((day) => days.has(day))),
  );

  export function focusSearch() {
    searchField?.focus();
    searchField?.select();
  }

  onMount(() => {
    attempt(async () => {
      const [saved] = await Promise.all([settingsApi.getCalendarView(), store.reload()]);
      view = saved;
    });
  });

  function changeView(changes: Partial<CalendarView>) {
    if (!view) return;
    const next = { ...view, ...changes };
    view = next; // sofort sichtbar; Speichern im Hintergrund
    attempt(async () => {
      await settingsApi.setCalendarView(next);
    });
  }

  function show(day: string, nextMode: CalendarMode = mode) {
    anchor = day;
    pinnedId = null;
    if (nextMode !== mode) changeView({ mode: nextMode });
  }

  function move(taskId: number, day: string) {
    pinnedId = taskId;
    store.moveToDay(taskId, day);
  }

  function onsearchkey(e: KeyboardEvent) {
    if (e.key === 'Escape' && store.query) {
      e.preventDefault(); // TaskPanel ignoriert behandelte Esc – leert nur die Suche
      store.query = '';
    }
  }
</script>

<div class="topbar">
  <h1>{L.calendar}</h1>
  <div class="period">
    <button aria-label={L.previousPeriod[mode]} title={L.previousPeriod[mode]} onclick={() => show(shiftPeriod(anchor, mode, -1))}>‹</button>
    <button onclick={() => show(today)}>{L.today}</button>
    <button aria-label={L.nextPeriod[mode]} title={L.nextPeriod[mode]} onclick={() => show(shiftPeriod(anchor, mode, 1))}>›</button>
  </div>
  <h2 aria-live="polite">{periodTitle(anchor, mode)}</h2>
  <div class="tools">
    <div class="switch" role="group" aria-label={L.viewLabel}>
      {#each ['month', 'week'] as const as kind (kind)}
        <button aria-pressed={mode === kind} onclick={() => show(anchor, kind)}>{L.calendarModes[kind]}</button>
      {/each}
    </div>
    <Menu label={L.calendarPlans} kind="dialog" align="right">
      {#snippet button()}
        <span class:active={shownPlans.length < activePlans.length}>
          {shownPlans.length < activePlans.length
            ? L.plansShown(shownPlans.length, activePlans.length)
            : L.plans}
        </span>
      {/snippet}
      {#snippet children()}
        <div class="plans">
          {#each activePlans as plan (plan.id)}
            <label>
              <input
                type="checkbox"
                checked={!hiddenPlans.includes(plan.id)}
                onchange={() => changeView({ hidden_plan_ids: toggled(hiddenPlans, plan.id) })}
              />
              <span class="dot" style:background={colorCss(plan.color)}></span>
              {plan.name}
            </label>
          {:else}
            <span class="muted">{L.noPlans}</span>
          {/each}
        </div>
      {/snippet}
    </Menu>
    <input
      bind:this={searchField}
      bind:value={store.query}
      type="search"
      maxlength="100"
      placeholder={L.search}
      title={L.searchHint}
      aria-label={L.searchHint}
      onkeydown={onsearchkey}
    />
  </div>
</div>

{#if nothingFound}<p class="muted note" role="status">{L.noMatchesInPeriod}</p>{/if}

<div class="workspace">
  <div class="calendar">
    {#if view}
      <div class="weekdays" aria-hidden="true">
        {#each L.weekdaysShort as weekday (weekday)}<span>{weekday}</span>{/each}
      </div>
      <div
        class="grid"
        bind:clientHeight={gridHeight}
        style:--chip="{CHIP_PX}px"
        style:--rows="repeat({weeks.length}, minmax({MIN_WEEK_PX}px, 1fr))"
        class:week={mode === 'week'}
      >
        {#each weeks.flat() as day (day)}
          <CalendarDay
            {day}
            tasks={days.get(day) ?? []}
            {limit}
            {pinnedId}
            {planById}
            {today}
            outside={mode === 'month' && day.slice(0, 7) !== anchor.slice(0, 7)}
            openTaskId={store.openTaskId}
            onmove={(taskId) => move(taskId, day)}
            ontoggle={store.toggle}
            onopen={store.open}
            onmore={() => show(day, 'week')}
          />
        {/each}
      </div>
    {/if}
  </div>
  <OpenTaskPanel {store} />
</div>

<style>
  .topbar, .tools, .period { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
  .period { gap: 0.25rem; }
  .tools { margin-left: auto; }
  h1 { font-size: 1.4rem; margin: 0; }
  h2 { font-size: 1.1rem; font-weight: 600; margin: 0; }
  input[type='search'] { width: 14rem; }
  .switch { display: flex; }
  .switch button { border-radius: 0; }
  .switch button:first-child { border-radius: 6px 0 0 6px; }
  .switch button:last-child { border-radius: 0 6px 6px 0; border-left: none; }
  .switch button[aria-pressed='true'] { background: var(--accent); border-color: var(--accent); color: var(--panel); }
  .active { color: var(--accent); font-weight: 600; }
  .plans { display: flex; flex-direction: column; gap: 0.3rem; padding: 0.4rem; max-height: 60vh; overflow-y: auto; }
  .plans label { display: flex; align-items: center; gap: 0.4rem; font-size: 0.9rem; }
  .dot { flex: none; width: 0.7rem; height: 0.7rem; border-radius: 50%; }
  .note { margin: 0; }
  .workspace { flex: 1; min-height: 0; display: flex; gap: 1rem; }
  /* Mit offenem Panel bleibt wenig Platz: lieber waagrecht scrollen als Tage unlesbar schmal. */
  .calendar { flex: 1; min-width: 0; overflow-x: auto; display: flex; flex-direction: column; }
  .weekdays, .grid { min-width: 52rem; }
  .weekdays {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    font-size: 0.8rem;
    color: var(--muted);
    text-align: center;
    padding-bottom: 0.25rem;
  }
  .grid {
    position: relative; /* Bezugsrahmen für .sr-only, wie im Board */
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    grid-template-rows: var(--rows);
    border-top: 1px solid var(--border);
    border-left: 1px solid var(--border);
  }
  .grid.week { grid-template-rows: minmax(100%, max-content); }
</style>
````

- [x] **Schritt 5: Seitenleiste und App**

````diff
diff --git a/frontend/src/App.svelte b/frontend/src/App.svelte
--- a/frontend/src/App.svelte
+++ b/frontend/src/App.svelte
@@ -7,6 +7,7 @@
   import AppearanceMenu from './components/AppearanceMenu.svelte';
   import BackupDialog from './components/BackupDialog.svelte';
   import Board from './components/Board.svelte';
+  import Calendar from './components/Calendar.svelte';
   import ConfirmDialog from './components/ConfirmDialog.svelte';
   import FilterNotice from './components/FilterNotice.svelte';
   import InfoBar from './components/InfoBar.svelte';
@@ -73,9 +74,9 @@
   let addRequest = $state(0);
   let toolbar = $state<ReturnType<typeof Toolbar>>();
 
-  // Was im Hauptbereich steht: ein Plan oder die plan-übergreifende Ansicht „Übersicht“.
+  // Was im Hauptbereich steht: ein Plan oder eine plan-übergreifende Ansicht.
   let mode = $state<ViewMode>('plan');
-  let myTasks = $state<ReturnType<typeof MyTasks>>();
+  let overall = $state<ReturnType<typeof MyTasks> | ReturnType<typeof Calendar>>();
 
   let version = $state<string | null>(null);
   let plans = $state<PlanSummary[]>([]);
@@ -122,7 +123,7 @@
   }
 
   async function openPlan(id: number | null) {
-    // Ein wartendes Löschen erst abschließen: Kommt es aus „Übersicht“, kann die Aufgabe
+    // Ein wartendes Löschen erst abschließen: Kommt es aus Übersicht oder Kalender, kann die Aufgabe
     // zu dem Plan gehören, der gleich geladen wird – sonst stünde sie dort noch als Karte.
     await deletion.flush();
     mode = 'plan';
@@ -146,12 +147,12 @@
     await api.setCurrentPlan(id);
   }
 
-  async function openMyTasks() {
+  async function openOverall(view: Exclude<ViewMode, 'plan'>) {
     await deletion.flush(); // wie bei openPlan: erst löschen, dann die Liste laden
     openTaskId = null;
-    mode = 'my_tasks';
+    mode = view;
     // setCurrentPlan merkt beim Öffnen eines Plans die Ansicht „plan“ mit (Server).
-    await settingsApi.setCurrentView('my_tasks');
+    await settingsApi.setCurrentView(view);
   }
 
   async function reloadPlan() {
@@ -172,8 +173,8 @@
       ]);
       version = info.version;
       plans = list;
-      if (view.view === 'my_tasks') await openMyTasks();
-      else await openPlan(pickStartPlan(list, current.plan_id));
+      if (view.view === 'plan') await openPlan(pickStartPlan(list, current.plan_id));
+      else await openOverall(view.view);
     });
     // Über Mitternacht: „überfällig“ und „heute fällig“ aktuell halten.
     const timer = setInterval(() => (today = todayIso()), 60_000);
@@ -399,10 +400,10 @@
   function onshortcut(e: KeyboardEvent) {
     const shortcut = shortcutFor(e, document.querySelector('dialog[open]') !== null);
     if (!shortcut) return;
-    if (mode === 'my_tasks') {
+    if (mode !== 'plan') {
       if (shortcut !== 'search') return; // N: neue Aufgaben nur im Plan
       e.preventDefault();
-      myTasks?.focusSearch();
+      overall?.focusSearch();
       return;
     }
     if (!plan) return;
@@ -443,8 +444,8 @@
     <Sidebar
       {plans}
       currentId={mode === 'plan' ? (plan?.id ?? null) : null}
-      myTasksOpen={mode === 'my_tasks'}
-      onmytasks={() => attempt(openMyTasks)}
+      {mode}
+      onview={(view) => attempt(() => openOverall(view))}
       onopen={(id) => attempt(() => openPlan(id))}
       oncreate={createPlan}
     />
@@ -465,7 +466,16 @@
 
     {#if mode === 'my_tasks'}
       <MyTasks
-        bind:this={myTasks}
+        bind:this={overall}
+        {plans}
+        {today}
+        {deletion}
+        {attempt}
+        notify={(message) => notice.show(message)}
+      />
+    {:else if mode === 'calendar'}
+      <Calendar
+        bind:this={overall}
         {plans}
         {today}
         {deletion}
diff --git a/frontend/src/components/Sidebar.svelte b/frontend/src/components/Sidebar.svelte
--- a/frontend/src/components/Sidebar.svelte
+++ b/frontend/src/components/Sidebar.svelte
@@ -1,21 +1,27 @@
 <script lang="ts">
-  // Eintrag „Übersicht“, darunter die Pläne; archivierte eingeklappt unten.
+  // Einträge „Übersicht“ und „Kalender“, darunter die Pläne; archivierte eingeklappt unten.
   import { colorCss } from '../lib/colors';
   import { L } from '../lib/labels.de';
   import { NAME_MAX } from '../lib/limits';
   import { splitPlans } from '../lib/plans';
-  import type { PlanSummary } from '../lib/types';
+  import type { PlanSummary, ViewMode } from '../lib/types';
   import InlineEdit from './InlineEdit.svelte';
 
+  type OverallView = Exclude<ViewMode, 'plan'>;
+  const overall: { view: OverallView; icon: string; name: string }[] = [
+    { view: 'my_tasks', icon: '☑', name: L.myTasks },
+    { view: 'calendar', icon: '▦', name: L.calendar },
+  ];
+
   interface Props {
     plans: PlanSummary[];
     currentId: number | null;
-    myTasksOpen: boolean;
-    onmytasks: () => void;
+    mode: ViewMode;
+    onview: (view: OverallView) => void;
     onopen: (id: number) => void;
     oncreate: (name: string) => void;
   }
-  let { plans, currentId, myTasksOpen, onmytasks, onopen, oncreate }: Props = $props();
+  let { plans, currentId, mode, onview, onopen, oncreate }: Props = $props();
 
   let creating = $state(false);
   const groups = $derived(splitPlans(plans));
@@ -40,15 +46,19 @@
 {/snippet}
 
 <nav aria-label={L.plans}>
-  <button
-    class="plan my-tasks"
-    class:current={myTasksOpen}
-    aria-current={myTasksOpen ? 'page' : undefined}
-    onclick={onmytasks}
-  >
-    <span class="icon" aria-hidden="true">☑</span>
-    <span class="name">{L.myTasks}</span>
-  </button>
+  <div class="overall">
+    {#each overall as { view, icon, name } (view)}
+      <button
+        class="plan"
+        class:current={mode === view}
+        aria-current={mode === view ? 'page' : undefined}
+        onclick={() => onview(view)}
+      >
+        <span class="icon" aria-hidden="true">{icon}</span>
+        <span class="name">{name}</span>
+      </button>
+    {/each}
+  </div>
 
   <h2>{L.plans}</h2>
   {@render planList(groups.active)}
@@ -95,7 +105,7 @@
   .dot { flex: none; width: 0.7rem; height: 0.7rem; border-radius: 50%; }
   /* so breit wie der Farbpunkt, damit die Namen bündig stehen */
   .icon { flex: none; width: 0.7rem; display: grid; place-items: center; font-size: 0.85rem; }
-  .my-tasks { margin-bottom: 0.75rem; }
+  .overall { display: flex; flex-direction: column; gap: 2px; margin-bottom: 0.75rem; }
   .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
   .add { align-self: flex-start; background: none; border-color: transparent; color: var(--accent); }
   details { margin-top: 0.75rem; }
````

- [x] **Schritt 6: Prüfen** – `npm test; npm run check; npm run build` → grün, 0 Warnungen

- [x] **Schritt 7: Commit** (nach Freigabe) – „Kalender mit Monat, Woche und Ziehen“

## Aufgabe 5: Abnahme

- [x] **Testordner** `C:\Temp\meineaufgaben-test-p10` mit Beispielplan und einem zweiten Plan; nie `data/`.
  Im Browserbetrieb hell und dunkel, bei 1280 × 800 und schmaler:
  - Monat, Woche, Zurück/Heute/Weiter über den Jahreswechsel; gemerkt nach Neustart
  - Ziehen mit Maus und Tastatur (Leertaste, Tab, Leertaste): genau ein `PATCH`; Beginn rückt mit;
    Aufgabe nur mit Beginn; auf einen vollen Tag und von ihm weg
  - Ziehen hinter das Ende einer Wiederholung: Meldung, Aufgabe springt zurück
  - Abhaken (auch wiederkehrend), „+n mehr“, Panel in der Woche, Löschen mit Rückgängig
  - Pläne ausblenden, archivierter Plan fehlt, Suche mit und ohne Treffer, `/` und `Esc`
  - Board: Ziehen per Maus und Tastatur unverändert; Konsole ohne Fehler
- [x] **Fenstertest durch den Nutzer** im Programmfenster, vor allem Ziehen mit der echten Maus

## Aufgabe 6: Doku und Abschluss

- [x] `docs/anleitung.md`: Abschnitt „Kalender“ nach „Übersicht“ (Inhalt, Monat/Woche, Ziehen mit
  mitrückendem Beginn, „+n mehr“, Pläne ausblenden, keine Vorschau auf Wiederholungen); dazu
  „Pläne“ (zuletzt offene Ansicht) und „Tastenkürzel“ ergänzen
- [x] `CHANGELOG.md`, Unreleased → Neu: „Kalender“; `README.md`, falls dort Ansichten aufgezählt sind
- [x] `ROADMAP.md`: Plan 10 ✓ nach der Abnahme
- [x] Security-Scan der Änderungen ab `e645c5e` (Stufe medium, Start nach Bestätigung); Befunde
  einzeln mit Test beheben
- [x] Release 1.4.0 nur auf Anfrage (Version an drei Stellen, siehe `AGENTS.md`)
