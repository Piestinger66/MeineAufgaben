# Plan 6 – Release 1.0: Umsetzungsplan

> **Für ausführende Agenten:** Mit superpowers:executing-plans Schritt für Schritt abarbeiten.
> Testgetrieben: erst der fehlschlagende Test, dann der Code. Commits nur nach Freigabe des
> Nutzers; Push, Tag und GitHub-Release nur auf ausdrückliche Anfrage.

**Ziel:** MeineAufgaben wird Version 1.0.0. Vorher prüft ein Security-Scan das ganze Repo,
gefundene Schwachstellen werden behoben. Anleitung und README entsprechen dem tatsächlichen
Stand. Das Repo bekommt eine MIT-Lizenz, ein CHANGELOG, einen Tag `v1.0.0` und eine
Release-Seite auf GitHub.

**Architektur:** Keine neuen Funktionen und keine Migration. Geändert werden nur Versionsangaben,
Dokumente und das, was der Scan als Befund bestätigt.

**Tech-Stack:** wie Plan 5, keine neue Bibliothek.

## Entscheidungen (mit dem Nutzer abgestimmt am 2026-12-06)

| Frage | Entscheidung |
|---|---|
| Security-Scan | **Claude Security, Stufe medium**, ganzes Repo. Start erst nach kurzer Bestätigung (Kosten) |
| Lizenz | **MIT**, Inhaber Piestinger66 |
| Release-Form | **Tag `v1.0.0` + GitHub-Release** mit Versionshinweisen aus `CHANGELOG.md`. Kein Installer, Start weiter über die Desktop-Verknüpfung |
| Version im Programm | gibt es schon (Seitenleiste unten, „Version …“ aus `/api/info`). Bleibt so; neu ist ein Test, der die drei Versionsangaben gleich hält |
| Anleitung | **nur Text**, keine Bildschirmfotos. Gegen den tatsächlichen Stand abgleichen, Lücken schließen |

## Chunk 1: Version und Lizenz

### Aufgabe 1: Versionsangaben gleich halten, dann 1.0.0

Dateien: `backend/tests/test_version.py` (neu), `backend/pyproject.toml`,
`backend/meineaufgaben/__init__.py`, `frontend/package.json`, `frontend/package-lock.json`,
`backend/uv.lock`.

1. Test `test_versions_match`: liest `version` aus `backend/pyproject.toml` (`tomllib`), aus
   `frontend/package.json` (`json`) und `meineaufgaben.__version__`; alle drei gleich. Test
   `test_version_is_semver`: Muster `^\d+\.\d+\.\d+$`. Beide laufen mit 0.1.0 grün (Stand
   prüfen).
2. Test vorübergehend rot machen: nur `pyproject.toml` auf 1.0.0 → Test schlägt fehl.
3. `__init__.py` und `package.json` auf 1.0.0; `npm install --package-lock-only` und
   `uv lock` aktualisieren die Sperrdateien. Test grün.
4. `test_info_returns_version` bleibt unverändert grün (liest `__version__`).

### Aufgabe 2: Lizenz

Dateien: `LICENSE` (neu), `backend/pyproject.toml`, `frontend/package.json`, `README.md`.

1. `LICENSE` mit dem MIT-Standardtext, `Copyright (c) 2026 Piestinger66`.
2. `pyproject.toml`: `license = "MIT"`, `license-files = ["../LICENSE"]` nur, wenn uv/hatch das
   außerhalb des Projektordners akzeptiert; sonst nur `license = "MIT"`. `uv sync` muss
   durchlaufen.
3. `package.json`: `"license": "MIT"` (bleibt `"private": true`).
4. README: Abschnitt „Lizenz“ am Ende mit Verweis auf `LICENSE`.
5. Prüfen: Lizenzen der Abhängigkeiten vertragen sich mit MIT (`uv pip list` /
   `npm ls --all`, Stichprobe auf GPL/AGPL). Ergebnis nur melden, nichts einchecken.

