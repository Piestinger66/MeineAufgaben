# Plan 14 – ICS-Export

> **Für KI-Werkzeuge:** Mit dem Skill `executing-plans` Schritt für Schritt abarbeiten, testgetrieben
> (`test-driven-development`). Schritte sind Checkboxen (`- [ ]`). Commits nur nach Freigabe durch
> den Nutzer.

**Ziel:** Offene Aufgaben mit Fälligkeit aus gewählten Plänen als Kalenderdatei speichern, gedacht für
den Import in Proton Kalender.

**Aufbau:** `GET /api/calendar/export` liefert die Datei; `domain/ics.py` schreibt das Format,
`services/calendar_export.py` wählt die Aufgaben. Im Kalender öffnet **Exportieren …** den neuen
`ExportDialog`, der die Datei holt und als Download anbietet. Das Programmfenster zeigt dafür
„Speichern unter“. Keine neue Abhängigkeit, keine Migration.

Entwurf: [design.md](../design.md), Abschnitt „Erweiterung: ICS-Export (Plan 14)“.

**Stand des Codes hier:** geschrieben am 2026-12-22 auf Basis von `981cad2` (Release 1.7.0). Die
Codeblöcke stammen aus einer Wegwerfkopie: pytest (667), ruff, vitest (301), svelte-check und Build
grün. Der Download wurde dort im echten WebView2-Fenster geprüft, mit einem Ersatz für den
Windows-Dialog: Datei gespeichert, Vorschlag „Downloads“ und `aufgaben-2026-12-22.ics`. Ohne
`ALLOW_DOWNLOADS` entsteht keine Datei und kein Dialog. Nicht geprüft: der echte Windows-Dialog, das
Aussehen und der Import in Proton.

Umgesetzt und im Browser abgenommen am 2026-12-22. Abweichung: Der Dialog schließt sich über
`dialog.close()`, sonst ging nach Esc der Fokus verloren (unten eingearbeitet).

## Dateien

| Datei | Aufgabe |
|---|---|
| `backend/meineaufgaben/domain/ics.py` (neu) + `tests/test_ics.py` | Format schreiben |
| `backend/meineaufgaben/services/calendar_export.py` (neu) | Aufgaben wählen, Beschreibung bauen |
| `backend/meineaufgaben/api/calendar_export.py` (neu) + `tests/test_api_calendar_export.py` | Endpunkt |
| `domain/limits.py`, `main.py`, `services/tasks.py` | Grenze, Router, `active_plan` öffentlich |
| `schemas.py`, `services/settings.py` + `tests/test_api_settings.py` | abgewählte Pläne merken |
| `backend/meineaufgaben/window.py` | Downloads im Programmfenster |
| `frontend/src/lib/api/client.ts` (+ Test), `lib/api/calendarExport.ts` (neu) | Datei abrufen |
| `frontend/src/lib/calendarExport.ts` (neu) + Test | zählen, Dateiname, speichern |
| `lib/types.ts`, `lib/labels.de.ts`, `lib/api/settings.test.ts` | Typ, Texte |
| `components/ExportDialog.svelte` (neu), `components/Calendar.svelte` | Dialog, Knopf |
| `docs/anleitung.md`, `CHANGELOG.md`, `ROADMAP.md` | Doku |

## Entscheidungen

- **Termin (`VEVENT`), nicht Aufgabe (`VTODO`):** Die Proton-Hilfe spricht nur von Terminen.
- **`UID` = `task.uid`:** bleibt bei jedem Export gleich, damit ein erneuter Import den Termin
  überschreiben kann. Ob Proton über die `UID` abgleicht, zeigt erst der Probeimport.
- **`DTEND` entfällt am 9999-12-31**, sonst liefe das Datum über.
- **Fehler erscheinen im Dialog**, wie bei Plan 13. Nach jedem Fehler laden Pläne und Aufgaben neu.
- **Wartende Löschung zuerst abschicken** (`deletion.flush()`), sonst enthielte die Datei die Aufgabe.
- **Blob-Adresse erst nach 60 Sekunden freigeben:** sofort freigegeben, könnte der Download ins Leere
  greifen.
- **Keine Erfolgsmeldung:** Die Oberfläche erfährt nicht, ob im Windows-Dialog abgebrochen wurde.

## Sicherheit

| Gefahr | Abwehr |
|---|---|
| Zugriff anderer Programme/Webseiten | Sitzung (Test: 401); nur lesend; `no-store` |
| Unsinnige Eingaben | 1–500 Plan-Nummern von 1 bis 2^63−1, sonst 422 |
| Eingeschleuste Kalendereinträge (auch über `uid` aus fremder Sicherung) | Zeilenumbrüche maskiert, Steuerzeichen entfernt (Test) |
| Hohe Last | Regex ohne Rückverfolgung, `join` statt `+=`, Lasttest mit 200 × 10.000 Zeichen |
| SQL-Injection, XSS | nur ORM; Namen nur als Text, kein `{@html}` |
| Downloads im ganzen Fenster erlaubt | nur eigene Oberfläche (CSP), jeder Download braucht „Speichern unter“ |
| Aufgaben unverschlüsselt in „Downloads“ | Hinweis in der Anleitung: nach dem Import löschen |
| Abhängigkeiten, Shell | keine neuen |

Befehle: Backend in `backend/` mit `uv run --no-sync pytest …`, Frontend in `frontend/`. „Änderung“ heißt:
Diff gegen `981cad2`.

---

## Aufgabe 1: Format

- [x] **Schritt 1: Test schreiben** – `backend/tests/test_ics.py`:

