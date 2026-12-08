# Plan 8 – Wiederkehrende Aufgaben: Umsetzungsplan

> **Für ausführende Agenten:** Mit superpowers:executing-plans Schritt für Schritt abarbeiten,
> in kleinen Tranchen (eine Aufgabe je Tranche). Commits nur nach Freigabe des Nutzers; Push nur
> auf ausdrückliche Anfrage.

**Ziel:** Eine Aufgabe kann sich wiederholen (täglich, an Werktagen, wöchentlich, alle 2 Wochen,
monatlich, jährlich oder benutzerdefiniert, optional bis zu einem Enddatum). Beim Abhaken entsteht
oben im selben Bucket eine neue Aufgabe mit dem nächsten Termin; die erledigte bleibt als Verlauf.

**Architektur:** Die Regel steht als Spalten `recur_*` direkt an der Aufgabe (Weg A), dazu
`previous_task_id` (Verweis der neuen Aufgabe auf ihre Vorgängerin) und `untouched`. Den nächsten
Termin berechnet die reine Funktion `next_due` in `domain/recurrence.py`. `services/tasks.update_task`
legt beim Abhaken die Nachfolgerin an und entfernt sie beim Zurücknehmen wieder, wenn sie noch
unangefasst ist – alles in einer Transaktion. `PATCH /api/tasks/{id}` antwortet mit `TaskUpdateOut`
(Aufgabe + `next_task`, `removed_task_id`, `series_ended`, `next_task_skipped`). Das Frontend
übernimmt das ohne Neuladen (`applyUpdate` in `lib/tasks.ts`) und zeigt eine kurze Meldung.
Dies ist die **erste Migration nach dem Grundschema**; die automatische Sicherung vor Migrationen
gibt es seit Plan 5.

**Tech-Stack:** wie bisher (FastAPI, SQLAlchemy, Alembic, Svelte 5, vitest, pytest), keine neue
Bibliothek.

Entwurf: [docs/design.md](../design.md), Abschnitt „Erweiterung: Wiederkehrende Aufgaben (Plan 8)“.

## Entscheidungen (mit dem Nutzer abgestimmt am 2026-12-08)

| Frage | Entscheidung |
|---|---|
| Abhaken | neue Aufgabe mit nächstem Termin (wie Planner), erledigte bleibt |
| Rhythmen | Täglich, An Werktagen, Wöchentlich, Alle 2 Wochen, Monatlich, Jährlich, Benutzerdefiniert (alle N Tage/Wochen/Monate/Jahre, bei Wochen Wochentage) |
| Nächster Termin | im Rhythmus ab der bisherigen Fälligkeit, verpasste übersprungen (frühestens heute) |
| Übernahme | alles; Checkliste ohne Haken; Fortschritt „Nicht begonnen“; Beginndatum rückt mit; oben im Bucket |
| Fälligkeit | Regel ohne Fälligkeit → heute; Fälligkeit löschen → Regel weg (Meldung) |
| Zurücknehmen | unangefasste Nachfolgerin verschwindet; sonst verliert die zurückgenommene ihre Regel |
| Serienende | optional „Endet am“ |
| Speicherung | Weg A: Spalten an `task` |

## API

| Methode | Pfad | Änderung |
|---|---|---|
| PATCH | `/api/tasks/{id}` | neues Feld `recurrence: {unit, interval, weekdays, until} \| null` (null = entfernen, fehlt = unverändert); Antwort `TaskUpdateOut` |
| alle, die `TaskOut` liefern | – | neues Feld `recurrence: {unit, interval, weekdays, until, month_day} \| null` |

`weekdays`: Liste 0 = Mo … 6 = So, nur bei `unit = "week"`; `null` = Wochentag der Fälligkeit.

## Dateien

| Datei | Zweck |
|---|---|
| `backend/meineaufgaben/domain/recurrence.py` (neu) | `RecurUnit`, `Rule`, `next_due`, Masken-Hilfen – rein, ohne DB |
| `backend/meineaufgaben/db/models.py` | Spalten an `Task`, CHECKs, Property `recurrence` |
| `backend/migrations/versions/<rev>_wiederholung.py` (neu) | Migration |
| `backend/meineaufgaben/schemas.py` | `Recurrence`, `RecurrenceOut`, `TaskUpdate.recurrence`, `TaskOut.recurrence`, `TaskUpdateOut` |
| `backend/meineaufgaben/services/tasks.py` | Fälligkeitsregeln, Nachfolgerin anlegen/entfernen, `untouched`, `TaskUpdateResult` |
| `backend/meineaufgaben/services/checklist.py` | `untouched` zurücksetzen |
| `backend/meineaufgaben/api/tasks.py` | Antwort `TaskUpdateOut` |
| `backend/tests/test_recurrence.py` (neu) | `next_due` |
| `backend/tests/test_api_recurrence.py` (neu) | Service/API |
| `backend/tests/test_migrations.py`, `test_restore.py` | Migration mit Daten, alte Sicherung, ungültige Regelwerte |
| `frontend/src/lib/types.ts`, `lib/api/tasks.ts`, `lib/labels.de.ts` | Typen, API, Texte |
| `frontend/src/lib/recurrence.ts` (+ `.test.ts`, neu) | Auswahl erkennen, Regel bauen, Zusammenfassung |
| `frontend/src/lib/tasks.ts` (+ Test) | `applyUpdate`, `formatWeekdayDate` |
| `frontend/src/lib/notice.svelte.ts` (+ Test, neu) | kurze Meldung mit Zeitlimit |
| `frontend/src/components/InfoBar.svelte` (neu) | Meldungsleiste |
| `frontend/src/components/RecurrenceField.svelte` (neu) | Feld „Wiederholen“ im Panel |
| `frontend/src/components/TaskPanel.svelte` | Feld einbinden |
| `frontend/src/components/RecurIcon.svelte` (neu) | ↻ mit Tooltip und Bildschirmleser-Text |
| `TaskCard.svelte`, `TaskList.svelte`, `MyTaskRow.svelte` | ↻ anzeigen |
| `App.svelte`, `MyTasks.svelte` | `applyUpdate`, Meldung |
| `docs/anleitung.md`, `ROADMAP.md`, `CHANGELOG.md` | Doku |

**Abweichung vom Entwurf:** Für Svelte-Komponenten gibt es im Projekt keine Komponenten-Tests
(kein Testing-Library). Die Logik von `RecurrenceField` liegt deshalb vollständig in
`lib/recurrence.ts` und wird dort mit vitest geprüft; die Komponente selbst in der Browserabnahme.

## Befehle

Backend aus `backend/`: `uv run pytest -q`, `uv run ruff check .`, `uv run ruff format --check .`.
Läuft das Programm gerade, `uv run --no-sync …` verwenden (sonst scheitert die Neuinstallation an
der gesperrten `meineaufgaben-start.exe`).
Frontend aus `frontend/`: `npx vitest run`, `npm run check`, `npm run build`.

---

## Chunk 1: Backend

### Aufgabe 1: Rechenlogik `next_due`

**Files:**
- Create: `backend/meineaufgaben/domain/recurrence.py`
- Test: `backend/tests/test_recurrence.py`

Kalender zur Orientierung: 2026-11-30 ist ein Montag, 2026-12-08 ein Dienstag.

- [ ] **Schritt 1: Tests schreiben**

