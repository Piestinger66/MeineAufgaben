# Änderungen

Alle wichtigen Änderungen an MeineAufgaben stehen hier. Das Format folgt
[Keep a Changelog](https://keepachangelog.com/de/1.1.0/), die Versionsnummern folgen
[Semantic Versioning](https://semver.org/lang/de/).

## [Unreleased]

## [1.10.0] – 2027-01-01

### Neu

- **Erledigte löschen:** Ein Eintrag im Planmenü löscht nach einer Rückfrage alle erledigten
  Aufgaben des Plans auf einmal.

## [1.9.2] – 2026-12-30

### Behoben

- Lief die App, brach Windows das Herunterfahren oder Abmelden ab („Diese App verhindert das
  Herunterfahren“). Sie stimmt jetzt sofort zu; eine gerade gelöschte Aufgabe bleibt trotzdem gelöscht.

## [1.9.1] – 2026-12-26

### Behoben

- In der Übersicht erschien bei vielen Aufgaben oder geöffneten Details rechts eine zweite
  Bildlaufleiste, und das ganze Fenster ließ sich verschieben.

### Geändert

- Die verwendeten Pakete sind auf aktuellem Stand.

## [1.9.0] – 2026-12-22

### Neu

- **Drucken und PDF:** **Drucken …** (oder Strg+P) in Board, Liste und Übersicht bringt die Aufgaben
  übersichtlich aufs Papier oder in ein PDF, auf Wunsch mit Notizen, Checklisten und erledigten Aufgaben.
  Suche und Filter gelten auch im Druck.

## [1.8.0] – 2026-12-22

### Neu

- **Kalenderdatei (ICS):** **Exportieren …** im Kalender speichert offene Aufgaben mit Fälligkeit aus
  den gewählten Plänen als Datei für Proton Kalender und andere Kalenderprogramme, mit Plan, Notizen und
  Checkliste.

## [1.7.0] – 2026-12-22

### Neu

- **Verschieben und Kopieren zwischen Plänen:** **Verschieben / Kopieren …** in den Details bringt
  eine Aufgabe in einen anderen Plan oder legt dort eine offene Kopie an, mit Wahl des Buckets.
  Bezeichnungen werden nach dem Namen zugeordnet, fehlende angelegt. Der Hinweis danach öffnet die
  Aufgabe mit **Anzeigen** im Zielplan.

## [1.6.0] – 2026-12-22

### Neu

- **Schnellerfassung in Übersicht und Kalender:** Neue Aufgaben lassen sich direkt in der
  Übersicht (Eingabezeile mit Plan, Datum, **Heute** und **Morgen**) und am Kalendertag (**+**)
  anlegen, ohne in den Plan zu wechseln. Die Taste **N** wirkt jetzt auch dort. Der zuletzt so
  verwendete Plan ist vorausgewählt.

### Behoben

- **Uhrzeit der Erinnerung:** Das Eingabefeld verlor nach der ersten Ziffer den Fokus und
  speicherte eine falsche Uhrzeit. Jetzt lässt sie sich in einem Zug tippen, etwa „0600“ für 06:00.

## [1.5.0] – 2026-12-21

### Neu

- **Infobereich und tägliche Erinnerung:** Meine Aufgaben zeigt ein Symbol neben der Uhr und
  läuft nach dem X im Hintergrund weiter; beendet wird über das Symbol. Auf Wunsch startet es mit
  Windows. Einmal am Tag erinnert eine Windows-Benachrichtigung an heute fällige und überfällige
  Aufgaben; ein Klick öffnet die Übersicht. Einstellbar unter **Start und Erinnerung**.

### Behoben

- **Wiederholung über die API:** Fehlten beim Setzen einer Wiederholung `until`, `interval` oder
  `weekdays`, antwortete der Server mit einem Fehler. Jetzt gelten die Standardwerte. Die
  Oberfläche war nicht betroffen.

## [1.4.0] – 2026-12-20

### Neu

- **Kalender:** Neue Ansicht in der Seitenleiste mit den offenen Aufgaben aller Pläne an ihrem
  Fälligkeitstag, als Monat oder Woche. Aufgaben lassen sich mit Maus oder Tastatur auf einen
  anderen Tag ziehen; ein Beginndatum rückt mit. Einzelne Pläne sind ausblendbar.

### Geändert

- **Breiteres Detailfenster:** Die Details einer Aufgabe nutzen jetzt rund 40 % der Fensterbreite,
  bis zum Doppelten der bisherigen Breite. In kleinen Fenstern bleibt es so schmal wie bisher.

## [1.3.0] – 2026-12-19

### Neu

- **Links an Aufgaben:** In den Details einer Aufgabe lassen sich Links speichern und per Klick
  öffnen: Webseiten, OneNote-Notizen, gespeicherte E-Mails (`.eml`, `.msg`), Dokumente und
  Ordner. Karte und Übersicht zeigen 🔗 mit der Anzahl. Wiederkehrende Aufgaben geben ihre
  Links weiter. Adressen einzelner Mails aus Proton Mail öffnen sich in der Proton-App.
  Programme, Skripte und Netzwerkpfade (`\\server\…`) sind gesperrt.
- **Fensterposition merken:** Das Programmfenster öffnet mit der Größe und Position vom letzten
  Beenden, auch maximiert. Fehlt der damalige Monitor, holt Windows das Fenster auf den
  Bildschirm zurück. Gespeichert wird in `<Datenordner>\fenster.json`; wer die Datei löscht,
  bekommt wieder die Standardgröße in der Bildschirmmitte.

## [1.2.0] – 2026-12-08

### Neu

- **Wiederkehrende Aufgaben:** In den Details einer Aufgabe stellt **Wiederholen** ein, wie oft
  sie wiederkommt – täglich, an Werktagen, wöchentlich, alle 2 Wochen, monatlich, jährlich oder
  benutzerdefiniert (alle *n* Tage/Wochen/Monate/Jahre, bei Wochen mit Wochentagen), optional
  mit **Endet am**. Beim Abhaken legt Meine Aufgaben die nächste Aufgabe an (Titel, Notizen,
  Priorität, Bezeichnungen, Checkliste wieder offen) und meldet das kurz. Verpasste Termine
  werden übersprungen. Wird das Abhaken zurückgenommen, verschwindet die noch unveränderte neue
  Aufgabe wieder. Wiederkehrende Aufgaben tragen **↻** auf Karte, Liste und Übersicht.

### Geändert

- Lange Checklisten-Einträge brechen im Seitenpanel um, statt am rechten Rand abgeschnitten zu
  werden – auch schon beim Eintippen. Enter speichert weiterhin; eingefügte Zeilenumbrüche
  werden zu Leerzeichen.
- Enter beim Bearbeiten eines Checklisten-Eintrags speichert und setzt den Cursor ins Feld für
  neue Einträge; das Feld bleibt dabei im sichtbaren Bereich.
- **Darstellung:** „Wie Windows“ zeigt, was gerade gilt – etwa „Wie Windows (hell)“ – und
  wechselt sofort mit, wenn Windows umschaltet. Ein kurzer Hinweis im Menü erklärt die Option.

### Behoben

- Eine Sicherung mit ungültigen Verweisen zwischen den Daten wird beim Wiederherstellen mit einer
  verständlichen Meldung abgelehnt statt mit einem internen Fehler.

## [1.1.0] – 2026-12-08

### Neu

- **Übersicht:** neue Ansicht ganz oben in der Seitenleiste. Sie zeigt die offenen Aufgaben
  aller aktiven Pläne, gruppiert nach Fälligkeit (Überfällig, Heute, Diese Woche, Später, Ohne
  Datum). Man kann dort suchen, abhaken (die Aufgabe bleibt durchgestrichen stehen, bis man die
  Ansicht verlässt) und die Details im Seitenpanel bearbeiten. War die Ansicht zuletzt offen,
  startet das Programm wieder damit.
- **Ladeanzeige beim Start:** Gleich nach dem Doppelklick erscheint „Meine Aufgaben startet …“,
  bis das Programmfenster da ist. Vor allem der erste Start nach dem Hochfahren dauert einige
  Sekunden – jetzt sieht man sofort, dass etwas passiert.

### Geändert

- Das Programm heißt in Fenstertitel, Seitenleiste und Meldungen jetzt **Meine Aufgaben**
  (mit Leerzeichen). Die Desktop-Verknüpfung und der Projektordner heißen weiter MeineAufgaben.

## [1.0.0] – 2026-12-06

Erste Version. MeineAufgaben verwaltet Aufgaben in Plänen und Buckets nach dem Vorbild von
Microsoft Planner. Es läuft komplett auf dem eigenen PC: keine Cloud, kein Benutzerkonto.

### Neu

- **Programmfenster** mit Desktop-Verknüpfung. Ein Doppelklick startet das Programm. Ein
  zweiter Doppelklick holt das offene Fenster nach vorne, statt das Programm noch einmal zu
  starten.
- **Pläne:** anlegen, umbenennen, einfärben, archivieren und wiederherstellen, löschen. Der
  zuletzt geöffnete Plan ist beim nächsten Start wieder da, sein Name steht im Fenstertitel.
- **Buckets** als Spalten: anlegen, umbenennen, nach links oder rechts verschieben, löschen.
- **Bezeichnungen:** farbige Schlagworte je Plan, mit Farben, die hell und dunkel gut lesbar
  sind.
- **Aufgaben:**
  - Karten mit Priorität, Fortschritt, Fälligkeit (überfällig rot, heute hervorgehoben) und
    Stand der Checkliste
  - Detailbereich, der sich selbst speichert: Titel, Notizen, Bucket, Fortschritt,
    Priorität, Beginn und Fälligkeit, Bezeichnungen
  - Checkliste mit bis zu 20 Einträgen
  - Abhaken, erledigte Aufgaben einklappen
  - Löschen mit 5 Sekunden „Rückgängig“
- **Verschieben** von Aufgaben mit der Maus und mit der Tastatur, innerhalb eines Buckets und
  zwischen Buckets.
- **Ansicht Liste:** alle Aufgaben eines Plans als Tabelle, nach jeder Spalte sortierbar.
- **Filter:** nach Fälligkeit, Priorität, Fortschritt und Bezeichnungen.
- **Suche** in Titel und Notizen. Ansicht, Filter und Sortierung merkt sich das Programm je
  Plan.
- **Tastenkürzel:** **N** für eine neue Aufgabe, **/** für die Suche.
- **Darstellung** hell, dunkel oder wie Windows.
- **Sicherungen:**
  - automatisch beim Start, einmal am Tag (die neuesten 14 bleiben)
  - automatisch vor jedem Umbau der Datenbank durch ein Update
  - von Hand
  - Wiederherstellen aus der Liste oder aus einer Datei; der jetzige Stand wird vorher
    gesichert
- **Anleitung** in [docs/anleitung.md](docs/anleitung.md).

### Behoben

- Wurde das Programm innerhalb der 5 Sekunden nach dem Löschen einer Aufgabe geschlossen oder
  neu geladen, war die Aufgabe beim nächsten Start wieder da. Jetzt wird sie auch dann
  gelöscht.

### Sicherheit

- Das Programm ist nur auf diesem PC erreichbar. Fremde Webseiten und andere Programme
  kommen nicht an die Daten: Sitzungsgeheimnis je Start, Pflicht-Header, feste Liste
  erlaubter Herkünfte, Schutzregeln gegen eingeschleusten Code.
- Sicherungen aus fremder Quelle werden vor dem Wiederherstellen streng geprüft.
- Security-Scan des ganzen Projekts vor der Veröffentlichung, vier Befunde (einer mittel,
  drei niedrig), alle behoben:
  - Die Prüfung von Sicherungen auf fremden Code hängt nicht mehr von der Groß- und
    Kleinschreibung ab.
  - Beim Wiederherstellen übernimmt das Programm nur noch die Daten. Den Aufbau der Datenbank
    legt es selbst frisch an.
  - Sicherungsdateien werden nur noch mit Größenbegrenzung entpackt.
  - Nach einer fehlgeschlagenen Migration bleiben keine Arbeitsdateien mehr liegen.
- Die verwendeten Pakete haben keine bekannten Lücken. Dependabot meldet neue Lücken und
  schlägt Updates vor.

Einzelheiten: [docs/sicherheit.md](docs/sicherheit.md).

[Unreleased]: https://github.com/Piestinger66/MeineAufgaben/compare/v1.10.0...HEAD
[1.10.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.10.0
[1.9.2]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.9.2
[1.9.1]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.9.1
[1.9.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.9.0
[1.8.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.8.0
[1.7.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.7.0
[1.6.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.6.0
[1.5.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.5.0
[1.4.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.4.0
[1.3.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.3.0
[1.2.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.2.0
[1.1.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.1.0
[1.0.0]: https://github.com/Piestinger66/MeineAufgaben/releases/tag/v1.0.0
