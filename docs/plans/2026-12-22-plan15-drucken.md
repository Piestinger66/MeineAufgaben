# Plan 15 – Drucken und PDF

> **Für KI-Werkzeuge:** Mit dem Skill `executing-plans` Schritt für Schritt abarbeiten, testgetrieben
> (`test-driven-development`). Schritte sind Checkboxen (`- [ ]`). Commits nur nach Freigabe durch
> den Nutzer.

**Ziel:** Board, Liste und Übersicht übersichtlich drucken oder als PDF speichern.

**Aufbau:** **Drucken …** (oder Strg+P) öffnet `PrintDialog` mit zwei Häkchen. Danach legt er
`PrintSheet` an, eine eigene Ansicht nur fürs Papier, und ruft `window.print()` auf. Was in welcher
Gliederung gedruckt wird, entscheidet `lib/print.ts`. Das Backend merkt sich nur die Häkchen. Keine
neue Abhängigkeit, keine Migration.

Entwurf: [design.md](../design.md), Abschnitt „Erweiterung: Drucken und PDF (Plan 15)“.

**Stand des Codes hier:** geschrieben am 2026-12-22 auf Basis von `df6d8ad` (Release 1.8.0). Die
Codeblöcke stammen aus einer Wegwerfkopie: pytest (676), ruff, vitest (313), svelte-check (0/0) und
Build grün. Mit dem Beispielplan und 45 Zusatzaufgaben wurde der Ablauf in Edge ohne Fenster
durchgespielt (`window.print` ersetzt); die Druckseiten wurden als PDF ausgegeben und angesehen: hell
trotz Dunkelmodus, saubere Umbrüche, Spaltenköpfe der Liste auf jeder Seite. **Nicht geprüft:** der
echte Druckdialog, vor allem im Programmfenster (Aufgabe 1), und das Aussehen des Dialogs.

Umgesetzt und im Browser abgenommen am 2026-12-22 (dort mit ersetztem `window.print`). Abweichung: Der
Fokus liegt beim Öffnen auf **Drucken …** statt auf **Abbrechen** (unten eingearbeitet). In der Druckprobe
erschien die Vorschau; Speichern, Abbrechen und erneutes Drucken bestätigte der Handtest.

## Dateien

| Datei | Aufgabe |
|---|---|
| `backend/meineaufgaben/schemas.py`, `services/settings.py`, `api/settings.py` | Häkchen merken |
| `backend/tests/test_api_settings_print.py` (neu) | Tests dazu |
| `frontend/src/lib/print.ts` (neu) + Test | Auswahl, Gliederung, Anzahl |
| `frontend/src/lib/shortcuts.ts` + Test | Strg+P |
| `lib/types.ts`, `lib/labels.de.ts`, `lib/api/settings.ts` + Test | Typ, Texte, Abruf |
| `components/PrintSheet.svelte` (neu), `app.css` | Druckansicht |
| `components/PrintDialog.svelte` (neu) | Häkchen, Druck auslösen |
| `components/Toolbar.svelte`, `components/MyTasks.svelte`, `App.svelte` | Knopf, Strg+P, Einbinden |
| `docs/anleitung.md`, `CHANGELOG.md`, `ROADMAP.md`, `AGENTS.md` | Doku |

## Entscheidungen

- **Druckansicht direkt unter `#app`:** Beim Drucken ist alles daneben ausgeblendet. Läge sie in der
  Übersicht, verschwände sie mit. Deshalb hält `App.svelte` den Dialog, die Übersicht meldet nur,
  was zu drucken ist.
- **Regeln greifen nur, wenn eine Druckansicht da ist.** Sonst käme aus dem Kalender ein leeres Blatt.
- **Abräumen erst bei `afterprint`**, falls `print()` zurückkehrt, bevor der Druckdialog zu ist. Bleibt
  das Ereignis aus, öffnet der nächste Druck trotzdem neu (`{#key}`).
- **Quelle als Funktion:** Strg+P beim Tippen speichert das Feld erst, wenn der Dialog den Fokus nimmt.
  Der Dialog liest deshalb den laufenden Stand, nicht eine Kopie.
- **„5 von 12“ zählt beide Zahlen mit denselben Häkchen:** Ohne „Erledigte Aufgaben“ zählen erledigte
  auf keiner Seite mit.
- **Bezeichnungen in der Übersicht:** `/api/my-tasks` liefert nur Nummern. Die Namen werden beim
  Drucken aus den betroffenen Plänen geholt.
- **In der Übersicht hier Abgehaktes wird nicht gedruckt**, auch wenn es noch durchgestrichen dasteht.

## Sicherheit

| Gefahr | Abwehr |
|---|---|
| Zugriff anderer Programme/Webseiten | Sitzung (Test: 401), Pflicht-Header, Origin |
| Unsinnige Eingaben | zwei Wahrheitswerte, unbekannte Felder abgelehnt, sonst 422 |
| Kaputter gespeicherter Wert | Standardwerte (Test) |
| XSS über Titel, Notizen, Namen | nur Text, kein `{@html}`; CSP unverändert. In der Probe blieb `<b>` Text |
| SQL-Injection, Pfade, Shell | nur ORM; keine Dateien, keine Aufrufe |
| PDF liegt unverschlüsselt | Hinweis in der Anleitung |
| Abhängigkeiten | keine neuen |

Befehle: Backend in `backend/` mit `uv run --no-sync pytest …`, Frontend in `frontend/`. Diffs gelten
gegen `df6d8ad`.

---