`backend/tests/test_ics.py`:

```python
"""Kalenderdatei schreiben (Plan 14): Format nach RFC 5545."""

import time
from datetime import UTC, date, datetime

from meineaufgaben.domain.ics import Event, calendar_text

STAMP = datetime(2026, 12, 22, 9, 30, tzinfo=UTC)


def event(**fields):
    return Event(**{"uid": "u-1", "day": date(2026, 12, 31), "title": "Titel"} | fields)


def unfold(text):
    return text.replace("\r\n ", "").split("\r\n")


def lines(**fields):
    return unfold(calendar_text([event(**fields)], STAMP))


def test_whole_file():
    assert calendar_text([event(description="Plan: Auto")], STAMP) == "\r\n".join(
        [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//MeineAufgaben//Aufgaben//DE",
            "CALSCALE:GREGORIAN",
            "BEGIN:VEVENT",
            "UID:u-1",
            "DTSTAMP:20261222T093000Z",
            "DTSTART;VALUE=DATE:20261231",
            "DTEND;VALUE=DATE:20270101",
            "SUMMARY:Titel",
            "DESCRIPTION:Plan: Auto",
            "TRANSP:TRANSPARENT",
            "END:VEVENT",
            "END:VCALENDAR",
            "",
        ]
    )


def test_special_characters_are_escaped():
    assert r"SUMMARY:a\, b\; c\\n" in lines(title="a, b; c\\n")


def test_text_cannot_start_a_new_line():
    evil = "x\r\nEND:VEVENT\rBEGIN:VEVENT\nUID:2\x00\x0b\x85\u2028y"
    result = lines(uid=evil, title=evil, description=evil)
    safe = r"x\nEND:VEVENT\nBEGIN:VEVENT\nUID:2y"
    assert [f"UID:{safe}", f"SUMMARY:{safe}", f"DESCRIPTION:{safe}"] == [
        line for line in result if "2y" in line
    ]
    assert result.count("BEGIN:VEVENT") == result.count("END:VEVENT") == 1


def test_long_lines_are_folded_without_splitting_characters():
    title = "Größe 👍 " * 40
    text = calendar_text([event(title=title)], STAMP)
    raw = text.encode("utf-8").split(b"\r\n")
    assert max(len(line) for line in raw) <= 75
    for line in raw:
        line.decode("utf-8")  # kein Zeichen zerteilt
    assert f"SUMMARY:{title}" in unfold(text)


def test_dates_at_the_edges():
    assert "DTSTART;VALUE=DATE:00010101" in lines(day=date.min)
    last = lines(day=date.max)
    assert "DTSTART;VALUE=DATE:99991231" in last
    assert not any(line.startswith("DTEND") for line in last)


def test_large_export_stays_fast():
    events = [event(uid=str(i), description="ä,;\n" * 2500) for i in range(200)]
    start = time.perf_counter()
    assert calendar_text(events, STAMP).count("BEGIN:VEVENT") == 200
    assert time.perf_counter() - start < 10
```


- [x] **Schritt 2:** `pytest tests/test_ics.py` → Fehler beim Import (`meineaufgaben.domain.ics` fehlt).
- [x] **Schritt 3: Umsetzen** – `backend/meineaufgaben/domain/ics.py`:

`backend/meineaufgaben/domain/ics.py`:

```python
"""Kalenderdatei (iCalendar, RFC 5545) aus ganztägigen Terminen schreiben – reine Logik.

Texte sind Eingaben des Nutzers oder stammen aus einer Sicherung: Keiner darf eine neue Zeile
der Datei beginnen, sonst ließen sich Einträge einschleusen.
"""

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

LINE_BYTES = 75  # ohne Zeilenende; längere Zeilen gehen nach CRLF + Leerzeichen weiter

_NEWLINES = re.compile(r"\r\n?")
# Steuerzeichen (außer Tab und \n) und Unicode-Zeilentrenner
_CONTROL = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029]")
_ESCAPES = str.maketrans({"\\": "\\\\", ";": "\\;", ",": "\\,", "\n": "\\n"})


@dataclass(frozen=True)
class Event:
    uid: str
    day: date
    title: str
    description: str = ""


def _escape(text: str) -> str:
    return _CONTROL.sub("", _NEWLINES.sub("\n", text)).translate(_ESCAPES)


def _fold(line: str) -> str:
    """Bricht nach höchstens 75 Bytes um, ohne ein Zeichen zu zerteilen."""
    parts: list[str] = []
    start = size = 0
    for index, char in enumerate(line):
        width = len(char.encode("utf-8"))
        if size + width > LINE_BYTES:
            parts.append(line[start:index])
            start, size = index, 1  # das Leerzeichen der Folgezeile zählt mit
        size += width
    parts.append(line[start:])
    return "\r\n ".join(parts)


def _day(value: date) -> str:
    return value.isoformat().replace("-", "")  # strftime("%Y") füllt Jahre < 1000 nicht auf


def _event_lines(event: Event, stamp: str) -> Iterator[str]:
    yield "BEGIN:VEVENT"
    yield f"UID:{_escape(event.uid)}"
    yield f"DTSTAMP:{stamp}"
    yield f"DTSTART;VALUE=DATE:{_day(event.day)}"
    if event.day < date.max:  # ohne Ende dauert ein ganztägiger Termin einen Tag
        yield f"DTEND;VALUE=DATE:{_day(event.day + timedelta(days=1))}"
    yield f"SUMMARY:{_escape(event.title)}"
    if event.description:
        yield f"DESCRIPTION:{_escape(event.description)}"
    yield "TRANSP:TRANSPARENT"
    yield "END:VEVENT"


def calendar_text(events: Iterable[Event], now: datetime) -> str:
    """now: Zeitpunkt des Exports, mit Zeitzone."""
    stamp = now.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//MeineAufgaben//Aufgaben//DE",
        "CALSCALE:GREGORIAN",
    ]
    for event in events:
        lines.extend(_event_lines(event, stamp))
    lines.append("END:VCALENDAR")
    return "".join(f"{_fold(line)}\r\n" for line in lines)
```


