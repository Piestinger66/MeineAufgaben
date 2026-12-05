# Plan 5 – Sicherungen und Beispielplan: Umsetzungsplan

> **Für ausführende Agenten:** Mit superpowers:executing-plans Schritt für Schritt abarbeiten.
> Testgetrieben: erst der fehlschlagende Test, dann der Code. Commits nur nach Freigabe des
> Nutzers; Push nur auf ausdrückliche Anfrage.

**Ziel:** Die Daten sind geschützt. Das Programm sichert beim Start (höchstens einmal am Tag)
und vor jeder Datenbank-Migration automatisch. Im Dialog „Sicherungen“ (unten in der
Seitenleiste) lässt sich von Hand sichern, eine Sicherung wiederherstellen oder löschen, auch
eine Sicherungsdatei von außerhalb (USB-Stick, Cloud). Jede Sicherung, die wiederhergestellt
wird, durchläuft eine Prüfkette wie eine fremde Datei. Ein Befehl legt einen erfundenen
Beispielplan für Tests und zum Ausprobieren an.

**Architektur:** Übernommen aus Ahnengrün (`services/backup.py`, `services/restore.py`,
`api/backups.py`) und angepasst: keine Fotos, Name `aufgaben-…zip`, Sicherung **über den
Dateipfad** statt über die Engine (so geht sie auch vor der Migration, bevor es eine Engine
gibt). Neu gegenüber Ahnengrün: Sicherung beim Start, Aufräumen der Start-Sicherungen, der
Startablauf in `services/startup.py`. Wiederherstellen kopiert die geprüfte Datenbank über die
SQLite-Backup-API **in** die geöffnete Datenbank (kein Dateitausch, unter Windows gesperrt);
danach lädt die Oberfläche komplett neu.

**Tech-Stack:** wie Plan 4, keine neue Bibliothek. **Keine Migration** – Sicherungen sind
Dateien, ihre Eigenschaften stehen im Dateinamen.

## Entscheidungen (mit dem Nutzer abgestimmt am 2026-12-05)

| Frage | Entscheidung |
|---|---|
| Format | **ZIP mit `aufgaben.db`** (wie Ahnengrün; komprimiert, bereit für spätere Anhänge) |
| Aufräumen | **nur Start-Sicherungen**, die neuesten **14** bleiben. Von Hand angelegte und Sicherheitskopien (vor Update, vor Wiederherstellen, vor Beispielplan) bleiben, bis man sie selbst löscht |
| Fremde Sicherungsdatei | **ja**: „Aus Datei wiederherstellen …“, Upload mit Größengrenze, dieselbe Prüfkette |
| Beispielplan | **Befehl** `uv run python -m meineaufgaben.beispiel`, legt nur einen Plan hinzu, vorher Sicherung; keine Schaltfläche in der Oberfläche |
| Ort in der Oberfläche (Vorschlag, aus Entwurf/Plan 4) | Knopf **„Sicherungen“** unten in der Seitenleiste über „Darstellung“; öffnet einen Dialog |
| Nach dem Wiederherstellen (Vorschlag) | Oberfläche lädt komplett neu (`location.reload()`); Plan, Darstellung und Ansichten kommen aus der wiederhergestellten Datenbank. Die Sitzung bleibt gültig (liegt im Speicher, nicht in der DB) |
| Sicherungsordner (Vorschlag) | Pfad wird im Dialog als Text angezeigt (zum Kopieren auf einen USB-Stick); kein „Im Explorer öffnen“, das wäre ein Shell-Aufruf aus der Oberfläche |
| Scheitert eine Sicherung beim Start (Vorschlag) | **vor Update:** Start bricht ab, keine Migration ohne Sicherung (Meldung über das Startprotokoll des Starters). **Tägliche Start-Sicherung:** nur Warnung ins Protokoll, das Programm startet |

### Dateinamen

`aufgaben-<JJJJMMTT>-<HHMMSS>[-<Zähler>][-<Anlass>].zip`, Zähler nur bei mehreren in derselben
Sekunde. Anlässe (fest, Positivliste):

