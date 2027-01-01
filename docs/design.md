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
- Kalenderansicht → Entwurf siehe Abschnitt „Erweiterung: Kalender (Plan 10)“
- Infobereich und tägliche Erinnerung → Entwurf siehe Abschnitt „Erweiterung: Infobereich und Erinnerungen (Plan 11)“
- Wiederkehrende Aufgaben → Entwurf siehe Abschnitt „Erweiterung: Wiederkehrende Aufgaben (Plan 8)“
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
- **Erledigte Aufgaben eines Plans löschen** (Planmenü, `DELETE /api/plans/{id}/completed-tasks`)
  mit Rückfrage samt Anzahl; gilt für den ganzen Plan, auch bei aktivem Filter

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

## Erweiterung: Wiederkehrende Aufgaben (Plan 8)

Stand: 2026-12-08 · abgestimmt im Brainstorming

**Zweck:** Routinen (Haushalt, Termine, Wartung) nicht jedes Mal neu anlegen. Vorbild Planner:
Beim Abhaken entsteht eine neue Aufgabe mit dem nächsten Termin; die erledigte bleibt als Verlauf.

### Oberfläche und Verhalten

- **Einstellen:** Im Seitenpanel unter „Fälligkeit“ das Feld „Wiederholen“: Nie · Täglich ·
  An Werktagen · Wöchentlich · Alle 2 Wochen · Monatlich · Jährlich · Benutzerdefiniert …
  Benutzerdefiniert: „Alle [N] [Tage | Wochen | Monate | Jahre]“ (N 1–99), bei Wochen zusätzlich
  Wochentage Mo–So (Mehrfachwahl). Optional „Endet am“ (leer = ohne Ende). Zusammenfassung in
  Worten, z. B. „Wiederholt sich alle 2 Wochen am Mo und Do, bis 31.03.2027“.
- **Feste Auswahlen folgen der Fälligkeit:** Wochentag bzw. Monatstag kommen aus dem
  Fälligkeitsdatum; wird es verlegt, wandert der Rhythmus mit. Nur Benutzerdefiniert mit
  Wochentagen hat feste Tage.
- **Fälligkeit:** Wiederholung ohne Fälligkeit setzt die Fälligkeit auf heute. Fälligkeit
  löschen entfernt die Wiederholung (kurze Meldung).
- **Erkennen:** Symbol ↻ neben dem Datum auf Karte, in der Liste und in der Übersicht;
  Tooltip mit der Regel in Worten, für Bildschirmleser „wiederholt sich“.
- **Abhaken:** Die Aufgabe wird erledigt; oben im selben Bucket entsteht eine neue mit dem
  nächsten Termin. Übernommen werden Titel, Notizen, Bucket, Priorität, Bezeichnungen,
  Checkliste (ohne Haken) und Regel; Fortschritt „Nicht begonnen“; ein Beginndatum rückt um
  denselben Abstand mit. Meldung „Nächste Aufgabe am Mo, 15.12. angelegt“. In der Übersicht
  bleibt die abgehakte durchgestrichen stehen, die neue erscheint sofort in ihrer Gruppe.
- **Nächster Termin:** im Rhythmus ab der bisherigen Fälligkeit, verpasste Termine werden
  übersprungen (frühestens heute). Beispiel: wöchentlich, fällig Mo 1.12., erledigt Mi 10.12. →
  Mo 15.12. „Monatlich am 31.“ fällt in kurzen Monaten auf den letzten Tag und kehrt danach zum
  31. zurück; 29.2. wird in Nicht-Schaltjahren zum 28.2.
- **Serienende:** Liegt der nächste Termin nach „Endet am“, entsteht keine neue Aufgabe; Meldung
  „Letzte Aufgabe der Serie erledigt“.
- **Zurücknehmen:** Ist die neue Aufgabe noch unangefasst (keine Änderung, auch nicht an
  Checkliste oder Position), verschwindet sie wieder. Sonst bleibt sie, und die zurückgenommene
  Aufgabe verliert ihre Regel (keine doppelte Serie).
- **Ändern/Löschen:** Die Regel gehört der jeweils offenen Aufgabe und wirkt nur nach vorne.
  Erledigte bleiben unverändert. Offene Aufgabe löschen beendet die Serie.
- **Nicht im Umfang:** Regeln wie „erster Montag im Monat“, Ende nach Anzahl, Vorschau
  künftiger Termine, Liste aller Aufgaben einer Serie.

### Datenmodell

Neue Spalten an `task` (Alembic-Migration, die erste nach dem Grundschema; die automatische
Sicherung vor Migrationen läuft vorher):

| Spalte | Bedeutung |
|---|---|
| `recur_unit` | `day` / `week` / `month` / `year`, NULL = keine Wiederholung |
| `recur_interval` | alle N, 1–99 (CHECK) |
| `recur_weekdays` | Bitmaske Mo=1 … So=64, nur bei `week`; NULL = Wochentag der Fälligkeit (CHECK 1–127) |
| `recur_month_day` | gemerkter Monatstag 1–31 (CHECK); gesetzt, wenn Fälligkeit oder Regel gesetzt wird |
| `recur_until` | optionales Enddatum |
| `previous_task_id` | Vorgängerin der automatisch angelegten Aufgabe, FK `ON DELETE SET NULL` |
| `untouched` | neue Aufgabe noch unangefasst; jede Änderung (auch Checkliste, Verschieben) setzt false |

Auswahlen: Täglich = day/1 · An Werktagen = week/1/Mo–Fr · Wöchentlich = week/1 · Alle 2 Wochen =
week/2 · Monatlich = month/1 · Jährlich = year/1 · sonst Benutzerdefiniert (erkennt das Frontend).
API: `recurrence: {unit, interval, weekdays: [0..6], until} | null` in `TaskUpdate`/`TaskOut`;
`recur_month_day` führt nur das Backend.

### Architektur und Datenfluss