- [x] **Schritt 4:** `pytest tests/test_ics.py` → grün.

---

## Aufgabe 2: Endpunkt

- [x] **Schritt 1: Test schreiben** – `backend/tests/test_api_calendar_export.py`:

`backend/tests/test_api_calendar_export.py`:

```python
"""Fällige Aufgaben als Kalenderdatei (Plan 14)."""

import pytest
from apiclient import anonymous_client

URL = "/api/calendar/export"


@pytest.fixture
def add(client, make_task):
    def _add(plan, title, **changes):
        task = make_task(plan["buckets"][0]["id"], title)
        changes = {"due_date": "2026-12-31"} | changes
        response = client.patch(f"/api/tasks/{task['id']}", json=changes)
        assert response.status_code == 200, response.text
        return response.json()

    return _add


def export(client, *plan_ids):
    return client.get(URL, params={"plan_id": list(plan_ids)})


def lines(response):
    assert response.status_code == 200, response.text
    return response.text.replace("\r\n ", "").split("\r\n")


def titles(response):
    return [line[8:] for line in lines(response) if line.startswith("SUMMARY:")]


def test_exports_open_due_tasks_of_chosen_plans(client, make_plan, add):
    home, garden, other = make_plan("Haushalt"), make_plan("Garten"), make_plan("Privat")
    add(home, "Später", due_date="2027-01-05")
    add(garden, "Früher", due_date="2026-12-01")
    add(home, "Ohne Datum", due_date=None, start_date="2026-12-24")
    add(home, "Fertig", progress="completed")
    add(other, "Nicht gewählt")
    response = export(client, home["id"], garden["id"])
    assert titles(response) == ["Früher", "Später"]
    assert response.headers["content-type"] == "text/calendar; charset=utf-8"
    assert response.headers["cache-control"] == "no-store"


def test_entry_contains_plan_notes_and_checklist_but_no_links(client, make_plan, add):
    task = add(make_plan("Auto"), "Reifen", notes="Erst anrufen.\n\nDann hin.\n")
    client.post(f"/api/tasks/{task['id']}/links", json={"target": "https://x.example"})
    client.post(f"/api/tasks/{task['id']}/checklist", json={"text": "Keller"})
    item = client.post(f"/api/tasks/{task['id']}/checklist", json={"text": "Anrufen"}).json()[
        "checklist_items"
    ][1]
    client.patch(f"/api/checklist/{item['id']}", json={"done": True})
    result = lines(export(client, task["plan_id"]))
    assert f"UID:{task['uid']}" in result
    expected = r"Plan: Auto\n\nErst anrufen.\n\nDann hin.\n\n☐ Keller\n☑ Anrufen"
    assert f"DESCRIPTION:{expected}" in result


def test_recurring_task_is_a_single_entry(client, make_plan, add):
    rule = {"unit": "week", "interval": 1, "weekdays": None, "until": None}
    task = add(make_plan(), "Müll", recurrence=rule)
    response = export(client, task["plan_id"])
    assert titles(response) == ["Müll"]
    assert "RRULE" not in response.text


def test_nothing_due(client, make_plan):
    response = export(client, make_plan()["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "nothing_to_export"


def test_missing_and_archived_plans_are_reported(client, make_plan, add):
    plan, archived = make_plan("Haushalt"), make_plan("Alt")
    add(plan, "Da")
    client.patch(f"/api/plans/{archived['id']}", json={"archived": True})
    assert export(client, plan["id"], 999).status_code == 404
    response = export(client, plan["id"], archived["id"])
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "plan_archived"


@pytest.mark.parametrize("ids", [[], ["x"], [0], [2**63], list(range(1, 502))])
def test_rejects_bad_selection(client, ids):
    assert export(client, *ids).status_code == 422


def test_export_needs_session(app):
    assert export(anonymous_client(app), 1).status_code == 401
```


- [x] **Schritt 2:** `pytest tests/test_api_calendar_export.py` → rot (404 statt Datei); nur der Sitzungstest
  ist schon grün.
- [x] **Schritt 3: `active_plan` öffentlich machen** – Änderung an `services/tasks.py`:

`backend/meineaufgaben/services/tasks.py`:

```diff
@@ -103,5 +103,5 @@
 
 
-def _active_plan(session: Session, plan_id: int) -> Plan:
+def active_plan(session: Session, plan_id: int) -> Plan:
     plan = get_plan(session, plan_id)
     if plan.archived:
@@ -130,5 +130,5 @@
     """Schnellerfassung: ganz oben in den ersten Bucket, notfalls in einen neuen
     „Zu erledigen“. Merkt den Plan als Vorauswahl – alles in einem Commit."""
-    plan = _active_plan(session, plan_id)
+    plan = active_plan(session, plan_id)
     _require_room(session, plan.id)
     bucket = _first_bucket(session, plan)
@@ -337,5 +337,5 @@
 def _prepare_target(session: Session, task: Task, data: TaskTarget) -> tuple[Bucket, list[Label]]:
     """Ziel prüfen, fehlenden Bucket und fehlende Bezeichnungen anlegen (ohne Commit)."""
-    plan = _active_plan(session, data.plan_id)
+    plan = active_plan(session, data.plan_id)
     _require_room(session, plan.id)
     if data.bucket_id is None:
```