| Anlass | Bedeutung | Anzeige |
|---|---|---|
| (keiner) | von Hand | Von Hand |
| `start` | automatisch beim Start | Beim Start |
| `vor-update` | vor einer Migration | Vor Update |
| `vor-wiederherstellen` | Stand vor dem Wiederherstellen | Vor Wiederherstellen |
| `vor-beispiel` | vor dem Anlegen des Beispielplans | Vor Beispielplan |

### Startablauf (`services/startup.py`, aufgerufen von `create_app`)

1. Gibt es die Datenbank und steht sie nicht auf dem neuesten Schema → Sicherung `vor-update`
   (scheitert sie, bricht der Start ab).
2. Migration (`upgrade_to_head`).
3. Gab es die Datenbank schon vor dem Start und gibt es heute noch keine `start`-Sicherung →
   Sicherung `start`, danach Start-Sicherungen über 14 löschen. Fehler → Warnung im Log.

Ein neuer, leerer Datenordner bekommt keine Sicherung (nichts zu schützen).

## API

| Methode | Pfad | Inhalt |
|---|---|---|
| GET | `/api/backups` | `{ "folder": "C:\\…\\backups", "backups": [BackupOut, …] }`, neueste zuerst |
| POST | `/api/backups` | jetzt sichern (von Hand) → 201 `BackupOut` |
| DELETE | `/api/backups/{name}` | 204; Name nicht nach Muster → 422 `invalid_name`, fehlt → 404 |
| POST | `/api/backups/{name}/restore` | → `{ "safety_backup": "aufgaben-…-vor-wiederherstellen.zip" }` |
| POST | `/api/backups/restore` | roher Body (ZIP), höchstens 100 MB → wie oben |

```json
{ "name": "aufgaben-20261205-081500-start.zip", "created": "2026-12-05T08:15:00",
  "reason": "start", "size": 18342, "tasks": 42 }
```

`tasks` = Anzahl Aufgaben in der Sicherung, `null` = Sicherung nicht lesbar (beschädigt).
Fehlercodes beim Wiederherstellen: `invalid_backup`, `unsafe_backup`, `backup_too_large`,
`newer_backup`, `restore_failed` (Meldungen deutsch, siehe Code).

---

## Chunk 1: Sicherung und Startablauf

### Aufgabe 1: Schema-Stand einer Datenbankdatei

**Dateien:** `backend/meineaufgaben/db/migrate.py`, Test `backend/tests/test_migrate.py` (neu)

- [ ] **Tests schreiben:**

```python
"""Schema-Stand vorhandener Datenbankdateien lesen."""

from meineaufgaben.db.migrate import database_revision, head_revision, known_revisions


def test_missing_file_has_no_revision(tmp_path):
    assert database_revision(tmp_path / "fehlt.db") is None


def test_empty_file_has_no_revision(tmp_path):
    path = tmp_path / "leer.db"
    path.write_bytes(b"")
    assert database_revision(path) is None


def test_migrated_database_is_at_head(settings, engine):
    assert database_revision(settings.db_path) == head_revision()


def test_head_is_known():
    assert head_revision() in known_revisions()
```

- [ ] **Umsetzen** (aus Ahnengrün `db/migrate.py` übernehmen): `database_revision(db_path)`
  öffnet nur lesend (`file:…?mode=ro`, URI aus `db_path.resolve().as_uri()`), liefert `None`
  bei fehlender Datei, fehlender Tabelle `alembic_version` oder leerer Tabelle.
  `known_revisions()` über `ScriptDirectory.walk_revisions()`.
- [ ] `uv run pytest tests/test_migrate.py` grün.

### Aufgabe 2: Sicherung anlegen, auflisten, aufräumen

**Dateien:** `backend/meineaufgaben/services/backup.py` (neu), Test `backend/tests/test_backup.py` (neu)

- [ ] **Tests schreiben** (Auswahl; Hilfsfunktion `fill(engine)` legt per Service einen Plan mit
  zwei Aufgaben an):

