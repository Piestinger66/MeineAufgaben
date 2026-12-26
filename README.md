# MeineAufgaben

[![Tests](https://github.com/Piestinger66/MeineAufgaben/actions/workflows/tests.yml/badge.svg)](https://github.com/Piestinger66/MeineAufgaben/actions/workflows/tests.yml)

MeineAufgaben ist ein Programm, mit dem du deine Aufgaben in Plänen und Spalten („Buckets“)
organisierst, nach dem Vorbild von Microsoft Planner. Es läuft **komplett auf deinem eigenen
Rechner**: Deine Daten gehen an keinen Server und in keine Cloud, und es gibt kein Benutzerkonto.

![Board: Pläne in der Seitenleiste, Aufgaben als Karten in vier Buckets](docs/bilder/board.png)

![Kalender: Aufgaben aller Pläne im Januar, farbig nach Plan](docs/bilder/kalender.png)

![Übersicht in dunkler Darstellung: Aufgaben nach Fälligkeit, rechts die Details einer Aufgabe](docs/bilder/uebersicht-dunkel.png)

*Die Bilder zeigen erfundene Beispieldaten.*

## Was MeineAufgaben kann

- **Pläne und Buckets:** beliebig viele Themen nebeneinander, Aufgaben als Karten im **Board** per
  Maus oder Tastatur verschieben oder als sortierbare **Liste** ansehen
- **Aufgaben mit allem Nötigen:** Termine, Priorität, Fortschritt, farbige Bezeichnungen, Notizen,
  Checkliste und Links auf Webseiten, E-Mails, OneNote, Dateien und Ordner
- **Übersicht** über alle Pläne: was überfällig, heute, diese Woche oder später dran ist
- **Kalender** mit Monat und Woche: Aufgaben auf einen anderen Tag ziehen, Export als
  Kalenderdatei (ICS), etwa für Proton Kalender
- **Wiederkehrende Aufgaben:** täglich, an Werktagen, wöchentlich, monatlich, jährlich oder nach
  eigenem Rhythmus; Abhaken legt den nächsten Termin an
- **Tägliche Erinnerung** als Windows-Benachrichtigung, auf Wunsch mit Autostart; das Programm
  wartet dafür als Symbol neben der Uhr
- **Schnell erfassen, suchen und filtern**, Aufgaben zwischen Plänen **verschieben oder kopieren**
- **Drucken** oder als **PDF** speichern, wahlweise mit Notizen und Checklisten
- **Automatische Sicherungen** und Wiederherstellen per Knopf, **helle und dunkle** Darstellung

Was jeder Knopf bewirkt, steht in der **[Benutzeranleitung](docs/anleitung.md)**, was sich
zuletzt geändert hat, im [CHANGELOG](CHANGELOG.md).

## Schnellstart (Windows 10/11)

MeineAufgaben gibt es nicht als fertiges Setup. Du richtest es mit kostenlosen Werkzeugen selbst
ein. Alle Befehle gibst du in **PowerShell** ein (Startmenü → „PowerShell“ eintippen).

### 1. Werkzeuge installieren (einmalig)

```powershell
winget install --id astral-sh.uv -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Git.Git -e
```

- **uv** richtet Python und alle Python-Bausteine ein (Python selbst musst du nicht installieren).
- **Node.js** baut die Oberfläche.
- **Git** lädt MeineAufgaben herunter und später Aktualisierungen.

Danach PowerShell **schließen und neu öffnen**, damit die neuen Befehle gefunden werden.

### 2. MeineAufgaben herunterladen

```powershell
cd $HOME
git clone https://github.com/Piestinger66/MeineAufgaben.git
```

### 3. Einrichten und Verknüpfung anlegen

```powershell
cd $HOME\MeineAufgaben\frontend
npm ci
npm run build
cd ..\backend
uv sync
uv run meineaufgaben-verknuepfung
```

Auf dem Desktop liegt jetzt **MeineAufgaben**. Ein Doppelklick öffnet das Programmfenster.

**Erst einmal ausprobieren?** Dieser Befehl legt den erfundenen Plan „Beispiel: Umzug“ an. Das
Programm muss dafür geschlossen sein. Den Plan kannst du später im Planmenü löschen.

```powershell
cd $HOME\MeineAufgaben\backend
uv run python -m meineaufgaben.beispiel
```

### Aktualisieren

```powershell
cd $HOME\MeineAufgaben
git pull
```

Läuft das Programm noch, beende es über das Symbol neben der Uhr (Rechtsklick → **Beenden**).
Danach wie gewohnt per Doppelklick starten: Es baut die Oberfläche bei Bedarf neu und sichert die
Daten automatisch, bevor es die Datenbank umbaut.

## Mit einem KI-Assistenten einrichten

Wer mit PowerShell nicht vertraut ist, kann sich von einem KI-Assistenten (Claude, ChatGPT o. ä.)
durch die Einrichtung führen lassen. Zum Beispiel so:

> Ich möchte das Programm MeineAufgaben von https://github.com/Piestinger66/MeineAufgaben auf
> meinem Windows-PC einrichten. Ich bin kein Programmierer. Führe mich Schritt für Schritt durch
> den „Schnellstart“ aus der README, frage nach jedem Schritt, was ich auf dem Bildschirm sehe,
> und erkläre mir Fehlermeldungen in einfachen Worten.

KI-Werkzeuge, die selbst Befehle ausführen können (z. B. Claude Code), finden in
[AGENTS.md](AGENTS.md) eine Beschreibung des Projekts mit allen Befehlen und Regeln.

## Wo deine Daten liegen

Alles liegt im Ordner **`data`** innerhalb des Programmordners (bei der Anleitung oben:
`MeineAufgaben\data` in deinem Benutzerordner). Diesen Ordner **nicht löschen**, auch nicht beim
Aktualisieren. Git rührt ihn nicht an.

Das Programm sichert beim Start höchstens einmal am Tag nach `data\backups`. Kopiere ab und zu eine
Sicherung auf einen USB-Stick, sonst ist bei einem Festplattenschaden alles weg. Wie das Programm
deine Daten schützt, steht in [docs/sicherheit.md](docs/sicherheit.md).

## Bekannte Grenzen

- Gedacht für **eine Person an einem Rechner**: keine Benutzerverwaltung, kein gemeinsames
  Arbeiten, kein Abgleich mit Handy oder anderen Geräten.
- Entwickelt und getestet nur unter **Windows**.
- Das Programm lauscht nur auf `127.0.0.1`. **Nicht auf einem Server im Netz oder Internet
  betreiben.**
- Kein Installer und keine automatische Update-Prüfung.

## Fehler melden

Fehler und Wünsche bitte als [Issue auf GitHub](https://github.com/Piestinger66/MeineAufgaben/issues)
melden: mit Windows-Version, was du getan hast und was passiert ist. Hilfreich ist das
Startprotokoll `data\logs\start.log`. Schau es vorher durch und entferne Persönliches. **Bitte
weder Datenbank noch Sicherungen anhängen**, darin stehen alle deine Aufgaben.

**Sicherheitslücken** bitte nicht öffentlich als Issue, sondern
[vertraulich melden](https://github.com/Piestinger66/MeineAufgaben/security/advisories/new).

## Entwicklung

Das Backend ist in Python geschrieben (FastAPI, SQLite), die Oberfläche in Svelte 5 und TypeScript.

- Einrichten, Testen und Regeln: [AGENTS.md](AGENTS.md)
- Entscheidungen und Architektur: [docs/design.md](docs/design.md)
- Fortschritt: [ROADMAP.md](ROADMAP.md), Umsetzungspläne in [docs/plans](docs/plans)

## Lizenz

MIT, siehe [LICENSE](LICENSE). MeineAufgaben ist ein privates Projekt und steht in keiner Verbindung
zu Microsoft.