- [x] **Schritt 4: Service** – `backend/meineaufgaben/services/calendar_export.py`:

`backend/meineaufgaben/services/calendar_export.py`:

```python
"""Offene Aufgaben mit Fälligkeit als Kalenderdatei (Plan 14)."""

from collections.abc import Collection
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from meineaufgaben.db.models import Progress, Task
from meineaufgaben.domain.ics import Event, calendar_text
from meineaufgaben.errors import DomainError
from meineaufgaben.services.tasks import active_plan


def _description(task: Task, plan_name: str) -> str:
    checklist = "\n".join(f"{'☑' if i.done else '☐'} {i.text}" for i in task.checklist_items)
    parts = (f"Plan: {plan_name}", task.notes.strip(), checklist)
    return "\n\n".join(part for part in parts if part)


def export_calendar(session: Session, plan_ids: Collection[int]) -> str:
    """Wiederkehrende Aufgaben erscheinen nur mit dem aktuellen Termin."""
    names = {plan_id: active_plan(session, plan_id).name for plan_id in plan_ids}
    tasks = session.scalars(
        select(Task)
        .where(
            Task.plan_id.in_(names),
            Task.due_date.is_not(None),
            Task.progress != Progress.COMPLETED,
        )
        .options(selectinload(Task.checklist_items))
        .order_by(Task.due_date, Task.id)
    )
    events = [
        Event(task.uid, task.due_date, task.title, _description(task, names[task.plan_id]))
        for task in tasks
    ]
    if not events:
        raise DomainError(
            "nothing_to_export", "In den gewählten Plänen ist keine offene Aufgabe fällig."
        )
    return calendar_text(events, datetime.now(UTC))
```


- [x] **Schritt 5: Router** – `backend/meineaufgaben/api/calendar_export.py`, dazu Grenze und Einbindung:

`backend/meineaufgaben/api/calendar_export.py`:

```python
"""Kalenderdatei zum Speichern (Plan 14)."""

from typing import Annotated

from fastapi import APIRouter, Query, Response

from meineaufgaben.api.deps import SessionDep
from meineaufgaben.domain.limits import MAX_EXPORT_PLANS
from meineaufgaben.schemas import RowId
from meineaufgaben.services import calendar_export

router = APIRouter(prefix="/api/calendar", tags=["Kalender"])


@router.get("/export", response_class=Response)
def export(
    plan_id: Annotated[list[RowId], Query(min_length=1, max_length=MAX_EXPORT_PLANS)],
    session: SessionDep,
) -> Response:
    return Response(
        calendar_export.export_calendar(session, set(plan_id)),
        media_type="text/calendar",
        headers={"Cache-Control": "no-store"},
    )
```

`backend/meineaufgaben/domain/limits.py`:

```diff
@@ -8,2 +8,3 @@
 MAX_LINKS = 20  # je Aufgabe
 MAX_HIDDEN_PLANS = 500  # im Kalender ausgeblendet
+MAX_EXPORT_PLANS = 500  # Pläne je Kalenderdatei
```

`backend/meineaufgaben/main.py`:

```diff
@@ -11,5 +11,5 @@
 
 from meineaufgaben import __version__
-from meineaufgaben.api import backups, buckets, labels, plans, tasks
+from meineaufgaben.api import backups, buckets, calendar_export, labels, plans, tasks
 from meineaufgaben.api import settings as settings_api
 from meineaufgaben.config import DEV_PORT, ICON_PATH, Settings, load_settings
@@ -150,4 +150,5 @@
         settings_api.router,
         backups.router,
+        calendar_export.router,
     ):
         app.include_router(router)
```


- [x] **Schritt 6:** `pytest tests/test_api_calendar_export.py` → grün.

---

## Aufgabe 3: Abgewählte Pläne merken

- [x] **Schritt 1: Tests anpassen und ergänzen:**

`backend/tests/test_api_settings.py`:

```diff
@@ -182,13 +182,14 @@
 
 CALENDAR_URL = "/api/settings/calendar-view"
+DEFAULT_CALENDAR = {"mode": "month", "hidden_plan_ids": [], "export_excluded_plan_ids": []}
 
 
 def test_calendar_view_defaults_to_month(client):
-    assert client.get(CALENDAR_URL).json() == {"mode": "month", "hidden_plan_ids": []}
+    assert client.get(CALENDAR_URL).json() == DEFAULT_CALENDAR
 
 
 def test_calendar_view_is_remembered_without_duplicates(client):
-    sent = {"mode": "week", "hidden_plan_ids": [3, 1, 3]}
-    saved = {"mode": "week", "hidden_plan_ids": [3, 1]}
+    sent = {"mode": "week", "hidden_plan_ids": [3, 1, 3], "export_excluded_plan_ids": [2, 2]}
+    saved = {"mode": "week", "hidden_plan_ids": [3, 1], "export_excluded_plan_ids": [2]}
     assert client.put(CALENDAR_URL, json=sent).json() == saved
     assert client.get(CALENDAR_URL).json() == saved
@@ -201,4 +202,5 @@
         {"mode": "week", "hidden_plan_ids": ["x"]},
         {"mode": "week", "hidden_plan_ids": list(range(501))},
+        {"mode": "week", "export_excluded_plan_ids": list(range(501))},
         {"mode": "week", "unbekannt": 1},
     ],
@@ -212,13 +214,21 @@
     session.add(AppSetting(key="calendar_view", value='{"mode": "jahr"}'))
     session.commit()
-    assert client.get(CALENDAR_URL).json() == {"mode": "month", "hidden_plan_ids": []}
-
-
-def test_deleted_plan_is_no_longer_hidden(client, make_plan):
-    """SQLite vergibt IDs neu: Ein neuer Plan darf nicht unsichtbar starten."""
-    plan = make_plan()
-    client.put(CALENDAR_URL, json={"mode": "week", "hidden_plan_ids": [plan["id"], 77]})
+    assert client.get(CALENDAR_URL).json() == DEFAULT_CALENDAR
+
+
+def test_calendar_view_saved_before_plan_14_stays_valid(client, session):
+    session.add(AppSetting(key="calendar_view", value='{"mode": "week", "hidden_plan_ids": [3]}'))
+    session.commit()
+    saved = {"mode": "week", "hidden_plan_ids": [3], "export_excluded_plan_ids": []}
+    assert client.get(CALENDAR_URL).json() == saved
+
+
+@pytest.mark.parametrize("field", ["hidden_plan_ids", "export_excluded_plan_ids"])
+def test_deleted_plan_is_forgotten_in_calendar(client, make_plan, field):
+    """SQLite vergibt IDs neu: Ein neuer Plan darf nicht unsichtbar oder abgewählt starten."""
+    plan = make_plan()
+    client.put(CALENDAR_URL, json={"mode": "week", field: [plan["id"], 77]})
     client.delete(f"/api/plans/{plan['id']}")
-    assert client.get(CALENDAR_URL).json() == {"mode": "week", "hidden_plan_ids": [77]}
+    assert client.get(CALENDAR_URL).json()[field] == [77]
 
 
```


- [x] **Schritt 2:** `pytest tests/test_api_settings.py` → rot (Feld unbekannt).
- [x] **Schritt 3: Umsetzen:**

`backend/meineaufgaben/schemas.py`:

```diff
@@ -170,4 +170,8 @@
     mode: Literal["month", "week"] = "month"
     hidden_plan_ids: Annotated[list[int], AfterValidator(_unique)] = Field(
+        default_factory=list, max_length=MAX_HIDDEN_PLANS
+    )
+    # beim Export abgewählt (Plan 14); fehlt in Werten aus älteren Fassungen
+    export_excluded_plan_ids: Annotated[list[int], AfterValidator(_unique)] = Field(
         default_factory=list, max_length=MAX_HIDDEN_PLANS
     )
```

`backend/meineaufgaben/services/settings.py`:

```diff
@@ -224,9 +224,13 @@
 def forget_plan(session: Session, plan_id: int) -> None:
     """Nach dem Löschen eines Plans: seine gemerkte Ansicht, sein Ausblenden im Kalender und
-    seine Vorauswahl in der Schnellerfassung entfernen (SQLite kann die ID später wieder
-    vergeben)."""
+    beim Export und seine Vorauswahl in der Schnellerfassung entfernen (SQLite kann die ID
+    später wieder vergeben)."""
     view = calendar_view(session)
-    if plan_id in view.hidden_plan_ids:
-        view.hidden_plan_ids.remove(plan_id)
+    remembered = [
+        ids for ids in (view.hidden_plan_ids, view.export_excluded_plan_ids) if plan_id in ids
+    ]
+    for ids in remembered:
+        ids.remove(plan_id)
+    if remembered:
         set_calendar_view(session, view)
     forgotten = [_plan_view_key(plan_id)]
```


- [x] **Schritt 4:** `pytest tests/test_api_settings.py` → grün.

---

## Aufgabe 4: Downloads im Programmfenster

- [x] **Schritt 1:**

`backend/meineaufgaben/window.py`:

```diff
@@ -426,4 +426,8 @@
     except ImportError:
         sys.exit("pywebview fehlt. Bitte im Ordner backend „uv sync“ ausführen.")
+
+    # Sonst bricht pywebview jeden Download ab. Mit der Einstellung zeigt es „Speichern unter“
+    # (Kalenderdatei, Plan 14).
+    webview.settings["ALLOW_DOWNLOADS"] = True
 
     port = free_port()
```


  Kein eigener pytest: `run_window` startet ein echtes Fenster. Geprüft wird in Aufgabe 7.

---

## Aufgabe 5: Frontend-Logik

- [x] **Schritt 1: Tests** – `frontend/src/lib/calendarExport.test.ts` und Änderungen:

`frontend/src/lib/calendarExport.test.ts`:

```ts
import { afterEach, describe, expect, it, vi } from 'vitest';
import { getCalendarFile } from './api/calendarExport';
import { exportCounts, exportFileName } from './calendarExport';
import type { Task } from './types';

const task = (id: number, plan_id: number, fields: Partial<Task> = {}) =>
  ({ id, plan_id, due_date: '2026-12-31', progress: 'not_started', ...fields }) as Task;

describe('exportCounts', () => {
  it('zählt je Plan nur offene Aufgaben mit Fälligkeit', () => {
    const tasks = [
      task(1, 1),
      task(2, 1, { progress: 'in_progress' }),
      task(3, 1, { due_date: null }),
      task(4, 2, { progress: 'completed' }),
      task(5, 3),
    ];
    expect([...exportCounts(tasks, null)]).toEqual([[1, 2], [3, 1]]);
  });

  it('lässt die gerade gelöschte Aufgabe weg', () => {
    expect(exportCounts([task(1, 1), task(2, 1)], 2).get(1)).toBe(1);
  });
});

it('benennt die Datei nach dem Tag', () => {
  expect(exportFileName('2026-12-22')).toBe('aufgaben-2026-12-22.ics');
});

describe('getCalendarFile', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('nennt jeden gewählten Plan', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('x'));
    vi.stubGlobal('fetch', fetchMock);
    await getCalendarFile([3, 5]);
    expect(fetchMock.mock.calls[0][0]).toBe('/api/calendar/export?plan_id=3&plan_id=5');
  });
});
```