- **`domain/recurrence.py`** (rein, ohne DB): `next_due(rule, due, month_day, today)` → erster
  Termin im Rhythmus, der nach `due` und ≥ `today` liegt, oder `None` nach `until`. Tage/Wochen
  per Arithmetik; Wochen mit Tagen: jede N-te Woche ab der (Montags-)Woche der Fälligkeit;
  Monate/Jahre: + k·N Monate am gemerkten Tag, gekappt aufs Monatsende. Weit verpasste Termine:
  direkter Sprung in die Nähe von heute, feste Schrittobergrenze; Datumsgrenzen (Jahr 9999)
  führen zu `None` statt Absturz.
- **`services/tasks.update_task`:** Fälligkeits-Regeln (Regel ohne Fälligkeit → heute;
  Fälligkeit gelöscht → Regel weg; Fälligkeit/Regel gesetzt → Monatstag merken). Beim Wechsel auf
  „Erledigt“ mit Regel und ohne vorhandene Nachfolgerin: Nachfolgerin anlegen (oben im Bucket,
  Kopie wie oben, `previous_task_id`, `untouched = true`). Beim Zurücknehmen: unangefasste
  Nachfolgerin löschen, sonst Regel der zurückgenommenen entfernen. Alles in einer Transaktion.
  Plan-Obergrenze erreicht → nur erledigen, Hinweis in der Antwort.
- **`untouched` zurücksetzen** in `update_task`, Checklisten-Service und `order_bucket`.
- **API:** keine neuen Endpunkte. `PATCH /api/tasks/{id}` antwortet mit `TaskUpdateOut` =
  `TaskOut` + `next_task: TaskOut | null`, `removed_task_id: int | null`, `series_ended: bool`,
  `next_task_skipped: bool` (Obergrenze).
- **Frontend:** `lib/recurrence.ts` (rein: Auswahl erkennen, Zusammenfassung, Werte für die
  API bauen); `components/RecurrenceField.svelte` im `TaskPanel`; ↻ in `TaskCard`, Liste und
  `MyTaskRow`; Board, Liste und Übersicht übernehmen `next_task`/`removed_task_id` ohne Neuladen
  und zeigen die Meldung.

### Fehlerbehandlung

- Ungültige Regel (N außerhalb 1–99, Wochentage bei anderen Einheiten, doppelte/leere Wochentage,
  Ende vor Fälligkeit) → 422 mit deutscher Meldung, nichts geändert.
- Obergrenze je Plan → erledigt ohne Nachfolgerin, Meldung.
- Abhaken optimistisch wie bisher; bei Fehler Rücksprung und Hinweis.

### Sicherheit

- Kein neuer Eingabeweg: bestehende Sitzungs-, Header- und Origin-Prüfung gelten.
- Alle Felder mit Grenzen (Pydantic) **und** CHECK-Regeln in der DB. Beim Wiederherstellen werden
  Zeilen einer fremden Sicherung in die frisch migrierte DB kopiert → unsinnige Regelwerte
  scheitern an den CHECKs, falsche `previous_task_id` an `foreign_key_check`.
- Rechenlogik ohne Endlosschleife (Sprung + Obergrenze), robust gegen Extremdaten.
- Regeltext nur als Text, kein `{@html}`.
- Nach der Umsetzung `/security-review` über die Änderungen anbieten (Start nach Bestätigung).

### Tests

- pytest: `next_due` tabellarisch (Monatsende, Schaltjahr, Wochentage mit N=2, verpasste Termine,
  Ende, Jahr 9999); Service (Abhaken legt Kopie an, Zurücknehmen entfernt/behält, Löschen,
  Obergrenze, Fälligkeits-Regeln, `untouched`); API-Validierung (422); Migration mit Daten;
  Wiederherstellen einer 1.1-Sicherung; Sicherung mit ungültigen Regelwerten abgelehnt.
- vitest: `recurrence.ts` (Auswahl erkennen, Zusammenfassung), `RecurrenceField`, Übernahme der
  PATCH-Antwort.
- svelte-check, ruff, build; Browserabnahme im Testordner (hell/dunkel); Kurztest im
  Programmfenster durch den Nutzer.
- Doku: `anleitung.md`, ROADMAP (Plan 8), CHANGELOG „Unreleased“ (später 1.2.0).

## Erweiterung: Links (Plan 9)

Freigegeben am 2026-12-19, Einzelheiten in [plans/2026-12-19-plan9-links.md](plans/2026-12-19-plan9-links.md).

- Tabelle `task_link` (id, task_id, name, target, sort_order), höchstens 20 je Aufgabe; leerer
  Name = Anzeige aus dem Ziel. Nur Verweise, keine Dateikopien.
- `domain/links.py` prüft das Ziel (Positivliste, ohne Festplattenzugriff), `services/links.py`
  prüft Ordner/Datei und öffnet mit `os.startfile`, jeweils nach erneuter Prüfung.
- Die Oberfläche setzt das Ziel nie in ein `href`, sondern ruft `POST /api/links/{id}/open`.
- Mails in Proton: gespeichert bleibt die Webadresse. Beim Öffnen wird daraus
  `proton-inbox://open_mail?labelID=5&elementID=…`, wenn die App installiert ist, sonst öffnet der
  Browser. Der Aufruf ist nicht dokumentiert (abgelesen aus Proton Mail 1.16.1) und kann sich
  ändern.

## Erweiterung: Kalender (Plan 10)

Stand: 2026-12-20 · abgestimmt im Brainstorming

**Zweck:** Sehen, wann was ansteht, und Termine durch Ziehen verlegen – über alle aktiven Pläne.

### Oberfläche und Verhalten

- **Einstieg:** „Kalender“ in der Seitenleiste unter „Übersicht“. Die zuletzt offene Ansicht wird
  gemerkt; Fenstertitel wie bei der Übersicht.
