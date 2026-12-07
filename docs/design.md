# MeineAufgaben – Entwurf (MVP)

Stand: 2026-12-05 · abgestimmt im Brainstorming

## Ziel

Lokale Desktop-App zur Aufgabenverwaltung, funktional angelehnt an Microsoft Planner.
Läuft komplett auf dem eigenen Rechner, startet über eine Desktop-Verknüpfung in einem
eigenen Programmfenster (kein Browser-Tab), ohne Cloud und ohne Benutzerkonto.

**Nutzung:** eine Person, ein PC. Keine Zuweisung, keine Kommentare, keine
Benachrichtigungen, keine Synchronisation.

## Umfang

### MVP
- **Pläne:** mehrere Pläne mit Name und Farbe; umbenennen, archivieren, löschen
- **Buckets:** frei benannte Spalten je Plan; anlegen, umbenennen, sortieren, löschen
- **Aufgaben:** Titel, Notizen (reiner Text), Fortschritt (nicht begonnen / in Arbeit /
  erledigt), Priorität (dringend / wichtig / mittel / niedrig), Start- und Fälligkeitsdatum,
  farbige Bezeichnungen je Plan, Checkliste
- **Ansicht Board:** Kanban mit Drag & Drop zwischen und innerhalb von Buckets;
  erledigte Aufgaben je Bucket einklappbar
- **Ansicht Liste:** Tabelle, sortierbar per Spaltenkopf
- **Filter und Suche:** Fälligkeit (überfällig, heute, diese Woche), Priorität,
  Bezeichnung, Fortschritt; Volltextsuche in Titel und Notizen
- **Datensicherung:** automatisch und per Knopf, Wiederherstellen
- **Dunkelmodus:** Hell / Dunkel / Wie Windows

### Später (nicht im MVP)
- Zeitplan-/Kalenderansicht, danach Anbindung an den Proton-Kalender (voraussichtlich ICS)
- Diagramme (Fortschritt je Bucket/Priorität)
- Dateianhänge
- Wiederkehrende Aufgaben
- Plan-übergreifende Ansicht „Meine Aufgaben“ → Entwurf siehe Abschnitt „Erweiterung: Meine Aufgaben (Plan 7)“

## Architektur

Gleicher Stack wie Ahnengrün (Stammbaum-Projekt), Code wird kopiert und angepasst, nicht als
gemeinsame Bibliothek ausgelagert.

- **Backend:** Python (uv-Projekt), FastAPI, SQLite über SQLAlchemy, Migrationen mit Alembic
- **Frontend:** Svelte 5 + TypeScript, Vite
- **Programmfenster:** pywebview mit Edge WebView2; Start per Desktop-Verknüpfung
  (`launcher.py`, `window.py`); alternativ Browserbetrieb für Entwicklung und Tests
- Oberfläche und Server sprechen ausschließlich per HTTP miteinander

```
backend/    Python-Paket: api/, services/, db/, window.py, launcher.py; migrations/; tests/
frontend/   Svelte-App: src/lib/ (Logik + *.test.ts), src/components/
seed/       erfundener Beispielplan für Tests
docs/       design.md, anleitung.md, plans/
data/       Daten des Nutzers – gitignored
```

Verworfene Alternativen: pywebview mit `js_api`-Brücke ohne HTTP-Server (kleinste
Angriffsfläche, aber kein Browserbetrieb, schlechter testbar, nichts wiederverwendbar);
Tauri/Electron (fremder Stack ohne Mehrwert).

## Datenmodell

Eine SQLite-Datei `data/aufgaben.db` für alle Pläne (plan-übergreifende Abfragen für
spätere Ansicht „Meine Aufgaben“ und Kalender bleiben trivial).

| Tabelle | Felder |
|---|---|
| `plan` | id, name, color, sort_order, archived, created_at, updated_at |
| `bucket` | id, plan_id, name, sort_order |
| `label` | id, plan_id, name, color (feste Palette) |
| `task` | id, uid (UUID), plan_id, bucket_id, title, notes, progress, priority, start_date, due_date, sort_order, completed_at, created_at, updated_at |
| `task_label` | task_id, label_id |
| `checklist_item` | id, task_id, text, done, sort_order |
| `app_setting` | key, value (JSON) – Hell/Dunkel, Filter je Plan u. ä. |