`frontend/src/lib/api/client.test.ts`:

```diff
@@ -1,8 +1,29 @@
 import { afterEach, describe, expect, it, vi } from 'vitest';
 import { L } from '../labels.de';
-import { ApiError, errorFromResponse, request } from './client';
+import { ApiError, errorFromResponse, request, requestBlob } from './client';
 
 const json = (body: unknown, status = 200) =>
   new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
+
+describe('requestBlob', () => {
+  afterEach(() => vi.unstubAllGlobals());
+
+  it('liefert die Datei', async () => {
+    const fetchMock = vi.fn().mockResolvedValue(new Response('BEGIN:VCALENDAR'));
+    vi.stubGlobal('fetch', fetchMock);
+    expect(await (await requestBlob('/datei')).text()).toBe('BEGIN:VCALENDAR');
+    expect(fetchMock.mock.calls[0][0]).toBe('/api/datei');
+    expect(fetchMock.mock.calls[0][1].headers).toEqual({ 'X-MeineAufgaben': '1' });
+  });
+
+  it('meldet Fehler des Backends statt sie als Datei zu liefern', async () => {
+    const body = { detail: { code: 'nothing_to_export', message: 'Nichts fällig.' } };
+    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(json(body, 422)));
+    await expect(requestBlob('/datei')).rejects.toMatchObject({
+      code: 'nothing_to_export',
+      message: 'Nichts fällig.',
+    });
+  });
+});
 
 describe('request', () => {
```

`frontend/src/lib/api/settings.test.ts`:

```diff
@@ -39,8 +39,8 @@
     [
       'setCalendarView',
-      () => api.setCalendarView({ mode: 'week', hidden_plan_ids: [3] }),
+      () => api.setCalendarView({ mode: 'week', hidden_plan_ids: [3], export_excluded_plan_ids: [4] }),
       'PUT',
       '/api/settings/calendar-view',
-      { mode: 'week', hidden_plan_ids: [3] },
+      { mode: 'week', hidden_plan_ids: [3], export_excluded_plan_ids: [4] },
     ],
   ] as const)('%s', async (_name, call, method, url, body) => {
```


- [x] **Schritt 2:** `npx vitest run` → rot (Module fehlen).
- [x] **Schritt 3: Umsetzen:**

`frontend/src/lib/api/client.ts`:

```diff
@@ -62,4 +62,9 @@
 }
 
+/** Antwort als Datei statt JSON. */
+export async function requestBlob(path: string): Promise<Blob> {
+  return (await fetchOk('GET', path, { ...APP_HEADERS })).blob();
+}
+
 async function send<T>(
   method: Method,
@@ -69,4 +74,17 @@
   options: RequestOptions = {},
 ): Promise<T> {
+  const response = await fetchOk(method, path, headers, body, options);
+  if (response.status === 204) return undefined as T;
+  return (await response.json()) as T;
+}
+
+/** Wirft ApiError, wenn der Server nicht erreichbar ist oder einen Fehler meldet. */
+async function fetchOk(
+  method: Method,
+  path: string,
+  headers: Record<string, string>,
+  body?: BodyInit,
+  options: RequestOptions = {},
+): Promise<Response> {
   let response: Response;
   try {
@@ -78,6 +96,5 @@
     throw errorFromResponse(response.status, await response.json().catch(() => null));
   }
-  if (response.status === 204) return undefined as T;
-  return (await response.json()) as T;
+  return response;
 }
 
```

`frontend/src/lib/types.ts`:

```diff
@@ -125,4 +125,6 @@
   mode: CalendarMode;
   hidden_plan_ids: number[];
+  /** beim Export abgewählt */
+  export_excluded_plan_ids: number[];
 }
 
```

`frontend/src/lib/api/calendarExport.ts`:

```ts
// API für die Kalenderdatei.
import { requestBlob } from './client';

export const getCalendarFile = (planIds: readonly number[]): Promise<Blob> =>
  requestBlob(`/calendar/export?${planIds.map((id) => `plan_id=${id}`).join('&')}`);
```

`frontend/src/lib/calendarExport.ts`:

```ts
// Kalenderdatei (Plan 14): Anzahl je Plan, Dateiname, Speichern.
import type { Task } from './types';

/** Offene Aufgaben mit Fälligkeit je Plan – dieselbe Auswahl trifft der Server. */
export function exportCounts(
  tasks: readonly Task[],
  hiddenId: number | null,
): Map<number, number> {
  const counts = new Map<number, number>();
  for (const task of tasks) {
    // Hier abgehakte und gerade gelöschte Aufgaben stehen noch in der Liste.
    if (!task.due_date || task.progress === 'completed' || task.id === hiddenId) continue;
    counts.set(task.plan_id, (counts.get(task.plan_id) ?? 0) + 1);
  }
  return counts;
}

export const exportFileName = (today: string): string => `aufgaben-${today}.ics`;

/** Als Download anbieten; im Programmfenster zeigt pywebview dafür „Speichern unter“. */
export function saveFile(file: Blob, name: string): void {
  const url = URL.createObjectURL(file);
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  // Nicht sofort freigeben: Der Download liest die Adresse erst nach dem Klick.
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}
```