- **Kopfzeile:** Zurück / Heute / Weiter, Zeitraum, Umschalter Monat/Woche, Menü „Pläne“, Suche.
- **Inhalt:** offene Aufgaben aller aktiven Pläne mit Planfarbe, genau einmal: am Fälligkeitstag,
  sonst am Beginntag. Aufgaben ohne beide Daten stehen nur in der Übersicht.
- **Monat:** Wochen von Montag bis Sonntag, Heute hervorgehoben, Tage der Nachbarmonate blasser.
  Volle Tage zeigen „+3 mehr“; ein Klick öffnet die Woche. **Woche:** sieben Tage, alle Aufgaben
  ungekürzt, kein Stundenraster (Aufgaben haben keine Uhrzeit).
- **Pläne ausblenden:** im Menü „Pläne“; gemerkt wie Monat/Woche. Der gezeigte Zeitraum wird nicht
  gemerkt, der Kalender öffnet bei heute.
- **Ziehen** (Maus und Tastatur): ändert die Fälligkeit; ein Beginndatum rückt um denselben Abstand
  mit. Bei reinem Beginndatum ändert sich der Beginn.
- **Abhaken, Details, Löschen, Suche:** wie in der Übersicht; Abgehaktes bleibt durchgestrichen
  stehen, bis man die Ansicht verlässt.
- **Wiederkehrende Aufgaben:** nur der aktuelle Termin, keine Vorschau.
- **Nicht im Umfang:** Aufgabe am Tag anlegen, undatierte Aufgaben einplanen, erledigte
  einblenden, Balken von Beginn bis Fälligkeit, Proton-Kalender/ICS.

### Architektur

- **Backend:** Aufgaben über `GET /api/my-tasks`. Neu: `current_view` kennt `calendar`; Einstellung
  `calendar_view` (`mode`, `hidden_plan_ids`) über `GET/PUT /api/settings/calendar-view`.
  Keine Migration.
- **Frontend:** `lib/calendar.ts` (reine Datumslogik), eigenes Raster ohne Kalenderbibliothek,
  Ziehen mit `svelte-dnd-action`. Die gemeinsame Logik von Übersicht und Kalender wandert aus
  `MyTasks.svelte` in einen Baustein.

### Fehlerbehandlung und Sicherheit

- Verschieben optimistisch; lehnt der Server ab, springt die Aufgabe zurück und ein Hinweis erscheint.
- Kein neuer Eingabeweg außer der Einstellung: Positivliste für `mode`, begrenzte Anzahl Plan-IDs,
  hinter Sitzungs-, Header- und Origin-Prüfung. Texte nur als Text, kein `{@html}`.
- Security-Scan der Änderungen vor dem Release (Start nach Bestätigung).

### Tests

- vitest: Raster (Monats-/Jahreswechsel, Schaltjahr, Zeitumstellung), Verteilung auf Tage,
  Verschieben mit Beginn. pytest: Einstellung (speichern, lesen, 422, Schutz), Verschieben mit
  Wiederholung. Browserabnahme im Testordner (hell/dunkel), Fenstertest durch den Nutzer.

## Erweiterung: Infobereich und Erinnerungen (Plan 11)

Stand: 2026-12-21 · abgestimmt im Brainstorming

**Zweck:** An fällige Aufgaben erinnert werden, auch wenn das Fenster nicht offen ist.

### Oberfläche und Verhalten

- **Einstellungen** im Dialog **Start und Erinnerung** (Knopf in der Fußzeile neben „Sicherungen“;
  ein Menü eignet sich schlecht für eine Uhrzeit-Eingabe): **Mit Windows starten** (Standard aus;
  trägt die App in den Windows-Autostart ein bzw. aus) und **Tägliche Erinnerung um [HH:MM]**
  (Standard an, 08:00).
- **Infobereich:** Solange die App läuft, steht ihr Symbol neben der Uhr. Tooltip mit Stand,
  z. B. „Meine Aufgaben – heute 3 fällig, 1 überfällig“. Klick öffnet das Fenster, Rechtsklick
  zeigt **Öffnen** und **Beenden**.
- **X am Fenster blendet aus**, statt zu beenden; beim ersten Mal ein Hinweis „Meine Aufgaben
  läuft im Infobereich weiter“. Beendet wird nur über **Beenden** im Symbolmenü.
- **Autostart** startet ohne Fenster und ohne Ladeanzeige, nur mit Symbol. Doppelklick auf die
  Desktop-Verknüpfung zeigt das (auch ausgeblendete) Fenster sofort.
- **Tägliche Erinnerung:** ab der eingestellten Uhrzeit einmal am Tag eine
  Windows-Benachrichtigung „Heute fällig: 3 · Überfällig: 1“ mit bis zu drei Titeln. Gezählt
  werden offene Aufgaben aktiver Pläne. Ist nichts fällig, kommt keine Meldung. Klick öffnet das
  Fenster mit der Übersicht. War der PC zur Uhrzeit aus, kommt die Meldung beim nächsten Start.
- **Nicht im Umfang:** Erinnerung je Aufgabe, Uhrzeiten an Aufgaben, Schlummern, Ton-Einstellungen.

### Architektur

- **Keine neuen Pakete.** Symbol und Meldung über `Shell_NotifyIconW` per `ctypes`; Windows 10/11
  zeigt die Sprechblase als Benachrichtigung, ein Klick kommt als `NIN_BALLOONUSERCLICK`.
- `tray.py`: Symbol, Menü, Meldung, Klicks; eigener Thread mit Nachrichtenschleife und
  verborgenem Nachrichtenfenster.
- `autostart.py`: Wert `MeineAufgaben` unter `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`
  lesen/setzen/löschen über `winreg`. Befehl: `"<uvw.exe>" run --project "<backend>"
  meineaufgaben-start --hintergrund`. Der Zustand wird nicht gespeichert, sondern jedes Mal aus
  der Registry gelesen.