Entscheidungen:
- **Notizen als reiner Text** – kein HTML, damit grundsätzlich kein XSS.
- **`uid` (UUID) je Aufgabe** ab Start – stabile, global eindeutige ID für den späteren
  ICS-Austausch mit dem Kalender.
- **Datumsfelder ohne Uhrzeit** (wie Planner).
- **Wiederkehrende Aufgaben:** noch keine Spalte; später per Alembic-Migration.
- **Sortierung:** Ganzzahl je Bucket; beim Verschieben schreibt der Server die Reihenfolge
  des betroffenen Buckets neu.
- **Bucket löschen** löscht enthaltene Aufgaben (mit Rückfrage; Sicherung vorhanden).
- **Einstellungen serverseitig** (`app_setting`), nicht im `localStorage`: Das Fenster läuft
  auf einem zufälligen Port, der Ursprung – und damit `localStorage` – wechselt bei jedem
  Start (ergänzt 2026-12-05 bei der Planung).

## Oberfläche

```
┌──────────────┬──────────────────────────────────────────────────────────────┐
│ MeineAufgaben│  Haushalt ▾      [Board] [Liste]     🔍 Suche   Filter ▾  ⋯  │
│              ├──────────────────────────────────────────────────────────────┤
│ PLÄNE        │  Zu erledigen      In Arbeit         Warten auf      + Bucket│
│ ● Haushalt   │  + Aufgabe         + Aufgabe         + Aufgabe               │
│ ● Job        │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│ ● Garten     │  │▬▬ Steuer     │  │▬ Auto        │  │ Rückruf      │        │
│              │  │Steuererkl.   │  │Pickerl       │  │Versicherung  │        │
│ + Neuer Plan │  │! 📅 12.12. ☑2/5│ │◐ 📅 03.12.⚠ │  │📅 20.12.     │        │
│              │  └──────────────┘  └──────────────┘  └──────────────┘        │
│              │  ▸ Erledigt (4)    ▸ Erledigt (1)                            │
│ ⚙ Sicherungen│                                                              │
└──────────────┴──────────────────────────────────────────────────────────────┘
```

- **Seitenleiste:** Pläne mit Farbpunkt, „Neuer Plan“, Sicherungen; archivierte Pläne
  eingeklappt unten
- **Kopfzeile:** Planname mit Menü (umbenennen, Farbe, Bezeichnungen, archivieren, löschen),
  Umschalter Board/Liste, Suche, Filter
- **Karte:** Bezeichnungsbalken, Titel, Priorität, Fortschritt, Fälligkeit (rot bei
  überfällig), Checklistenstand; Kreissymbol hakt direkt ab
- **Aufgabendetails:** Seitenpanel rechts (Board bleibt sichtbar), speichert automatisch beim
  Verlassen eines Feldes
- **Liste:** Spalten Titel, Bucket, Fortschritt, Priorität, Start, Fällig, Bezeichnungen
- **Filter** werden je Plan gemerkt; deutlicher Hinweis „Filter aktiv“
- **Tastatur:** `N` neue Aufgabe, `Esc` Panel schließen, `/` Suche
- **Sprache:** Oberfläche deutsch (Texte zentral in `labels.de.ts`), Code englisch,
  Datumsformat `TT.MM.JJJJ`
- **Farben:** ausschließlich über CSS-Variablen; Plan- und Bezeichnungsfarben mit Varianten
  für hell und dunkel (Kontrast in beiden Modi prüfen)
- **Drag & Drop:** kleine gepflegte Bibliothek (Kandidat `svelte-dnd-action`) – wird vor
  der Installation vorgelegt

## Sicherheit

Nach `~/.claude/memory/domain/sicheres-programmieren.md`, Muster aus Ahnengrün:

- Server nur auf `127.0.0.1`, zufälliger Port
- **Sitzungsgeheimnis je Programmstart** (`secrets.token_urlsafe`); Anmelde-Token nur einmal
  einlösbar, danach getrennte Sitzungs-ID im Cookie; Vergleich mit `hmac.compare_digest`
