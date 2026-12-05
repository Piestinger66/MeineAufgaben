# MeineAufgaben – Anleitung

Diese Anleitung wächst mit jeder neuen Funktion.

## Starten

Doppelklick auf **MeineAufgaben** auf dem Desktop. Beim ersten Start oder nach einer
Aktualisierung baut das Programm zuerst die Oberfläche, das kann einige Sekunden dauern.

Das Programm läuft immer nur einmal gleichzeitig. Ein zweiter Doppelklick holt das offene
Fenster nach vorne.

Geht das Fenster nicht auf, erscheint eine Meldung. Die Einzelheiten stehen in
`data\logs\start.log`.

## Pläne

Ein Plan sammelt die Aufgaben zu einem Thema, etwa „Haushalt“ oder „Garten“. Links in der
Seitenleiste stehen alle Pläne. Mit **+ Neuer Plan** legst du einen an: Namen eingeben, Enter
drücken. Ein Klick auf einen Plan öffnet ihn. Beim nächsten Start ist der zuletzt geöffnete
Plan wieder da, und sein Name steht im Fenstertitel.

Das kleine Dreieck neben dem Plannamen öffnet das **Planmenü**:

- **Umbenennen**: neuen Namen eingeben, Enter speichert, Esc bricht ab. Ein leerer Name wird
  nicht gespeichert.
- **Farbe**: der Punkt vor dem Plan in Seitenleiste und Kopfzeile nimmt die Farbe an.
- **Archivieren**: der Plan wandert in der Seitenleiste nach unten unter „Archiviert“ und
  bekommt das Kennzeichen „Archiviert“. **Wiederherstellen** im selben Menü holt ihn zurück.
- **Plan löschen**: löscht den Plan mit allen Buckets und Aufgaben. Vorher kommt eine
  Rückfrage. Gelöschte Pläne lassen sich nicht zurückholen.

## Buckets

Buckets sind die Spalten eines Plans, zum Beispiel „Zu erledigen“, „In Arbeit“ und „Warten
auf“. Ein neuer Plan beginnt mit „Zu erledigen“. Mit **+ Bucket hinzufügen** rechts kommt
eine Spalte dazu.

Das Menü **…** oben an jeder Spalte bietet **Umbenennen**, **Nach links**, **Nach rechts** und
**Bucket löschen**. Beim Löschen verschwinden auch alle Aufgaben darin, deshalb fragt das
Programm vorher nach.

## Bezeichnungen

Bezeichnungen sind farbige Schlagworte wie „Einkauf“ oder „Dringend“, die du später an
Aufgaben hängst. Sie gehören zu einem Plan. Du verwaltest sie im Planmenü unter
**Bezeichnungen …**: Name und Farbe wählen, **Hinzufügen** klicken. Bestehende Bezeichnungen
kannst du dort direkt umbenennen und umfärben. Das **✕** löscht eine Bezeichnung nach einer
Rückfrage; sie verschwindet dann auch von allen Aufgaben.

## Aufgaben

**Anlegen:** **+ Aufgabe hinzufügen** oben in einem Bucket, Titel eingeben, Enter. Die neue
Aufgabe steht oben im Bucket.

**Die Karte** zeigt die Bezeichnungen als farbige Chips, darunter den Titel und eine Zeile mit
Hinweisen: ‼ dringend, ! wichtig, ↓ niedrig, ◐ in Arbeit, das Fälligkeitsdatum und ☑ mit den
erledigten Einträgen der Checkliste (etwa 1/3). Ein überfälliges Datum ist rot, ein heute
fälliges hervorgehoben.

**Abhaken:** Der Kreis links auf der Karte markiert die Aufgabe als erledigt. Sie wandert
unten in den Bucket unter **Erledigt (…)**; ein Klick darauf klappt die erledigten Aufgaben auf.
Ein Klick auf den Haken öffnet sie wieder.

**Verschieben mit der Maus:** Karte greifen und an die gewünschte Stelle ziehen, im selben
Bucket oder in einen anderen.

**Verschieben mit der Tastatur:** Mit Tab zur Karte gehen (zur Karte selbst, nicht zu
Kreis oder Titel), dann:

- **Leertaste** nimmt die Karte auf,
- **Pfeil hoch/runter** verschiebt sie im Bucket,
- **Tab** bzw. **Umschalt+Tab** bringt sie in den nächsten bzw. vorigen Bucket,
- **Leertaste** legt sie ab, **Esc** ebenso.

**Details:** Ein Klick auf den Titel (oder Enter darauf) öffnet rechts die Details. Alles
speichert sich selbst: Titel und Notizen beim Verlassen des Feldes, Bucket, Fortschritt und
Priorität sofort, ein Datum kurz nach der Eingabe. Ein Klick auf eine Bezeichnung hängt sie an
oder nimmt sie ab. Liegt der Beginn nach dem Fälligkeitsdatum, erscheint oben eine Meldung,
und das Feld zeigt wieder den gespeicherten Wert. **✕** oder Esc schließt die Details.

**Checkliste:** Eintrag eingeben, Enter. Das Kästchen hakt ab, das ✕ daneben löscht den
Eintrag. Höchstens 20 Einträge je Aufgabe.

**Löschen:** **Aufgabe löschen** unten in den Details. Die Aufgabe verschwindet sofort, unten
erscheint für 5 Sekunden **Rückgängig**. Danach ist sie endgültig weg.

## Hell und dunkel

MeineAufgaben richtet sich nach der Windows-Einstellung (Einstellungen → Personalisierung →
Farben → „Modus auswählen“). Eine eigene Umschaltung im Programm kommt später.

## Deine Daten

Alle Daten liegen im Ordner `data` im Programmordner. Es geht nichts ins Internet.