- `services/reminder.py`: reine Logik (fällig? Zählung, Text). Ein Thread prüft jede Minute;
  ist die Erinnerung fällig, wird ihr Zeitpunkt (heute, eingestellte Uhrzeit) in
  `reminder_last_date` gemerkt und ggf. gemeldet. Fällig ist sie, sobald die Uhrzeit erreicht
  und der gemerkte Zeitpunkt älter ist – wer die Uhrzeit auf später stellt, wird am selben Tag
  noch einmal erinnert (Handtest: nur der Tag gemerkt, neue Uhrzeit wurde ignoriert).
- `window.py`: `--hintergrund` erzeugt das Fenster verborgen; `closing` blendet aus, außer beim
  Beenden (dann wie bisher Lage merken und Löschfrist abwarten). `bring_process_to_front` findet
  auch verborgene Fenster und zeigt sie. Der Klick auf die Meldung ruft im Frontend den Wechsel
  zur Übersicht auf.
- **Einstellungen** in `app_setting`: `reminder` (`enabled`, `time`), `reminder_last_date`,
  `hide_hint_shown`. API: `GET/PUT /api/settings/reminder`, `GET/PUT /api/settings/autostart`.
  Keine Migration.

### Fehlerbehandlung und Sicherheit

- Fehler beim Setzen des Autostarts kommen als verständliche Meldung zurück; der Schalter zeigt
  danach den echten Stand.
- Lässt sich das Symbol nicht anlegen (z. B. außerhalb von Windows), läuft die App wie bisher:
  X beendet dann.
- Registry-Wert nur aus festen Pfaden, keine Eingaben aus der Oberfläche, keine Shell.
- Neue Endpunkte hinter Sitzungs-, Header- und Origin-Prüfung; Uhrzeit streng `HH:MM`.
- Meldungstext nur als reiner Text, auf die Windows-Grenzen gekürzt (Titel 63, Text 255 Zeichen).
- Security-Scan der Änderungen vor dem Release (Start nach Bestätigung).

### Tests

- pytest: Fälligkeit der Erinnerung (vor/nach Uhrzeit, schon gemeldet, Tageswechsel), Zählung
  und Text (Kürzen, archivierte Pläne, erledigte Aufgaben), Registry-Befehl, Einstellungs-API
  (speichern, lesen, 422, Schutz), Fensterhaken mit Ersatzobjekten.
- vitest/Browser: Dialog „Start und Erinnerung“ hell/dunkel.
- Handtest durch den Nutzer: Autostart nach Anmeldung, Meldung und Klick, X, Beenden,
  Doppelklick bei ausgeblendetem Fenster.

### Umsetzung: Abweichungen vom Entwurf

- Einstellungen in einem eigenen Dialog statt im Darstellungsmenü (Uhrzeit-Eingabe).
- Fälligkeit über den gemerkten Zeitpunkt statt nur den Tag (siehe Architektur); im Handtest
  wurde eine später gestellte Uhrzeit sonst übergangen.
- Ein zweiter Start schickt zuerst eine Nachricht an das verborgene Symbolfenster
  (`MeineAufgaben.Infobereich`); erst ohne Antwort greift das bisherige Nach-vorne-Holen.
- Herunterfahren: Der Fenster-Subclass beantwortet `WM_QUERYENDSESSION` selbst mit „ja“, bevor
  WinForms das Schließen sieht. Erst bei `WM_ENDSESSION` (es ist sicher so weit) merkt sich das
  Programm die Lage und schickt wartendes Löschen ab (≤ 3 s). Lehnt ein anderes Programm ab, läuft
  alles unverändert weiter. (Korrigiert 2026-12-30: Vorher brach die Löschfrist das erste
  Schließen ab, und Windows wertete das als Ablehnung.)
- Beim Start im Hintergrund wird das (unsichtbare) Fenster nicht nach vorne geholt, damit es
  nach der Anmeldung anderen Programmen nicht den Fokus nimmt.
- Handtest 2026-12-21 bestanden: Autostart, Benachrichtigung und Klick, X mit Hinweis,
  Beenden, Doppelklick, Herunterfahren, Neustart des Explorers.

## Erweiterung: Schnellerfassung (Plan 12)

Stand: 2026-12-22 · abgestimmt im Brainstorming

**Zweck:** Eine Aufgabe dort anlegen, wo man gerade schaut – in der Übersicht oder am Kalendertag –,
ohne erst in den Plan zu wechseln.

### Oberfläche und Verhalten

- **Übersicht:** feste Eingabezeile über den Gruppen:
  `+ Neue Aufgabe…` · Planwahl `● Haushalt ▾` · Datumsfeld (leer) mit Knöpfen **Heute** und
  **Morgen**. Enter legt an; der Titel leert sich, Plan und Datum bleiben für die nächste stehen.
  Esc leert die Zeile. Taste `N` springt in die Zeile (bisher ohne Wirkung).
- Die neue Aufgabe erscheint in ihrer Gruppe und leuchtet kurz auf; landet sie in „Ohne Datum“,
  klappt die Gruppe auf. Passt sie nicht zur laufenden Suche, bleibt sie trotzdem sichtbar, bis
  man die Ansicht verlässt (wie Abgehaktes).
- **Kalender:** an jedem Tag ein „+“ neben der Tageszahl, sichtbar beim Überfahren und bei
  Tastaturfokus. Klick öffnet am Tag ein kleines Aufklappfeld mit Titel und Planwahl; Fälligkeit
  ist dieser Tag. Enter legt an und lässt das Feld für die nächste offen; Esc oder Klick daneben
  schließt. `N` öffnet das Feld am heutigen Tag (springt nötigenfalls zu heute).