- **Pflicht-Header** `X-MeineAufgaben` für ändernde Anfragen; **strikte Origin-Prüfung**
  (exakt der eigene Ursprung)
- **Content-Security-Policy** ab Start; kein `{@html}`
- Nur ORM/Platzhalter; Sortier-/Filterfelder aus fester Positivliste
- **Wiederherstellen aus Sicherung** = fremde DB-Datei: Trigger/Views ablehnen,
  `PRAGMA trusted_schema=OFF`, Schema prüfen, auf Kopie arbeiten
- Eingabegrenzen per Pydantic (Titellänge, Notizgröße, Anzahl Checklistenpunkte)
- `data/`, `*.db`, Geheimnisse in `.gitignore`; Dependabot und CI ab dem ersten Push
- Im MVP keine Importe/Anhänge → keine Fremddatei-Parser, kein Pfad-Traversal-Risiko;
  wird bei Kalender/Anhängen eigens betrachtet
- **Security-Scan vor dem ersten Release** ist fester Planschritt

## Daten und Betrieb

- SQLite im WAL-Modus; **Datensperre** (eine Instanz je Datenordner)
- **Automatische Sicherung** beim Start (höchstens einmal täglich) und vor jeder Migration;
  die letzten N werden aufbewahrt; manuell sichern und wiederherstellen per Knopf
- `MEINEAUFGABEN_DATA_DIR` schaltet auf einen anderen Datenordner (Tests nie auf Echtdaten)
- Startprotokoll unter `data/logs/`

## Fehlerbehandlung

- Verständliche deutsche Fehlermeldungen vom Server, Anzeige als Hinweisleiste
- **Optimistische Aktualisierung** bei Drag & Drop und Abhaken; bei Fehler Rücksprung und
  Meldung
- **Aufgabe löschen** mit einige Sekunden sichtbarem „Rückgängig“; Bucket/Plan löschen mit
  Rückfrage

## Tests und Qualität

- Testgetrieben: erst fehlschlagender Test, dann Code
- Backend: pytest; Frontend-Logik: vitest; `svelte-check`; ruff (kein prettier)
- Oberflächenprüfung im Browserbetrieb mit dem Beispielplan im Testordner
- CI auf GitHub (Windows) bei jedem Push
- Benutzeranleitung `docs/anleitung.md` wächst mit

## Erweiterung: Meine Aufgaben (Plan 7)

Stand: 2026-12-07 · abgestimmt im Brainstorming

**Zweck:** Tagesblick „Was steht an?“ über alle Pläne. Ohne Zuweisung heißt „meine“: alle
offenen Aufgaben aller **nicht archivierten** Pläne. Erledigte erscheinen nicht.

### Oberfläche und Verhalten

- **Einstieg:** Eintrag „Meine Aufgaben“ ganz oben in der Seitenleiste (über „PLÄNE“),
  hervorgehoben wie ein offener Plan; Fenstertitel „Meine Aufgaben – MeineAufgaben“. Die zuletzt
  offene Ansicht (Plan oder Meine Aufgaben) wird serverseitig gemerkt und beim Start wieder geöffnet.
- **Kopfzeile:** Titel und Suche (wie im Plan, Taste `/`). Kein Board/Liste-Umschalter, kein
  Filtermenü – die Gruppen ersetzen den Fälligkeitsfilter; weitere Filter erst bei Bedarf.
- **Gruppen** (leere ausgeblendet): Überfällig (vor heute) · Heute · Diese Woche (nach heute bis
  Sonntag, wie Filter „Diese Woche“) · Später · Ohne Datum (standardmäßig eingeklappt, mit Anzahl).
  Nichts offen → Hinweis „Keine offenen Aufgaben“.
- **Zeile:** Abhak-Kreis, Titel, Farbpunkt + Planname, Priorität (nur dringend/wichtig),
  Fälligkeit (rot bei überfällig), Checklistenstand. Sortierung in der Gruppe: Fälligkeit,
  Priorität, Titel.