```python
"""Nächster Termin einer wiederkehrenden Aufgabe – reine Logik."""

from datetime import date

import pytest

from meineaufgaben.domain.recurrence import (
    RecurUnit,
    Rule,
    days_to_mask,
    mask_to_days,
    next_due,
)

D, W, M, Y = RecurUnit.DAY, RecurUnit.WEEK, RecurUnit.MONTH, RecurUnit.YEAR
MO_DO = days_to_mask([0, 3])
WERKTAGE = days_to_mask([0, 1, 2, 3, 4])


@pytest.mark.parametrize(
    ("rule", "due", "today", "expected"),
    [
        # Tage
        (Rule(D), date(2026, 12, 1), date(2026, 12, 1), date(2026, 12, 2)),
        (Rule(D), date(2026, 12, 1), date(2026, 12, 10), date(2026, 12, 10)),  # verpasste weg
        (Rule(D, 3), date(2026, 12, 1), date(2026, 12, 10), date(2026, 12, 10)),
        (Rule(D, 3), date(2026, 12, 1), date(2026, 12, 11), date(2026, 12, 13)),
        (Rule(D), date(2026, 12, 20), date(2026, 12, 8), date(2026, 12, 21)),  # früh erledigt
        # Wochen ohne Tage: Wochentag der Fälligkeit
        (Rule(W), date(2026, 11, 30), date(2026, 11, 30), date(2026, 12, 7)),
        (Rule(W), date(2026, 11, 30), date(2026, 12, 9), date(2026, 12, 14)),
        (Rule(W, 2), date(2026, 11, 30), date(2026, 12, 1), date(2026, 12, 14)),
        # Wochen mit Tagen
        (Rule(W, 1, WERKTAGE), date(2026, 12, 4), date(2026, 12, 4), date(2026, 12, 7)),
        (Rule(W, 2, MO_DO), date(2026, 11, 30), date(2026, 11, 30), date(2026, 12, 3)),
        (Rule(W, 2, MO_DO), date(2026, 12, 3), date(2026, 12, 3), date(2026, 12, 14)),
        (Rule(W, 2, MO_DO), date(2026, 11, 30), date(2026, 12, 8), date(2026, 12, 14)),
        # Monate: Monatsende und Rückkehr zum gemerkten Tag
        (Rule(M, month_day=31), date(2027, 1, 31), date(2027, 1, 31), date(2027, 2, 28)),
        (Rule(M, month_day=31), date(2027, 2, 28), date(2027, 2, 28), date(2027, 3, 31)),
        (Rule(M), date(2026, 1, 15), date(2026, 12, 8), date(2026, 12, 15)),
        (Rule(M), date(2026, 1, 15), date(2026, 12, 16), date(2027, 1, 15)),
        (Rule(M, 3, month_day=15), date(2026, 1, 15), date(2026, 1, 15), date(2026, 4, 15)),
        # Jahre und Schaltjahr
        (Rule(Y, month_day=29), date(2028, 2, 29), date(2028, 2, 29), date(2029, 2, 28)),
        (Rule(Y, month_day=29), date(2031, 2, 28), date(2031, 2, 28), date(2032, 2, 29)),
    ],
)
def test_next_due(rule, due, today, expected):
    assert next_due(rule, due, today) == expected


def test_until_ends_series():
    rule = Rule(W, until=date(2026, 12, 6))
    assert next_due(rule, date(2026, 11, 30), date(2026, 11, 30)) is None
    rule = Rule(W, until=date(2026, 12, 7))
    assert next_due(rule, date(2026, 11, 30), date(2026, 11, 30)) == date(2026, 12, 7)


def test_end_of_calendar_gives_none_not_crash():
    assert next_due(Rule(D), date(9999, 12, 30), date(9999, 12, 30)) == date(9999, 12, 31)
    assert next_due(Rule(D), date(9999, 12, 31), date(9999, 12, 31)) is None
    assert next_due(Rule(Y), date(9999, 6, 1), date(9999, 6, 1)) is None
    assert next_due(Rule(W, 99, MO_DO), date(9999, 12, 30), date(9999, 12, 30)) is None


def test_far_overdue_is_fast_and_correct():
    """Kein Weiterzählen Tag für Tag: 2000 Jahre zurück liegt sofort richtig."""
    assert next_due(Rule(D), date(1, 1, 1), date(2026, 12, 8)) == date(2026, 12, 8)
    assert next_due(Rule(M), date(1, 1, 8), date(2026, 12, 9)) == date(2027, 1, 8)


def test_strange_values_are_tamed():
    """Werte außerhalb der Grenzen (z. B. aus einer manipulierten Datenbank) führen nicht zum
    Absturz: Intervall wird auf 1–99 begrenzt, leere Wochentagsmaske ergibt keinen Termin."""
    assert next_due(Rule(D, 0), date(2026, 12, 1), date(2026, 12, 1)) == date(2026, 12, 2)
    assert next_due(Rule(W, 1, 0b10000000), date(2026, 12, 1), date(2026, 12, 1)) is None
    assert next_due(Rule(M, month_day=99), date(2027, 1, 31), date(2027, 1, 31)) == date(
        2027, 2, 28
    )


def test_mask_round_trip():
    assert days_to_mask([0, 3]) == 0b1001
    assert mask_to_days(0b1001) == [0, 3]
    assert mask_to_days(days_to_mask([6, 0, 6])) == [0, 6]
```

- [ ] **Schritt 2: rot prüfen** – `uv run pytest -q tests/test_recurrence.py` → ImportError.

- [ ] **Schritt 3: Umsetzen**

```python
"""Wiederkehrende Aufgaben: nächsten Termin berechnen – reine Logik ohne Datenbank.

Gesucht ist der erste Termin im Rhythmus, der nach der bisherigen Fälligkeit **und**
frühestens heute liegt (verpasste Termine werden übersprungen). Weit verpasste Termine werden
nicht Schritt für Schritt nachgezählt, sondern direkt angesprungen; alle Schleifen haben eine
feste Obergrenze. Termine jenseits des Kalenders (Jahr 9999) ergeben None statt eines Absturzes.
"""

import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum


class RecurUnit(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"


MAX_INTERVAL = 99
ALL_WEEKDAYS = 0b1111111  # Mo = Bit 0 … So = Bit 6


@dataclass(frozen=True)
class Rule:
    unit: RecurUnit
    interval: int = 1
    weekdays: int | None = None  # Bitmaske, nur bei Wochen; None = Wochentag der Fälligkeit
    month_day: int | None = None  # gemerkter Monatstag; None = Tag der Fälligkeit
    until: date | None = None


def days_to_mask(days: list[int]) -> int:
    return sum(1 << day for day in set(days))


def mask_to_days(mask: int) -> list[int]:
    return [day for day in range(7) if mask & (1 << day)]


def next_due(rule: Rule, due: date, today: date) -> date | None:
    try:
        floor = max(due, today - timedelta(days=1))  # Ergebnis muss danach liegen
        candidate = _first_after(rule, due, floor)
    except (OverflowError, ValueError):
        return None
    if candidate is None or (rule.until is not None and candidate > rule.until):
        return None
    return candidate


def _first_after(rule: Rule, due: date, floor: date) -> date | None:
    interval = max(1, min(rule.interval, MAX_INTERVAL))
    if rule.unit == RecurUnit.DAY:
        return _by_days(due, floor, interval)
    if rule.unit == RecurUnit.WEEK:
        if rule.weekdays is None:
            return _by_days(due, floor, 7 * interval)
        return _by_weekdays(due, floor, interval, rule.weekdays & ALL_WEEKDAYS)
    months = interval if rule.unit == RecurUnit.MONTH else 12 * interval
    day = max(1, min(rule.month_day or due.day, 31))
    return _by_months(due, floor, months, day)


def _by_days(due: date, floor: date, step: int) -> date:
    steps = (floor - due).days // step + 1
    return due + timedelta(days=steps * step)


def _by_weekdays(due: date, floor: date, interval: int, mask: int) -> date | None:
    """Jede interval-te Woche ab der (Montags-)Woche der Fälligkeit, an den Tagen der Maske."""
    first_monday = due - timedelta(days=due.weekday())
    day = floor + timedelta(days=1)
    week = (day - first_monday).days // 7
    if week % interval:  # in eine gültige Woche springen
        week += interval - week % interval
        day = first_monday + timedelta(weeks=week)
    for _ in range(7 * interval + 7):  # spätestens in der nächsten gültigen Woche
        if ((day - first_monday).days // 7) % interval == 0 and mask & (1 << day.weekday()):
            return day
        day += timedelta(days=1)
    return None


def _by_months(due: date, floor: date, step: int, month_day: int) -> date | None:
    start = due.year * 12 + due.month - 1
    steps = max(1, (floor.year * 12 + floor.month - 1 - start) // step)
    for _ in range(3):  # zwei Versuche reichen immer, einer als Reserve
        candidate = _month_date(start + steps * step, month_day)
        if candidate > floor:
            return candidate
        steps += 1
    return None


def _month_date(index: int, day: int) -> date:
    """Monatsindex (Jahr·12 + Monat−1) → Datum; Tag aufs Monatsende gekappt."""
    year, month = divmod(index, 12)
    month += 1
    if not 1 <= year <= 9999:
        raise ValueError("außerhalb des Kalenders")
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))
```

- [ ] **Schritt 4: grün prüfen** – `uv run pytest -q tests/test_recurrence.py`, dann `ruff`.

### Aufgabe 2: Modell und Migration

**Files:**
- Modify: `backend/meineaufgaben/db/models.py` (Klasse `Task`)
- Create: `backend/migrations/versions/<rev>_wiederholung.py`
- Test: `backend/tests/test_migrations.py`, `backend/tests/test_restore.py`

- [ ] **Schritt 1: Tests schreiben**

In `tests/test_migrations.py`:

```python
import sqlite3

from alembic import command

from meineaufgaben.db.migrate import alembic_config, upgrade_to_head

GRUNDSCHEMA = "996f50ef1d7b"


def test_upgrade_keeps_tasks_without_recurrence(tmp_path):
    """Erste Migration nach dem Grundschema: vorhandene Aufgaben bleiben, ohne Wiederholung."""
    db_path = tmp_path / "alt.db"
    url = f"sqlite:///{db_path.as_posix()}"
    command.upgrade(alembic_config(url), GRUNDSCHEMA)
    connection = sqlite3.connect(db_path)
    connection.executescript(
        "INSERT INTO plan (id, name, color, sort_order, archived, created_at, updated_at)"
        " VALUES (1, 'Alt', 'blau', 0, 0, '2026-12-01', '2026-12-01');"
        "INSERT INTO bucket (id, plan_id, name, sort_order) VALUES (1, 1, 'Zu erledigen', 0);"
        "INSERT INTO task (id, uid, plan_id, bucket_id, title, notes, progress, priority,"
        " sort_order, created_at, updated_at) VALUES (1, 'u-1', 1, 1, 'Müll', '',"
        " 'not_started', 'medium', 0, '2026-12-01', '2026-12-01');"
    )
    connection.close()

    upgrade_to_head(url)

    connection = sqlite3.connect(db_path)
    row = connection.execute(
        "SELECT title, recur_unit, recur_interval, previous_task_id, untouched FROM task"
    ).fetchone()
    connection.close()
    assert row == ("Müll", None, None, None, 0)


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE task SET recur_unit = 'hourly', recur_interval = 1",
        "UPDATE task SET recur_unit = 'day', recur_interval = 0",
        "UPDATE task SET recur_unit = 'day', recur_interval = 100",
        "UPDATE task SET recur_unit = 'day'",  # ohne Intervall
        "UPDATE task SET recur_interval = 1",  # ohne Einheit
        "UPDATE task SET recur_unit = 'week', recur_interval = 1, recur_weekdays = 128",
        "UPDATE task SET recur_unit = 'week', recur_interval = 1, recur_weekdays = 0",
        "UPDATE task SET recur_unit = 'month', recur_interval = 1, recur_month_day = 32",
    ],
)
def test_database_rejects_invalid_rules(tmp_path, sql):
    """Grenzen auch in der Datenbank – wichtig für Zeilen aus fremden Sicherungen."""
    db_path = tmp_path / "neu.db"
    upgrade_to_head(f"sqlite:///{db_path.as_posix()}")
    connection = sqlite3.connect(db_path)
    connection.executescript(
        "INSERT INTO plan (id, name, color, sort_order, archived, created_at, updated_at)"
        " VALUES (1, 'P', 'blau', 0, 0, '2026-12-01', '2026-12-01');"
        "INSERT INTO bucket (id, plan_id, name, sort_order) VALUES (1, 1, 'B', 0);"
        "INSERT INTO task (id, uid, plan_id, bucket_id, title, notes, progress, priority,"
        " sort_order, created_at, updated_at) VALUES (1, 'u-1', 1, 1, 'T', '',"
        " 'not_started', 'medium', 0, '2026-12-01', '2026-12-01');"
    )
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(sql)
    connection.close()
```