- **Planwahl:** nur aktive Pläne, im Kalender nur eingeblendete (sonst wäre die neue Aufgabe
  sofort unsichtbar). Vorausgewählt ist der Plan, in den zuletzt schnell erfasst wurde; ist er
  archiviert, gelöscht oder ausgeblendet, der zuletzt geöffnete Plan, sonst der erste aktive.
  Ohne aktiven (bzw. eingeblendeten) Plan: Zeile gesperrt mit Hinweis „Zuerst einen Plan
  anlegen“, im Kalender kein „+“.
- **Ziel im Plan:** immer ganz oben im ersten Bucket (wie Taste `N` im Board). Hat der Plan keinen
  Bucket mehr, wird „Zu erledigen“ angelegt.
- **Nicht im Umfang:** Bucket, Priorität, Bezeichnungen oder Wiederholung beim Erfassen; Datum aus
  dem Titel lesen („morgen …“); Anlegen durch Ziehen im Kalender; globale Schnellerfassung über
  den Infobereich.

### Architektur

- **Backend:** `services/tasks.create_task_in_plan(session, plan_id, data)` – Plan prüfen
  (unbekannt → 404, archiviert → `DomainError("plan_archived")` = 422), Aufgabengrenze wie
  `create_task`, erster Bucket nach `sort_order` bzw. neuer Bucket „Zu erledigen“, Aufgabe ganz
  oben mit `due_date`, Plan als `quick_add_plan_id` merken – alles in einem Commit.
  Endpunkt `POST /api/plans/{plan_id}/tasks` mit `QuickTaskCreate` (`title: Title`,
  `due_date: date | None = None`), Antwort `TaskOut` (201).
- **Einstellung** `quick_add_plan_id` in `app_setting` (nur beim Anlegen geschrieben).
  `GET /api/settings/quick-add-plan` liefert `{plan_id}` – schon aufgelöst: gemerkter Plan, falls
  vorhanden und aktiv, sonst `current_plan_id` (falls aktiv), sonst erster aktiver Plan nach
  `sort_order`, sonst `null`. Kein PUT. Keine Migration.
- **Frontend:**
  - `lib/quickAdd.ts` (rein, vitest): `pickPlan(candidates, preferred)` – Vorauswahl unter den
    angebotenen Plänen (im Kalender ohne ausgeblendete).
  - `lib/api/tasks.ts`: `createTaskInPlan(planId, title, dueDate)`; `lib/api/settings.ts`:
    `getQuickAddPlan()`.
  - `OpenTasks.create(planId, title, due)`: anlegen, in `tasks` einfügen, ID in `added` merken
    (Suche ignoriert sie, kurzes Aufleuchten über `fresh`), gemerkte Vorauswahl auf den Plan setzen.
  - `components/PlanSelect.svelte` (Auswahl mit Farbpunkt), `components/QuickAdd.svelte`
    (Zeile der Übersicht), `components/CalendarQuickAdd.svelte` (Aufklappfeld am Tag).
  - `MyTasks.svelte`: Zeile einbauen, `<details>` von „Ohne Datum“ gesteuert öffnen.
    `CalendarDay.svelte`: „+“ und Aufklappfeld. `App.svelte`: Taste `N` an Übersicht und Kalender
    weiterreichen.

### Fehlerbehandlung

- Fehler (Grenze erreicht, Plan archiviert, Server weg) erscheinen in der Hinweisleiste; der Titel
  bleibt im Feld, damit nichts verloren geht.
- 404 (Plan inzwischen gelöscht, z. B. nach Wiederherstellen): Hinweis, Planliste neu laden,
  Vorauswahl neu bestimmen.
- Leerer Titel: Enter tut nichts (wie im Board).

### Sicherheit

Nach `~/.claude/memory/domain/sicheres-programmieren.md`:

- **Lokale API:** Der neue POST-Endpunkt und der GET der Einstellung liegen hinter Sitzungs-,
  Header- (`X-MeineAufgaben: 1`) und Origin-Prüfung – je ein Test ohne Header/mit fremdem Origin.
- **Eingaben:** `plan_id` als `int` im Pfad, `title` über den vorhandenen Typ `Title`
  (Länge begrenzt, getrimmt), `due_date` strenges `date` (sonst 422), unbekannte Felder abgelehnt
  (`Input`-Basis). Keine Regex, kein Parser für Fremdeingaben.
- **SQL:** nur ORM; Einstellungsschlüssel fest in `KNOWN_KEYS`.
- **Gemerkter Wert:** `quick_add_plan_id` wird beim Lesen geprüft (nur echtes `int`, kein `bool`;
  Plan muss existieren und aktiv sein) – ein kaputter oder veralteter Wert führt nur zum Rückfall.
- **Ressourcen:** Aufgabengrenze je Plan (`MAX_TASKS`) gilt auch hier; ein Bucket wird nur
  angelegt, wenn keiner da ist.
- **XSS:** Titel und Plannamen nur als Text, kein `{@html}`, CSP unverändert.
- Keine Dateien, Shell-Aufrufe, Importe oder neuen Pakete.
- Security-Scan der Änderungen vor dem Release (Start nach Bestätigung).

### Tests

- pytest: Anlegen mit/ohne Datum (oben im ersten Bucket), Plan ohne Bucket, archivierter Plan
  (422), unbekannter Plan (404), Aufgabengrenze, 422 bei leerem/zu langem Titel, falschem Datum
  und unbekanntem Feld, Schutzprüfungen; Vorauswahl (gemerkt, archiviert, gelöscht, kaputter
  Wert, Rückfall auf aktuellen/ersten Plan, keine Pläne).
- vitest: `pickPlan`; `OpenTasks.create` (eingefügt, trotz Suche sichtbar, Fehler lässt Liste
  unverändert).
- svelte-check, ruff, build; Browserabnahme im Testordner (Übersicht und Kalender, Monat/Woche,
  Tastatur, hell/dunkel); Handtest im Programmfenster durch den Nutzer.
- Doku: `anleitung.md`, ROADMAP (Plan 12), CHANGELOG „Unreleased“.

### Umsetzung: Ergänzungen zum Entwurf