## Aufgabe 1: Öffnet das Programmfenster den Druckdialog?

Alles Weitere hängt daran, deshalb zuerst und ohne Projektcode.

- [x] **Schritt 1: Wegwerfskript** im Temp-Ordner (nicht im Projekt), `druckprobe.py`:

```python
import webview

HTML = """<h1 id="t">Druckprobe</h1><button onclick="los()">Drucken</button>
<script>
addEventListener('afterprint', () => document.title = t.textContent = 'afterprint gemeldet');
function los() { print(); t.textContent += ' – print() kehrte zurück'; }
</script>"""
webview.create_window("Druckprobe", html=HTML)
webview.start()
```

- [x] **Schritt 2: Starten und mit dem Nutzer ansehen** (`uv run --no-sync python <Temp>\druckprobe.py`):
  Auf **Drucken** klicken, „Als PDF speichern“ wählen, speichern; danach einmal abbrechen.
  Erwartet: Druckdialog erscheint, das PDF entsteht, danach steht „afterprint gemeldet“ da.
- [x] **Schritt 3: Falls kein Dialog erscheint: anhalten** und mit dem Nutzer entscheiden. Ausweg wäre
  der Druckaufruf von WebView2 aus Python (`CoreWebView2.ShowPrintUI`). Fehlt nur `afterprint`, geht es
  weiter: Die Druckansicht bleibt dann unsichtbar stehen, bis zum nächsten Druck.

---

## Aufgabe 2: Häkchen merken (Backend)

- [x] **Schritt 1: Test schreiben**

`backend/tests/test_api_settings_print.py` (neu):

```python
"""Gemerkte Häkchen im Druckdialog (Plan 15)."""

import pytest

from meineaufgaben.db.models import AppSetting
from tests.apiclient import anonymous_client

URL = "/api/settings/print-options"
DEFAULT = {"details": False, "completed": False}


def test_defaults_to_compact(client):
    assert client.get(URL).json() == DEFAULT


def test_is_remembered(client):
    sent = {"details": True, "completed": False}
    assert client.put(URL, json=sent).json() == sent
    assert client.get(URL).json() == sent


@pytest.mark.parametrize("bad", [{"details": "vielleicht"}, {"details": None}, {"unbekannt": True}])
def test_rejects_invalid(client, bad):
    assert client.put(URL, json=bad).status_code == 422
    assert client.get(URL).json() == DEFAULT


@pytest.mark.parametrize("value", ["kaputt", "[]", '{"details": "vielleicht"}'])
def test_broken_stored_value_falls_back_to_default(client, session, value):
    session.add(AppSetting(key="print_options", value=value))
    session.commit()
    assert client.get(URL).json() == DEFAULT


def test_needs_session(app):
    assert anonymous_client(app).get(URL).status_code == 401
    assert anonymous_client(app).put(URL, json=DEFAULT).status_code == 401
```

- [x] **Schritt 2:** `uv run --no-sync pytest tests/test_api_settings_print.py` → schlägt fehl (404).

- [x] **Schritt 3: Umsetzen**

`backend/meineaufgaben/schemas.py`:

```diff
@@ -188,4 +188,11 @@ class ReminderSetting(Input):
 
 
+class PrintOptions(Input):
+    """Häkchen im Druckdialog (Plan 15)."""
+
+    details: bool = False  # Notizen und Checklisten
+    completed: bool = False  # erledigte Aufgaben
+
+
 class AutostartSetting(Input):
     enabled: bool
```

`backend/meineaufgaben/services/settings.py`:

```diff
@@ -18,4 +18,5 @@ from meineaufgaben.schemas import (
     CurrentView,
     PlanView,
+    PrintOptions,
     ReminderSetting,
     Theme,
@@ -34,4 +35,5 @@ REMINDER_LAST = "reminder_last_date"
 HIDE_HINT_SHOWN = "hide_hint_shown"
 QUICK_ADD_PLAN = "quick_add_plan_id"
+PRINT_OPTIONS = "print_options"
 KNOWN_KEYS = frozenset(
     {
@@ -44,4 +46,5 @@ KNOWN_KEYS = frozenset(
         HIDE_HINT_SHOWN,
         QUICK_ADD_PLAN,
+        PRINT_OPTIONS,
     }
 )
@@ -160,4 +163,20 @@ def set_calendar_view(session: Session, view: CalendarView) -> CalendarView:
 
 
+def print_options(session: Session) -> PrintOptions:
+    """Gemerkte Häkchen beim Drucken; Standard, wenn nichts (Gültiges) gespeichert ist."""
+    stored = _read(session, PRINT_OPTIONS)
+    if stored is None:
+        return PrintOptions()
+    try:
+        return PrintOptions.model_validate(stored)
+    except ValidationError:
+        return PrintOptions()
+
+
+def set_print_options(session: Session, value: PrintOptions) -> PrintOptions:
+    _write(session, PRINT_OPTIONS, value.model_dump(mode="json"))
+    return value
+
+
 def reminder(session: Session) -> ReminderSetting:
     """Tägliche Erinnerung; Standard, wenn nichts (Gültiges) gespeichert ist."""
```

`backend/meineaufgaben/api/settings.py`:

```diff
@@ -15,4 +15,5 @@ from meineaufgaben.schemas import (
     CurrentView,
     PlanView,
+    PrintOptions,
     QuickAddPlan,
     ReminderSetting,
@@ -97,4 +98,14 @@ def read_quick_add_plan(session: SessionDep) -> QuickAddPlan:
 
 
+@router.get("/print-options")
+def read_print_options(session: SessionDep) -> PrintOptions:
+    return settings_service.print_options(session)
+
+
+@router.put("/print-options")
+def set_print_options(data: PrintOptions, session: SessionDep) -> PrintOptions:
+    return settings_service.set_print_options(session, data)
+
+
 @router.get("/reminder")
 def read_reminder(session: SessionDep) -> ReminderSetting:
```

- [x] **Schritt 4:** Test grün, dann ganzes pytest, `ruff check`, `ruff format`.

---

## Aufgabe 3: Typ, Texte, Abruf, Tastenkürzel

- [x] **Schritt 1: Tests ergänzen**

`frontend/src/lib/api/settings.test.ts`:

```diff
@@ -35,4 +35,12 @@ describe('API für Einstellungen', () => {
       { enabled: false, time: '06:45' },
     ],
+    ['getPrintOptions', () => api.getPrintOptions(), 'GET', '/api/settings/print-options', undefined],
+    [
+      'setPrintOptions',
+      () => api.setPrintOptions({ details: true, completed: false }),
+      'PUT',
+      '/api/settings/print-options',
+      { details: true, completed: false },
+    ],
     ['getAutostart', () => api.getAutostart(), 'GET', '/api/settings/autostart', undefined],
     ['setAutostart', () => api.setAutostart(true), 'PUT', '/api/settings/autostart', { enabled: true }],
```

`frontend/src/lib/shortcuts.test.ts`:

```diff
@@ -21,4 +21,12 @@ describe('shortcutFor', () => {
       .toBeNull();
   });
+  it('Strg+P druckt, auch beim Tippen', () => {
+    expect(shortcutFor(key('p', { ctrlKey: true }), false)).toBe('print');
+    expect(shortcutFor(key('P', { ctrlKey: true, target: { tagName: 'INPUT' } }), false)).toBe('print');
+    expect(shortcutFor(key('p'), false)).toBeNull();
+    expect(shortcutFor(key('p', { ctrlKey: true, shiftKey: true }), false)).toBeNull();
+    expect(shortcutFor(key('p', { ctrlKey: true, altKey: true }), false)).toBeNull();
+    expect(shortcutFor(key('p', { ctrlKey: true }), true)).toBeNull();
+  });
   it('nicht mit Strg/Alt, bei offenem Dialog oder schon behandelt', () => {
     expect(shortcutFor(key('n', { ctrlKey: true }), false)).toBeNull();
```

- [x] **Schritt 2:** `npx vitest run src/lib/shortcuts.test.ts src/lib/api/settings.test.ts` → schlägt fehl.

- [x] **Schritt 3: Umsetzen**

`frontend/src/lib/types.ts`:

```diff
@@ -174,4 +174,11 @@ export interface ReminderSetting {
 }
 
+/** Häkchen im Druckdialog (backend: schemas.PrintOptions). */
+export interface PrintOptions {
+  /** Notizen und Checklisten */
+  details: boolean;
+  completed: boolean;
+}
+
 /** „Mit Windows starten“. available: false im Browserbetrieb – dann kein Schalter. */
 export interface AutostartState {
```

`frontend/src/lib/api/settings.ts`:

```diff
@@ -5,4 +5,5 @@ import type {
   CalendarView,
   PlanView,
+  PrintOptions,
   ReminderSetting,
   Theme,
@@ -32,4 +33,8 @@ export const getReminder = (): Promise<ReminderSetting> => request('GET', '/sett
 export const setReminder = (value: ReminderSetting): Promise<ReminderSetting> =>
   request('PUT', '/settings/reminder', value);
+export const getPrintOptions = (): Promise<PrintOptions> =>
+  request('GET', '/settings/print-options');
+export const setPrintOptions = (value: PrintOptions): Promise<PrintOptions> =>
+  request('PUT', '/settings/print-options', value);
 export const getAutostart = (): Promise<AutostartState> => request('GET', '/settings/autostart');
 export const setAutostart = (enabled: boolean): Promise<AutostartState> =>
```

`frontend/src/lib/labels.de.ts`:

```diff
@@ -70,4 +70,20 @@ export const L = {
   planWithCount: (plan: string, count: number) => `${plan} (${count})`,
 
+  // Drucken (Plan 15)
+  print: 'Drucken …',
+  printHint: 'Drucken oder als PDF speichern (Strg+P)',
+  printTitle: 'Drucken oder als PDF speichern',
+  printDetails: 'Notizen und Checklisten',
+  printCompleted: 'Erledigte Aufgaben',
+  printCount: (count: number) =>
+    count === 0
+      ? 'Keine Aufgabe zum Drucken.'
+      : count === 1
+        ? 'Gedruckt wird 1 Aufgabe.'
+        : `Gedruckt werden ${count} Aufgaben.`,
+  printDate: (date: string) => `Stand ${date}`,
+  printFiltered: (shown: number, total: number) => `Gefiltert: ${shown} von ${total} Aufgaben`,
+  plan: 'Plan',
+
   planMenu: 'Planmenü',
   planName: 'Name des Plans',
```

`frontend/src/lib/shortcuts.ts`:

```diff
@@ -1,5 +1,5 @@
-// Tastenkürzel des Boards: N = neue Aufgabe, / = Suche. Nie beim Tippen, nie mit Strg/Alt,
-// nicht bei offenem Dialog.
-export type Shortcut = 'new-task' | 'search';
+// Tastenkürzel: N = neue Aufgabe, / = Suche – nie beim Tippen, nie mit Strg/Alt. Strg+P = Drucken,
+// auch beim Tippen. Alle nicht bei offenem Dialog.
+export type Shortcut = 'new-task' | 'search' | 'print';
 
 function isTypingTarget(target: EventTarget | null): boolean {
@@ -10,5 +10,7 @@ function isTypingTarget(target: EventTarget | null): boolean {
 
 export function shortcutFor(e: KeyboardEvent, dialogOpen: boolean): Shortcut | null {
-  if (e.defaultPrevented || e.ctrlKey || e.altKey || e.metaKey || dialogOpen) return null;
+  if (e.defaultPrevented || e.altKey || dialogOpen) return null;
+  if (e.ctrlKey && !e.shiftKey && !e.metaKey && e.key.toLowerCase() === 'p') return 'print';
+  if (e.ctrlKey || e.metaKey) return null;
   if (isTypingTarget(e.target)) return null;
   if (e.key === 'n' || e.key === 'N') return 'new-task';
```

- [x] **Schritt 4:** beide Tests grün. `App.svelte` behandelt `print` erst ab Aufgabe 6; bis dahin nicht
  ausliefern (Strg+P legte sonst eine Aufgabe an).

---

## Aufgabe 4: Auswahl und Gliederung

- [x] **Schritt 1: Test schreiben**

`frontend/src/lib/print.test.ts` (neu):

```ts
import { describe, expect, it } from 'vitest';
import { offersCompleted, printDocument, type PrintSource } from './print';
import type { Task } from './types';

const task = (id: number, fields: Partial<Task> = {}) =>
  ({
    id, plan_id: 1, bucket_id: 1, title: `A${id}`, progress: 'not_started', priority: 'medium',
    due_date: null, sort_order: id, label_ids: [], ...fields,
  }) as Task;

const source = (fields: Partial<PrintSource> = {}): PrintSource => {
  const tasks = fields.tasks ?? [];
  return {
    kind: 'board', title: 'Haushalt', today: '2026-12-22', tasks, all: tasks, filtering: false,
    buckets: [
      { id: 1, name: 'Zu erledigen', sort_order: 0 },
      { id: 2, name: 'Leer', sort_order: 1 },
      { id: 3, name: 'In Arbeit', sort_order: 2 },
    ],
    planNames: new Map([[1, 'Haushalt'], [2, 'Garten']]),
    labelNames: new Map([[7, 'Steuer'], [8, 'Amt']]),
    ...fields,
  };
};

const outline = (s: PrintSource, completed = false) =>
  printDocument(s, completed).sections.map((x) => [x.title, x.rows.map((r) => r.task.id)]);

describe('Board', () => {
  const tasks = [
    task(1, { sort_order: 1 }),
    task(2, { sort_order: 0 }),
    task(3, { bucket_id: 3 }),
    task(4, { progress: 'completed', sort_order: 0 }),
  ];
  it('gliedert nach Buckets, ohne leere und ohne erledigte', () => {
    expect(outline(source({ tasks }))).toEqual([['Zu erledigen', [2, 1]], ['In Arbeit', [3]]]);
  });
  it('stellt erledigte ans Ende ihres Buckets', () => {
    expect(outline(source({ tasks }), true)).toEqual([
      ['Zu erledigen', [2, 1, 4]], ['In Arbeit', [3]],
    ]);
  });
  it('braucht keine Spalte für den Bucket', () => {
    expect(printDocument(source({ tasks }), false).placeLabel).toBeNull();
  });
});

describe('Liste', () => {
  it('behält die Sortierung und nennt den Bucket', () => {
    const tasks = [task(5, { bucket_id: 3 }), task(1)];
    const doc = printDocument(source({ kind: 'list', tasks }), false);
    expect(doc.placeLabel).toBe('Bucket');
    expect(doc.sections).toHaveLength(1);
    expect(doc.sections[0].title).toBeNull();
    expect(doc.sections[0].rows.map((r) => [r.task.id, r.place])).toEqual([
      [5, 'In Arbeit'], [1, 'Zu erledigen'],
    ]);
  });
});

describe('Übersicht', () => {
  const tasks = [
    task(1), task(2, { due_date: '2026-12-01', plan_id: 2 }),
    task(3, { due_date: '2026-12-22', progress: 'completed' }),
  ];
  const overview = source({ kind: 'overview', tasks, buckets: [] });
  it('gliedert nach Fälligkeit und nennt den Plan', () => {
    expect(outline(overview)).toEqual([['Überfällig', [2]], ['Ohne Datum', [1]]]);
    expect(printDocument(overview, false).sections[0].rows[0].place).toBe('Garten');
  });
  it('druckt nie erledigte, auch nicht hier abgehakte', () => {
    expect(offersCompleted(overview)).toBe(false);
    expect(printDocument(overview, true).count).toBe(2);
  });
});

it('nennt Bezeichnungen als Text, unbekannte nicht', () => {
  const doc = printDocument(source({ tasks: [task(1, { label_ids: [7, 99, 8] })] }), false);
  expect(doc.sections[0].rows[0].labels).toBe('Steuer, Amt');
});

describe('Anzahl', () => {
  const all = [task(1), task(2), task(3, { progress: 'completed' })];
  it('zählt gefiltert nur, was die Häkchen zulassen', () => {
    const s = source({ tasks: [all[0], all[2]], all, filtering: true });
    expect(printDocument(s, false).filtered).toEqual({ shown: 1, total: 2 });
    expect(printDocument(s, true).filtered).toEqual({ shown: 2, total: 3 });
  });
  it('ohne Filter kein Hinweis, ohne Aufgaben 0', () => {
    expect(printDocument(source({ tasks: all }), false).filtered).toBeNull();
    expect(printDocument(source(), true).count).toBe(0);
  });
});
```