```python
import zipfile
from datetime import datetime

import pytest

from meineaufgaben.errors import DomainError
from meineaufgaben.services.backup import (
    BACKUP_NAME, START_KEEP, backup_file, create_backup, has_start_backup_on,
    list_backups, prune_start_backups,
)

NOON = datetime(2026, 12, 5, 12, 0, 0)


def test_backup_contains_database(settings, engine):
    path = create_backup(settings.db_path, settings.backup_dir, now=NOON)
    assert path.name == "aufgaben-20261205-120000.zip"
    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == ["aufgaben.db"]


def test_same_second_gets_counter(settings, engine):
    first = create_backup(settings.db_path, settings.backup_dir, now=NOON, reason="start")
    second = create_backup(settings.db_path, settings.backup_dir, now=NOON, reason="start")
    assert (first.name, second.name) == (
        "aufgaben-20261205-120000-start.zip", "aufgaben-20261205-120000-2-start.zip")


def test_unknown_reason_is_rejected(settings, engine):
    with pytest.raises(ValueError):
        create_backup(settings.db_path, settings.backup_dir, reason="../x")


def test_list_newest_first_with_task_count(settings, engine): ...
    # zwei Sicherungen, dazwischen fill(engine) → tasks 0 und 2, neueste zuerst


def test_list_ignores_foreign_files(settings, engine):
    # notiz.txt, aufgaben-kaputt.zip, Unterordner → nicht gelistet


def test_damaged_backup_has_no_task_count(settings):
    # Datei mit passendem Namen, aber kein ZIP → tasks None


def test_prune_keeps_newest_start_backups_only(settings, engine):
    # START_KEEP + 3 Start-Sicherungen an verschiedenen Tagen, dazu je eine von Hand und
    # vor-update → nach prune: START_KEEP Start-Sicherungen (die neuesten), die anderen bleiben


def test_has_start_backup_on(settings, engine):
    create_backup(settings.db_path, settings.backup_dir, now=NOON, reason="start")
    assert has_start_backup_on(settings.backup_dir, NOON.date())
    assert not has_start_backup_on(settings.backup_dir, datetime(2026, 12, 6).date())


@pytest.mark.parametrize("name", ["../aufgaben.db", "aufgaben-20261205-120000.zip/..",
                                  "x.zip", "aufgaben-20261205-120000-boese.zip"])
def test_backup_file_rejects_foreign_names(settings, name):
    with pytest.raises(DomainError):
        backup_file(settings.backup_dir, name)
```

- [ ] **Umsetzen:**
  - `REASONS = ("start", "vor-update", "vor-wiederherstellen", "vor-beispiel")`,
    `START_KEEP = 14`.
  - `BACKUP_NAME = re.compile(r"^aufgaben-(\d{8})-(\d{6})(?:-(\d+))?(?:-(start|vor-update|vor-wiederherstellen|vor-beispiel))?\.zip$")`
    – Anlässe fest im Muster, damit kein beliebiger Text in den Namen kommt.
  - `create_backup(db_path, backup_dir, *, now=None, reason=None) -> Path`: `reason` muss in
    `REASONS` sein (sonst `ValueError`); `_free_name` wie Ahnengrün; Kopie per
    `sqlite3.connect(db_path).backup(tmp)` in `<ziel>.db.tmp`, dann ins ZIP (`ZIP_DEFLATED`),
    temporäre Datei immer löschen. Wird das ZIP nicht fertig, die halbe Datei entfernen.
  - `BackupInfo(name, created, reason, size, tasks)`; `list_backups(backup_dir)` wie Ahnengrün,
    `_count_tasks` öffnet die entpackte Kopie **nur lesend** mit `PRAGMA trusted_schema=OFF`
    und zählt nur, wenn `task` eine Tabelle ist (keine View); Einträge über 200 MB entpackt
    nicht öffnen → `None`.
  - `has_start_backup_on(backup_dir, day)` und `prune_start_backups(backup_dir, keep=START_KEEP)`
    (sortiert nach Zeitstempel + Zähler, löscht nur Anlass `start`, gibt die gelöschten Namen
    zurück).
  - `backup_file(backup_dir, name) -> Path`: Name muss auf `BACKUP_NAME` passen (sonst
    `DomainError("invalid_name", "Ungültiger Name einer Sicherung.")`), zusätzlich
    `resolve()` + `is_relative_to(backup_dir.resolve())`; fehlt die Datei →
    `NotFoundError("Sicherung", name)`.