- **Titel:** leert sich sofort beim Enter, nicht erst nach der Antwort – sonst ging schon
  weitergetippter Text verloren. Bei einem Fehler kommt er zurück (`restoredTitle`).
- **Datum:** Heute und Morgen sind Umschalter. Ein halb getipptes Datum wird gemeldet, statt die
  Aufgabe still ohne Datum anzulegen.
- **Aufklappfeld:** liegt neben dem Tag, damit die neue Aufgabe zu sehen ist; in der letzten Zeile
  nach oben, rechts nach links. Es schließt auch, wenn der Fokus es mit Tab verlässt.
- **Voller Monatstag:** Die neue Aufgabe wird angeheftet und verschwindet nicht hinter „+n mehr“.
  In der Übersicht wird sie in den Blick gescrollt.
- **Neu laden von Plänen und Vorauswahl:** bei 404 und auch bei `plan_archived`.
- **Vorauswahl:** wird beim Löschen des Plans vergessen, damit eine neu vergebene ID nicht den
  falschen Plan vorauswählt.

## Erweiterung: Verschieben und Kopieren (Plan 13)

Stand: 2026-12-22 · abgestimmt im Brainstorming

**Zweck:** Eine Aufgabe in einen anderen Plan verschieben oder als Kopie anlegen, ohne sie neu zu
erfassen.

### Oberfläche und Verhalten

- **Einstieg:** Knopf **Verschieben / Kopieren …** in der Fußzeile des Seitenpanels neben „Aufgabe
  löschen“, also gleich in Board, Liste, Übersicht und Kalender.
- **Dialog:** Zielplan (nur aktive) und Bucket (vorgewählt der erste), dazu **Abbrechen**,
  **Kopieren** und **Verschieben**. Vorgeschlagen wird der zuletzt gewählte Zielplan, solange das
  Programm läuft, sonst der erste andere aktive Plan.
- **Eigener Plan:** Kopieren geht, Verschieben ist gesperrt mit Hinweis auf das Feld „Bucket“.
- **Ziel:** ganz oben im gewählten Bucket. Hat der Plan keinen, wird „Zu erledigen“ angelegt.
- **Danach** bleibt man, wo man ist. Ein Hinweis („Nach „Garten“ verschoben.“) mit **Anzeigen**
  bleibt 8 Sekunden stehen; der Knopf öffnet den Zielplan mit der Aufgabe. Nach dem Verschieben
  schließt sich das Panel, nach dem Kopieren bleibt das Original offen.

| | Verschieben | Kopieren |
|---|---|---|
| Titel, Notizen, Priorität, Links, Beginn, Fälligkeit, Wiederholung | bleibt | wird übernommen |
| Fortschritt, Checkliste | bleibt | „Nicht begonnen“, alle Einträge offen |
| Bezeichnungen | gleichnamige des Zielplans, fehlende werden angelegt | ebenso; im eigenen Plan dieselben |
| Serie | läuft im Zielplan weiter | zweite, unabhängige Serie |
| `uid` | bleibt | neu |

- Der Titel der Kopie bleibt gleich, ohne „Kopie von“.
- **Nicht im Umfang:** mehrere Aufgaben auf einmal, Ziehen auf die Seitenleiste, „Rückgängig“,
  Kopieren ganzer Pläne oder Buckets.

### Architektur

- **Endpunkte:** `POST /api/tasks/{id}/move` (200) und `POST /api/tasks/{id}/copy` (201), beide mit
  `TaskTarget` (`plan_id`, `bucket_id` oder `null` = erster bzw. neuer Bucket), Antwort `TaskOut`.
  Jeder Aufruf ist ein Commit: Es gibt keine halb verschobene Aufgabe. Verworfen wurden das
  Erweitern von `PATCH /tasks/{id}` (vermischt Zuständigkeiten, löst das Kopieren nicht) und
  „neu anlegen und Original löschen“ in der Oberfläche (kann auf halbem Weg abbrechen).
- **Bezeichnungen:** Vergleich ohne Groß-/Kleinschreibung (`casefold`), genaue Übereinstimmung geht
  vor. Treffen zwei Bezeichnungen der Aufgabe dieselbe im Zielplan, wird sie einmal zugeordnet.
- **Serie:** Verschieben setzt `untouched = false` (wie ein Bucket-Wechsel) und lässt
  `previous_task_id` stehen: Wird die erledigte Vorgängerin zurückgenommen, bleibt die verschobene
  Aufgabe erhalten und die Vorgängerin verliert ihre Regel. Eine Kopie hat keine Vorgängerin.
- **Gemeinsamer Code:** Nachfolgerin einer Serie und Kopie entstehen in derselben Funktion.
- **Frontend:** `TransferDialog.svelte` im `TaskPanel`; `lib/transfer.ts` für Vorauswahl und Aufruf;
  `Notice` bekommt einen optionalen Knopf. Keine Migration, kein neues Paket.

### Fehlerbehandlung

- Meldung im Dialog, der offen bleibt: Zielplan archiviert (`plan_archived`), voll
  (`too_many_tasks`, `too_many_labels`), Bucket nicht im Plan (`invalid_bucket`), Verschieben in den
  eigenen Plan (`same_plan`), Plan oder Aufgabe weg (404).
- Bei 404 und `plan_archived` lädt die Planliste neu; nach jedem Fehler auch die Bucket-Auswahl.
- Scheitert etwas, bleiben Aufgabe, Buckets und Bezeichnungen unverändert.

### Sicherheit

Nach `~/.claude/memory/domain/sicheres-programmieren.md`:

- **Lokale API:** beide Endpunkte hinter Sitzung, Pflicht-Header und Origin-Prüfung, je mit Test.
- **Eingaben:** nur Nummern (`int`, auf den Bereich von SQLite begrenzt), unbekannte Felder
  abgelehnt. Der Bucket muss zum Zielplan gehören.
