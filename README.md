# MeineAufgaben

[![Tests](https://github.com/Piestinger66/MeineAufgaben/actions/workflows/tests.yml/badge.svg)](https://github.com/Piestinger66/MeineAufgaben/actions/workflows/tests.yml)

MeineAufgaben verwaltet Aufgaben in Plänen und Buckets, nach dem Vorbild von Microsoft Planner.
Es läuft **komplett auf deinem eigenen Rechner**: keine Cloud, kein Benutzerkonto, deine Daten
bleiben im Ordner `data/`.

> **Version 1.9.** Was sich geändert hat, steht im [CHANGELOG](CHANGELOG.md), was als
> Nächstes kommt, in der [Roadmap](ROADMAP.md).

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

## Aktualisieren

Im Projektordner:

```powershell
git pull
```

Danach wie gewohnt per Doppelklick starten. Das Programm baut die Oberfläche bei Bedarf neu
und sichert die Daten automatisch, bevor es die Datenbank umbaut.

## Weitere Dokumente

Wie das Programm bedient wird, steht in der [Anleitung](docs/anleitung.md), wie es deine Daten
schützt, in [docs/sicherheit.md](docs/sicherheit.md). Hinweise für
Entwicklung und KI-Werkzeuge stehen in [AGENTS.md](AGENTS.md), die Entscheidungen hinter dem
Aufbau in [docs/design.md](docs/design.md).

## Lizenz

MIT, siehe [LICENSE](LICENSE).