(Spalten von `plan`/`bucket` laut Grundschema; `import pytest` steht bereits oben, sonst ergänzen.)

In `tests/test_restore.py`:

```python
from alembic import command

from meineaufgaben.db.migrate import alembic_config


def test_backup_of_version_1_1_can_be_restored(settings, engine, tmp_path):
    """Sicherungen ohne die neuen Spalten werden erst migriert, dann übernommen."""
    folder = tmp_path / "v11"
    folder.mkdir()
    db_path = folder / "aufgaben.db"
    old_engine_url = f"sqlite:///{db_path.as_posix()}"
    command.upgrade(alembic_config(old_engine_url), "996f50ef1d7b")
    connection = sqlite3.connect(db_path)
    connection.executescript(
        "INSERT INTO plan (id, name, color, sort_order, archived, created_at, updated_at)"
        " VALUES (1, 'Alt', 'blau', 0, 0, '2026-12-01', '2026-12-01');"
        "INSERT INTO bucket (id, plan_id, name, sort_order) VALUES (1, 1, 'B', 0);"
        "INSERT INTO task (id, uid, plan_id, bucket_id, title, notes, progress, priority,"
        " sort_order, created_at, updated_at) VALUES (1, 'u-1', 1, 1, 'Müll', '',"
        " 'not_started', 'medium', 0, '2026-12-01', '2026-12-01');"
    )
    connection.close()
    backup = create_backup(db_path, folder / "backups")

    restore_backup(engine, settings, backup)

    assert plan_names(engine) == ["Alt"]
    assert task_count(engine) == 1


def test_backup_with_invalid_rule_is_rejected(settings, engine, backup_with):
    fill(engine)
    zip_path = backup_with(
        "PRAGMA ignore_check_constraints = ON;"
        "INSERT INTO plan (id, name, color, sort_order, archived, created_at, updated_at)"
        " VALUES (1, 'P', 'blau', 0, 0, '2026-12-01', '2026-12-01');"
        "INSERT INTO bucket (id, plan_id, name, sort_order) VALUES (1, 1, 'B', 0);"
        "INSERT INTO task (id, uid, plan_id, bucket_id, title, notes, progress, priority,"
        " sort_order, created_at, updated_at, recur_unit, recur_interval, untouched)"
        " VALUES (1, 'u-1', 1, 1, 'T', '', 'not_started', 'medium', 0, '2026-12-01',"
        " '2026-12-01', 'day', 5000, 0);"
    )
    assert_rejected("invalid_backup", engine, settings, zip_path)


def test_backup_with_dangling_previous_task_is_rejected(settings, engine, backup_with):
    fill(engine)
    zip_path = backup_with(
        "INSERT INTO plan (id, name, color, sort_order, archived, created_at, updated_at)"
        " VALUES (1, 'P', 'blau', 0, 0, '2026-12-01', '2026-12-01');"
        "INSERT INTO bucket (id, plan_id, name, sort_order) VALUES (1, 1, 'B', 0);"
        "INSERT INTO task (id, uid, plan_id, bucket_id, title, notes, progress, priority,"
        " sort_order, created_at, updated_at, previous_task_id, untouched)"
        " VALUES (1, 'u-1', 1, 1, 'T', '', 'not_started', 'medium', 0, '2026-12-01',"
        " '2026-12-01', 999, 0);"
    )
    assert_rejected("invalid_backup", engine, settings, zip_path)
```

- [ ] **Schritt 2: rot prüfen** – die neuen Tests scheitern (Spalten fehlen).

- [ ] **Schritt 3: Modell erweitern** (`db/models.py`, Klasse `Task`)

```python
from sqlalchemy import CheckConstraint, text  # zu den bestehenden Importen
from meineaufgaben.domain.recurrence import RecurUnit

class Task(Base):
    __tablename__ = "task"
    __table_args__ = (
        Index("ix_task_bucket_order", "bucket_id", "sort_order"),
        CheckConstraint(
            "recur_interval IS NULL OR recur_interval BETWEEN 1 AND 99", name="recur_interval"
        ),
        CheckConstraint(
            "recur_weekdays IS NULL OR recur_weekdays BETWEEN 1 AND 127", name="recur_weekdays"
        ),
        CheckConstraint(
            "recur_month_day IS NULL OR recur_month_day BETWEEN 1 AND 31", name="recur_month_day"
        ),
        CheckConstraint("(recur_unit IS NULL) = (recur_interval IS NULL)", name="recur_complete"),
    )
    # … bestehende Spalten …
    # Wiederholung (Plan 8): Regel der offenen Aufgabe; beim Abhaken in die Nachfolgerin kopiert.
    recur_unit: Mapped[RecurUnit | None] = mapped_column(_enum(RecurUnit, "recur_unit"))
    recur_interval: Mapped[int | None] = mapped_column(Integer)
    recur_weekdays: Mapped[int | None] = mapped_column(Integer)  # Bitmaske Mo=1 … So=64
    recur_month_day: Mapped[int | None] = mapped_column(Integer)  # gemerkter Monatstag
    recur_until: Mapped[date | None] = mapped_column(Date)
    previous_task_id: Mapped[int | None] = mapped_column(
        ForeignKey("task.id", ondelete="SET NULL"), index=True
    )
    # Automatisch angelegte Nachfolgerin, seither unverändert → darf beim Zurücknehmen weg.
    untouched: Mapped[bool] = mapped_column(default=False, server_default=text("0"))

    @property
    def recurrence(self) -> dict | None:
        """Für die API: Regel als ein Block (Wochentage als Liste), None ohne Wiederholung."""
        if self.recur_unit is None:
            return None
        return {
            "unit": self.recur_unit,
            "interval": self.recur_interval,
            "weekdays": None if self.recur_weekdays is None else mask_to_days(self.recur_weekdays),
            "until": self.recur_until,
            "month_day": self.recur_month_day,
        }
```

- [ ] **Schritt 4: Migration anlegen**

`uv run alembic revision -m "Wiederholung"` (aus `backend/`) erzeugt die Datei mit Revision und
`down_revision = "996f50ef1d7b"`. Inhalt von Hand (Autogenerate erkennt CHECKs nicht):

```python
def upgrade() -> None:
    with op.batch_alter_table("task", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "recur_unit",
                sa.Enum(
                    "day", "week", "month", "year",
                    name="recur_unit", native_enum=False, create_constraint=True, length=20,
                ),
                nullable=True,
            )
        )
        batch_op.add_column(sa.Column("recur_interval", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("recur_weekdays", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("recur_month_day", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("recur_until", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("previous_task_id", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column("untouched", sa.Boolean(), server_default=sa.text("0"), nullable=False)
        )
        batch_op.create_foreign_key(
            batch_op.f("fk_task_previous_task_id_task"), "task",
            ["previous_task_id"], ["id"], ondelete="SET NULL",
        )
        batch_op.create_index(batch_op.f("ix_task_previous_task_id"), ["previous_task_id"])
        batch_op.create_check_constraint(
            batch_op.f("ck_task_recur_interval"),
            "recur_interval IS NULL OR recur_interval BETWEEN 1 AND 99",
        )
        batch_op.create_check_constraint(
            batch_op.f("ck_task_recur_weekdays"),
            "recur_weekdays IS NULL OR recur_weekdays BETWEEN 1 AND 127",
        )
        batch_op.create_check_constraint(
            batch_op.f("ck_task_recur_month_day"),
            "recur_month_day IS NULL OR recur_month_day BETWEEN 1 AND 31",
        )
        batch_op.create_check_constraint(
            batch_op.f("ck_task_recur_complete"),
            "(recur_unit IS NULL) = (recur_interval IS NULL)",
        )


def downgrade() -> None:
    with op.batch_alter_table("task", schema=None) as batch_op:
        for name in ("recur_complete", "recur_month_day", "recur_weekdays", "recur_interval"):
            batch_op.drop_constraint(batch_op.f(f"ck_task_{name}"), type_="check")
        batch_op.drop_index(batch_op.f("ix_task_previous_task_id"))
        batch_op.drop_constraint(batch_op.f("fk_task_previous_task_id_task"), type_="foreignkey")
        for column in (
            "untouched", "previous_task_id", "recur_until", "recur_month_day",
            "recur_weekdays", "recur_interval", "recur_unit",
        ):
            batch_op.drop_column(column)
```

Bleibt der Test mit `recur_unit = 'hourly'` rot, legt `add_column` im Batch-Modus den
Enum-CHECK nicht an → zusätzlich `create_check_constraint(batch_op.f("ck_task_recur_unit"),
"recur_unit IN ('day', 'week', 'month', 'year')")` und im Modell `_enum` ohne eigenen
Constraint prüfen (Ziel: genau ein CHECK je Regel; `test_migrations_match_models` muss grün bleiben).