- [ ] Tests grün, ruff.

### Aufgabe 3: Startablauf mit automatischer Sicherung

**Dateien:** `backend/meineaufgaben/services/startup.py` (neu), `backend/meineaufgaben/main.py`,
Test `backend/tests/test_startup.py` (neu)

- [ ] **Tests schreiben:**
  - neuer Datenordner → DB auf Head, **kein** Sicherungsordner bzw. keine Sicherung
  - vorhandene DB, heute noch keine Start-Sicherung → genau eine `start`-Sicherung
  - zweiter Start am selben Tag → keine weitere
  - Start-Sicherung von gestern vorhanden → neue für heute
  - 14 alte Start-Sicherungen + Start → 14 bleiben, die älteste ist weg
  - Migration ausstehend (`monkeypatch` von `startup.head_revision` auf `"zukunft"` und
    `startup.upgrade_to_head` auf eine Attrappe) → zuerst `vor-update`-Sicherung, **dann**
    Migration (Reihenfolge über eine Aufrufliste prüfen)
  - `vor-update` scheitert (`create_backup` wirft `OSError`) → `prepare_database` wirft,
    Migration wurde **nicht** aufgerufen
  - Start-Sicherung scheitert → kein Fehler, Warnung in `caplog`
  - `create_app` mit vorhandener DB legt die Start-Sicherung an (ein Test über die App-Fabrik)
- [ ] **Umsetzen:**

```python
"""Datenbank beim Programmstart vorbereiten: sichern, migrieren, täglich sichern."""

import logging
import sqlite3
from datetime import datetime

from meineaufgaben.config import Settings
from meineaufgaben.db.migrate import database_revision, head_revision, upgrade_to_head
from meineaufgaben.services.backup import create_backup, has_start_backup_on, prune_start_backups

log = logging.getLogger(__name__)


def prepare_database(settings: Settings, now: datetime | None = None) -> None:
    now = now or datetime.now()
    existed = database_revision(settings.db_path) is not None
    if existed and database_revision(settings.db_path) != head_revision():
        # Keine Migration ohne Sicherung: Scheitert sie, bricht der Start hier ab.
        create_backup(settings.db_path, settings.backup_dir, now=now, reason="vor-update")
    upgrade_to_head(settings.db_url)
    if existed and not has_start_backup_on(settings.backup_dir, now.date()):
        try:
            create_backup(settings.db_path, settings.backup_dir, now=now, reason="start")
            prune_start_backups(settings.backup_dir)
        except (OSError, sqlite3.Error):  # requires-python >=3.12 → mit Klammern
            log.warning("Automatische Sicherung beim Start fehlgeschlagen", exc_info=True)
```

  In `create_app`: `upgrade_to_head(settings.db_url)` und den Kommentar „Ab Plan 5 …“ durch
  `prepare_database(settings)` ersetzen.
- [ ] Prüfen, dass bisherige Tests unverändert grün sind (frische Ordner → keine Sicherungen).
- [ ] `AGENTS.md`: Satz „Bis Plan 5 … nur die Grundschema-Migration“ ersetzen durch „Vor jeder
  Migration sichert das Programm automatisch (`vor-update`).“ `ROADMAP.md`-Hinweis ebenso.

## Chunk 2: Wiederherstellen und API

### Aufgabe 4: Prüfkette und Wiederherstellen

**Dateien:** `backend/meineaufgaben/services/restore.py` (neu), Test `backend/tests/test_restore.py` (neu)