- [x] **Schritt 2:** `npx vitest run src/lib/print.test.ts` → schlägt fehl (Modul fehlt).

- [x] **Schritt 3: Umsetzen**

`frontend/src/lib/print.ts` (neu):

```ts
// Drucken (Plan 15): Was steht in welcher Gliederung auf dem Papier? Reine Logik.
import { L } from './labels.de';
import { groupByDue } from './myTasks';
import { tasksOfBucket } from './tasks';
import type { Bucket, Task } from './types';

/** Was gerade auf dem Bildschirm steht. */
export interface PrintSource {
  kind: 'board' | 'list' | 'overview';
  title: string;
  /** JJJJ-MM-TT */
  today: string;
  /** sichtbare Aufgaben (nach Suche und Filter), bei der Liste schon sortiert */
  tasks: readonly Task[];
  /** ohne Suche und Filter, für „5 von 12“ */
  all: readonly Task[];
  filtering: boolean;
  /** Board und Liste */
  buckets: readonly Bucket[];
  /** Übersicht: Planname je Plan */
  planNames: ReadonlyMap<number, string>;
  labelNames: ReadonlyMap<number, string>;
}

export interface PrintRow {
  task: Task;
  /** Bucket (Liste) bzw. Plan (Übersicht); beim Board leer, dort ist er die Überschrift */
  place: string;
  labels: string;
}

export interface PrintSection {
  /** null = ohne Überschrift (Liste) */
  title: string | null;
  rows: PrintRow[];
}

export interface PrintDocument {
  title: string;
  /** Überschrift der Spalte `place`; null = keine Spalte */
  placeLabel: string | null;
  sections: PrintSection[];
  count: number;
  /** null = ungefiltert */
  filtered: { shown: number; total: number } | null;
}

/** Die Übersicht kennt nur offene Aufgaben: Dort gibt es keine erledigten zur Wahl. */
export const offersCompleted = (source: PrintSource): boolean => source.kind !== 'overview';

export function printDocument(source: PrintSource, withCompleted: boolean): PrintDocument {
  const completed = withCompleted && offersCompleted(source);
  const printed = (task: Task) => completed || task.progress !== 'completed';
  const tasks = source.tasks.filter(printed);
  const bucketNames = new Map(source.buckets.map((bucket) => [bucket.id, bucket.name]));

  const place = (task: Task): string => {
    if (source.kind === 'list') return bucketNames.get(task.bucket_id) ?? '';
    if (source.kind === 'overview') return source.planNames.get(task.plan_id) ?? '';
    return '';
  };
  const row = (task: Task): PrintRow => ({
    task,
    place: place(task),
    labels: task.label_ids.flatMap((id) => source.labelNames.get(id) ?? []).join(', '),
  });

  const sections = groups(source, tasks)
    .filter((group) => group.tasks.length > 0)
    .map((group) => ({ title: group.title, rows: group.tasks.map(row) }));
  const count = sections.reduce((sum, section) => sum + section.rows.length, 0);
  return {
    title: source.title,
    placeLabel: { board: null, list: L.bucket, overview: L.plan }[source.kind],
    sections,
    count,
    filtered: source.filtering ? { shown: count, total: source.all.filter(printed).length } : null,
  };
}

function groups(source: PrintSource, tasks: Task[]): { title: string | null; tasks: Task[] }[] {
  switch (source.kind) {
    case 'board':
      return source.buckets.map((bucket) => {
        const { open, done } = tasksOfBucket(tasks, bucket.id);
        return { title: bucket.name, tasks: [...open, ...done] };
      });
    case 'list':
      return [{ title: null, tasks }];
    case 'overview':
      return groupByDue(tasks, source.today).map((entry) => ({
        title: L.dueGroups[entry.group],
        tasks: entry.tasks,
      }));
  }
}
```

- [x] **Schritt 4:** Test grün.

---

## Aufgabe 5: Druckansicht und Dialog

- [x] **Schritt 1: Druckansicht**

`frontend/src/components/PrintSheet.svelte` (neu):

