"""Kalenderdatei (iCalendar, RFC 5545) aus ganztägigen Terminen schreiben – reine Logik.

Texte sind Eingaben des Nutzers oder stammen aus einer Sicherung: Keiner darf eine neue Zeile
der Datei beginnen, sonst ließen sich Einträge einschleusen.
"""

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

LINE_BYTES = 75  # ohne Zeilenende; längere Zeilen gehen nach CRLF + Leerzeichen weiter

_NEWLINES = re.compile(r"\r\n?")
# Steuerzeichen (außer Tab und \n) und Unicode-Zeilentrenner
_CONTROL = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029]")
_ESCAPES = str.maketrans({"\\": "\\\\", ";": "\\;", ",": "\\,", "\n": "\\n"})


@dataclass(frozen=True)
class Event:
    uid: str
    day: date
    title: str
    description: str = ""


def _escape(text: str) -> str:
    return _CONTROL.sub("", _NEWLINES.sub("\n", text)).translate(_ESCAPES)


def _fold(line: str) -> str:
    """Bricht nach höchstens 75 Bytes um, ohne ein Zeichen zu zerteilen."""
    parts: list[str] = []
    start = size = 0
    for index, char in enumerate(line):
        width = len(char.encode("utf-8"))
        if size + width > LINE_BYTES:
            parts.append(line[start:index])
            start, size = index, 1  # das Leerzeichen der Folgezeile zählt mit
        size += width
    parts.append(line[start:])
    return "\r\n ".join(parts)


def _day(value: date) -> str:
    return value.isoformat().replace("-", "")  # strftime("%Y") füllt Jahre < 1000 nicht auf


def _event_lines(event: Event, stamp: str) -> Iterator[str]:
    yield "BEGIN:VEVENT"
    yield f"UID:{_escape(event.uid)}"
    yield f"DTSTAMP:{stamp}"
    yield f"DTSTART;VALUE=DATE:{_day(event.day)}"
    if event.day < date.max:  # ohne Ende dauert ein ganztägiger Termin einen Tag
        yield f"DTEND;VALUE=DATE:{_day(event.day + timedelta(days=1))}"
    yield f"SUMMARY:{_escape(event.title)}"
    if event.description:
        yield f"DESCRIPTION:{_escape(event.description)}"
    yield "TRANSP:TRANSPARENT"
    yield "END:VEVENT"


def calendar_text(events: Iterable[Event], now: datetime) -> str:
    """now: Zeitpunkt des Exports, mit Zeitzone."""
    stamp = now.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//MeineAufgaben//Aufgaben//DE",
        "CALSCALE:GREGORIAN",
    ]
    for event in events:
        lines.extend(_event_lines(event, stamp))
    lines.append("END:VCALENDAR")
    return "".join(f"{_fold(line)}\r\n" for line in lines)
