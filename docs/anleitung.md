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

## Hell und dunkel

MeineAufgaben richtet sich nach der Windows-Einstellung (Einstellungen → Personalisierung →
Farben → „Modus auswählen“). Eine eigene Umschaltung im Programm kommt später.

## Deine Daten

Alle Daten liegen im Ordner `data` im Programmordner. Es geht nichts ins Internet.
