# AGENTS.md – Hinweise für KI-Werkzeuge

Diese Datei richtet sich an KI-Assistenten (Claude Code, Codex, Copilot o. ä.), die
MeineAufgaben einrichten, erklären oder weiterentwickeln. Für Menschen ist das
[README](README.md) der Einstieg.

## Was das Projekt ist

Eine lokale Desktop-App zur Aufgabenverwaltung nach dem Vorbild von Microsoft Planner. Ein
**FastAPI-Server** (Python, SQLite über SQLAlchemy und Alembic) läuft nur auf `127.0.0.1`. Die
**Oberfläche** ist eine Svelte-5-App (TypeScript) im Programmfenster (pywebview mit Edge
WebView2) oder im Browser. Oberfläche und Server sprechen nur per HTTP miteinander. Der Aufbau
folgt dem Schwesterprojekt Ahnengrün (Stammbaum).

```
backend/      Python-Paket meineaufgaben (uv-Projekt)
  meineaufgaben/  main.py (App-Fabrik), security.py, config.py, db/ (Modelle, Migration),
                  window.py (Programmfenster), launcher.py (Start per Doppelklick),
                  tray.py (Symbol im Infobereich, Benachrichtigung), background.py
                  (Ausblenden, tägliche Erinnerung), autostart.py (Registry-Eintrag)
  migrations/ Alembic-Migrationen
  tests/      pytest
frontend/     Svelte-App (Vite); src/lib/ Logik mit *.test.ts
docs/         design.md (Entscheidungen), anleitung.md (Bedienung), plans/ (Umsetzungspläne)
tools/        einmalige Hilfsskripte (Programmsymbol)
data/         Daten des Nutzers – gitignored, nie anfassen
```

## Einrichten und starten (Windows)

```powershell
cd frontend; npm ci; npm run build      # Oberfläche bauen → frontend/dist
cd ..\backend; uv sync                  # Python-Umgebung → backend/.venv
uv run meineaufgaben-fenster            # Programmfenster starten
uv run meineaufgaben-verknuepfung       # Desktop-Verknüpfung „MeineAufgaben“ anlegen
```

**Browserbetrieb** (Entwicklung, Vorschau) immer mit einem Testordner:

```powershell
$env:MEINEAUFGABEN_DATA_DIR = "C:\Temp\meineaufgaben-test"
uv run python -m meineaufgaben          # http://127.0.0.1:8010
```

Erfundener **Beispielplan** „Beispiel: Umzug“ (Fälligkeiten relativ zu heute, Bezeichnungen,
Checkliste) – fügt nur hinzu und sichert eine vorhandene Datenbank vorher. Programm dafür
schließen:

```powershell
uv run python -m meineaufgaben.beispiel
```

Die Anmelde-Adresse mit dem Sitzungsgeheimnis steht in `<Datenordner>\sitzung.url`. Einmal
öffnen, danach gilt ein Sitzungs-Cookie.

**Vite-Dev-Server:** Das Backend zusätzlich mit
`$env:MEINEAUFGABEN_DEV_ORIGIN = "http://localhost:5173"` starten, dann `npm run dev`. In der
Anmelde-Adresse `http://127.0.0.1:8010` durch `http://localhost:5173` ersetzen und öffnen.

Typische Stolpersteine:
- **`python` nicht direkt aufrufen**, unter Windows startet sonst oft der Store-Platzhalter.
  Immer `uv run python …`.
- „MeineAufgaben ist bereits geöffnet“: Je Datenordner läuft nur ein Programm (Sperre
  `meineaufgaben.lock`). Läuft es ausgeblendet im Infobereich, holt ein zweiter Start nur das
  Fenster nach vorne. Wirklich beendet wird es über **Beenden** im Symbolmenü.
- Autostart und Benachrichtigungen nicht mit dem echten Programm ausprobieren, solange
  `data/` daran hängt: Der Autostart-Eintrag gilt für das Windows-Konto.
- Oberfläche wirkt veraltet: `npm run build` vergessen (die Verknüpfung baut bei Bedarf selbst).

## Tests und Prüfungen

```powershell
cd backend;  uv run pytest; uv run ruff check meineaufgaben tests; uv run ruff format meineaufgaben tests
cd frontend; npm test; npm run check
```

- Python wird mit **ruff** formatiert. Im Frontend gibt es **keinen** Formatierer, also **kein
  `prettier`** laufen lassen.
- Neue Funktionen testgetrieben: erst ein fehlschlagender Test, dann der Code.
- Dieselben Prüfungen laufen auf GitHub bei jedem Push (`.github/workflows/tests.yml`, Windows).
- **Version** steht an drei Stellen: `backend/pyproject.toml`, `backend/meineaufgaben/__init__.py`
  und `frontend/package.json`. Immer alle drei gemeinsam ändern (`tests/test_version.py` prüft
  das), danach `uv lock` und `npm install --package-lock-only`.
- Änderungen für Nutzer in `CHANGELOG.md` eintragen (Abschnitt `[Unreleased]` bzw. neue Version).

## Daten des Nutzers – unbedingt beachten

- `data/` enthält **echte Aufgaben**. Nie dort testen, nichts löschen oder überschreiben.
- Für Tests und Ausprobieren `MEINEAUFGABEN_DATA_DIR` auf einen eigenen Ordner setzen.
- Nie echte Daten oder Sicherungen ins Repository übernehmen.

## Konventionen

- **Oberfläche deutsch, Code englisch.** Texte der Oberfläche stehen in
  `frontend/src/lib/labels.de.ts`.
- **Farben nur über CSS-Variablen** in `frontend/src/app.css`, jeweils mit `light-dark()` für
  hell und dunkel.
- **Druckansicht (`PrintSheet.svelte`) direkt unter `#app`:** Beim Drucken blendet `app.css` alles
  daneben aus. Weiter innen eingebunden, bliebe das Blatt leer.
- **Einstellungen nie in `localStorage`.** Das Fenster läuft auf einem zufälligen Port, und
  `localStorage` ist nach jedem Start leer. Einstellungen gehören in die Tabelle `app_setting`.
- **Sicherheit:** Ändernde Anfragen brauchen den Header `X-MeineAufgaben: 1` und einen
  erlaubten Origin (nur der eigene Ursprung und optional `MEINEAUFGABEN_DEV_ORIGIN`). Kein
  `{@html}`, Notizen sind reiner Text. Checkliste: `docs/design.md`, Abschnitt „Sicherheit“.
- **Datenbankänderungen nur über Alembic:** `uv run alembic revision --autogenerate -m "…"` im
  Ordner `backend` und mit gesetztem `MEINEAUFGABEN_DATA_DIR`. Die Migration prüfen und **nur
  die neue Datei** mit ruff formatieren. Vor jeder Migration sichert das Programm beim Start
  automatisch (Sicherung mit Anlass `vor-update`, siehe `services/startup.py`).
