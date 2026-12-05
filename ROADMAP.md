# MeineAufgaben – Roadmap

Entwurf: [docs/design.md](docs/design.md). Jeder Plan liefert für sich lauffähige, getestete
Software und liegt unter `docs/plans/`. ✓ = erledigt.

## MVP (v1.0)

| Plan | Inhalt | Ergebnis |
|---|---|---|
| 1 – Fundament ✓ | Backend-Gerüst, Sicherheit (Sitzungsgeheimnis, strikte Origin, CSP), Doppelstart-Sperre, vollständiges Datenbankschema mit Migration, Programmfenster, Desktop-Verknüpfung, Frontend-Gerüst mit Farbvariablen (hell/dunkel nach Windows), CI, Dependabot | Leeres Programmfenster startet per Doppelklick |
| 2 – Pläne, Buckets, Bezeichnungen ✓ | API und Oberfläche: Seitenleiste mit Plänen, Planmenü, Buckets als Spalten, Bezeichnungen mit Farbpalette (hell/dunkel, Kontrasttest), Fenstertitel mit Planname | Pläne und leere Boards anlegen und gestalten |
| 3 – Aufgaben und Board ✓ | Aufgaben-API, Karten, Seitenpanel mit Autospeichern, Checkliste, Bezeichnungen zuordnen, Drag & Drop (Bibliothek vorher vorlegen), Abhaken, erledigte einklappen, Löschen mit Rückgängig | Planner-Board voll nutzbar |
| 4 – Liste, Filter, Suche, Einstellungen ✓ | Ansicht Liste, Filter (Fälligkeit, Priorität, Bezeichnung, Fortschritt), Suche, Tastenkürzel, Einstellungen serverseitig (Hell/Dunkel/Wie Windows, Filter je Plan) | Alle MVP-Ansichten |
| 5 – Sicherungen und Beispielplan | Automatische Sicherung beim Start und vor Migrationen, Sicherungen verwalten, Wiederherstellen mit Prüfkette (Trigger/Views ablehnen, Schema vergleichen), Beispielplan für Tests | Daten sind geschützt |
| 6 – Release | Benutzeranleitung vervollständigen, Security-Scan, Befunde beheben, Version 1.0 | v1.0 |

**Wichtig:** Bis Plan 5 darf es nur die eine Grundschema-Migration geben. Ab dann sichert das
Programm vor jeder Migration automatisch.

## Später

- Plan-übergreifende Ansicht „Meine Aufgaben“
- Zeitplan-/Kalenderansicht, dann Proton-Kalender (voraussichtlich ICS über `task.uid`)
- Wiederkehrende Aufgaben
- Diagramme
- Dateianhänge