```svelte
<script lang="ts">
  // Druckansicht: nur auf dem Papier sichtbar. Sie muss direkt unter #app stehen, die Regeln zum
  // Ein- und Ausblenden stehen in app.css.
  import { L } from '../lib/labels.de';
  import type { PrintDocument } from '../lib/print';
  import { dueState, formatDate } from '../lib/tasks';

  interface Props {
    doc: PrintDocument;
    today: string;
    /** Notizen und Checklisten */
    details: boolean;
  }
  let { doc, today, details }: Props = $props();
  const columns = $derived(doc.placeLabel === null ? 5 : 6);
</script>

<div class="print-sheet">
  <header>
    <h1>{doc.title}</h1>
    <span>{L.printDate(formatDate(today))}</span>
  </header>
  {#if doc.filtered}<p>{L.printFiltered(doc.filtered.shown, doc.filtered.total)}</p>{/if}

  {#each doc.sections as section, index (index)}
    {#if section.title !== null}
      <h2>{L.groupWithCount(section.title, section.rows.length)}</h2>
    {/if}
    <table>
      <colgroup>
        <col class="box" /><col />
        {#if doc.placeLabel !== null}<col class="place" />{/if}
        <col class="priority" /><col class="due" /><col class="labels" />
      </colgroup>
      {#if section.title === null}
        <!-- wiederholt der Browser auf jeder Seite -->
        <thead>
          <tr>
            <th></th>
            <th>{L.columns.title}</th>
            {#if doc.placeLabel !== null}<th>{doc.placeLabel}</th>{/if}
            <th>{L.columns.priority}</th>
            <th>{L.columns.due_date}</th>
            <th>{L.columns.labels}</th>
          </tr>
        </thead>
      {/if}
      <tbody>
        {#each section.rows as { task, place, labels } (task.id)}
          {@const more = details && (task.notes.trim() !== '' || task.checklist_items.length > 0)}
          <tr class="task" class:more>
            <td>{task.progress === 'completed' ? '☑' : '☐'}</td>
            <td>{task.title}</td>
            {#if doc.placeLabel !== null}<td>{place}</td>{/if}
            <td>{L.priorityLabels[task.priority]}</td>
            <td class:overdue={dueState(task, today) === 'overdue'}>
              {task.due_date ? formatDate(task.due_date) : ''}
            </td>
            <td>{labels}</td>
          </tr>
          {#if more}
            <tr class="details">
              <td></td>
              <td colspan={columns - 1}>
                {#if task.notes.trim() !== ''}<div class="notes">{task.notes}</div>{/if}
                {#each task.checklist_items as item (item.id)}
                  <div class="item"><span>{item.done ? '☑' : '☐'}</span><span>{item.text}</span></div>
                {/each}
              </td>
            </tr>
          {/if}
        {/each}
      </tbody>
    </table>
  {/each}
</div>

<style>
  .print-sheet { font-size: 10pt; line-height: 1.35; }
  header { display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; }
  h1 { font-size: 16pt; margin: 0; min-width: 0; overflow-wrap: anywhere; }
  header span { flex: none; }
  p { margin: 0.2rem 0 0; }
  h2 { font-size: 11pt; margin: 1rem 0 0.2rem; break-after: avoid; overflow-wrap: anywhere; }
  /* Feste Spalten: So stehen sie in allen Abschnitten untereinander. */
  table { width: 100%; table-layout: fixed; border-collapse: collapse; }
  header + table, p + table { margin-top: 0.8rem; }
  .box { width: 6mm; }
  .place { width: 32mm; }
  .priority { width: 20mm; }
  .due { width: 23mm; }
  .labels { width: 34mm; }
  th, td { text-align: left; vertical-align: top; padding: 1mm 2mm 1mm 0; overflow-wrap: anywhere; }
  th { border-bottom: 1.5px solid var(--text); }
  .task td { border-top: 1px solid var(--border); }
  .task { break-inside: avoid; }
  .task.more { break-after: avoid; } /* Notizen nicht vom Titel trennen */
  .overdue { font-weight: 700; }
  .details td { padding-top: 0; padding-bottom: 2mm; }
  .notes { white-space: pre-wrap; }
  .item { display: flex; gap: 1.5mm; break-inside: avoid; }
</style>
```

`frontend/src/app.css`:

```diff
@@ -108,2 +108,13 @@ dialog::backdrop { background: rgb(0 0 0 / 0.35); }
   border: 0;
 }
+
+/* Drucken (Plan 15): Solange eine Druckansicht da ist, kommt nur sie aufs Papier, immer hell. Ohne
+   sie (z. B. Kalender) druckt der Browser wie gewohnt den Bildschirm. */
+.print-sheet { display: none; }
+@media print {
+  :root:has(.print-sheet) { color-scheme: light !important; background: none; }
+  :root:has(.print-sheet) :is(body, #app) { height: auto; }
+  :root:has(.print-sheet) { height: auto; }
+  #app:has(> .print-sheet) > :not(.print-sheet) { display: none !important; }
+  .print-sheet { display: block; }
+}
```

- [x] **Schritt 2: Dialog**

`frontend/src/components/PrintDialog.svelte` (neu):