## Chunk 2: Security-Scan

### Aufgabe 3: Scan durchführen

1. Nutzer kurz bestätigen lassen (Kosten), dann Skill `claude-security:claude-security`:
   ganzes Repo, Stufe **medium**. `data/`, `node_modules/`, `.venv/`, `frontend/dist/`
   gehören nicht zum Umfang.
2. Bericht bleibt **außerhalb des Repos** (Ordner des Scans); ins Repo kommt nur die
   Zusammenfassung (Aufgabe 5).
3. Zusätzlich die Abhängigkeiten prüfen: offene Dependabot-Hinweise
   (`gh api repos/Piestinger66/MeineAufgaben/dependabot/alerts --jq '.[] | select(.state=="open")'`),
   `npm audit --omit=dev` im Frontend; im Backend die Sperrdatei prüfen:
   `uv export --frozen --no-emit-project --no-hashes > <tmp>/req.txt`, dann
   `uvx pip-audit --no-deps --disable-pip -r <tmp>/req.txt` (`uv run --with pip-audit pip-audit`
   prüft eine temporäre Umgebung, nicht die des Projekts).

### Aufgabe 4: Befunde beheben

1. Befunde dem Nutzer als Liste vorlegen: Schweregrad, Ort, kurze Erklärung, Vorschlag
   (beheben / bewusst hinnehmen mit Begründung). Entscheidung je Befund durch den Nutzer.
2. Jeder zu behebende Befund: erst ein Test, der die Schwachstelle zeigt (rot), dann die
   Korrektur (grün). Ein Befund = ein abgegrenzter Schritt.
3. Nach allen Korrekturen: komplette Tests (siehe Aufgabe 8).

### Aufgabe 4b: Fehler – gelöschte Aufgabe ist nach Neustart wieder da

Vom Nutzer gemeldet am 2026-12-06: Aufgabe löschen → verschwindet → Programm neu starten →
Aufgabe ist wieder da.

**Ursache (Analyse):** Aufgaben werden mit „Rückgängig“ gelöscht. `App.svelte` blendet die
Aufgabe nur aus; das echte `DELETE /api/tasks/{id}` schickt erst `DelayedAction` nach
`UNDO_MS` = 5 s. Schließt der Nutzer in dieser Frist das Fenster (oder lädt neu), stirbt der
Zeitgeber mit der Seite, `window.py` beendet danach den Server – die Löschung kommt nie an.
Es gibt keinen Handler für `pagehide`/`beforeunload` und keinen `closing`-Haken in pywebview.
Backend (`services/tasks.delete_task` mit `commit`) ist in Ordnung. Pläne, Buckets,
Bezeichnungen, Checklisten-Punkte und Sicherungen löschen sofort und sind nicht betroffen.

Dateien: `frontend/src/lib/delayed.ts`, `frontend/src/App.svelte`,
`frontend/src/lib/api/client.ts`, `backend/meineaufgaben/window.py`, Tests dazu.

1. **Nachstellen (zuerst):** im Testordner `C:\Temp\meineaufgaben-test-p6` Aufgabe löschen,
   Fenster innerhalb von 5 s schließen, neu starten → Aufgabe wieder da. Gegenprobe: löschen,
   > 5 s warten, schließen → Aufgabe weg. Weicht das Ergebnis ab (auch nach > 5 s wieder
   da), Analyse neu aufrollen, bevor weiter umgesetzt wird.
2. **Browser/Fenster – Seite verlässt:** `App.svelte` registriert `pagehide` (und
   `beforeunload` als Rückfall) und ruft dort `deletion.flush()`. Der Löschaufruf läuft
   dabei mit `fetch(..., { keepalive: true })`, damit er das Entladen überlebt
   (`client.ts`: Option `keepalive` für `request`; Pflicht-Header bleiben gesetzt, gleiche
   Origin, also kein Preflight-Problem). `sendBeacon` scheidet aus (nur POST, keine eigenen
   Header).