- **Abhaken:** Aufgabe bleibt durchgestrichen stehen, bis man die Ansicht verlässt; erneuter
  Klick nimmt es zurück (Ersatz für ein Rückgängig, das es beim Abhaken nicht gibt).
- **Details:** Klick öffnet das bekannte Seitenpanel; Bucket-Wechsel nur im eigenen Plan.
  Eine Aufgabe mit offenem Panel wechselt ihre Gruppe erst nach dem Schließen. Löschen mit
  Rückgängig wie gewohnt.
- **Tastatur:** `/` Suche, `Esc` Panel schließen; `N` ohne Wirkung (neu nur im Plan).

### Architektur und Datenfluss

- **Backend:** `services/tasks.list_open_tasks(session)` (Join auf `plan`, nicht archiviert,
  `progress != erledigt`, Bezeichnungen und Checkliste mitgeladen); `GET /api/my-tasks` liefert
  `TaskOut` (kein neues Schema – Planname/-farbe ordnet das Frontend über die geladene Planliste zu).
  Neue Einstellung `current_view` ∈ {`plan`, `my_tasks`} (Pydantic-`Literal`) über
  `GET/PUT /api/settings/current-view`; `current_plan_id` bleibt, Rückweg öffnet den letzten Plan.
- **Frontend:** `lib/myTasks.ts` (rein, vitest: `groupByDue(tasks, today)` mit `dueState` und
  `weekRange`, Sortierung, „abgehakt bleibt stehen“ über `keep`); `lib/api/myTasks.ts`;
  `components/MyTasks.svelte` (eigener Zustand: Aufgaben, offene Aufgabe, `keep`, je Plan
  zwischengespeicherte `PlanDetail` für das Panel über `GET /api/plans/{id}`);
  `components/MyTaskRow.svelte`. `TaskPanel` bleibt unverändert. `App.svelte` bekommt nur den
  Modus Plan/Meine Aufgaben.
- **Aufräumen:** Löschen mit Rückgängig (`DelayedAction`, `UndoBar`, `flushOnLeave`) wird aus
  `App.svelte` in einen gemeinsamen Baustein gezogen. Es gibt weiterhin **eine** wartende Löschung
  im Programm; sie wird beim Ansichtswechsel und beim Schließen ausgeführt.

### Fehlerbehandlung

- Hinweisleiste wie bisher; Abhaken optimistisch mit Rücksprung bei Fehler.
- Aufgabe/Plan inzwischen weg (z. B. nach Wiederherstellen) → 404 beim Öffnen: Hinweis, Panel zu,
  Liste neu laden.
- `current_view = my_tasks` funktioniert auch ohne Pläne.

### Sicherheit

- Nur ein lesender GET ohne Parameter und eine Einstellung – beide hinter Sitzungs-, Origin- und
  Header-Prüfung (Test). `current_view` nur aus Positivliste (sonst 422), nur ORM.
- Titel, Notizen, Plannamen nur als Text, kein `{@html}`, CSP unverändert.
- Keine Fremddateien, Importe oder Shell-Aufrufe.
- Abfrage ohne Obergrenze: für eine Person unkritisch, Antwortzeit per Lasttest (5.000 Aufgaben).

### Tests

- pytest: `list_open_tasks` (ohne erledigte/archivierte, mit Bezeichnungen/Checkliste),
  Endpunkt mit Schutzprüfungen, `current_view` (speichern/lesen, 422), Lasttest.
- vitest: `groupByDue` (Sonntag/Montag, Monats-/Jahreswechsel, ohne Datum), Sortierung,
  „abgehakt bleibt stehen“, Lösch-Baustein (eine wartende Löschung, Flush bei Wechsel/Verlassen).
- svelte-check, ruff, build; Browserabnahme im Testordner (zwei Pläne, einer archiviert,
  hell/dunkel); Kurztest im Programmfenster: in „Meine Aufgaben“ löschen, sofort schließen →
  bleibt gelöscht.
- Doku: `anleitung.md`, ROADMAP (Plan 7), CHANGELOG „Unreleased“ (später 1.1.0).