- [ ] **Tests schreiben** (Hilfen: `make_zip(path, entries: dict[str, bytes])`,
  `backup_with(sql)` = Sicherung einer frisch migrierten DB, an der vor dem Packen `sql`
  ausgeführt wurde):
  - Gültige Sicherung mit 2 Aufgaben; danach Live-DB ändern; `restore_backup` → Live-DB hat
    wieder genau die 2 Aufgaben, Rückgabe ist der Name einer `vor-wiederherstellen`-Sicherung,
    die den geänderten Stand enthält
  - Kein ZIP → `invalid_backup`; ZIP ohne `aufgaben.db` → `invalid_backup`
  - Eintrag `../x`, `/x`, `C:/x`, `a\\..\\x` → `unsafe_backup`
  - Summe der entpackten Größen über der Grenze (Grenze per `monkeypatch` klein setzen) →
    `backup_too_large`
  - `integrity_check` schlägt fehl (zufällige Bytes als `aufgaben.db`) → `invalid_backup`
  - **Trigger** (`CREATE TRIGGER t AFTER UPDATE ON task BEGIN DELETE FROM plan; END`) →
    `invalid_backup`, und die Live-DB ist unverändert
  - **View** → `invalid_backup`
  - Zusätzliche Tabelle, zusätzliche Spalte, geänderter Default → `invalid_backup`
    (Schemavergleich nach der Migration)
  - Unbekannte Revision in `alembic_version` → `newer_backup`
  - Fehlende Pflichttabellen → `invalid_backup`
  - Arbeitsordner `restore-*` ist nach Erfolg **und** Fehler wieder weg
  - Scheitert das Hineinkopieren (Attrappe wirft) → `restore_failed`, Live-DB unverändert
- [ ] **Umsetzen** nach Ahnengrün `services/restore.py`, ohne Fotos:
  - `DB_ENTRY = "aufgaben.db"`, `REQUIRED_TABLES = {"plan", "bucket", "task", "alembic_version"}`,
    `MAX_UNPACKED_BYTES = 500 * 1024**2`
  - `prepare_restore(zip_path, work_dir)`: `_check_archive` (Pfade, Größe, Eintrag vorhanden),
    nur `aufgaben.db` entpacken (gestreamt, `shutil.copyfileobj`), `_check_database`
    (`mode=ro`, `PRAGMA trusted_schema=OFF`, `integrity_check`, Pflichttabellen, **keine
    Trigger/Views – vor der Migration ablehnen**)
  - `_check_revision` (gegen `known_revisions()`), Migration der **Kopie**, `_check_schema`:
    **erst** die Objektlisten (Art, Name, Tabelle) von Kopie und Live-DB vergleichen, **erst
    bei Gleichheit** `table_xinfo` je Tabelle lesen. So gelangen nur die eigenen, bekannten
    Tabellennamen in ein PRAGMA (Abweichung zu Ahnengrün, das fremde Namen direkt einsetzt)
  - `restore_backup(engine, settings, zip_path) -> str`: Arbeitsordner
    `data_dir/restore-<hex>`; `prepare_checked_copy`; Sicherheitskopie
    `create_backup(settings.db_path, …, reason="vor-wiederherstellen")`;
    `_copy_into_live_database(db_path, engine)` (Backup-API in die geöffnete DB), bei Fehler
    `DomainError("restore_failed", …)`; danach `engine.dispose()`; Arbeitsordner immer
    entfernen.
- [ ] Tests grün, ruff.

### Aufgabe 5: API für Sicherungen

**Dateien:** `backend/meineaufgaben/api/backups.py` (neu), `backend/meineaufgaben/schemas.py`,
`backend/meineaufgaben/main.py`, Test `backend/tests/test_api_backups.py` (neu)

