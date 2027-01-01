# Sicherheit

## Sicherheitsmodell

MeineAufgaben läuft nur auf diesem PC und lauscht ausschließlich auf `127.0.0.1`. Fremde
Host-Namen werden abgewiesen (Schutz gegen DNS-Rebinding).

Wer die API benutzen will, braucht ein Sitzungs-Cookie. Das gibt es nur mit einem Geheimnis,
das bei jedem Start neu entsteht und nur das Programmfenster bzw. der Datenordner kennt.
Ändernde Anfragen brauchen zusätzlich den Header `X-MeineAufgaben` und einen Origin aus einer
festen Liste. Damit können weder fremde Webseiten noch andere Programme auf anderen
localhost-Ports Daten lesen oder ändern.

Jede Antwort trägt eine strenge Content-Security-Policy gegen eingeschleusten Code in der
Oberfläche.

Sicherungen aus fremder Quelle (Datei-Upload) durchlaufen vor dem Wiederherstellen eine
Prüfkette:
- nur ZIP mit `stored`/`deflated` und Größenlimit beim Entpacken
- keine Trigger oder Views (unabhängig von Groß-/Kleinschreibung)
- `trusted_schema=OFF`
- Integritätstest der Datenbank (`integrity_check`), Schemavergleich und `foreign_key_check`

In die Live-Datenbank kommen nur die Zeilen der eigenen Tabellen, das Schema baut die eigene
Migration frisch auf.

Links an Aufgaben öffnet der Server mit dem Windows-Standardprogramm. Weil Windows dabei auch
Programme starten würde, gilt eine Positivliste: Webadressen, `onenote:`-Links, bekannte
Dokumenttypen und vorhandene Ordner. Netzwerkpfade sind gesperrt, weil schon der Zugriff die
Windows-Anmeldung an einen fremden Server senden kann. Aus demselben Grund dürfen
`onenote:`-Links nur auf OneDrive, SharePoint Online oder ein lokales Laufwerk zeigen.

Geprüft wird beim Speichern und erneut vor jedem Öffnen, damit auch Links aus einer fremden
Sicherung nicht durchrutschen. Die Oberfläche übergibt nur die Nummer des Links, nie ein Ziel.
Adressen einzelner Mails auf `mail.proton.me` gehen an die Proton-App; den Aufruf baut das
Programm selbst aus der geprüften Kennung, gespeicherte `proton-inbox:`-Adressen lehnt es ab.

