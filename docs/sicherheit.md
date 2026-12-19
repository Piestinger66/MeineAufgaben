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
- Schemavergleich und `foreign_key_check`

In die Live-Datenbank kommen nur die Zeilen der eigenen Tabellen, das Schema baut die eigene
Migration frisch auf.

Links an Aufgaben öffnet der Server mit dem Windows-Standardprogramm. Weil Windows dabei auch
Programme starten würde, gilt eine Positivliste: Webadressen, `onenote:`-Links, bekannte
Dokumenttypen und vorhandene Ordner. Netzwerkpfade sind gesperrt, weil schon der Zugriff die
Windows-Anmeldung an einen fremden Server senden kann. Aus demselben Grund dürfen
`onenote:`-Links nur auf OneDrive, SharePoint Online oder ein lokales Laufwerk zeigen. Geprüft wird beim Speichern und erneut
vor jedem Öffnen, damit auch Links aus einer fremden Sicherung nicht durchrutschen. Die
Oberfläche übergibt nur die Nummer des Links, nie ein Ziel. Adressen einzelner Mails auf
`mail.proton.me` gehen an die Proton-App; den Aufruf baut das Programm selbst aus der geprüften
Kennung, gespeicherte `proton-inbox:`-Adressen lehnt es ab.

Das Programm ruft keine Shell auf. Unterprozesse (Frontend-Build, Desktop-Verknüpfung) laufen
mit festen Argumentlisten ohne Benutzereingaben.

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

## Abhängigkeiten

Stand 2026-12-06:
- `npm audit` im Frontend: 0 Lücken
- `pip-audit` über die Sperrdatei des Backends: 0 Lücken
- Dependabot-Warnmeldungen: 0 offen

Dependabot ist eingeschaltet: Es meldet neue Lücken und schlägt wöchentlich Updates als
Pull-Request vor. Übernommen wird davon nichts automatisch.