> **Umgesetzt abweichend (Tranche 2):** Alembic ordnet beim Tabellen-Neuaufbau (batch) die
> Constraints bei jedem Lauf zufällig an (SQLAlchemy hält sie ungeordnet) – auch mit `copy_from`.
> `ALTER TABLE ADD COLUMN` wäre stabil, aber dann erkennt SQLAlchemy Name und `ON DELETE` des
> Fremdschlüssels nicht (`test_migrations_match_models` rot). Lösung: Migration mit
> `copy_from=_task_v1()` (feste Beschreibung der alten Tabelle, unabhängig von fremdem Schema),
> Rückweg = Neuaufbau nach `_task_v1()`; der F2-Test (`_schema_sql` in `test_restore.py`)
> vergleicht die Zeilen in `CREATE TABLE` sortiert, Indizes weiter exakt. Außerdem: ungültige
> Verweise in einer Sicherung lösten in `migrations/env.py` eine RuntimeError aus (alle Tabellen,
> schon vor Plan 8) → `restore_backup` macht daraus `invalid_backup` („ungültige Verweise“).

- [ ] **Schritt 5: grün prüfen** – `uv run pytest -q tests/test_migrations.py tests/test_restore.py`,
  dann die ganze Suite (bestehende Restore-/Backup-Tests nutzen die neue Migration mit).

### Aufgabe 3: Schemas und Eingabeprüfung

**Files:**
- Modify: `backend/meineaufgaben/schemas.py`
- Test: `backend/tests/test_api_recurrence.py` (neu, erste Tests)

- [ ] **Schritt 1: Tests schreiben**

```python
"""Wiederkehrende Aufgaben über die API (Plan 8)."""

from datetime import date

import pytest

from meineaufgaben.services import tasks as task_service

TODAY = date(2026, 12, 8)  # Dienstag


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr(task_service, "local_today", lambda: TODAY)


@pytest.fixture
def task(make_plan, make_task):
    plan = make_plan()
    return make_task(plan["buckets"][0]["id"], "Müll rausbringen")


def patch(client, task_id, **changes):
    return client.patch(f"/api/tasks/{task_id}", json=changes)


WEEKLY = {"unit": "week", "interval": 1, "weekdays": None, "until": None}


def test_new_task_has_no_recurrence(task):
    assert task["recurrence"] is None


def test_set_and_remove_recurrence(client, task):
    response = patch(client, task["id"], due_date="2026-12-07", recurrence=WEEKLY)
    assert response.status_code == 200, response.text
    assert response.json()["recurrence"] == {**WEEKLY, "month_day": 7}
    response = patch(client, task["id"], recurrence=None)
    assert response.json()["recurrence"] is None


@pytest.mark.parametrize(
    "recurrence",
    [
        {"unit": "hourly", "interval": 1},
        {"unit": "day", "interval": 0},
        {"unit": "day", "interval": 100},
        {"unit": "day", "interval": 1, "weekdays": [0]},  # Tage nur bei Wochen
        {"unit": "week", "interval": 1, "weekdays": []},
        {"unit": "week", "interval": 1, "weekdays": [0, 0]},
        {"unit": "week", "interval": 1, "weekdays": [7]},
        {"unit": "week", "interval": 1, "weekdays": [0, 1, 2, 3, 4, 5, 6, 0]},
    ],
)
def test_invalid_recurrence_is_rejected(client, task, recurrence):
    response = patch(client, task["id"], due_date="2026-12-07", recurrence=recurrence)
    assert response.status_code == 422
    assert client.get(f"/api/plans/{task['plan_id']}/tasks").json()[0]["recurrence"] is None
```

- [ ] **Schritt 2: rot prüfen.**

- [ ] **Schritt 3: Schemas**

```python
RecurUnitName = Literal["day", "week", "month", "year"]
Weekday = Annotated[int, Field(ge=0, le=6)]


class Recurrence(Input):
    """Wiederholung einer Aufgabe. weekdays: 0 = Mo … 6 = So, nur bei Wochen;
    None = Wochentag der Fälligkeit."""

    unit: RecurUnitName
    interval: int = Field(default=1, ge=1, le=99)
    weekdays: list[Weekday] | None = Field(default=None, max_length=7)
    until: date | None = None

    @model_validator(mode="after")
    def _weekdays_fit(self) -> "Recurrence":
        if self.weekdays is None:
            return self
        if self.unit != "week":
            raise ValueError("Wochentage gibt es nur bei wöchentlicher Wiederholung.")
        if not self.weekdays:
            raise ValueError("Bitte mindestens einen Wochentag wählen.")
        if len(set(self.weekdays)) != len(self.weekdays):
            raise ValueError("Jeder Wochentag darf nur einmal vorkommen.")
        return self
```

- `TaskUpdate`: `recurrence: Recurrence | None = None` (null erlaubt = entfernen; **nicht** in die
  Liste `_required_fields_not_null` aufnehmen).
- Ausgabe:

```python
class RecurrenceOut(Output):
    unit: RecurUnitName
    interval: int
    weekdays: list[int] | None
    until: date | None
    month_day: int | None


class TaskOut(Output):
    # … bestehende Felder …
    recurrence: RecurrenceOut | None


class TaskUpdateOut(TaskOut):
    """Antwort auf PATCH: die Aufgabe und was die Wiederholung dabei ausgelöst hat."""

    next_task: TaskOut | None = None
    removed_task_id: int | None = None
    series_ended: bool = False
    next_task_skipped: bool = False
```

- [ ] **Schritt 4:** Tests bis auf `test_set_and_remove_recurrence` grün (die Speicherung folgt in
  Aufgabe 4); `month_day` erscheint erst mit Aufgabe 4.

### Aufgabe 4: Service – Fälligkeitsregeln, Abhaken, Zurücknehmen

**Files:**
- Modify: `backend/meineaufgaben/services/tasks.py`, `services/checklist.py`, `api/tasks.py`,
  `beispiel.py` (Rückgabewert von `update_task` hat sich geändert, nur prüfen)
- Test: `backend/tests/test_api_recurrence.py`

- [ ] **Schritt 1: Tests ergänzen**

```python
def tasks_of(client, plan_id):
    return client.get(f"/api/plans/{plan_id}/tasks").json()


def weekly_task(client, task, due="2026-12-07", **extra):
    response = patch(client, task["id"], due_date=due, recurrence={**WEEKLY, **extra})
    assert response.status_code == 200, response.text
    return response.json()


def complete(client, task_id):
    response = patch(client, task_id, progress="completed")
    assert response.status_code == 200, response.text
    return response.json()


def test_recurrence_without_due_sets_today(client, task):
    body = patch(client, task["id"], recurrence=WEEKLY).json()
    assert body["due_date"] == "2026-12-08"


def test_clearing_due_removes_recurrence(client, task):
    weekly_task(client, task)
    body = patch(client, task["id"], due_date=None).json()
    assert body["due_date"] is None and body["recurrence"] is None


def test_until_before_due_is_rejected(client, task):
    response = patch(
        client, task["id"], due_date="2026-12-07", recurrence={**WEEKLY, "until": "2026-12-01"}
    )
    assert response.status_code == 422


def test_completing_creates_next_task(client, task):
    plan_id = task["plan_id"]
    label = client.post(f"/api/plans/{plan_id}/labels", json={"name": "Haus", "color": "rot"})
    label_id = label.json()["id"]
    client.post(f"/api/tasks/{task['id']}/checklist", json={"text": "Gelbe Tonne"})
    item = tasks_of(client, plan_id)[0]["checklist_items"][0]
    client.patch(f"/api/checklist/{item['id']}", json={"done": True})
    patch(client, task["id"], notes="Vor 7 Uhr", priority="important", label_ids=[label_id],
          start_date="2026-12-05", progress="in_progress")
    weekly_task(client, task)  # fällig Mo 7.12.

    body = complete(client, task["id"])

    assert body["progress"] == "completed"
    nxt = body["next_task"]
    assert nxt["due_date"] == "2026-12-14"  # Mo, verpasster 7.12. liegt vor heute
    assert nxt["start_date"] == "2026-12-12"  # gleicher Abstand
    assert (nxt["title"], nxt["notes"], nxt["priority"]) == ("Müll rausbringen", "Vor 7 Uhr", "important")
    assert nxt["progress"] == "not_started" and nxt["label_ids"] == [label_id]
    assert [(i["text"], i["done"]) for i in nxt["checklist_items"]] == [("Gelbe Tonne", False)]
    assert nxt["recurrence"] == body["recurrence"]
    assert nxt["bucket_id"] == task["bucket_id"]
    assert nxt["sort_order"] < min(t["sort_order"] for t in tasks_of(client, plan_id) if t["id"] != nxt["id"])
    assert body["series_ended"] is False


def test_completing_twice_creates_only_one(client, task):
    weekly_task(client, task)
    complete(client, task["id"])
    assert patch(client, task["id"], progress="completed").json()["next_task"] is None
    assert len(tasks_of(client, task["plan_id"])) == 2


def test_series_ends_at_until(client, task):
    weekly_task(client, task, until="2026-12-10")
    body = complete(client, task["id"])
    assert body["next_task"] is None and body["series_ended"] is True


def test_plan_limit_skips_next_task(client, task, monkeypatch):
    from meineaufgaben.domain import limits

    monkeypatch.setattr(limits, "MAX_TASKS", 1)
    weekly_task(client, task)
    body = complete(client, task["id"])
    assert body["progress"] == "completed"
    assert body["next_task"] is None and body["next_task_skipped"] is True


def test_reopen_removes_untouched_next_task(client, task):
    weekly_task(client, task)
    nxt = complete(client, task["id"])["next_task"]
    body = patch(client, task["id"], progress="not_started").json()
    assert body["removed_task_id"] == nxt["id"]
    assert body["recurrence"] is not None
    assert [t["id"] for t in tasks_of(client, task["plan_id"])] == [task["id"]]


@pytest.mark.parametrize(
    "touch",
    [
        lambda client, nxt: patch(client, nxt["id"], title="Neu"),
        lambda client, nxt: client.post(f"/api/tasks/{nxt['id']}/checklist", json={"text": "X"}),
    ],
)
def test_reopen_keeps_touched_next_task_and_drops_rule(client, task, touch):
    weekly_task(client, task)
    nxt = complete(client, task["id"])["next_task"]
    touch(client, nxt)
    body = patch(client, task["id"], progress="not_started").json()
    assert body["removed_task_id"] is None and body["recurrence"] is None
    assert len(tasks_of(client, task["plan_id"])) == 2


def test_moving_next_task_to_other_bucket_counts_as_touched(client, make_plan, make_task):
    plan = make_plan()
    first, second = plan["buckets"][0]["id"], plan["buckets"][1]["id"]
    task = make_task(first)
    weekly_task(client, task)
    nxt = complete(client, task["id"])["next_task"]
    client.put(f"/api/buckets/{second}/task-order", json={"ids": [nxt["id"]]})
    body = patch(client, task["id"], progress="not_started").json()
    assert body["removed_task_id"] is None


def test_deleting_previous_task_keeps_next(client, task):
    weekly_task(client, task)
    nxt = complete(client, task["id"])["next_task"]
    assert client.delete(f"/api/tasks/{task['id']}").status_code == 204
    assert [t["id"] for t in tasks_of(client, task["plan_id"])] == [nxt["id"]]


def test_month_day_survives_short_month(client, task, monkeypatch):
    monkeypatch.setattr(task_service, "local_today", lambda: date(2027, 1, 31))
    patch(client, task["id"], due_date="2027-01-31",
          recurrence={"unit": "month", "interval": 1, "weekdays": None, "until": None})
    feb = complete(client, task["id"])["next_task"]
    assert feb["due_date"] == "2027-02-28" and feb["recurrence"]["month_day"] == 31
    patch(client, feb["id"], title="Miete Februar")  # andere Änderung: Monatstag bleibt
    monkeypatch.setattr(task_service, "local_today", lambda: date(2027, 2, 28))
    assert complete(client, feb["id"])["next_task"]["due_date"] == "2027-03-31"
```

