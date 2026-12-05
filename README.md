# MeineAufgaben

[![Tests](https://github.com/Piestinger66/MeineAufgaben/actions/workflows/tests.yml/badge.svg)](https://github.com/Piestinger66/MeineAufgaben/actions/workflows/tests.yml)

MeineAufgaben verwaltet Aufgaben in Plänen und Buckets, nach dem Vorbild von Microsoft Planner.
Es läuft **komplett auf deinem eigenen Rechner**: keine Cloud, kein Benutzerkonto, deine Daten
bleiben im Ordner `data/`.

> Stand: in Entwicklung (Plan 1 „Fundament“). Was als Nächstes kommt, steht in der
> [Roadmap](ROADMAP.md).

## Schnellstart (Windows 10/11)

### 1. Werkzeuge installieren (einmalig)

```powershell
winget install --id astral-sh.uv -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Git.Git -e
```

Danach PowerShell **schließen und neu öffnen**, damit die neuen Befehle gefunden werden.

### 2. Einrichten und Verknüpfung anlegen

Im Projektordner:

```powershell
cd frontend; npm ci; npm run build
cd ..\backend; uv sync
uv run meineaufgaben-verknuepfung
```

Auf dem Desktop liegt jetzt **MeineAufgaben**. Ein Doppelklick öffnet das Programmfenster.

Wie das Programm bedient wird, steht in der [Anleitung](docs/anleitung.md). Hinweise für
Entwicklung und KI-Werkzeuge stehen in [AGENTS.md](AGENTS.md), die Entscheidungen hinter dem
Aufbau in [docs/design.md](docs/design.md).