- [ ] **Tests schreiben:**
  - GET leer → `{"folder": "<…>/backups", "backups": []}`
  - POST → 201, Name ohne Anlass, erscheint in GET mit `reason: null` und `tasks`
  - DELETE vorhandene → 204, danach weg; DELETE `..%2Faufgaben.db`, `x.zip` → 422 bzw. 404;
    die Datenbankdatei existiert danach noch
  - POST `/{name}/restore` stellt her (Aufgabe danach wieder da) und liefert `safety_backup`
  - POST `/restore` mit ZIP-Body stellt her; mit Body über der Grenze (Grenze per
    `monkeypatch` klein) → 413 `backup_too_large`, keine `upload-*`-Datei bleibt liegen
  - POST `/restore` mit Trigger-Sicherung → 422 `invalid_backup`
  - ohne Sitzung (`anonymous_client`) → 401 für GET und POST; ohne Pflicht-Header bzw. mit
    fremdem Origin → 403 (je ein Test genügt, die Middleware ist in Plan 1 geprüft)
- [ ] **Umsetzen** nach Ahnengrün `api/backups.py`:
  - Schemas `BackupOut(Output)`, `BackupList(folder: str, backups: list[BackupOut])`,
    `RestoreResult(safety_backup: str)`
  - `MAX_UPLOAD_BYTES = 100 * 1024**2`; `Content-Length` über der Grenze sofort ablehnen,
    sonst gestreamt zählen (`receive_upload`)
  - Upload-Datei `data_dir/upload-<hex>.zip`, im `finally` löschen
  - Wiederherstellen und Sichern laufen über `run_in_threadpool` (blockiert sonst den
    Event-Loop)
  - `DomainError("invalid_name")` → 422 (vorhandener Handler), `NotFoundError` → 404
  - Router in `create_app` einbinden
- [ ] Tests grün, ruff.

## Chunk 3: Beispielplan

### Aufgabe 6: Befehl `python -m meineaufgaben.beispiel`

**Dateien:** `backend/meineaufgaben/beispiel.py` (neu), Test `backend/tests/test_beispiel.py` (neu)

- [ ] **Tests schreiben:**
  - `add_example(session, today=date(2026, 12, 5))` legt Plan „Beispiel: Umzug“ an mit
    Buckets „Zu erledigen“, „In Arbeit“, „Warten auf“, „Erledigt“; Bezeichnungen (z. B.
    „Behörde“ rot, „Einkauf“ grün, „Handwerker“ orange); rund 12 Aufgaben mit allen
    Prioritäten und Fortschritten, Fälligkeiten **gestern, heute, diese Woche, später, ohne**
    (relativ zu `today`), zwei erledigt, Notizen mit Suchwörtern, eine Checkliste mit 2 von 4
    erledigt
  - vorhandene andere Pläne bleiben unverändert
  - zweiter Aufruf → `DomainError("example_exists")`, nichts doppelt
  - `main()` in leerem Datenordner (`MEINEAUFGABEN_DATA_DIR` per `monkeypatch.setenv`) →
    DB angelegt, keine Sicherung; mit vorhandener DB → genau eine `vor-beispiel`-Sicherung
  - `main()` bei laufendem Programm (Sperre gehalten) → Beenden mit verständlicher Meldung
- [ ] **Umsetzen:** Daten nur über die Services (`create_plan`, `create_bucket`, `create_label`,
  `create_task`, `update_task`, `add_item`, `update_item`), damit dieselben Prüfungen gelten.
  `main()`: `single_instance(settings.data_dir)` → bei `AlreadyRunning` Meldung
  „Bitte MeineAufgaben vorher schließen.“; `prepare_database(settings)`; falls die DB schon
  vor dem Aufruf Daten hatte: `create_backup(…, reason="vor-beispiel")`; dann `add_example`
  und Ausgabe „Beispielplan angelegt.“ Nur erfundene Inhalte.
- [ ] `AGENTS.md`, Abschnitt Browserbetrieb: Beispielplan-Befehl ergänzen.
- [ ] Tests grün, ruff.

## Chunk 4: Oberfläche

### Aufgabe 7: Typen, Texte, API, Formatierung

**Dateien:** `frontend/src/lib/types.ts`, `lib/labels.de.ts`, `lib/api/backups.ts` (+ Test),
`lib/backups.ts` (+ Test)

