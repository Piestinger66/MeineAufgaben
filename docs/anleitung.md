# Meine Aufgaben – Anleitung

Diese Anleitung beschreibt Version 1.9.

## Starten

Doppelklick auf **MeineAufgaben** auf dem Desktop. Beim ersten Start oder nach einer
Aktualisierung baut das Programm zuerst die Oberfläche, das kann einige Sekunden dauern.

Bis das Programmfenster da ist, zeigt ein kleines Fenster „Meine Aufgaben startet …“. Der
erste Start nach dem Hochfahren des PCs dauert länger als die folgenden, weil Windows die
Programmdateien erst von der Festplatte lesen und vom Virenschutz prüfen lassen muss.

Das Programm läuft immer nur einmal gleichzeitig. Ein zweiter Doppelklick holt das offene
Fenster nach vorne.

Welche Version läuft, steht unten in der Seitenleiste („Version …“).

Geht das Fenster nicht auf, erscheint eine Meldung, siehe [Wenn das Programm nicht
startet](#wenn-das-programm-nicht-startet).

## Pläne

Ein Plan sammelt die Aufgaben zu einem Thema, etwa „Haushalt“ oder „Garten“. Links in der
Seitenleiste stehen alle Pläne. Mit **+ Neuer Plan** legst du einen an: Namen eingeben, Enter
drücken. Ein Klick auf einen Plan öffnet ihn. Beim nächsten Start ist der zuletzt geöffnete
Plan wieder da (oder die [Übersicht](#übersicht) bzw. der [Kalender](#kalender), falls das
zuletzt offen war), und sein Name steht im Fenstertitel.

Das kleine Dreieck neben dem Plannamen öffnet das **Planmenü**:

- **Umbenennen**: neuen Namen eingeben, Enter speichert, Esc bricht ab. Ein leerer Name wird
  nicht gespeichert.
- **Farbe**: der Punkt vor dem Plan in Seitenleiste und Kopfzeile nimmt die Farbe an.
- **Archivieren**: der Plan wandert in der Seitenleiste nach unten unter „Archiviert“ und
  bekommt das Kennzeichen „Archiviert“. **Wiederherstellen** im selben Menü holt ihn zurück.
- **Erledigte löschen**: löscht alle erledigten Aufgaben des Plans auf einmal. Die Zahl
  dahinter zeigt, wie viele es sind. Vorher kommt eine Rückfrage, ein **Rückgängig** gibt es danach
  nicht. Auch Erledigtes, das Filter oder Suche gerade ausblenden, wird gelöscht. Offene Aufgaben
  bleiben, auch die nächste Aufgabe einer Wiederholung.
- **Plan löschen**: löscht den Plan mit allen Buckets, Bezeichnungen und Aufgaben. Vorher kommt eine
  Rückfrage. Gelöschte Pläne lassen sich nicht zurückholen.

## Buckets

Buckets sind die Spalten eines Plans, zum Beispiel „Zu erledigen“, „In Arbeit“ und „Warten
auf“. Ein neuer Plan beginnt mit „Zu erledigen“. Mit **+ Bucket hinzufügen** rechts kommt
eine Spalte dazu.

Das Menü **⋯** oben an jeder Spalte bietet **Umbenennen**, **Nach links**, **Nach rechts** und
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
und das Feld zeigt wieder den gespeicherten Wert. **✕** oder Esc schließt die Details. Unter
den Datumsfeldern stellst du ein, ob sich die Aufgabe wiederholt – siehe
[Wiederkehrende Aufgaben](#wiederkehrende-aufgaben).

**Links:** **Link hinzufügen** speichert einen Verweis, auf Wunsch mit eigenem Namen. Ein Klick
öffnet ihn im passenden Programm, ✎ ändert ihn, ✕ entfernt ihn. So kommt das Ziel hinein:

- **Webseite:** Adresse mit `https://` einfügen.
- **OneNote:** Rechtsklick auf Seite oder Absatz, Link kopieren, einfügen.
- **E-Mail in Proton Mail:** Die Mail im Browser auf `mail.proton.me` öffnen und die Adresse aus
  der Adresszeile einfügen (die Proton-App zeigt keine Adresse an). Der Klick öffnet die Mail in
  der Proton-App, ohne installierte App im Browser. Bei mehreren Konten muss in der App das
  Konto offen sein, zu dem die Mail gehört.
- **E-Mail aus anderen Programmen:** Als Datei speichern (`.eml` oder `.msg`), im Explorer mit
  Rechtsklick **Als Pfad kopieren**, einfügen. Windows braucht ein Programm, das solche Dateien
  anzeigt, etwa Outlook oder Thunderbird. Proton Mail kann das nicht.
- **Datei oder Ordner:** ebenfalls **Als Pfad kopieren**.

Gespeichert wird nur der Verweis, nicht die Datei: Wird sie verschoben oder umbenannt, findet
der Link sie nicht mehr, und in den Sicherungen ist sie nicht enthalten. Erlaubt sind E-Mails,
PDF, Office-Dokumente, Texte und Bilder, aber keine Programme. Statt Netzwerkpfaden
(`\\server\…`) ein verbundenes Laufwerk verwenden, etwa `Z:\…`.

**Checkliste:** Eintrag eingeben, Enter. Das Kästchen hakt ab, das ✕ daneben löscht den
Eintrag. Höchstens 20 Einträge je Aufgabe.

**In einen anderen Plan verschieben oder kopieren:** **Verschieben / Kopieren …** unten in den
Details, auch in Übersicht und Kalender. Zielplan und Bucket wählen, dann **Verschieben** oder
**Kopieren**. Die Aufgabe steht danach oben im Bucket; **Anzeigen** im Hinweis unten öffnet sie dort.

- Beim Verschieben bleibt alles erhalten, auch Fortschritt und Wiederholung.
- Eine Kopie ist wieder offen, samt allen Einträgen der Checkliste. Termine, Wiederholung, Notizen
  und Links übernimmt sie. Kopieren geht auch im selben Plan.
- Bezeichnungen werden nach dem Namen zugeordnet; fehlt eine im Zielplan, wird sie dort angelegt.

**Löschen:** **Aufgabe löschen** unten in den Details. Die Aufgabe verschwindet sofort, unten
erscheint für 5 Sekunden **Rückgängig**. Danach ist sie endgültig weg. Schließt du das
Programm vorher, wird sie trotzdem gelöscht. Alle erledigten Aufgaben eines Plans auf einmal löscht
der Eintrag **Erledigte löschen** im [Planmenü](#pläne).

## Wiederkehrende Aufgaben

Für Aufgaben, die immer wieder anstehen – Müll rausbringen, Monatsabrechnung, Geburtstage.

**Einstellen:** In den Details unter **Wiederholen** eine Auswahl treffen: Täglich, An Werktagen
(Montag bis Freitag), Wöchentlich, Alle 2 Wochen, Monatlich, Jährlich oder **Benutzerdefiniert**.
Benutzerdefiniert bietet „Alle *n* Tage / Wochen / Monate / Jahre“ (1 bis 99), bei Wochen dazu
die Wochentage (Mo … So). Darunter steht in Worten, was eingestellt ist, etwa „Wiederholt sich
alle 2 Wochen am Mo und Do“. **Nie** schaltet die Wiederholung wieder aus.

Eine Wiederholung braucht ein Fälligkeitsdatum. Hat die Aufgabe noch keines, gilt heute.
Löschst du das Fälligkeitsdatum, fällt die Wiederholung weg; unten erscheint dazu ein Hinweis.

**Erkennen:** Wiederkehrende Aufgaben tragen **↻** neben dem Datum – auf der Karte, in der
Liste und in der Übersicht. Mit der Maus darauf zeigt sich die Regel.

**Abhaken:** Hakst du eine wiederkehrende Aufgabe ab (oder setzt den Fortschritt auf Erledigt),
legt Meine Aufgaben sofort die nächste an und meldet unten kurz „Nächste Aufgabe am … angelegt“.
Die neue Aufgabe steht oben im selben Bucket, mit Titel, Notizen, Priorität, Bezeichnungen und
Checkliste (alle Einträge wieder offen). Ein Beginndatum rückt um denselben Abstand mit.

Der nächste Termin folgt dem Rhythmus ab dem Fälligkeitsdatum. Hast du eine Aufgabe länger
liegen lassen, werden verpasste Termine übersprungen: Die neue Aufgabe ist frühestens heute
fällig, nie in der Vergangenheit.

**Versehentlich abgehakt?** Nimm den Haken wieder weg. Hast du die neue Aufgabe noch nicht
angefasst, verschwindet sie wieder. Hast du sie schon bearbeitet, bleibt sie – und die Serie
läuft mit ihr weiter; die zurückgenommene Aufgabe verliert dann ihre Wiederholung, damit nicht
zwei Serien nebeneinander laufen.

**Endet am:** Optional das letzte mögliche Datum der Serie. Liegt der nächste Termin danach,
entsteht keine neue Aufgabe mehr, und unten steht „Letzte Aufgabe der Serie erledigt“.

**Monatsende:** „Monatlich“ wiederholt sich am Tag des Fälligkeitsdatums. Gibt es diesen Tag in
einem Monat nicht (31. im April, 30. im Februar), ist die Aufgabe am letzten Tag des Monats
fällig – im Monat danach aber wieder am 31.

**Löschen** einer wiederkehrenden Aufgabe beendet die Serie. Hat der Plan schon die Höchstzahl
an Aufgaben, wird beim Abhaken keine neue angelegt; ein Hinweis sagt das.

## Ansicht Liste

Oben rechts schaltet **Board | Liste** um. Die Liste zeigt alle Aufgaben des Plans in einer
Tabelle, auch die erledigten (durchgestrichen). Ein Klick auf einen Spaltenkopf sortiert danach,
ein zweiter Klick dreht die Reihenfolge um. Aufgaben ohne Datum stehen beim Sortieren nach
Datum immer unten. Der Kreis hakt ab, der Titel öffnet die Details. **+ Aufgabe hinzufügen**
über der Tabelle legt die Aufgabe im ersten Bucket an.

## Filter und Suche

**Filter** öffnet vier Gruppen: Fälligkeit (Überfällig, Heute, Diese Woche – Montag bis
Sonntag –, Ohne Datum), Priorität, Fortschritt und Bezeichnungen. Innerhalb einer Gruppe reicht
ein Treffer („Dringend **oder** Wichtig“), zwischen den Gruppen muss alles passen („Dringend
**und** Bezeichnung Finanzen“). Die Zahl am Knopf zeigt, wie viele Häkchen gesetzt sind.

**Suchen** findet Aufgaben, deren Titel oder Notizen alle eingegebenen Wörter enthalten –
Groß- und Kleinschreibung egal. **Esc** im Suchfeld leert es.

Solange Filter oder Suche Aufgaben ausblenden, steht oben **Filter aktiv: x von y Aufgaben**.
Im Board ist das Ziehen dann aus, damit nichts zwischen ausgeblendete Aufgaben rutscht.
**Filter und Suche löschen** zeigt wieder alles. Eine neu angelegte Aufgabe bleibt sichtbar,
bis du Filter oder Suche änderst.

Ansicht, Filter und Sortierung merkt sich Meine Aufgaben **je Plan**, auch nach einem Neustart.
Die Suche beginnt jedes Mal leer.

## Übersicht

Die **Übersicht** ganz oben in der Seitenleiste zeigt, was ansteht: alle offenen Aufgaben aus
allen Plänen auf einen Blick. Aufgaben aus archivierten Plänen und erledigte Aufgaben erscheinen
hier nicht.

Die Aufgaben stehen in Gruppen nach Fälligkeit:

- **Überfällig** – das Fälligkeitsdatum ist vorbei
- **Heute**
- **Diese Woche** – nach heute bis einschließlich Sonntag
- **Später**
- **Ohne Datum** – zunächst eingeklappt; ein Klick auf die Überschrift klappt sie auf

Leere Gruppen fehlen. Innerhalb einer Gruppe steht die früheste Fälligkeit oben, bei gleichem
Datum die höhere Priorität, dann der Titel nach dem Alphabet. Jede Zeile zeigt, zu welchem Plan
die Aufgabe gehört (Farbpunkt und Name).

- **Abhaken:** Der Kreis hakt die Aufgabe ab. Sie bleibt durchgestrichen stehen, solange du in
  der Ansicht bleibst – ein zweiter Klick öffnet sie wieder, falls du dich verklickt hast. Wenn
  du die Ansicht verlässt, verschwindet sie.
- **Details:** Ein Klick auf den Titel öffnet das Seitenpanel wie im Plan. Den Bucket kannst du
  dort nur innerhalb des eigenen Plans wechseln. Änderst du das Fälligkeitsdatum, wandert die
  Aufgabe erst nach dem Schließen des Panels in die passende Gruppe.
- **Löschen** funktioniert wie im Plan, mit einigen Sekunden **Rückgängig**.
- **Suchen** wie im Plan (Taste **/**), **Esc** leert das Suchfeld. Filter gibt es hier nicht – die
  Gruppen ersetzen den Fälligkeitsfilter.
- **Schnell erfassen:** In der Zeile **Neue Aufgabe…** über den Gruppen (Taste **N**) Titel
  eingeben, Plan wählen, Enter. Eine Fälligkeit ist freiwillig: Datum eintragen oder **Heute**
  bzw. **Morgen** anklicken, ein zweiter Klick nimmt sie wieder weg. Plan und Datum bleiben für
  die nächste Aufgabe stehen, **Esc** leert Titel und Datum. Die neue Aufgabe leuchtet kurz auf
  und liegt im Plan ganz oben im ersten Bucket. Passt sie nicht zur Suche, bleibt sie trotzdem
  sichtbar, bis du die Ansicht verlässt. Vorausgewählt ist der Plan, in dem du zuletzt so eine
  Aufgabe angelegt hast.

War die Übersicht zuletzt offen, startet Meine Aufgaben beim nächsten Mal wieder damit.

## Kalender

Der **Kalender** in der Seitenleiste zeigt die offenen Aufgaben aller Pläne an ihrem
Fälligkeitstag. Hat eine Aufgabe nur ein Beginndatum, steht sie an diesem Tag. Aufgaben ganz ohne
Datum findest du in der [Übersicht](#übersicht). Der Balken links an der Aufgabe hat die Farbe
des Plans, Überfälliges ist rot. Mit der Maus darauf erscheinen Titel und Plan.

- **Blättern:** **‹** und **›** wechseln den Zeitraum, **Heute** springt zurück.
- **Monat | Woche:** Die Woche zeigt alle Aufgaben mit vollem Titel. Im Monat steht an vollen
  Tagen etwa „+3 mehr“; ein Klick darauf öffnet die Woche.
- **Auf einen anderen Tag ziehen:** Aufgabe greifen und am gewünschten Tag ablegen, das ändert die
  Fälligkeit. Ein Beginndatum rückt um denselben Abstand mit. Auf einen Tag in einem anderen
  Zeitraum verschiebst du über das Datum in den Details.
- **Mit der Tastatur ziehen:** Mit Tab zur Aufgabe gehen (nicht zu Kreis oder Titel),
  **Leertaste** nimmt sie auf, **Tab** bzw. **Umschalt+Tab** bringt sie zum nächsten bzw. vorigen
  Tag, **Leertaste** oder **Esc** legt sie ab.
- **Schnell erfassen:** Fährst du mit der Maus über einen Tag (oder gehst mit Tab dorthin),
  erscheint links oben ein **+**. Es öffnet ein kleines Feld: Titel eingeben, Plan wählen, Enter –
  die Aufgabe ist an diesem Tag fällig. Das Feld bleibt für die nächste offen; **Esc** oder ein
  Klick daneben schließt es. Taste **N** öffnet es am heutigen Tag. Zur Wahl stehen nur
  eingeblendete Pläne.
- **Pläne:** Hier blendest du einzelne Pläne aus. Der Knopf zeigt dann etwa „Pläne (2 von 3)“.
- **Abhaken, Details, Löschen und Suchen** funktionieren wie in der Übersicht. Gesucht wird nur im
  gezeigten Zeitraum.

Von wiederkehrenden Aufgaben siehst du nur den aktuellen Termin, der nächste erscheint nach dem
Abhaken.

Ansicht (Monat oder Woche) und ausgeblendete Pläne merkt sich das Programm. Der Kalender öffnet
immer beim heutigen Tag. In schmalen Fenstern und neben den Details lässt er sich waagrecht
verschieben.

### In einen anderen Kalender übernehmen

**Exportieren …** oben im Kalender speichert deine offenen Aufgaben mit Fälligkeit als Kalenderdatei
(`.ics`), etwa für Proton Kalender. Hinter jedem Plan steht, wie viele Aufgaben er beisteuert. Nicht
gewünschte Pläne hakst du ab; beim Speichern merkt sich das Programm die Auswahl. Suche und ausgeblendete
Pläne spielen keine Rolle.

Jede Aufgabe wird ein ganztägiger Termin am Fälligkeitstag, mit Plan, Notizen und Checkliste in der
Beschreibung. Links sind nicht dabei. Von wiederkehrenden Aufgaben kommt nur der aktuelle Termin mit.

**In Proton Kalender importieren:** Lege dort am besten einen eigenen Kalender „Aufgaben“ an und
importiere die Datei in den Einstellungen in diesen Kalender.

- **Die Datei ist eine Momentaufnahme.** Spätere Änderungen kommen erst mit dem nächsten Export und
  Import an. Proton ändert dabei die vorhandenen Termine, statt sie zu verdoppeln.
- **Erledigtes und Gelöschtes bleibt im anderen Kalender stehen.** Zum Aufräumen den Kalender „Aufgaben“
  dort löschen, neu anlegen und frisch importieren.
- **Die Datei ist nicht verschlüsselt.** Lösche sie nach dem Import aus dem Ordner „Downloads“.

## Drucken und PDF

**Drucken …** (oder **Strg+P**) gibt es im Board, in der Liste und in der Übersicht. Gedruckt wird, was
die Ansicht gerade zeigt:

- **Board:** nach Buckets untereinander, leere entfallen
- **Liste:** als Tabelle in der eingestellten Sortierung
- **Übersicht:** nach Fälligkeit, auch die Gruppe **Ohne Datum**, wenn sie eingeklappt ist

Im Dialog wählst du, ob **Notizen und Checklisten** und **Erledigte Aufgaben** mit aufs Papier kommen. Das
Programm merkt sich die Wahl beim Drucken. In der Übersicht gibt es nur offene Aufgaben; was du dort
gerade abgehakt hast, wird nicht gedruckt.

Danach öffnet sich die Druckvorschau. Für ein PDF klappst du dort die Liste **Drucker** auf und wählst
**Als PDF speichern** oder **Microsoft Print to PDF**.

- **Suche und Filter gelten auch im Druck.** Oben auf dem Blatt steht dann etwa „Gefiltert: 5 von 12
  Aufgaben“.
- **Überfälliges** ist fett. Gedruckt wird immer hell, auch bei dunkler Darstellung.
- **„Es wird auf die Druckerverbindung gewartet“:** Windows erreicht deinen Standarddrucker nicht, etwa
  weil er aus ist. **Abbrechen** führt trotzdem zur Vorschau. Lädt sie endlos, wähle in der Liste
  **Drucker** einen anderen Eintrag.
- **Ein PDF ist nicht verschlüsselt.** Bedenke das, wenn du es weitergibst oder liegen lässt.

## Tastenkürzel

- **N** – neue Aufgabe (Board: im ersten Bucket, Liste: über der Tabelle, Übersicht: in der
  Eingabezeile, Kalender: am heutigen Tag)
- **/** – in die Suche springen (auch in Übersicht und Kalender)
- **Strg+P** – drucken (nicht im Kalender), auch während du tippst

**N** und **/** wirken nicht, während du in ein Feld tippst.

## Hell und dunkel

Unten in der Seitenleiste wählt **Darstellung** (der Eintrag mit **◐**) zwischen **Wie Windows** (folgt Einstellungen →
Personalisierung → Farben → „Modus auswählen“), **Hell** und **Dunkel**. Die Wahl bleibt
gespeichert. Bei **Wie Windows** steht dahinter, was gerade gilt, etwa „Wie Windows (hell)“.
Steht Windows auf hell, sieht **Wie Windows** deshalb genauso aus wie **Hell**; der Unterschied
zeigt sich erst, wenn Windows auf dunkel umschaltet.

## Infobereich, Autostart und Erinnerung

Solange Meine Aufgaben läuft, steht sein Symbol rechts unten neben der Uhr. Mit der Maus darauf
siehst du den Stand, etwa „Meine Aufgaben – heute 3 fällig, 1 überfällig“. Ein Klick auf das
Symbol öffnet das Fenster, ein Rechtsklick zeigt **Öffnen** und **Beenden**.

- **X am Fenster** blendet das Programm nur aus, es läuft im Infobereich weiter. Beim ersten
  Mal erklärt das ein Hinweis. Ganz beendet wird es über **Beenden** im Symbolmenü.
- **Desktop-Verknüpfung:** Läuft das Programm schon, holt ein Doppelklick das (auch
  ausgeblendete) Fenster nach vorne, statt ein zweites zu starten.

Unten in der Seitenleiste öffnet **Start und Erinnerung** die Einstellungen dazu. Jede Änderung
gilt sofort.

- **Mit Windows starten:** Meine Aufgaben startet nach der Anmeldung unsichtbar, ohne Fenster
  und Ladeanzeige, nur mit dem Symbol. Standard ist aus. Abschalten geht hier oder im
  Task-Manager unter **Autostart von Apps**. Im Browserbetrieb ist der Schalter gesperrt.
- **Tägliche Erinnerung um …:** Ab dieser Uhrzeit (Standard 08:00) kommt einmal am Tag eine
  Windows-Benachrichtigung, wenn Aufgaben heute fällig oder überfällig sind. Sie nennt die Anzahl
  und bis zu drei Titel. Ein Klick darauf öffnet die Übersicht. Gezählt werden offene Aufgaben
  aktiver Pläne; ist nichts fällig, kommt keine Meldung. Die Uhrzeit lässt sich ohne Doppelpunkt
  tippen: „0600“ ergibt 06:00. Gespeichert wird sie mit Enter, beim Verlassen des Feldes oder beim
  Schließen.

War der PC zur Uhrzeit aus, kommt die Erinnerung beim nächsten Start. Stellst du die Uhrzeit auf
später, wirst du am selben Tag zur neuen Zeit noch einmal erinnert. Erscheint gar keine
Benachrichtigung, prüfe in Windows, ob **Nicht stören** an ist (Klick auf die Uhr oder
Einstellungen → System → Benachrichtigungen).

Ohne Infobereich, etwa im Browserbetrieb, beendet das X das Programm wie bisher.

## Deine Daten

Alle Daten liegen im Ordner `data` im Programmordner. Es geht nichts ins Internet.

- `data\aufgaben.db` – deine Pläne und Aufgaben
- `data\backups` – die Sicherungen
- `data\logs\start.log` – Protokoll des letzten Starts

Den Ordner `data` nicht von Hand ändern, während das Programm läuft. Wie das Programm deine
Daten schützt, steht in [sicherheit.md](sicherheit.md).

## Sicherungen

Meine Aufgaben sichert deine Daten **automatisch**:

- **beim Start**, höchstens einmal am Tag. Die neuesten 14 dieser Sicherungen bleiben, ältere
  löscht das Programm selbst.
- **vor einem Update**, wenn eine neue Programmversion die Datenbank umbauen muss. Klappt diese
  Sicherung nicht, startet das Programm nicht (lieber kein Update als eines ohne Sicherung).

Unten in der Seitenleiste öffnet **Sicherungen** die Übersicht mit Datum, Anlass, Zahl der
Aufgaben und Größe. Oben steht der Ordner `data\backups`. Von dort kannst du Sicherungen auf
einen USB-Stick oder in die Cloud kopieren.

- **Jetzt sichern** legt eine Sicherung von Hand an. Sie bleibt, bis du sie selbst löschst.
- **Wiederherstellen** ersetzt **alle** Pläne durch den Stand der Sicherung. Vorher sichert das
  Programm den jetzigen Stand (Anlass „Vor Wiederherstellen“), du kannst also zurück. Danach
  lädt die Oberfläche neu.
- **Aus Datei wiederherstellen …** nimmt eine Sicherungsdatei von woanders, zum Beispiel nach
  einem PC-Wechsel (höchstens 100 MB).
- **Löschen** entfernt eine Sicherung endgültig (mit Rückfrage).

Jede Sicherung wird vor dem Wiederherstellen geprüft. Beschädigte Dateien, Sicherungen aus einer
neueren Programmversion oder Dateien mit unerwartetem Inhalt lehnt das Programm mit einer Meldung
ab, deine Daten bleiben dann unverändert. Eine beschädigte Sicherung steht in der Übersicht als
„beschädigt“ und lässt sich nicht wiederherstellen.

## Aktualisieren

Eine neue Version holst du im Programmordner mit PowerShell:

```powershell
git pull
```

Danach wie gewohnt per Doppelklick starten. Das Programm baut die Oberfläche neu, und
das kann beim ersten Start etwas dauern. Muss die Datenbank umgebaut werden, sichert es
vorher automatisch (Anlass „Vor Update“). Deine Daten im Ordner `data` bleiben dabei
unberührt.

## Wenn das Programm nicht startet

- **„Meine Aufgaben ist bereits geöffnet“:** Das Programm läuft schon, schau in die
  Taskleiste und neben die Uhr. Es kann immer nur einmal gleichzeitig laufen. Läuft es
  ausgeblendet im Infobereich, holt ein Doppelklick auf die Verknüpfung nur das Fenster nach vorne.
- **Im Task-Manager heißt es anders:** Läuft Meine Aufgaben ohne Fenster, steht es im
  Task-Manager unter Umständen als „Ahnengrün“ (mit dessen Symbol), obwohl Ahnengrün gar nicht
  geöffnet ist. Beide Desktop-Verknüpfungen starten über dasselbe Hilfsprogramm `uvw.exe`, und
  Windows nimmt Namen und Symbol der ersten Verknüpfung, die es dazu findet. Das ist nur eine
  Anzeigefrage. Zum Beenden besser **Beenden** im Symbolmenü neben der Uhr nehmen.
- **Eine andere Fehlermeldung:** Die Einzelheiten stehen in `data\logs\start.log`. Diese
  Datei hilft bei der Fehlersuche.
- **„… Node.js (npm) wurde nicht gefunden“:** Node.js fehlt, wird aber nach einem Update zum
  Neubau der Oberfläche gebraucht. Siehe README, Abschnitt „Werkzeuge installieren“.
- **Nach einem Update startet es nicht:** Hat die Sicherung vor dem Umbau der Datenbank
  nicht geklappt, startet das Programm absichtlich nicht. Die Meldung nennt den Grund (zum
  Beispiel zu wenig Platz auf der Festplatte). Ursache beheben, dann erneut starten.