3. **Programmfenster – Schließen:** In `window.py` vor `webview.start` einen Handler auf
   `window.events.closing` hängen, der `window.evaluate_js("window.__meineaufgabenFlush?.()")`
   aufruft und auf das Promise wartet (Zeitlimit z. B. 3 s), bevor das Fenster zugeht.
   `App.svelte` stellt `window.__meineaufgabenFlush` bereit: führt `deletion.flush()` aus und
   gibt das Promise des Löschaufrufs zurück. Damit ist die Löschung beim Server, bevor
   `server.should_exit` gesetzt wird. (Schritt 2 allein reicht im Fenster nicht sicher, weil
   der Server im selben Prozess direkt danach endet.)
4. **Tests zuerst (rot → grün):**
   - vitest `delayed.test.ts`: `flush()` gibt das Ergebnis der Aktion (Promise) zurück;
     ohne wartende Aktion `undefined`.
   - vitest App/Löschablauf: nach `deleteTask` und Ereignis `pagehide` wird `deleteTask`
     der API sofort aufgerufen (mit `keepalive`), nicht erst nach 5 s; nach „Rückgängig“
     löst `pagehide` nichts aus.
   - pytest `test_window.py`: Der `closing`-Handler ruft `evaluate_js` mit dem Flush-Aufruf;
     ein Fehler/Zeitüberschreitung in `evaluate_js` verhindert das Schließen nicht.
5. Abnahme wie Schritt 1, jetzt: Löschen → sofort schließen → neu starten → Aufgabe bleibt
   weg; „Rückgängig“ innerhalb der Frist funktioniert weiter. Im Browserbetrieb ebenso mit
   Neuladen (F5) direkt nach dem Löschen.
6. CHANGELOG (Aufgabe 7) unter „Behoben“ aufnehmen.

### Aufgabe 5: Zusammenfassung ins Repo

Datei: `docs/sicherheit.md` (neu).

Kurz: Sicherheitsmodell in fünf Sätzen (nur 127.0.0.1, Sitzungsgeheimnis + Pflicht-Header +
strikte Origin, CSP, Prüfkette für fremde Sicherungen, keine Shell-Aufrufe), Datum und Umfang
des Scans, Liste der Befunde mit Ergebnis (behoben in …, hingenommen weil …). Keine
Ausnutzungsdetails für offene Punkte.

## Chunk 3: Dokumentation

### Aufgabe 6: Anleitung und README abgleichen

Dateien: `docs/anleitung.md`, `README.md`, `AGENTS.md`, `ROADMAP.md`.

1. `docs/anleitung.md` Abschnitt für Abschnitt am laufenden Programm (Testordner mit
   Beispielplan) nachvollziehen: stimmen Knopf-Namen, Menüeinträge, Tastenkürzel, Meldungen?
   Abweichungen im Text korrigieren (nicht im Programm, außer bei echtem Fehler → melden).
2. Fehlende Themen ergänzen, mindestens: wo die Version steht; was bei „Programm startet
   nicht“ zu tun ist (Startprotokoll, Doppelstart); wie man aktualisiert (`git pull`, danach
   startet das Programm, baut neu und sichert vor der Migration).
3. README: Zeile „Stand: in Entwicklung (Plan 1)“ ersetzen durch „Version 1.0“; Abschnitt
   **Aktualisieren**; Verweise auf `CHANGELOG.md`, `docs/sicherheit.md`, `LICENSE`.
   Schnellstart-Befehle unverändert lassen, aber in Aufgabe 8 wörtlich ausprobieren.
4. AGENTS.md: Hinweis auf Versionstest (alle drei Angaben gemeinsam ändern) und auf
   `CHANGELOG.md`.