```svelte
<script lang="ts">
  // Vor dem Drucken: was mit aufs Papier soll. Legt danach die Druckansicht an und ruft den
  // Druckdialog auf. Muss direkt unter #app stehen (siehe PrintSheet).
  import { onMount, tick } from 'svelte';
  import { ApiError } from '../lib/api/client';
  import { getPrintOptions, setPrintOptions } from '../lib/api/settings';
  import { L } from '../lib/labels.de';
  import { offersCompleted, printDocument, type PrintSource } from '../lib/print';
  import type { PrintOptions } from '../lib/types';
  import PrintSheet from './PrintSheet.svelte';

  interface Props {
    /** liefert den aktuellen Stand der Ansicht */
    source: () => PrintSource;
    onclose: () => void;
  }
  let { source, onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let printButton = $state<HTMLButtonElement>();
  let options = $state<PrintOptions>({ details: false, completed: false });
  let busy = $state(true); // bis die gemerkten Häkchen da sind
  let printing = $state(false);
  let error = $state<string | null>(null);

  const current = $derived(source());
  const doc = $derived(printDocument(current, options.completed));

  onMount(async () => {
    dialog?.showModal();
    try {
      options = await getPrintOptions();
    } catch {
      // Standardwerte genügen; ein echtes Problem meldet sich beim Speichern.
    } finally {
      busy = false;
    }
    await tick(); // vorher war der Knopf gesperrt
    printButton?.focus(); // Strg+P, Enter druckt
  });

  const finished = () => onclose();
  $effect(() => () => window.removeEventListener('afterprint', finished));

  function close() {
    dialog?.close();
    onclose();
  }

  async function print() {
    if (busy || doc.count === 0) return;
    busy = true;
    error = null;
    try {
      await setPrintOptions({ ...options });
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
      busy = false;
      return;
    }
    dialog?.close();
    printing = true;
    await tick(); // die Druckansicht muss stehen, bevor der Browser sie aufnimmt
    // Erst danach abräumen – falls print() zurückkehrt, bevor der Druckdialog zu ist.
    window.addEventListener('afterprint', finished, { once: true });
    window.print();
  }
</script>

<dialog
  bind:this={dialog}
  aria-label={L.printTitle}
  oncancel={(e) => {
    e.preventDefault();
    close();
  }}
>
  <h2>{L.printTitle}</h2>
  <div class="options">
    <label><input type="checkbox" bind:checked={options.details} disabled={busy} />{L.printDetails}</label>
    {#if offersCompleted(current)}
      <label><input type="checkbox" bind:checked={options.completed} disabled={busy} />{L.printCompleted}</label>
    {/if}
  </div>
  <p class="muted" role="status">
    {L.printCount(doc.count)}
    {#if doc.filtered}{L.printFiltered(doc.filtered.shown, doc.filtered.total)}.{/if}
  </p>
  {#if error}<p class="error" role="alert">{error}</p>{/if}
  <div class="actions">
    <button onclick={close}>{L.cancel}</button>
    <button bind:this={printButton} onclick={print} disabled={busy || doc.count === 0}>{L.print}</button>
  </div>
</dialog>

{#if printing}
  <PrintSheet {doc} today={current.today} details={options.details} />
{/if}

<style>
  h2 { margin: 0 0 0.75rem; font-size: 1.1rem; }
  p { margin: 0.75rem 0 0; }
  .options { display: flex; flex-direction: column; gap: 0.4rem; }
  label { display: flex; align-items: center; gap: 0.4rem; }
</style>
```

- [x] **Schritt 3:** `npm run check` → 0 Fehler, 0 Warnungen.

---

## Aufgabe 6: Einbinden

- [x] **Schritt 1: Knopf und Strg+P**

`frontend/src/components/Toolbar.svelte`:

```diff
@@ -1,4 +1,4 @@
 <script lang="ts">
-  // Rechts im Kopf des Plans: Board/Liste, Suche, Filter.
+  // Rechts im Kopf des Plans: Board/Liste, Suche, Filter, Drucken.
   import { L } from '../lib/labels.de';
   import type { Label, TaskFilter, ViewKind } from '../lib/types';
@@ -13,6 +13,7 @@
     onquery: (query: string) => void;
     onfilter: (filter: TaskFilter) => void;
+    onprint: () => void;
   }
-  let { view, query, filter, labels, onview, onquery, onfilter }: Props = $props();
+  let { view, query, filter, labels, onview, onquery, onfilter, onprint }: Props = $props();
 
   let searchField = $state<HTMLInputElement>();
@@ -51,4 +52,5 @@
   />
   <FilterMenu {filter} {labels} onchange={onfilter} />
+  <button title={L.printHint} onclick={onprint}>{L.print}</button>
 </div>
 
```

`frontend/src/components/MyTasks.svelte`:

```diff
@@ -6,7 +6,9 @@
   import OpenTaskPanel from './OpenTaskPanel.svelte';
   import QuickAdd from './QuickAdd.svelte';
+  import { getPlan } from '../lib/api/plans';
   import { L } from '../lib/labels.de';
   import { groupByDue } from '../lib/myTasks';
   import { OpenTasks, type OpenTasksDeps } from '../lib/openTasks.svelte';
+  import type { PrintSource } from '../lib/print';
   import type { PlanSummary } from '../lib/types';
 
@@ -14,6 +16,10 @@
     plans: PlanSummary[];
     today: string;
+    /** öffnet den Druckdialog der App */
+    onprint: (source: () => PrintSource) => void;
   }
-  let { plans, today, deletion, attempt, notify, refreshPlans, announceTransfer }: Props = $props();
+  let {
+    plans, today, onprint, deletion, attempt, notify, refreshPlans, announceTransfer,
+  }: Props = $props();
 
   const store = new OpenTasks(
@@ -40,4 +46,27 @@
   }
 
+  /** Knopf und Strg+P. Die Namen der Bezeichnungen kennt nur der jeweilige Plan. */
+  export function print() {
+    return attempt(async () => {
+      const labelled = store.visible.filter((task) => task.label_ids.length > 0);
+      const planIds = [...new Set(labelled.map((task) => task.plan_id))];
+      const details = await Promise.all(planIds.map((id) => getPlan(id)));
+      const labelNames = new Map(
+        details.flatMap((plan) => plan.labels.map((label) => [label.id, label.name] as const)),
+      );
+      onprint(() => ({
+        kind: 'overview',
+        title: L.myTasks,
+        today,
+        tasks: store.visible,
+        all: store.tasks.filter((task) => task.id !== deletion.hiddenId),
+        filtering: store.query.trim() !== '',
+        buckets: [],
+        planNames: new Map(plans.map((plan) => [plan.id, plan.name])),
+        labelNames,
+      }));
+    });
+  }
+
   onMount(() => {
     attempt(async () => {
@@ -71,4 +100,5 @@
     onkeydown={onsearchkey}
   />
+  <button title={L.printHint} onclick={print} disabled={!store.loaded}>{L.print}</button>
 </div>
 
```

`frontend/src/App.svelte`:

```diff
@@ -14,4 +14,5 @@
   import LabelDialog from './components/LabelDialog.svelte';
   import MyTasks from './components/MyTasks.svelte';
+  import PrintDialog from './components/PrintDialog.svelte';
   import PlanHeader from './components/PlanHeader.svelte';
   import Sidebar from './components/Sidebar.svelte';
@@ -31,4 +32,5 @@
   import { PendingDelete } from './lib/pendingDelete.svelte';
   import { moveBucket, pickStartPlan } from './lib/plans';
+  import type { PrintSource } from './lib/print';
   import { shortcutFor } from './lib/shortcuts';
   import {
@@ -92,4 +94,6 @@
   let showBackups = $state(false);
   let showStartup = $state(false);
+  // Druckdialog offen: liefert, was die Ansicht gerade zeigt
+  let printSource = $state<(() => PrintSource) | null>(null);
   let confirmation = $state<Confirmation | null>(null);
   let today = $state(todayIso());
@@ -437,7 +441,33 @@
   }
 
+  /** false, wenn es hier nichts zu drucken gibt (Kalender, kein Plan). */
+  function print(): boolean {
+    if (mode === 'my_tasks' && overall && 'print' in overall) {
+      overall.print();
+      return true;
+    }
+    if (mode !== 'plan' || !plan) return false;
+    const shown = plan;
+    printSource = () => ({
+      kind: planView.view,
+      title: shown.name,
+      today,
+      tasks: planView.view === 'list' ? listTasks : shownTasks,
+      all: visibleTasks,
+      filtering,
+      buckets: shown.buckets,
+      planNames: new Map(),
+      labelNames: new Map(shown.labels.map((label) => [label.id, label.name])),
+    });
+    return true;
+  }
+
   function onshortcut(e: KeyboardEvent) {
     const shortcut = shortcutFor(e, document.querySelector('dialog[open]') !== null);
     if (!shortcut) return;
+    if (shortcut === 'print') {
+      if (print()) e.preventDefault();
+      return;
+    }
     if (mode !== 'plan') {
       e.preventDefault();
@@ -508,4 +538,5 @@
       <MyTasks
         bind:this={overall}
+        onprint={(source) => (printSource = source)}
         {plans}
         {today}
@@ -546,4 +577,5 @@
           onquery={changeQuery}
           onfilter={changeFilter}
+          onprint={print}
         />
       </div>
@@ -644,4 +676,11 @@
 {/if}
 
+{#if printSource}
+  <!-- {#key}: öffnet auch dann neu, wenn das Fenster das Ende des letzten Drucks nie meldet -->
+  {#key printSource}
+    <PrintDialog source={printSource} onclose={() => (printSource = null)} />
+  {/key}
+{/if}
+
 {#if confirmation}
   <ConfirmDialog
```

- [x] **Schritt 2:** `npx vitest run`, `npm run check` (0/0), `npm run build`.

---

## Aufgabe 7: Abnahme, Doku, Release

- [x] **Schritt 1: Gesamtprüfung** – pytest, ruff check, ruff format; vitest, check, build.

- [x] **Schritt 2: Browserabnahme im Testordner** (`MEINEAUFGABEN_DATA_DIR`, nie `data/`), hell und dunkel:
  - Board, Liste und Übersicht mit beiden Häkchen an und aus; Anzahl im Dialog = Zeilen auf dem Papier.
  - Suche und Filter: Hinweis „Gefiltert: … von …“ stimmt. Keine Treffer: **Drucken …** gesperrt.
  - Häkchen bleiben nach dem Drucken und Neuladen; nach **Abbrechen** nicht. Drucken aus der Übersicht
    ändert das gemerkte „Erledigte Aufgaben“ nicht.
  - Aufgabe löschen und in der Rückgängig-Frist drucken: Sie fehlt.
  - Notiz tippen und sofort Strg+P: Der neue Text steht im Druck.
  - Strg+P im Kalender: kein eigener Dialog, kein leeres Blatt.
  - Dialog: Aussehen, Tab-Reihenfolge, Esc schließt nur ihn. Fenster 900 px breit: Werkzeugleiste
    bricht sauber um.
  - Sehr langer Titel ohne Leerzeichen, viele Bezeichnungen, Notiz länger als eine Seite.
  - Server beenden, dann drucken → Meldung im Dialog, kein Druck.

- [x] **Schritt 3: Handtest durch den Nutzer** im Programmfenster: als PDF speichern, abbrechen, danach
  erneut drucken (2026-12-22: in Ordnung). Echtes Papier steht aus, der Drucker war nicht erreichbar.

- [x] **Schritt 4: Doku** – `docs/anleitung.md` (neuer Abschnitt „Drucken und PDF“, Strg+P bei den
  Tastenkürzeln, Hinweis auf unverschlüsseltes PDF), `CHANGELOG.md` unter `[Unreleased]`, `ROADMAP.md`
  (Plan 15 nach „Nach 1.0“ mit ✓, Abschnitt „Geplant“ entfällt), `AGENTS.md` (Druckansicht muss direkt
  unter `#app` stehen).

- [ ] **Schritt 5: Security-Scan** der Änderungen seit `ab6c566`, nach Bestätigung durch den Nutzer und
  in Tranchen mit Halt nach jeder. Der Scan liest nur Committetes, also vorher Commit mit Freigabe.

- [ ] **Schritt 6: Release 1.9.0** – Version an allen drei Stellen, `uv lock`; in `package-lock.json` nur
  die zwei Versionszeilen ändern. Commit, Tag und Push nur nach Freigabe.