- [ ] **Tests schreiben** (`backups.test.ts`, `api/backups.test.ts`):
  - `formatSize`: `512` → „1 KB“ (aufrunden, nie „0 KB“), `18342` → „18 KB“,
    `2_500_000` → „2,4 MB“
  - `formatCreated("2026-12-05T08:15:00")` → „05.12.2026, 08:15“
  - `reasonLabel(null)` → „Von Hand“, `"start"` → „Beim Start“, unbekannter Wert → „Automatisch“
  - API: `listBackups` GET `/api/backups`; `createBackup` POST; `deleteBackup(name)` DELETE mit
    `encodeURIComponent`; `restoreBackup(name)` POST `/api/backups/<name>/restore`;
    `restoreFromFile(file)` POST `/api/backups/restore` mit Body = Datei,
    Headern `X-MeineAufgaben: 1` und `Content-Type: application/zip`, Fehlerantwort → `ApiError`
- [ ] **Umsetzen:** `request` in `client.ts` um eine Variante für rohe Bodys erweitern
  (`requestRaw(method, path, body: Blob, contentType)`), gemeinsame Fehlerbehandlung nicht
  doppeln. Texte in `labels.de.ts`: `backups`, `backupNow`, `restore`, `restoreFromFile`,
  `confirmRestore(created)` („Stand vom … wiederherstellen? Der jetzige Stand wird vorher
  gesichert.“), `confirmDeleteBackup(created)`, `backupFolder`, `noBackups`,
  `backupDamaged` („beschädigt“), `tasksCount(n)`, `reasons`.
- [ ] `npm test`, `npm run check` grün.

### Aufgabe 8: Dialog „Sicherungen“

**Dateien:** `frontend/src/components/BackupDialog.svelte` (neu), `App.svelte`

- [ ] Dialog wie `LabelDialog` (`<dialog>` + `showModal`, Esc schließt): Überschrift,
  Ordnerpfad (als Text, markierbar), Knopf „Jetzt sichern“, Tabelle mit Spalten Datum, Anlass,
  Aufgaben, Größe und je Zeile „Wiederherstellen“ und „Löschen“ (mit `aria-label` inkl.
  Datum). Beschädigte Sicherung: „beschädigt“ statt Aufgabenzahl, „Wiederherstellen“
  deaktiviert. Unten „Aus Datei wiederherstellen …“ = verstecktes
  `<input type="file" accept=".zip">` hinter einem Knopf. Während einer Aktion sind alle
  Knöpfe gesperrt und ein Hinweis „Bitte warten …“ steht im Dialog (`aria-live="polite"`).
- [ ] Fehler erscheinen **im Dialog** (die Fehlerleiste der Hauptansicht liegt hinter dem
  Modal).
- [ ] Wiederherstellen und Löschen über `ConfirmDialog` (liegt im Top-Layer über dem Dialog).
  Nach erfolgreichem Wiederherstellen: `deletion.flush()` vorher, dann `location.reload()`.
- [ ] `App.svelte`: Knopf „Sicherungen“ im Seitenleisten-Fuß über `AppearanceMenu`; Zustand
  `showBackups`. Der Knopf wirkt wie ein Menüeintrag (`plain`-Stil wie das Darstellungsmenü).
- [ ] `npm run check`, `npm test`, `npm run build` grün.

## Chunk 5: Abnahme

### Aufgabe 9: Ende-zu-Ende im Testordner