(Ein neuer Plan hat nur den Bucket „Zu erledigen“: Im Test den zweiten Bucket per
`POST /api/plans/{id}/buckets` anlegen und dessen `id` statt `plan["buckets"][1]` verwenden.)

- [ ] **Schritt 2: rot prüfen.**

- [ ] **Schritt 3: Service umsetzen** (`services/tasks.py`)

```python
from dataclasses import dataclass
from datetime import date

from meineaufgaben.db.models import ChecklistItem, Task  # zu den bestehenden Importen
from meineaufgaben.domain.recurrence import RecurUnit, Rule, days_to_mask, next_due

_UNSET = object()


@dataclass
class TaskUpdateResult:
    task: Task
    next_task: Task | None = None
    removed_task_id: int | None = None
    series_ended: bool = False
    next_task_skipped: bool = False


def local_today() -> date:
    """Heute auf diesem PC – eigene Funktion, damit Tests sie ersetzen können."""
    return date.today()


def _has_room(session: Session, plan_id: int) -> bool:
    count = session.scalar(select(func.count()).select_from(Task).where(Task.plan_id == plan_id))
    return count < limits.MAX_TASKS


def _top_of(session: Session, bucket_id: int) -> int:
    first = session.scalar(select(func.min(Task.sort_order)).where(Task.bucket_id == bucket_id))
    return 0 if first is None else first - 1
```

`create_task` nutzt `_has_room` und `_top_of` (gleiche Meldung wie bisher). Dann:

```python
def update_task(session: Session, task_id: int, data: TaskUpdate) -> TaskUpdateResult:
    """Erst alles prüfen, dann ändern – ein Fehler lässt die Aufgabe unverändert.
    Wiederholung: Abhaken legt die Nachfolgerin an, Zurücknehmen nimmt sie zurück."""
    task = get_task(session, task_id)
    changes = data.model_dump(exclude_unset=True)
    rule = changes.pop("recurrence", _UNSET)
    rule_given = rule is not _UNSET
    if not rule_given:
        rule = _rule_of(task)
    due = changes.get("due_date", task.due_date)
    if rule is not None and due is None:
        if "due_date" in changes:
            rule = None  # Fälligkeit gelöscht → Wiederholung weg
        else:
            due = changes["due_date"] = local_today()
    start = changes.get("start_date", task.start_date)
    if start is not None and due is not None and start > due:
        raise DomainError("invalid_dates", "Das Startdatum liegt nach dem Fälligkeitsdatum.")
    if rule is not None and rule["until"] is not None and rule["until"] < due:
        raise DomainError(
            "invalid_recurrence", "Das Enddatum der Wiederholung liegt vor der Fälligkeit."
        )
    if "label_ids" in changes:
        task.labels = _labels_of_plan(session, task.plan_id, changes.pop("label_ids"))
    old_progress = task.progress
    if "progress" in changes and changes["progress"] != task.progress:
        task.completed_at = utcnow() if changes["progress"] == Progress.COMPLETED else None
    for field, value in changes.items():
        setattr(task, field, value)
    _set_rule(task, rule, reset_anchor=rule_given or "due_date" in changes)
    task.untouched = False
    result = TaskUpdateResult(task)
    if task.progress != old_progress:
        if task.progress == Progress.COMPLETED:
            _spawn_successor(session, task, result)
        elif old_progress == Progress.COMPLETED:
            _withdraw_successor(session, task, result)
    session.commit()
    return result


def _rule_of(task: Task) -> dict | None:
    recurrence = task.recurrence
    return None if recurrence is None else {
        "unit": recurrence["unit"], "interval": recurrence["interval"],
        "weekdays": recurrence["weekdays"], "until": recurrence["until"],
    }


def _set_rule(task: Task, rule: dict | None, reset_anchor: bool) -> None:
    if rule is None:
        task.recur_unit = task.recur_interval = task.recur_weekdays = None
        task.recur_month_day = task.recur_until = None
        return
    task.recur_unit = RecurUnit(rule["unit"])
    task.recur_interval = rule["interval"]
    task.recur_weekdays = days_to_mask(rule["weekdays"]) if rule["weekdays"] else None
    task.recur_until = rule["until"]
    if reset_anchor or task.recur_month_day is None:
        task.recur_month_day = task.due_date.day


def _spawn_successor(session: Session, task: Task, result: TaskUpdateResult) -> None:
    if task.recur_unit is None or task.due_date is None:
        return
    if session.scalar(select(Task.id).where(Task.previous_task_id == task.id)) is not None:
        return  # schon einmal abgehakt, Nachfolgerin besteht
    rule = Rule(task.recur_unit, task.recur_interval or 1, task.recur_weekdays,
                task.recur_month_day, task.recur_until)
    due = next_due(rule, task.due_date, local_today())
    if due is None:
        result.series_ended = True
        return
    if not _has_room(session, task.plan_id):
        result.next_task_skipped = True
        return
    try:
        start = task.start_date + (due - task.due_date) if task.start_date else None
    except OverflowError:
        start = None
    successor = Task(
        plan_id=task.plan_id, bucket_id=task.bucket_id, title=task.title, notes=task.notes,
        priority=task.priority, start_date=start, due_date=due,
        sort_order=_top_of(session, task.bucket_id),
        recur_unit=task.recur_unit, recur_interval=task.recur_interval,
        recur_weekdays=task.recur_weekdays, recur_month_day=task.recur_month_day,
        recur_until=task.recur_until, previous_task_id=task.id, untouched=True,
        labels=list(task.labels),
        checklist_items=[
            ChecklistItem(text=item.text, sort_order=item.sort_order)
            for item in task.checklist_items
        ],
    )
    session.add(successor)
    session.flush()
    result.next_task = successor


def _withdraw_successor(session: Session, task: Task, result: TaskUpdateResult) -> None:
    successor = session.scalar(select(Task).where(Task.previous_task_id == task.id))
    if successor is None:
        return
    if successor.untouched:
        result.removed_task_id = successor.id
        session.delete(successor)
    else:
        _set_rule(task, None, reset_anchor=True)  # sonst liefen zwei Serien nebeneinander
```

- `services/checklist.py`: in `add_item`, `update_item`, `delete_item` vor `commit`
  `task.untouched = False` (bei `update_item`: `item.task.untouched = False`).
- `order_bucket`: vor dem Umhängen `if tasks[task_id].bucket_id != bucket.id:
  tasks[task_id].untouched = False` (Reihenfolge im selben Bucket ändert nichts).
- `api/tasks.py`:

```python
@router.patch("/tasks/{task_id}")
def update_task(task_id: int, data: TaskUpdate, session: SessionDep) -> TaskUpdateOut:
    result = task_service.update_task(session, task_id, data)
    return TaskUpdateOut(
        **TaskOut.model_validate(result.task).model_dump(),
        next_task=None if result.next_task is None else TaskOut.model_validate(result.next_task),
        removed_task_id=result.removed_task_id,
        series_ended=result.series_ended,
        next_task_skipped=result.next_task_skipped,
    )
```