- **SQL:** nur ORM. **Ressourcen:** `MAX_TASKS` und `MAX_LABELS` gelten für den Zielplan.
- **Links:** Ziele werden unverändert übernommen und wie bisher vor jedem Öffnen geprüft.
- **XSS:** Plan- und Bucketnamen nur als Text, kein `{@html}`, CSP unverändert.
- Keine Dateien, Shell-Aufrufe, Importe oder neuen Pakete.
- Security-Scan der Änderungen vor dem Release (Start nach Bestätigung).

### Tests

- pytest: beide Wege mit allen Feldern, Bezeichnungen, Serien, Grenzen (ohne Reste), Schutz.
- vitest: Vorauswahl, API, `OpenTasks.transfer`, Hinweis mit Knopf.
- Browserabnahme im Testordner in allen vier Ansichten, hell und dunkel; Handtest durch den Nutzer.

### Umsetzung: Ergänzungen zum Entwurf

- **Fokus:** kehrt nach dem Schließen des Dialogs auf den Knopf zurück, aber erst, wenn der Dialog
  weg ist. Vorher nimmt der Browser den Fokus dort nicht an.
- **Hinweis:** sitzt etwas höher als bisher, weil er mit Knopf sonst die Rückgängig-Leiste überlappt.

## Erweiterung: ICS-Export (Plan 14)

Stand: 2026-12-22 · abgestimmt im Brainstorming

**Zweck:** Offene Aufgaben mit Fälligkeit als Kalenderdatei speichern und in Proton Kalender (oder
ein anderes Kalenderprogramm) importieren, um sie auch unterwegs zu sehen.

### Oberfläche und Verhalten

- **Einstieg:** Knopf **Exportieren …** oben in der Ansicht „Kalender“.
- **Dialog:** alle aktiven Pläne mit Häkchen und Anzahl der offenen Aufgaben mit Fälligkeit, etwa
  „Garten (4)“. **Speichern …** ist gesperrt, solange die Auswahl keine solche Aufgabe enthält.
- **Speichern:** Windows-Dialog „Speichern unter“, Vorschlag „Downloads“ und
  `aufgaben-JJJJ-MM-TT.ics`. Im Browserbetrieb ein gewöhnlicher Download.
- **Gemerkt** werden die abgewählten Pläne, und zwar beim Speichern. Neue Pläne sind angehakt.
- **Unabhängig** von Suche und ausgeblendeten Plänen im Kalender.

| Feld im Kalendereintrag | Inhalt |
|---|---|
| Tag | ganztägig am Fälligkeitstag; Überfälliges am ursprünglichen Tag |
| Titel | Titel der Aufgabe |
| Beschreibung | Plan, Notizen, Checkliste (☐/☑); keine Links |
| Kennung (`UID`) | `uid` der Aufgabe, bleibt bei jedem Export gleich |
| Verfügbarkeit | frei (`TRANSPARENT`), keine Erinnerung |

- **Serien:** nur der aktuelle Termin. Die Nachfolgerin ist eine neue Aufgabe mit eigener `uid`; eine
  exportierte Serie stünde nach dem nächsten Export doppelt im Kalender.
- **Momentaufnahme:** Ein erneuter Import in Proton ändert vorhandene Termine, statt sie zu verdoppeln
  (Handtest 2026-12-22). Erledigtes
  und Gelöschtes verschwindet dort aber nicht. Empfehlung in Dialog und Anleitung: eigener Kalender
  „Aufgaben“, zum Aufräumen löschen und neu importieren.
- **Nicht im Umfang:** Abo-Adresse, automatischer Abgleich, Import, erledigte Aufgaben, Aufgaben ohne
  Fälligkeit, Uhrzeiten, Erinnerungen.

### Architektur

- **Endpunkt:** `GET /api/calendar/export?plan_id=1&plan_id=2` liefert `text/calendar`. Er ändert nichts.
- **`domain/ics.py`:** reine Logik, Termine → Text (maskieren, Zeilen falten, CRLF). Kein neues Paket:
  Gebraucht werden sechs Felder, und nur geschrieben, nie gelesen.
- **`services/calendar_export.py`:** wählt die Aufgaben und baut die Beschreibung.
- **Einstellung:** `CalendarView` bekommt `export_excluded_plan_ids`. Alte gespeicherte Werte ohne das
  Feld bleiben gültig, keine Migration.
- **Frontend:** `ExportDialog.svelte` holt die Datei per `fetch` und speichert sie als Blob über einen
  Link mit `download`. So erscheinen Fehler im Dialog, statt das Fenster zu ersetzen.
- **Programmfenster:** `webview.settings["ALLOW_DOWNLOADS"] = True`; pywebview zeigt dann selbst den
  Speichern-Dialog.
- **Verworfen:** Server schreibt nach „Downloads“ (die API dürfte dann Dateien anlegen); eigener
  Dialog aus Python (nur im Programmfenster, mehr Code).

### Fehlerbehandlung

- Meldung im Dialog, der offen bleibt: Plan gelöscht (404) oder archiviert (`plan_archived`), dann lädt
  auch die Planliste neu; inzwischen nichts mehr fällig (`nothing_to_export`).
- Eine Löschung in der Rückgängig-Frist wird vor dem Export abgeschickt, sonst stünde die gelöschte
  Aufgabe in der Datei.
- Ob im Windows-Dialog gespeichert oder abgebrochen wurde, erfährt die Oberfläche nicht. Sie meldet
  deshalb keinen Erfolg.

### Sicherheit

Nach `~/.claude/memory/domain/sicheres-programmieren.md`:

- **Lokale API:** hinter der Sitzung (Test: 401). Nur lesend, Antwort mit `Cache-Control: no-store`.
- **Eingaben:** 1 bis 500 Plan-Nummern im Bereich von SQLite, sonst 422.
- **Einschleusen von Einträgen:** Alle Texte, auch die `uid` (kann aus einer fremden Sicherung stammen),
  werden maskiert und von Steuerzeichen befreit. Kein Text kann eine neue Zeile beginnen.