Der Autostart ist ein Eintrag `MeineAufgaben` unter
`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, nur für das eigene Windows-Konto. Er
enthält genau `"<uvw.exe>" run --project "<backend>" meineaufgaben-start --hintergrund`, gebaut
aus festen Pfaden der Installation; die Oberfläche schaltet nur an oder aus. Den Zustand liest
das Programm jedes Mal aus der Registry. Die Einstellungen dazu (`/api/settings/reminder`,
`/api/settings/autostart`) stehen hinter Sitzung, Header und Origin; die Uhrzeit muss streng
`HH:MM` sein.

Ein zweiter Start meldet sich beim laufenden Programm nur mit einer festen Fensternachricht an
dessen verborgenes Symbolfenster („Fenster zeigen“); Daten oder Befehle gehen dabei nicht über.
Benachrichtigungen und Tooltip zeigen Aufgabentitel als reinen Text, gekürzt auf die Grenzen von
Windows.

Unterprozesse (Frontend-Build, Ladeanzeige beim Start, Desktop-Verknüpfung) laufen mit festen
Befehlen; Eingaben aus der Oberfläche fließen nie ein. Die Desktop-Verknüpfung legt ein festes
PowerShell-Skript an. Es bekommt die Pfade über Umgebungsvariablen, damit Sonderzeichen darin
das Skript nicht verändern können.

## Security-Scan vor Version 1.0

- **Datum:** 2026-12-06
- **Werkzeug:** Claude Security, Stufe *medium*
- **Umfang:** ganzes Repository (Backend, Frontend, Migrationen, Start/Fenster, Build/CI).
  Nicht untersucht wurden Tests, Dokumentation und gebaute Dateien.
- **Ergebnis:** 4 bestätigte Befunde (0 kritisch, 0 hoch, 1 mittel, 3 niedrig), alle behoben

| Nr. | Schwere | Bereich | Befund | Ergebnis |
|---|---|---|---|---|
| F1 | mittel | Wiederherstellen | Prüfung auf fremden Code in der Sicherung (Trigger/Views) beachtete die Groß-/Kleinschreibung | behoben, Prüfung jetzt unabhängig von der Schreibweise |
| F2 | niedrig | Wiederherstellen | Schemavergleich ließ abweichende Definitionen eigener Objekte durch | behoben, Schema entsteht frisch per Migration, nur Zeilen werden übernommen |
| F3 | niedrig | Sicherungsliste/Wiederherstellen | Entpacken ohne Größenbegrenzung bei seltenen Kompressionsverfahren | behoben, nur `stored`/`deflated`, Entpacken mit Obergrenze |
| F4 | niedrig | Migration | Nach fehlgeschlagener Migration blieben Arbeitsdateien liegen | behoben, Verbindung wird immer geschlossen, Reste werden beim Start entfernt |

Jede Korrektur ist durch einen Test abgesichert, der vorher fehlschlug.

## Security-Scans seit Version 1.0

Seit Version 1.0 prüft Claude Security nur noch die Änderungen, aufgeteilt nach Ordnern.

| Datum | Geprüfte Änderungen | Stufe | Ergebnis |
|---|---|---|---|
| 2026-12-08 | `c0e90f2` bis `f5ccf2f` (Version 1.2.0) | *medium* | 0 Befunde |
| 2026-12-19 | `f5ccf2f` bis `e645c5e` (kurz vor Version 1.3.0) | *low*, `domain` und `services` (Link-Logik) zusätzlich *medium* | 1 Befund (niedrig), behoben |
| 2026-12-20 | `e645c5e` bis `c5ed50d` (Version 1.4.0), Server und Oberfläche | *medium* | 0 Befunde |
| 2026-12-21 | `c5ed50d` bis `8d5fe4f` (Plan 11: Infobereich, Autostart, Erinnerung), in vier Teilen: Autostart und Einstellungen, Infobereich und Hintergrund, Fenster und Start, Oberfläche | *medium* | 0 Befunde |
| 2026-12-22 | `8d5fe4f` bis `7d3c6ea` (Schnellerfassung, Uhrzeitfeld; vor Version 1.6.0), alle Dateien | *medium* | 0 Befunde |
| 2026-12-22 | `7d3c6ea` bis `4e51641` (Plan 13: Verschieben und Kopieren; vor Version 1.7.0), alle Dateien | *medium* | 0 Befunde |
| 2026-12-22 | `4e51641` bis `ab6c566` (Plan 14: Kalenderdatei exportieren; vor Version 1.8.0), in fünf Teilen: Kalenderdatei, Endpunkt, Einstellungen und Fenster, Abruf im Frontend, Dialog und Kalenderansicht | *medium* | 0 Befunde |
| 2026-12-22 | `ab6c566` bis `cdfc071` (Plan 15: Drucken und PDF; vor Version 1.9.0), in zwei Teilen: `backend/meineaufgaben`, `frontend/src` | *medium* | 0 Befunde |
| 2027-01-01 | `cdfc071` bis `5b7425e` (Paket-Updates, Versionen 1.9.1 und 1.9.2, Erledigte löschen; vor Version 1.10.0), alle Dateien | *medium* | 0 Befunde |

Der Befund vom 2026-12-19: Die Prüfung der OneNote-Server ließ getarnte Namen durch, zum
Beispiel `sharepoınt.com` mit „ı“ statt „i“. Seit `3c22ed3` gelten nur noch ASCII-Zeichen. Tests,
die vorher fehlschlugen, sichern das ab; die Korrektur selbst wurde nicht erneut gescannt.

Bis einschließlich 2026-12-21 und beim Scan von Plan 14 wurden Tests, Dokumentation und
Abhängigkeiten nicht untersucht, beim Scan von Plan 15 Backend-Tests, Dokumentation und
Abhängigkeiten. Der nächste Scan beginnt bei `5b7425e`.

## Abhängigkeiten

Stand 2027-01-01:
- `npm audit` im Frontend: 0 Lücken
- `pip-audit` über die Sperrdatei des Backends: 0 Lücken
- Dependabot-Warnmeldungen: 0 offen

Dependabot ist eingeschaltet: Es meldet neue Lücken und schlägt wöchentlich Updates als
Pull-Request vor. Übernommen wird davon nichts automatisch.