- [ ] **Schritt 4: grün prüfen** – ganze Suite, `ruff check`, `ruff format --check`.

---

## Chunk 2: Frontend-Logik

### Aufgabe 5: Typen, Texte, API

**Files:** `frontend/src/lib/types.ts`, `lib/api/tasks.ts` (+ Test), `lib/labels.de.ts`

- [ ] Typen:

```ts
export type RecurUnit = 'day' | 'week' | 'month' | 'year';

/** Wiederholung. weekdays: 0 = Mo … 6 = So, nur bei Wochen; null = Wochentag der Fälligkeit. */
export interface Recurrence {
  unit: RecurUnit;
  interval: number;
  weekdays: number[] | null;
  until: string | null;
  /** nur in Antworten: gemerkter Monatstag */
  month_day?: number | null;
}

// Task: recurrence: Recurrence | null;
// TaskChanges: recurrence?: Recurrence | null;

export interface TaskUpdateResult extends Task {
  next_task: Task | null;
  removed_task_id: number | null;
  series_ended: boolean;
  next_task_skipped: boolean;
}
```

- [ ] `updateTask` liefert `Promise<TaskUpdateResult>`; bestehenden API-Test um den Typ nicht
  erweitern müssen – nur prüfen, dass der Body `recurrence` unverändert durchreicht (neuer Test).
- [ ] Texte in `labels.de.ts`:

```ts
  repeat: 'Wiederholen',
  recurrencePresets: {
    none: 'Nie', daily: 'Täglich', workdays: 'An Werktagen', weekly: 'Wöchentlich',
    biweekly: 'Alle 2 Wochen', monthly: 'Monatlich', yearly: 'Jährlich',
    custom: 'Benutzerdefiniert …',
  },
  every: 'Alle',
  recurUnits: { day: 'Tage', week: 'Wochen', month: 'Monate', year: 'Jahre' },
  weekdaysShort: ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So'],
  weekdaysTitle: 'Wochentage',
  endsOn: 'Endet am',
  recurs: 'wiederholt sich',
  nextTaskCreated: (date: string) => `Nächste Aufgabe am ${date} angelegt`,
  seriesEnded: 'Letzte Aufgabe der Serie erledigt',
  nextTaskSkipped:
    'Erledigt – eine neue Aufgabe konnte nicht angelegt werden: Der Plan hat die Höchstzahl an Aufgaben erreicht.',
  recurrenceRemoved: 'Ohne Fälligkeit keine Wiederholung – die Wiederholung wurde entfernt.',
```

- [ ] `npx vitest run`, `npm run check` (Fehler in Komponenten, die `Task` ohne `recurrence`
  bauen – v. a. Testdaten – mit `recurrence: null` ergänzen).

### Aufgabe 6: `lib/recurrence.ts`

**Files:** Create `frontend/src/lib/recurrence.ts`, `frontend/src/lib/recurrence.test.ts`

- [ ] **Tests zuerst:**

```ts
import { describe, expect, it } from 'vitest';
import {
  presetOf, recurrenceFor, summary, toggleWeekday, weekdayOf, withInterval, withUnit,
} from './recurrence';
import type { Recurrence } from './types';

const r = (unit: Recurrence['unit'], interval = 1, weekdays: number[] | null = null,
  until: string | null = null, month_day: number | null = null): Recurrence =>
  ({ unit, interval, weekdays, until, month_day });

describe('presetOf', () => {
  it.each([
    [null, 'none'], [r('day'), 'daily'], [r('week', 1, [0, 1, 2, 3, 4]), 'workdays'],
    [r('week'), 'weekly'], [r('week', 2), 'biweekly'], [r('month'), 'monthly'],
    [r('year'), 'yearly'], [r('day', 3), 'custom'], [r('week', 1, [0, 3]), 'custom'],
    [r('week', 3), 'custom'], [r('month', 3), 'custom'],
  ] as const)('%j → %s', (rule, preset) => expect(presetOf(rule)).toBe(preset));
});

describe('recurrenceFor', () => {
  it('baut die festen Auswahlen und behält das Enddatum', () => {
    const current = r('day', 1, null, '2027-03-31');
    expect(recurrenceFor('none', current)).toBeNull();
    expect(recurrenceFor('workdays', current)).toEqual(
      { unit: 'week', interval: 1, weekdays: [0, 1, 2, 3, 4], until: '2027-03-31' });
    expect(recurrenceFor('biweekly', null)).toEqual(
      { unit: 'week', interval: 2, weekdays: null, until: null });
  });
  it('Benutzerdefiniert startet mit der bisherigen Regel oder wöchentlich', () => {
    expect(recurrenceFor('custom', r('month', 1, null, null, 31))).toEqual(
      { unit: 'month', interval: 1, weekdays: null, until: null });
    expect(recurrenceFor('custom', null)).toEqual(
      { unit: 'week', interval: 1, weekdays: null, until: null });
  });
});

describe('Bausteine für Benutzerdefiniert', () => {
  it('Intervall wird auf 1–99 begrenzt, Unsinn ergibt 1', () => {
    expect(withInterval(r('day'), 120).interval).toBe(99);
    expect(withInterval(r('day'), 0).interval).toBe(1);
    expect(withInterval(r('day'), Number.NaN).interval).toBe(1);
  });
  it('Einheit ohne Wochen verliert die Wochentage', () => {
    expect(withUnit(r('week', 2, [0, 3]), 'month').weekdays).toBeNull();
  });
  it('Wochentage umschalten startet beim Tag der Fälligkeit, letzter bleibt', () => {
    expect(toggleWeekday(r('week'), 3, '2026-11-30').weekdays).toEqual([0, 3]); // Mo fällig
    expect(toggleWeekday(r('week', 1, [0, 3]), 0, '2026-11-30').weekdays).toEqual([3]);
    expect(toggleWeekday(r('week', 1, [3]), 3, '2026-11-30').weekdays).toEqual([3]);
  });
  it('weekdayOf: 0 = Montag', () => {
    expect(weekdayOf('2026-11-30')).toBe(0);
    expect(weekdayOf('2026-12-06')).toBe(6);
  });
});

describe('summary', () => {
  it.each([
    [r('day'), '2026-12-08', 'Wiederholt sich täglich'],
    [r('day', 3), '2026-12-08', 'Wiederholt sich alle 3 Tage'],
    [r('week', 1, [0, 1, 2, 3, 4]), '2026-12-08', 'Wiederholt sich an Werktagen'],
    [r('week'), '2026-12-09', 'Wiederholt sich wöchentlich am Mi'],
    [r('week', 2, [0, 3]), '2026-12-08', 'Wiederholt sich alle 2 Wochen am Mo und Do'],
    [r('week', 1, [0, 2, 4]), '2026-12-08', 'Wiederholt sich wöchentlich am Mo, Mi und Fr'],
    [r('month', 1, null, null, 31), '2027-02-28', 'Wiederholt sich monatlich am 31.'],
    [r('month', 3, null, null, 15), '2027-01-15', 'Wiederholt sich alle 3 Monate am 15.'],
    [r('year'), '2026-12-24', 'Wiederholt sich jährlich am 24.12.'],
    [r('week', 1, null, '2027-03-31'), '2026-12-07',
      'Wiederholt sich wöchentlich am Mo, bis 31.03.2027'],
  ] as const)('%j', (rule, due, text) => expect(summary(rule, due)).toBe(text));
});
```

- [ ] **Umsetzen:**