- **Ressourcen:** Falten und Maskieren in linearer Zeit, Test mit großen Daten.
- **Downloads im Fenster:** Die Freigabe gilt für das ganze Fenster. Es lädt nur die eigene Oberfläche
  (CSP `default-src 'self'`), und jeder Download braucht den Speichern-Dialog.
- **Datenschutz:** Die Datei ist unverschlüsselt; die Anleitung rät, sie nach dem Import zu löschen.
- Security-Scan der Änderungen vor dem Release (Start nach Bestätigung).

### Tests

- pytest: Format (Maskierung, Falten mit Umlauten und Emojis, Tagesgrenzen), Auswahl, Fehler, Schutz.
- vitest: Zählen und Auswahl, Abruf und Speichern. Browserabnahme im Testordner.
- Nur im Programmfenster prüfbar: Speichern-Dialog. Nur durch den Nutzer: Import in Proton, erneuter
  Import nach einer Änderung, lange Notizen.

## Erweiterung: Drucken und PDF (Plan 15)

Stand: 2026-12-22 · abgestimmt im Brainstorming

**Zweck:** Einen Plan, die Liste oder die Übersicht auf Papier mitnehmen oder als PDF ablegen.

### Oberfläche und Verhalten

- **Einstieg:** Knopf **Drucken …** oben in Board, Liste und Übersicht, dazu Strg+P. Im Kalender
  gibt es keinen Druck.
- **Dialog:** Häkchen **Notizen und Checklisten** und **Erledigte Aufgaben**, beide anfangs aus und
  beim Drucken gemerkt. Darunter die Anzahl der Aufgaben; bei 0 ist **Drucken …** gesperrt.
- **Danach** öffnet sich der Druckdialog mit „Als PDF speichern“.

| Ansicht | Gliederung auf dem Papier |
|---|---|
| Board | nach Buckets untereinander, leere entfallen |
| Liste | eine Tabelle in der eingestellten Sortierung, mit Spalte Bucket |
| Übersicht | nach Fälligkeit mit Planname; „Ohne Datum“ auch, wenn eingeklappt; nur Offenes, daher ohne Häkchen „Erledigte Aufgaben“ |

- **Suche und Filter gelten auch im Druck.** Unter dem Titel steht dann „Gefiltert: 5 von 12
  Aufgaben“, damit der Ausdruck nicht für vollständig gehalten wird.
- **Je Aufgabe:** Kästchen, Titel, Priorität, Fälligkeit, Bezeichnungen als Text. Überfälliges ist
  fett und damit auch in Schwarz-Weiß erkennbar.
- **Immer hell**, auch im Dunkelmodus. Aufgabenzeilen werden nicht über zwei Seiten zerrissen, lange
  Notizen dürfen umbrechen.
- **Nicht im Umfang:** Kalender drucken, Spalten nebeneinander, Links, eigene Kopf- und Fußzeilen.

### Architektur

- **Eigene Druckansicht:** `PrintSheet.svelte` ist nur beim Drucken sichtbar, die übrige Oberfläche
  dann ausgeblendet. Danach `window.print()`.
- **`lib/print.ts`:** reine Logik, Aufgaben → Abschnitte und Anzahl.
- **Einstellung** `print_options` (`details`, `completed`) über `GET/PUT /api/settings/print-options`.
  Keine Migration.
- **Verworfen:** Bildschirmansicht per CSS umbauen (Eingeklapptes und Notizen fehlen dort); PDF vom
  Server (neues Paket); Karten in Spalten (ab etwa fünf Buckets zu eng).

### Fehlerbehandlung

- Lässt sich die Einstellung nicht laden, gelten die Standardwerte. Scheitert das Merken, erscheint
  die Meldung im Dialog, und es wird nicht gedruckt.
- Eine Aufgabe in der Rückgängig-Frist einer Löschung wird nicht gedruckt.
- Ob gedruckt oder abgebrochen wurde, erfährt die Oberfläche nicht. Sie meldet daher keinen Erfolg.

### Sicherheit

Nach `~/.claude/memory/domain/sicheres-programmieren.md`:

- **Anzeige:** Titel, Notizen und Namen nur als Text, kein `{@html}`. Die CSP bleibt unverändert.
- **Eingabeweg:** nur die Einstellung mit zwei Wahrheitswerten, hinter Sitzung, Pflicht-Header und
  Origin-Prüfung.
- **Datenschutz:** Ein PDF ist unverschlüsselt; Hinweis in der Anleitung.
- Security-Scan der Änderungen vor dem Release (Start nach Bestätigung).

### Tests

- vitest: Auswahl, Gliederung, Anzahl, Tastenkürzel. pytest: Einstellung (Standard, speichern, 422,
  Schutz). Browserabnahme mit PDF im Testordner, hell und dunkel.
- Zuerst prüfen: ob `window.print()` im Programmfenster (pywebview) den Druckdialog öffnet.

### Umsetzung: Ergänzungen zum Entwurf

- **Druckprobe 2026-12-22:** Die Vorschau erscheint im Programmfenster. Ist der Standarddrucker nicht
  erreichbar, zeigt Windows vorher „Es wird auf die Druckerverbindung gewartet“; **Abbrechen** führt zur
  Vorschau (steht in der Anleitung).
- **Handtest 2026-12-22 im Programmfenster:** PDF speichern, abbrechen, erneut drucken und Strg+P in der
  Übersicht in Ordnung. Mit nicht erreichbarem Drucker lud die Vorschau endlos, mit PDF erschien sie.
- **„5 von 12“** zählt Erledigtes nur mit, wenn das Häkchen gesetzt ist.
- **Übersicht:** Dort gerade Abgehaktes wird nicht gedruckt.
- **Fokus** im Dialog liegt auf **Drucken …**, Strg+P und Enter genügen.