5. ROADMAP: Plan 6 ✓, Abschnitt „MVP (v1.0)“ als erledigt kennzeichnen.

### Aufgabe 7: CHANGELOG

Datei: `CHANGELOG.md` (neu), Format „Keep a Changelog“ auf Deutsch.

Abschnitt `## [1.0.0] – <Datum>` mit den Funktionen aus Plan 1–5 in Nutzersprache (Pläne,
Buckets, Bezeichnungen, Aufgaben mit Board und Liste, Filter/Suche, Tastenkürzel, Hell/Dunkel,
Sicherungen) und „Sicherheit“ (Scan, behobene Punkte aus Aufgabe 4) sowie „Behoben“ (Aufgabe 4b). Dieser Abschnitt ist
auch der Text der GitHub-Release-Seite.

## Chunk 4: Abnahme und Release

### Aufgabe 8: Abnahme

1. Backend: `uv run ruff check`, `uv run ruff format --check`, `uv run pytest`.
   Frontend: `npm run check`, `npm test`, `npm run build`. Alles grün.
2. **Frische Installation nach README:** Repo nach `C:\Temp\meineaufgaben-release` klonen
   (lokaler Klon des Arbeitsstands), Schnellstart-Befehle wörtlich ausführen, aber mit
   `MEINEAUFGABEN_DATA_DIR=C:\Temp\meineaufgaben-test-p6`. Programm startet, Seitenleiste
   zeigt „Version 1.0.0“. Die Desktop-Verknüpfung dabei **nicht** überschreiben (Schritt
   überspringen oder nur prüfen, dass der Befehl existiert).
3. **Update-Weg:** Testordner aus Plan 5 (`C:\Temp\meineaufgaben-test-p5`) mit 1.0.0 öffnen:
   Daten sind da, Start-Sicherung entsteht wie bisher.
4. Browserabnahme kurz, hell und dunkel: Board, Liste, Filter, Sicherungen-Dialog; die
   behobenen Befunde aus Aufgabe 4 einzeln nachstellen; Löschen + sofort schließen/neu laden
   (Aufgabe 4b).
5. Programmfenster: Nutzer startet über die Desktop-Verknüpfung, sieht „Version 1.0.0“, löscht eine
   Aufgabe, schließt sofort, startet neu – Aufgabe bleibt weg.

### Aufgabe 9: Commit, Push, Tag, Release (je nur auf Anfrage)

1. Commit „Plan 6: Release 1.0“ (ggf. vorher eigene Commits je Sicherheitskorrektur, wenn
   der Nutzer das so möchte). Push, CI grün abwarten.
2. Tag: `git tag -a v1.0.0 -m "MeineAufgaben 1.0.0"`, `git push origin v1.0.0`.
3. Release: `gh release create v1.0.0 --title "MeineAufgaben 1.0.0" --notes-file <Auszug>`,
   Auszug = Abschnitt 1.0.0 aus `CHANGELOG.md`. Keine Dateien anhängen.
4. Memory `projektstand.md` aktualisieren.

## Sicherheit in diesem Plan

| Punkt (Checkliste) | Umsetzung |
|---|---|
| Security-Scan vor dem ersten Release | Aufgabe 3, Claude Security medium über das ganze Repo, plus Prüfung der Abhängigkeiten (Dependabot, `npm audit`, `pip-audit`) |
| Befunde | je Befund Test → Korrektur; hingenommene Punkte mit Begründung in `docs/sicherheit.md` |
| Geheimnisse | Scanbericht bleibt außerhalb des Repos; vor dem Commit `git status` und Diff auf Pfade, Tokens, `sitzung.url`, `data/` prüfen |
| Neue Eingabewege | keine |
| Release | keine Binärdateien anhängen; Tag annotiert; kein Force-Push |
| Abnahme | nur in Testordnern unter `C:\Temp`, nie in `data/`; Desktop-Verknüpfung des Nutzers nicht überschreiben |