```ts
// Wiederholung: Auswahl erkennen, Regel bauen, in Worten zusammenfassen – reine Logik für
// RecurrenceField, Karte, Liste und Übersicht.
import { L } from './labels.de';
import { formatDate } from './tasks';
import type { RecurUnit, Recurrence } from './types';

export type Preset =
  | 'none' | 'daily' | 'workdays' | 'weekly' | 'biweekly' | 'monthly' | 'yearly' | 'custom';
export const PRESETS: Preset[] =
  ['none', 'daily', 'workdays', 'weekly', 'biweekly', 'monthly', 'yearly', 'custom'];
export const UNITS: RecurUnit[] = ['day', 'week', 'month', 'year'];
const WORKDAYS = [0, 1, 2, 3, 4];

const same = (a: number[], b: number[]) => a.length === b.length && a.every((d, i) => d === b[i]);

export function presetOf(rule: Recurrence | null): Preset {
  if (!rule) return 'none';
  const { unit, interval, weekdays } = rule;
  if (unit === 'week' && weekdays) return interval === 1 && same(weekdays, WORKDAYS) ? 'workdays' : 'custom';
  if (unit === 'week') return interval === 1 ? 'weekly' : interval === 2 ? 'biweekly' : 'custom';
  if (interval !== 1) return 'custom';
  return unit === 'day' ? 'daily' : unit === 'month' ? 'monthly' : 'yearly';
}

const rule = (unit: RecurUnit, interval: number, weekdays: number[] | null, until: string | null):
  Recurrence => ({ unit, interval, weekdays, until });

/** Regel für eine Auswahl; das Enddatum bleibt erhalten. */
export function recurrenceFor(preset: Preset, current: Recurrence | null): Recurrence | null {
  const until = current?.until ?? null;
  switch (preset) {
    case 'none': return null;
    case 'daily': return rule('day', 1, null, until);
    case 'workdays': return rule('week', 1, [...WORKDAYS], until);
    case 'weekly': return rule('week', 1, null, until);
    case 'biweekly': return rule('week', 2, null, until);
    case 'monthly': return rule('month', 1, null, until);
    case 'yearly': return rule('year', 1, null, until);
    case 'custom':
      return current
        ? rule(current.unit, current.interval, current.weekdays, until)
        : rule('week', 1, null, null);
  }
}

export function withInterval(current: Recurrence, value: number): Recurrence {
  const interval = Number.isFinite(value) ? Math.min(99, Math.max(1, Math.round(value))) : 1;
  return rule(current.unit, interval, current.weekdays, current.until);
}

export function withUnit(current: Recurrence, unit: RecurUnit): Recurrence {
  return rule(unit, current.interval, unit === 'week' ? current.weekdays : null, current.until);
}

export function withUntil(current: Recurrence, until: string | null): Recurrence {
  return rule(current.unit, current.interval, current.weekdays, until);
}

/** 0 = Montag … 6 = Sonntag */
export function weekdayOf(iso: string): number {
  return (new Date(`${iso}T00:00:00`).getDay() + 6) % 7;
}

/** Tag an/aus; ohne Auswahl startet es beim Wochentag der Fälligkeit. Mindestens einer bleibt. */
export function toggleWeekday(current: Recurrence, day: number, due: string | null): Recurrence {
  const base = current.weekdays ?? (due ? [weekdayOf(due)] : []);
  const next = base.includes(day) ? base.filter((d) => d !== day) : [...base, day].sort();
  return rule('week', current.interval, next.length ? next : base, current.until);
}

function joinDays(days: number[]): string {
  const names = days.map((d) => L.weekdaysShort[d]);
  return names.length === 1 ? names[0] : `${names.slice(0, -1).join(', ')} und ${names.at(-1)}`;
}

export function summary(r: Recurrence, due: string | null): string {
  const every = (single: string, plural: string) =>
    r.interval === 1 ? single : `alle ${r.interval} ${plural}`;
  let text: string;
  if (r.unit === 'week' && r.interval === 1 && r.weekdays && same(r.weekdays, WORKDAYS)) {
    text = 'an Werktagen';
  } else if (r.unit === 'day') {
    text = every('täglich', 'Tage');
  } else if (r.unit === 'week') {
    const days = r.weekdays ?? (due ? [weekdayOf(due)] : []);
    text = every('wöchentlich', 'Wochen') + (days.length ? ` am ${joinDays(days)}` : '');
  } else {
    const day = r.month_day ?? (due ? Number(due.slice(8, 10)) : null);
    const month = due ? due.slice(5, 7) : null;
    text = r.unit === 'month'
      ? every('monatlich', 'Monate') + (day ? ` am ${day}.` : '')
      : every('jährlich', 'Jahre') + (day && month ? ` am ${String(day).padStart(2, '0')}.${month}.` : '');
  }
  return `Wiederholt sich ${text}${r.until ? `, bis ${formatDate(r.until)}` : ''}`;
}
```

(Import-Zyklus `recurrence.ts` ↔ `tasks.ts` vermeiden: `tasks.ts` importiert **nicht** aus
`recurrence.ts`.)

- [ ] vitest grün, `npm run check`.

### Aufgabe 7: Antwort übernehmen und Meldung

**Files:** `frontend/src/lib/tasks.ts` (+ Test), Create `lib/notice.svelte.ts` (+ Test),
Create `components/InfoBar.svelte`

- [ ] **Tests zuerst** (`tasks.test.ts`):

```ts
describe('applyUpdate', () => {
  const base = task({ id: 1, due_date: '2026-12-07', recurrence: weekly });
  const result = (extra: Partial<TaskUpdateResult>): TaskUpdateResult => ({
    ...base, progress: 'completed', next_task: null, removed_task_id: null,
    series_ended: false, next_task_skipped: false, ...extra,
  });

  it('ersetzt die Aufgabe und hängt die neue an, mit Meldung', () => {
    const next = task({ id: 2, due_date: '2026-12-14', recurrence: weekly });
    const { tasks, message } = applyUpdate([base], result({ next_task: next }), base);
    expect(tasks.map((t) => [t.id, t.progress])).toEqual([[1, 'completed'], [2, 'not_started']]);
    expect(message).toBe('Nächste Aufgabe am Mo, 14.12. angelegt');
  });
  it('entfernt die zurückgenommene Nachfolgerin', () => {
    const next = task({ id: 2 });
    expect(applyUpdate([base, next], result({ removed_task_id: 2 }), base).tasks.map((t) => t.id))
      .toEqual([1]);
  });
  it('meldet Serienende, Obergrenze und entfernte Regel', () => {
    expect(applyUpdate([base], result({ series_ended: true }), base).message)
      .toBe('Letzte Aufgabe der Serie erledigt');
    expect(applyUpdate([base], result({ next_task_skipped: true }), base).message)
      .toContain('Höchstzahl');
    const cleared = result({ progress: 'not_started', due_date: null, recurrence: null });
    expect(applyUpdate([base], cleared, base).message).toContain('Wiederholung wurde entfernt');
  });
  it('ohne Besonderheit keine Meldung', () => {
    expect(applyUpdate([base], result({ progress: 'not_started' }), base).message).toBeNull();
  });
});

it('formatWeekdayDate: „Mo, 14.12.“', () => expect(formatWeekdayDate('2026-12-14')).toBe('Mo, 14.12.'));
```

(`task(...)` ist die vorhandene Testhilfe in `tasks.test.ts`; falls nicht vorhanden, eine kleine
Fabrik mit allen Pflichtfeldern anlegen. `weekly` = `{ unit: 'week', interval: 1, weekdays: null,
until: null }`.)

- [ ] **Umsetzen** (`lib/tasks.ts`):

```ts
const WEEKDAY_SHORT = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So'];

/** „2026-12-14“ → „Mo, 14.12.“ */
export function formatWeekdayDate(iso: string): string {
  const day = (new Date(`${iso}T00:00:00`).getDay() + 6) % 7;
  return `${WEEKDAY_SHORT[day]}, ${formatShortDate(iso)}`;
}

/** PATCH-Antwort übernehmen: Aufgabe ersetzen, Nachfolgerin anhängen bzw. entfernen,
 *  passende Meldung liefern. before = Stand vor der Änderung (für „Regel entfernt“). */
export function applyUpdate(
  tasks: Task[], result: TaskUpdateResult, before: Task | undefined,
): { tasks: Task[]; message: string | null } {
  const { next_task, removed_task_id, series_ended, next_task_skipped, ...task } = result;
  let list = tasks.filter((t) => t.id !== removed_task_id).map((t) => (t.id === task.id ? task : t));
  if (next_task && !list.some((t) => t.id === next_task.id)) list = [...list, next_task];
  let message: string | null = null;
  if (next_task?.due_date) message = L.nextTaskCreated(formatWeekdayDate(next_task.due_date));
  else if (series_ended) message = L.seriesEnded;
  else if (next_task_skipped) message = L.nextTaskSkipped;
  else if (before?.recurrence && !task.recurrence && before.due_date && !task.due_date) {
    message = L.recurrenceRemoved;
  }
  return { tasks: list, message };
}
```

(`L.weekdaysShort` statt eigener Liste verwenden, wenn `tasks.ts` `labels.de.ts` schon importiert.)

- [ ] **Meldung** `lib/notice.svelte.ts` (Test analog `pendingDelete.test.ts` mit Fake-Timern:
  `show` setzt `message`, nach `NOTICE_MS` wieder `null`, ein zweites `show` startet die Frist neu):

```ts
// Kurze Meldung unten (z. B. „Nächste Aufgabe am … angelegt“), verschwindet von selbst.
export const NOTICE_MS = 4000;

export class Notice {
  message = $state<string | null>(null);
  #timer: ReturnType<typeof setTimeout> | undefined;

  constructor(private readonly ms = NOTICE_MS) {}

  show(message: string) {
    clearTimeout(this.#timer);
    this.message = message;
    this.#timer = setTimeout(() => (this.message = null), this.ms);
  }
}
```

- [ ] `components/InfoBar.svelte`: wie `UndoBar.svelte`, aber ohne Knopf, `role="status"`, eine
  Zeile höher (`bottom: 4.25rem`), damit sie die Rückgängig-Leiste nicht verdeckt.

---

## Chunk 3: Oberfläche

### Aufgabe 8: Feld „Wiederholen“ im Panel

**Files:** Create `frontend/src/components/RecurrenceField.svelte`; Modify `TaskPanel.svelte`

```svelte
<script lang="ts">
  // Feld „Wiederholen“ im Seitenpanel. Alle Regeln stehen in lib/recurrence.ts.
  import { L } from '../lib/labels.de';
  import {
    PRESETS, UNITS, presetOf, recurrenceFor, summary, toggleWeekday, withInterval, withUnit,
    withUntil, type Preset,
  } from '../lib/recurrence';
  import type { Recurrence } from '../lib/types';

  interface Props {
    recurrence: Recurrence | null;
    due: string | null;
    onchange: (recurrence: Recurrence | null) => void;
  }
  let { recurrence, due, onchange }: Props = $props();

  // „Benutzerdefiniert“ bleibt offen, auch wenn die Regel wie eine feste Auswahl aussieht.
  let customOpen = $state(false);
  const preset = $derived<Preset>(customOpen && recurrence ? 'custom' : presetOf(recurrence));

  function choose(value: Preset) {
    customOpen = value === 'custom';
    onchange(recurrenceFor(value, recurrence));
  }

  function changeUntil(value: string) {
    if (!recurrence || (value && Number(value.slice(0, 4)) < 1000)) return; // Jahr unfertig
    onchange(withUntil(recurrence, value || null));
  }
</script>

<div class="recurrence">
  <label>
    {L.repeat}
    <select value={preset} onchange={(e) => choose(e.currentTarget.value as Preset)}>
      {#each PRESETS as p (p)}<option value={p}>{L.recurrencePresets[p]}</option>{/each}
    </select>
  </label>

  {#if recurrence && preset === 'custom'}
    <div class="custom">
      <label>
        {L.every}
        <input type="number" min="1" max="99" value={recurrence.interval}
          onchange={(e) => onchange(withInterval(recurrence, e.currentTarget.valueAsNumber))} />
      </label>
      <select aria-label={L.repeat} value={recurrence.unit}
        onchange={(e) => onchange(withUnit(recurrence, e.currentTarget.value as Recurrence['unit']))}>
        {#each UNITS as unit (unit)}<option value={unit}>{L.recurUnits[unit]}</option>{/each}
      </select>
      {#if recurrence.unit === 'week'}
        <div class="days" role="group" aria-label={L.weekdaysTitle}>
          {#each L.weekdaysShort as name, day (day)}
            <button type="button" aria-pressed={(recurrence.weekdays ?? []).includes(day)}
              onclick={() => onchange(toggleWeekday(recurrence, day, due))}>{name}</button>
          {/each}
        </div>
      {/if}
    </div>
  {/if}

  {#if recurrence}
    <label>
      {L.endsOn}
      <input type="date" value={recurrence.until ?? ''} min={due ?? undefined}
        onchange={(e) => changeUntil(e.currentTarget.value)} />
    </label>
    <p class="summary">{summary(recurrence, due)}</p>
  {/if}
</div>
```

