# MeineAufgaben – Roadmap

Entwurf: [docs/design.md](docs/design.md). Jeder Plan liefert für sich lauffähige, getestete
Software und liegt unter `docs/plans/`. ✓ = erledigt.

## MVP (v1.0) ✓ erledigt

| Plan | Inhalt | Ergebnis |
|---|---|---|
| 1 – Fundament ✓ | Backend-Gerüst, Sicherheit (Sitzungsgeheimnis, strikte Origin, CSP), Doppelstart-Sperre, vollständiges Datenbankschema mit Migration, Programmfenster, Desktop-Verknüpfung, Frontend-Gerüst mit Farbvariablen (hell/dunkel nach Windows), CI, Dependabot | Leeres Programmfenster startet per Doppelklick |
| 2 – Pläne, Buckets, Bezeichnungen ✓ | API und Oberfläche: Seitenleiste mit Plänen, Planmenü, Buckets als Spalten, Bezeichnungen mit Farbpalette (hell/dunkel, Kontrasttest), Fenstertitel mit Planname | Pläne und leere Boards anlegen und gestalten |
| 3 – Aufgaben und Board ✓ | Aufgaben-API, Karten, Seitenpanel mit Autospeichern, Checkliste, Bezeichnungen zuordnen, Drag & Drop (Bibliothek vorher vorlegen), Abhaken, erledigte einklappen, Löschen mit Rückgängig | Planner-Board voll nutzbar |
| 4 – Liste, Filter, Suche, Einstellungen ✓ | Ansicht Liste, Filter (Fälligkeit, Priorität, Bezeichnung, Fortschritt), Suche, Tastenkürzel, Einstellungen serverseitig (Hell/Dunkel/Wie Windows, Filter je Plan) | Alle MVP-Ansichten |
| 5 – Sicherungen und Beispielplan ✓ | Automatische Sicherung beim Start und vor Migrationen, Sicherungen verwalten, Wiederherstellen mit Prüfkette (Trigger/Views ablehnen, Schema vergleichen), Beispielplan für Tests | Daten sind geschützt |
| 6 – Release ✓ | Benutzeranleitung vervollständigen, Security-Scan, Befunde beheben, Version 1.0 | v1.0 |

**Wichtig:** Seit Plan 5 sichert das Programm vor jeder Migration automatisch (`vor-update`).

## Nach 1.0

| Plan | Inhalt | Ergebnis |
|---|---|---|
| 7 – Übersicht ✓ | Ansicht „Übersicht“ über alle aktiven Pläne: offene Aufgaben nach Fälligkeit gruppiert (Überfällig, Heute, Diese Woche, Später, Ohne Datum), Suche, Abhaken, Seitenpanel; zuletzt offene Ansicht wird gemerkt | Tagesblick „Was steht an?“ – v1.1 |
| 8 – Wiederkehrende Aufgaben ✓ | Wiederholung je Aufgabe (täglich, Werktage, wöchentlich, alle 2 Wochen, monatlich, jährlich, benutzerdefiniert mit Wochentagen, optional „Endet am“); Abhaken legt die nächste Aufgabe an, Zurücknehmen nimmt sie wieder weg; ↻ auf Karte, Liste und Übersicht | Routinen laufen von selbst weiter – v1.2 |
| 9 – Links an Aufgaben ✓ | Je Aufgabe Links auf Webseiten, OneNote-Notizen, gespeicherte E-Mails, Dokumente und Ordner; öffnen per Klick mit Positivliste; 🔗 auf Karte und Übersicht | Unterlagen sind einen Klick entfernt – v1.3 |
| 10 – Kalender ✓ | Ansicht „Kalender“ über alle aktiven Pläne: Monat und Woche, offene Aufgaben am Fälligkeitstag, Verschieben per Drag & Drop, Pläne ausblenden, Suche | Termine auf einen Blick – v1.4 |
| 11 – Infobereich und Erinnerungen ✓ | Symbol neben der Uhr, X blendet aus, Autostart mit Windows, tägliche Windows-Benachrichtigung zu fälligen und überfälligen Aufgaben, Klick öffnet die Übersicht; Dialog „Start und Erinnerung“ | Erinnert, auch wenn das Fenster zu ist – v1.5 |
| 12 – Schnellerfassung ✓ | Neue Aufgabe direkt in der Übersicht (Eingabezeile mit Datum) und am Kalendertag („+“), mit Wahl des Plans; Taste N; zuletzt verwendeter Plan vorausgewählt | Aufgaben dort anlegen, wo man gerade schaut – v1.6 |
| 13 – Verschieben und Kopieren ✓ | Aufgabe aus den Details in einen anderen Plan verschieben oder als offene Kopie anlegen, mit Wahl des Buckets; Bezeichnungen werden nach Namen zugeordnet oder angelegt; Hinweis mit „Anzeigen“ | Aufgaben wandern mit, ohne Neuerfassen – v1.7 |
| 14 – ICS-Export ✓ | „Exportieren …“ im Kalender: offene Aufgaben mit Fälligkeit aus gewählten Plänen als Kalenderdatei, mit Plan, Notizen und Checkliste | Fälligkeiten auch in Proton Kalender sehen – v1.8 |
| 15 – Drucken und PDF ✓ | „Drucken …“ und Strg+P in Board, Liste und Übersicht: eigene Druckansicht, nach Buckets bzw. Fälligkeit gegliedert, wahlweise mit Notizen, Checklisten und Erledigtem; Suche und Filter gelten auch im Druck | Aufgaben auf Papier mitnehmen oder als PDF ablegen – v1.9 |
