"""Kalenderdatei schreiben (Plan 14): Format nach RFC 5545."""

import time
from datetime import UTC, date, datetime

from meineaufgaben.domain.ics import Event, calendar_text

STAMP = datetime(2026, 12, 22, 9, 30, tzinfo=UTC)


def event(**fields):
    return Event(**{"uid": "u-1", "day": date(2026, 12, 31), "title": "Titel"} | fields)


def unfold(text):
    return text.replace("\r\n ", "").split("\r\n")


def lines(**fields):
    return unfold(calendar_text([event(**fields)], STAMP))


def test_whole_file():
    assert calendar_text([event(description="Plan: Auto")], STAMP) == "\r\n".join(
        [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//MeineAufgaben//Aufgaben//DE",
            "CALSCALE:GREGORIAN",
            "BEGIN:VEVENT",
            "UID:u-1",
            "DTSTAMP:20261222T093000Z",
            "DTSTART;VALUE=DATE:20261231",
            "DTEND;VALUE=DATE:20270101",
            "SUMMARY:Titel",
            "DESCRIPTION:Plan: Auto",
            "TRANSP:TRANSPARENT",
            "END:VEVENT",
            "END:VCALENDAR",
            "",
        ]
    )


def test_special_characters_are_escaped():
    assert r"SUMMARY:a\, b\; c\\n" in lines(title="a, b; c\\n")


def test_text_cannot_start_a_new_line():
    evil = "x\r\nEND:VEVENT\rBEGIN:VEVENT\nUID:2\x00\x0b\x85\u2028y"
    result = lines(uid=evil, title=evil, description=evil)
    safe = r"x\nEND:VEVENT\nBEGIN:VEVENT\nUID:2y"
    assert [f"UID:{safe}", f"SUMMARY:{safe}", f"DESCRIPTION:{safe}"] == [
        line for line in result if "2y" in line
    ]
    assert result.count("BEGIN:VEVENT") == result.count("END:VEVENT") == 1


def test_long_lines_are_folded_without_splitting_characters():
    title = "Größe 👍 " * 40
    text = calendar_text([event(title=title)], STAMP)
    raw = text.encode("utf-8").split(b"\r\n")
    assert max(len(line) for line in raw) <= 75
    for line in raw:
        line.decode("utf-8")  # kein Zeichen zerteilt
    assert f"SUMMARY:{title}" in unfold(text)


def test_dates_at_the_edges():
    assert "DTSTART;VALUE=DATE:00010101" in lines(day=date.min)
    last = lines(day=date.max)
    assert "DTSTART;VALUE=DATE:99991231" in last
    assert not any(line.startswith("DTEND") for line in last)


def test_large_export_stays_fast():
    events = [event(uid=str(i), description="ä,;\n" * 2500) for i in range(200)]
    start = time.perf_counter()
    assert calendar_text(events, STAMP).count("BEGIN:VEVENT") == 200
    assert time.perf_counter() - start < 10