- [x] **Schritt 4:** `npx vitest run` → grün.

---

## Aufgabe 6: Dialog

- [x] **Schritt 1: Texte:**

`frontend/src/lib/labels.de.ts`:

```diff
@@ -58,4 +58,15 @@
   startsOnly: 'nur Beginn, keine Fälligkeit',
   noMatchesInPeriod: 'In diesem Zeitraum passt keine offene Aufgabe zur Suche.',
+
+  // Kalenderdatei (Plan 14)
+  calendarExport: 'Exportieren …',
+  calendarExportTitle: 'Als Kalenderdatei speichern',
+  calendarExportInfo: 'Gespeichert werden offene Aufgaben mit Fälligkeit aus diesen Plänen:',
+  calendarExportHint:
+    'Die Datei ist eine Momentaufnahme: Was du hier später erledigst oder löschst, bleibt im ' +
+    'anderen Kalender stehen. Importiere sie am besten in einen eigenen Kalender „Aufgaben“, ' +
+    'den du zum Aufräumen löschen und neu befüllen kannst.',
+  calendarExportSave: 'Speichern …',
+  planWithCount: (plan: string, count: number) => `${plan} (${count})`,
 
   planMenu: 'Planmenü',
```


- [x] **Schritt 2: Dialog** – `frontend/src/components/ExportDialog.svelte`:

`frontend/src/components/ExportDialog.svelte`:

```svelte
<script lang="ts">
  // Offene Aufgaben mit Fälligkeit als Kalenderdatei speichern. Fehler erscheinen hier im Dialog:
  // Die Hinweisleiste der App läge dahinter. Wird vom Aufrufer per {#if} eingeblendet.
  import { untrack } from 'svelte';
  import { ApiError } from '../lib/api/client';
  import { colorCss } from '../lib/colors';
  import { L } from '../lib/labels.de';
  import type { PlanSummary } from '../lib/types';
  import { toggled } from '../lib/view';

  interface Props {
    /** aktive Pläne */
    plans: PlanSummary[];
    /** passende Aufgaben je Plan */
    counts: Map<number, number>;
    /** zuletzt abgewählt */
    excluded: number[];
    /** führt aus; wirft bei Fehlern */
    onexport: (planIds: number[], excluded: number[]) => Promise<void>;
    onclose: () => void;
  }
  let { plans, counts, excluded, onexport, onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let unchecked = $state(untrack(() => excluded));
  let busy = $state(false);
  let error = $state<string | null>(null);

  const chosen = $derived(plans.filter((plan) => !unchecked.includes(plan.id)));
  const ready = $derived(!busy && chosen.some((plan) => counts.has(plan.id)));

  $effect(() => {
    dialog?.showModal();
  });

  // close() gibt den Fokus zurück. Nicht auf das Ereignis „close“ warten: In einem verborgenen
  // Fenster kommt es verspätet.
  function close() {
    dialog?.close();
    onclose();
  }

  async function save() {
    if (!ready) return;
    busy = true;
    error = null;
    try {
      await onexport(chosen.map((plan) => plan.id), unchecked);
      close();
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
    } finally {
      busy = false;
    }
  }
</script>

<dialog
  bind:this={dialog}
  aria-label={L.calendarExportTitle}
  oncancel={(e) => {
    e.preventDefault();
    if (!busy) close();
  }}
  {onclose}
>
  <h2>{L.calendarExportTitle}</h2>
  <p>{L.calendarExportInfo}</p>
  <div class="plans">
    {#each plans as plan (plan.id)}
      <label>
        <input
          type="checkbox"
          checked={!unchecked.includes(plan.id)}
          onchange={() => (unchecked = toggled(unchecked, plan.id))}
        />
        <span class="dot" style:background={colorCss(plan.color)}></span>
        <span class="name">{L.planWithCount(plan.name, counts.get(plan.id) ?? 0)}</span>
      </label>
    {:else}
      <span class="muted">{L.noPlans}</span>
    {/each}
  </div>
  <p class="muted">{L.calendarExportHint}</p>
  {#if error}<p class="error" role="alert">{error}</p>{/if}
  <div class="actions">
    <button onclick={close} disabled={busy}>{L.cancel}</button>
    <button onclick={save} disabled={!ready}>{L.calendarExportSave}</button>
  </div>
</dialog>

<style>
  h2 { margin: 0 0 0.75rem; font-size: 1.1rem; }
  p { margin: 0.75rem 0 0; }
  .plans { display: flex; flex-direction: column; gap: 0.4rem; margin-top: 0.6rem; max-height: 40vh; overflow-y: auto; }
  label { display: flex; align-items: center; gap: 0.4rem; }
  .dot { flex: none; width: 0.7rem; height: 0.7rem; border-radius: 50%; }
  .name { min-width: 0; overflow-wrap: anywhere; }
  .error { color: var(--danger); }
</style>
```


- [x] **Schritt 3: Einbinden:**

`frontend/src/components/Calendar.svelte`:

```diff
@@ -4,4 +4,5 @@
   import { onMount, untrack } from 'svelte';
   import CalendarDay from './CalendarDay.svelte';
+  import ExportDialog from './ExportDialog.svelte';
   import Menu from './Menu.svelte';
   import OpenTaskPanel from './OpenTaskPanel.svelte';
@@ -10,4 +11,6 @@
     CHIP_PX, chipLimit, MIN_WEEK_PX, monthWeeks, periodTitle, shiftPeriod, tasksByDay, weekDays,
   } from '../lib/calendar';
+  import { getCalendarFile } from '../lib/api/calendarExport';
+  import { exportCounts, exportFileName, saveFile } from '../lib/calendarExport';
   import { colorCss } from '../lib/colors';
   import { L } from '../lib/labels.de';
@@ -29,4 +32,5 @@
   let pinnedId = $state<number | null>(null); // zuletzt verschoben oder neu angelegt
   let addingDay = $state<string | null>(null); // Tag mit offenem Aufklappfeld
+  let exporting = $state(false); // Dialog „Als Kalenderdatei speichern“ offen
   let gridHeight = $state(0);
   let searchField = $state<HTMLInputElement>();
@@ -96,4 +100,17 @@
     if (created) pinnedId = store.fresh; // auf einem vollen Tag nicht hinter „+n mehr“
     return created;
+  }
+
+  /** Wirft Fehler – der Dialog zeigt sie an. */
+  async function exportPlans(planIds: number[], excluded: number[]) {
+    try {
+      await deletion.flush(); // eine gerade gelöschte Aufgabe gehört nicht in die Datei
+      saveFile(await getCalendarFile(planIds), exportFileName(today));
+    } catch (e) {
+      // Pläne oder Aufgaben können sich geändert haben: Auswahl auf den neuen Stand bringen.
+      await Promise.all([refreshPlans(), store.reload()]).catch(() => {});
+      throw e;
+    }
+    changeView({ export_excluded_plan_ids: excluded });
   }
 
@@ -146,4 +163,5 @@
       {/snippet}
     </Menu>
+    <button onclick={() => (exporting = true)} disabled={!view}>{L.calendarExport}</button>
     <input
       bind:this={searchField}
@@ -207,4 +225,14 @@
 </div>
 
+{#if exporting && view}
+  <ExportDialog
+    plans={activePlans}
+    counts={exportCounts(store.tasks, deletion.hiddenId)}
+    excluded={view.export_excluded_plan_ids}
+    onexport={exportPlans}
+    onclose={() => (exporting = false)}
+  />
+{/if}
+
 <style>
   .topbar, .tools, .period { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
```


- [x] **Schritt 4:** `npm run check` (0/0), `npx vitest run`, `npm run build`.

---

## Aufgabe 7: Abnahme, Doku, Release

- [x] **Schritt 1: Gesamtprüfung** – Backend: pytest, ruff check, ruff format; Frontend: vitest, check, build.

- [x] **Schritt 2: Browserabnahme im Testordner** (`MEINEAUFGABEN_DATA_DIR`, nie `data/`), hell und dunkel:
  - Anzahl je Plan stimmt, auch nach Abhaken und Löschen im Kalender; Suche und ausgeblendete Pläne
    ändern sie nicht.
  - Keine passende Aufgabe oder kein Plan gewählt: **Speichern …** gesperrt.
  - Abgewählter Plan bleibt nach Speichern und Neuladen abgewählt; nach **Abbrechen** nicht.
  - Aufgabe löschen und in der Rückgängig-Frist exportieren: Sie fehlt in der Datei.
  - Plan im zweiten Tab archivieren, dann speichern → Meldung im Dialog, Plan verschwindet aus der Liste.
  - Tastatur: Tab-Reihenfolge, Esc schließt nur den Dialog, Fokus zurück auf den Knopf.
  - Fenster 900 px breit: Werkzeugleiste bricht sauber um. Viele Pläne und sehr langer Planname.

- [x] **Schritt 3: Handtest durch den Nutzer** im Programmfenster (2026-12-22: in Ordnung, der zweite
  Import änderte den Termin, statt ihn zu verdoppeln):
  - „Speichern unter“ schlägt „Downloads“ und den Dateinamen vor; einmal speichern, einmal abbrechen.
  - Datei in Proton in einen eigenen, leeren Kalender „Aufgaben“ importieren: Tag, Titel, Umlaute, Notizen
    und Checkliste stimmen.
  - Eine Aufgabe umbenennen und verschieben, neu exportieren und importieren: Der Termin ist geändert,
    nicht doppelt. **Falls doppelt:** nicht weiterbauen, sondern mit dem Nutzer entscheiden (dann hilft
    nur Kalender leeren und neu importieren, und Hinweis und Anleitung müssen das sagen).
  - Eine Aufgabe mit sehr langen Notizen: Kürzt Proton, kommt das in die Anleitung.

- [x] **Schritt 4: Doku** – `docs/anleitung.md` (Abschnitt „Kalender“: Export, Import in Proton, Momentaufnahme,
  Serien nur mit dem aktuellen Termin, Datei danach löschen), `CHANGELOG.md` unter `[Unreleased]`,
  `ROADMAP.md` (Plan 14 nach „Nach 1.0“ mit ✓), `design.md` (Ergebnisse des Probeimports).

- [x] **Schritt 5: Security-Scan** der Änderungen seit `4e51641`, nach Bestätigung durch den Nutzer.
  Der Änderungs-Scan liest nur Committetes, also vorher Commit mit Freigabe. Befunde beheben.

- [x] **Schritt 6: Release 1.8.0** – Version an allen drei Stellen, `uv lock`; in `package-lock.json` nur die
  zwei Versionszeilen ändern (`npm install --package-lock-only` entfernte zuletzt `libc`-Angaben).
  Commit, Tag und Push nur nach Freigabe.