Stil wie die Datumsfelder im Panel; Wochentag-Knöpfe klein, `aria-pressed="true"` mit
Akzentfarbe (`--accent`), hell und dunkel prüfen. `.summary` in `--muted`.

- [ ] In `TaskPanel.svelte` unter den Datumsfeldern einbinden:
  `<RecurrenceField recurrence={task.recurrence} due={task.due_date}
  onchange={(recurrence) => { saveDates(); onchange({ recurrence }); }} />`
  (`saveDates()` zuerst: ein noch wartendes Fälligkeitsdatum geht vor der Regel raus.)
- [ ] `npm run check`, `npm run build`.

**Umgesetzt mit Abweichungen (Browserprüfung):** Das Feld führt einen eigenen Stand
(`let recurrence = $derived(saved)`, jede Eingabe setzt ihn sofort) – sonst baute eine schnelle
zweite Eingabe auf dem alten Stand auf und überschrieb die erste (verlorener Wochentag). Das
Enddatum speichert wie die Datumsfelder im Panel erst nach 800 ms Ruhe oder beim Verlassen.
Die Einheiten-Auswahl heißt für Bildschirmleser „Einheit“ (`L.recurUnitTitle`). Testinstanz:
`.claude/launch.json` → `meineaufgaben-test-p8` (schon jetzt angelegt).

### Aufgabe 9: ↻ auf Karte, in Liste und Übersicht

**Files:** Create `components/RecurIcon.svelte`; Modify `TaskCard.svelte`, `TaskList.svelte`,
`MyTaskRow.svelte`

```svelte
<script lang="ts">
  // ↻ neben dem Datum: Tooltip mit der Regel, Bildschirmleser hören „wiederholt sich“.
  import { L } from '../lib/labels.de';
  import { summary } from '../lib/recurrence';
  import type { Task } from '../lib/types';

  let { task }: { task: Task } = $props();
</script>

{#if task.recurrence}
  <span class="recur" title={summary(task.recurrence, task.due_date)}
    ><span class="sr-only">{L.recurs}</span><span aria-hidden="true">↻</span></span
  >
{/if}

<style>
  .recur { color: var(--muted); }
</style>
```

- Karte: direkt hinter dem Fälligkeits-`<span class="due …">`.
- Liste: in der Zelle „Fällig“ hinter dem Datum.
- Übersicht-Zeile: hinter `dueText`.
- `.sr-only` ist global (app.css) – prüfen; sonst wie in `TaskCard` vorhanden verwenden.

### Aufgabe 10: App und Übersicht verdrahten

**Files:** `App.svelte`, `MyTasks.svelte`

- [ ] `App.svelte`: `const notice = new Notice();`, `<InfoBar>` neben `UndoBar` (nur wenn
  `notice.message`), `changeTask`:

```ts
  const changeTask = (id: number, changes: TaskChanges) =>
    attempt(() =>
      orReload(async () => {
        const before = tasks.find((t) => t.id === id);
        const applied = applyUpdate(tasks, await taskApi.updateTask(id, changes), before);
        tasks = applied.tasks;
        if (applied.message) notice.show(applied.message);
      }),
    );
```

  `toggleTask` bleibt (optimistisch), der Rest kommt über `changeTask`. `MyTasks` bekommt die
  Eigenschaft `notify: (message: string) => void` (= `(m) => notice.show(m)`).
- [ ] `MyTasks.svelte`: `changeTask` wie oben mit `applyUpdate`; danach die bisherige
  `keep`-Logik für erledigte Aufgaben anwenden (Aufgabe steht durchgestrichen, die neue erscheint
  in ihrer Gruppe). `replaceTask` bleibt für Checklisten-Antworten.
- [ ] Prüfen: Filter im Plan (`keep` für neue Aufgaben unter Filter wie bei `addTask`?) –
  Nachfolgerin bei aktivem Filter nur zeigen, wenn sie passt; keine Sonderbehandlung.
- [ ] `npx vitest run`, `npm run check`, `npm run build`.

**Umgesetzt mit Abweichung:** `changeTask` liest `tasks` erst **nach** `await updateTask(…)`
(`applyUpdate(tasks, await …)` läse die Liste vorher – eine zweite Antwort kurz danach ließe die
Nachfolgerin der ersten wieder verschwinden). In App wird eine Nachfolgerin verworfen, wenn
inzwischen ein anderer Plan offen ist.

---

## Chunk 4: Doku und Abnahme

### Aufgabe 11: Doku

- `docs/anleitung.md`: neuer Abschnitt „Wiederkehrende Aufgaben“ (Einstellen, ↻, Abhaken,
  Zurücknehmen, Endet am, Monatsende), Verweis im Panel-Abschnitt.
- `ROADMAP.md`: Zeile „8 – Wiederkehrende Aufgaben (in Arbeit)“ unter „Nach 1.0“, nach Abnahme ✓;
  „Wiederkehrende Aufgaben“ aus „Später“ entfernen.
- `CHANGELOG.md`: „Unreleased → Neu: Wiederkehrende Aufgaben“.

### Aufgabe 12: Abnahme im Testordner

`.claude/launch.json`: Eintrag `meineaufgaben-test-p8` (Daten `C:\Temp\meineaufgaben-test-p8`),
Beispielplan per `python -m meineaufgaben.beispiel` mit derselben Umgebungsvariable.

1. Jede Auswahl einstellen, Zusammenfassung prüfen; Benutzerdefiniert: alle 2 Wochen Mo+Do,
   alle 3 Monate, Endet am.
2. Ohne Fälligkeit „Wöchentlich“ wählen → heute eingetragen; Fälligkeit leeren → Regel weg, Meldung.
3. Abhaken im Board → neue oben im Bucket, Meldung mit Datum, Checkliste ohne Haken, Bezeichnungen da.
4. Zurücknehmen → neue verschwindet; nochmal: neue bearbeiten, dann zurücknehmen → bleibt,
   alte ohne ↻.
5. Liste und Übersicht: ↻ sichtbar, Abhaken in der Übersicht → durchgestrichen + neue in ihrer Gruppe.
6. Endet am erreicht → „Letzte Aufgabe der Serie erledigt“.
7. Hell und dunkel; Konsole ohne Fehler; keine 4xx/5xx außer bewusst ausgelösten 422.
8. Update-Weg: Testordner mit Daten von 1.1.0 (`git worktree` bzw. Datenordner einer 1.1-Kopie)
   mit dem neuen Stand öffnen → Sicherung `…-start.zip` vor der Migration, Daten da.
9. Alle Prüfungen: pytest, ruff, vitest, check, build.
10. Nutzer: Kurztest im Programmfenster (wöchentliche Aufgabe abhaken, App schließen und neu
    starten → neue Aufgabe da).

### Aufgabe 13: Security-Prüfung anbieten

Nach der Abnahme `/security-review` über die Änderungen anbieten (Start nur nach Bestätigung,
Kosten). Befunde einzeln vorlegen, je Test → Korrektur.

## Sicherheit in diesem Plan

- **Kein neuer Eingabeweg:** nur ein neues Feld im bestehenden PATCH; Sitzung, Pflicht-Header und
  Origin-Prüfung unverändert (bestehende Tests decken PATCH ab).
- **Eingaben begrenzt:** Pydantic (`unit` als Literal, `interval` 1–99, `weekdays` ≤ 7 eindeutige
  Werte 0–6, nur bei Wochen, Ende ≥ Fälligkeit) **und** CHECKs in der DB.
- **Fremde Sicherungen:** Zeilen landen in der frisch migrierten DB (`_rebuild`) → ungültige
  Regelwerte scheitern an den CHECKs, falsche `previous_task_id` an `foreign_key_check`
  (Tests in Aufgabe 2). Alte Sicherungen werden vorher migriert.
- **Keine Endlosschleifen / kein Absturz:** `next_due` springt direkt, alle Schleifen begrenzt,
  Kalendergrenzen → None (Tests mit Jahr 9999 und 2000 Jahren Rückstand).
- **Anzeige:** Regeltexte nur als Text (`{…}`), kein `{@html}`; CSP unverändert.
- **SQL:** nur ORM bzw. feste SQL-Texte in Migration und Tests.
- **Abschluss:** `/security-review` nach Bestätigung (Aufgabe 13).