- [ ] Alle Prüfungen grün (Backend: ruff check + format, pytest; Frontend: test, check, build).
- [ ] Frischer `C:\Temp\meineaufgaben-test`: `uv run python -m meineaufgaben.beispiel`
  (legt DB an, keine Sicherung), Browserbetrieb starten (jetzt: Start-Sicherung), Vorschau.
  1. Beispielplan sieht plausibel aus: überfällig rot, heute, Checkliste 2/4, Filter und
     Suche finden die erwarteten Aufgaben
  2. Seitenleiste „Sicherungen“ → Dialog zeigt Ordner und die Start-Sicherung mit
     Aufgabenzahl; „Jetzt sichern“ fügt eine Zeile „Von Hand“ oben ein
  3. Aufgabe löschen, Plan umbenennen → Sicherung wiederherstellen → Seite lädt neu, alter
     Stand ist da; neue Zeile „Vor Wiederherstellen“ enthält den geänderten Stand
  4. „Aus Datei wiederherstellen …“ mit einer kopierten Sicherung → geht; mit einer
     umbenannten Textdatei → verständliche Meldung im Dialog, Daten unverändert
  5. Präparierte Sicherung mit Trigger (per Skript im Scratchpad erzeugt) → abgelehnt
  6. Löschen mit Rückfrage; Esc schließt Rückfrage, dann Dialog
  7. Programm zweimal am selben Tag starten → nur eine Start-Sicherung; Dateidatum per
     Skript zurückdatieren (16 alte Start-Sicherungen anlegen) → nach dem Start 14
  8. Beispiel-Befehl ein zweites Mal → Meldung „gibt es schon“; bei laufendem Programm →
     „Bitte vorher schließen“
  9. Hell und dunkel ansehen, Konsole ohne Fehler, Tastatur: Tab erreicht alle Knöpfe
- [ ] Programmfenster im Testordner: Dialog öffnen, einmal wiederherstellen (Neuladen im
  WebView2 klappt, Fenstertitel stimmt danach).
- [ ] `docs/anleitung.md`: Abschnitt „Sicherungen“ (automatisch/von Hand, wo sie liegen,
  wiederherstellen, aus Datei, Aufräumregel). `README.md`/`AGENTS.md`: Beispielplan.
- [ ] `ROADMAP.md`: Plan 5 mit ✓. Memory `projektstand.md` um einen Eintrag ergänzen.

## Sicherheit in diesem Plan

| Punkt (Checkliste) | Umsetzung |
|---|---|
| Neue Eingabewege | fünf Endpunkte hinter Sitzungsgeheimnis, Pflicht-Header und strikter Origin (Plan 1); Upload nur als roher Body (kein Multipart-Parser) |
| Fremde DB-Datei (F6) | Sicherung wird wie Fremdcode behandelt: nur Kopie im Arbeitsordner, `mode=ro` + `PRAGMA trusted_schema=OFF` beim Prüfen, `integrity_check`, **Trigger/Views vor der Migration ablehnen**, unbekannte Revision ablehnen, nach der Migration Schemavergleich inkl. `table_xinfo` (Typ, NOT NULL, Default, Schlüssel, berechnete Spalten) mit der Live-DB |
| ZIP (Zip-Slip, Zip-Bombe) | nur der Eintrag `aufgaben.db` wird entpackt, unter festem Namen; Einträge mit `..`, absolutem Pfad oder Laufwerk → ganze Datei abgelehnt; Summe der entpackten Größen ≤ 500 MB; Upload ≤ 100 MB, gestreamt gezählt |
| Pfad-Traversal bei Sicherungsnamen | Name muss auf festes Muster passen (Anlässe fest im Regex), zusätzlich `resolve()` + `is_relative_to(backup_dir)`; Anlass beim Anlegen nur aus Positivliste |
| SQL | keine Eingaben in SQL; PRAGMA-Tabellennamen nur nach erfolgreichem Vergleich der Objektlisten, also nur bekannte Namen |
| Atomarität | Backup-API kopiert ganz oder gar nicht; vorher Sicherheitskopie `vor-wiederherstellen`; Arbeits- und Upload-Dateien im `finally` gelöscht |
| Datenverlust beim Update | keine Migration ohne vorherige Sicherung (`vor-update`, Fehler bricht den Start ab) |
| Regex | kurze Muster ohne verschachtelte Quantoren; nur auf Dateinamen angewandt |
| XSS | Namen und Pfad als Text-Interpolation, kein `{@html}` |
| Shell | keiner (kein „Ordner öffnen“) |
| Abhängigkeiten | keine neuen |
| Testdaten | Beispielplan nur erfunden; Tests nie in `data/`; Befehl sichert vorher und nimmt die Instanz-Sperre |
