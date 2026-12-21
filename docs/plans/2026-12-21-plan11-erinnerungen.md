# Plan 11 – Infobereich und Erinnerungen

> **Für KI-Werkzeuge:** Mit dem Skill `executing-plans` Schritt für Schritt abarbeiten, testgetrieben
> (`test-driven-development`). Schritte sind Checkboxen (`- [ ]`). Commits nur nach Freigabe durch
> den Nutzer.

**Ziel:** Meine Aufgaben läuft auf Wunsch ab der Windows-Anmeldung im Infobereich und erinnert
einmal am Tag per Windows-Benachrichtigung an fällige Aufgaben.

**Aufbau:** Reine Logik (`services/reminder.py`) entscheidet, ob und was gemeldet wird. `tray.py`
legt per `ctypes` ein Symbol im Infobereich an (Menü, Sprechblase = Benachrichtigung, Klicks).
`autostart.py` pflegt den Eintrag unter `HKCU\…\Run`. `window.py` verbindet alles: verborgener
Start, X blendet aus, Beenden über das Symbol, Erinnerungs-Thread. Keine neue Abhängigkeit, keine
Migration.

Entwurf: [design.md](../design.md), Abschnitt „Erweiterung: Infobereich und Erinnerungen (Plan 11)“.

**Stand des Codes hier:** geschrieben am 2026-12-21 auf Basis von `8eb85b6`; noch nicht erprobt.
Stellen, die erst am echten Fenster sicher sind, stehen unter „Beim Umsetzen prüfen“.

## Dateien

| Datei | Aufgabe |
|---|---|
| `backend/meineaufgaben/services/reminder.py` (neu) | fällig? Zählung, Meldungstext, Tooltip |
| `backend/meineaufgaben/autostart.py` (neu) | Autostart-Eintrag lesen, setzen, löschen |
| `backend/meineaufgaben/tray.py` (neu) | Symbol, Menü, Sprechblase, Signal vom zweiten Start |
| `backend/meineaufgaben/background.py` (neu) | Erinnerungs-Thread und Steuerung „ausblenden/zeigen/beenden“ |
| `schemas.py`, `services/settings.py`, `api/settings.py`, `main.py` | Einstellungen `reminder`, Autostart-API |
| `window.py`, `launcher.py` | `--hintergrund`, Schließen, Symbol, Signal an laufende Instanz |
| `frontend/src/components/StartupDialog.svelte` (neu) | Schalter und Uhrzeit |
| `App.svelte`, `lib/api/settings.ts`, `lib/types.ts`, `lib/labels.de.ts`, `lib/overview.ts` (neu) | Einbindung, Haken „Übersicht zeigen“ |
| Tests: `test_reminder.py`, `test_autostart.py`, `test_tray.py`, `test_background.py`, `test_api_settings_reminder.py` (neu), `test_window.py`, `test_launcher.py` | |
| `docs/anleitung.md`, `CHANGELOG.md`, `ROADMAP.md`, `README.md` | Doku |

## Entscheidungen

- **Eigener Dialog statt Menüeinträgen.** Eine Uhrzeit-Eingabe in einem Menü ist mit der Tastatur
  umständlich. In der Fußzeile kommt neben „Sicherungen“ ein Knopf **Start und Erinnerung**, der
  einen kleinen Dialog öffnet (wie der Sicherungsdialog).
- **Unsichtbares Fenster statt reinem Nachrichtenfenster** für das Symbol: Nur Fenster der obersten
  Ebene bekommen die Rundrufe `TaskbarCreated` (Explorer neu gestartet → Symbol neu anlegen) und
  `WM_QUERYENDSESSION`. `IsWindowVisible` ist für dieses Fenster immer falsch; `_window_of_process`
  übersieht es daher wie gewollt.
- **Zweiter Start signalisiert statt zu suchen.** Ein ausgeblendetes Fenster ist nicht sichtbar, die
  bisherige Suche (`_window_of_process`) fände es nicht. Der zweite Start sucht das Symbolfenster
  über seinen Klassennamen, erlaubt dem laufenden Prozess den Vordergrund
  (`AllowSetForegroundWindow`) und schickt `WM_SHOW_WINDOW`. Ohne Symbol bleibt der bisherige Weg.
- **Ein einziger `closing`-Haken.** pywebview ruft alle Haken auf, und schon ein `False` bricht ab.
  Der bisherige `flush_before_close` würde beim Ausblenden das Fenster zerstören. Deshalb entscheidet
  ein Haken (`close_or_hide`): ausblenden, oder Lage merken und wie bisher leeren und schließen.
- **Herunterfahren blockiert nicht zusätzlich.** Ein Unterklassen-Haken (`SetWindowSubclass`) am
  WinForms-Fenster sieht `WM_QUERYENDSESSION`, bevor WinForms `FormClosing` auslöst, und setzt
  „beendet wird“. Danach läuft der bisherige Weg (Lage merken, Löschfrist ≤ 3 s), wie heute.
- **Erinnerung im Server-Prozess**, nicht im Frontend: Sie muss auch bei verborgenem Fenster und
  noch nicht geladener Oberfläche laufen. Sie liest über `app.state.sessionmaker`.
- **Klick auf die Erinnerung** setzt `current_view` auf `my_tasks` (wirkt beim nächsten Laden) und
  ruft zusätzlich den Haken `__meineaufgabenShowOverview` (wirkt sofort, wenn die Seite geladen ist).
- **Autostart-Zustand nur in der Registry.** `available: false`, wenn `uvw.exe` nicht zu finden ist
  oder im Browserbetrieb (Entwicklung); der Schalter ist dann gesperrt.
- **Hinweis beim ersten Ausblenden** als Sprechblase des Symbols, nicht als Dialog.

### Beim Umsetzen prüfen (am echten Fenster)

1. pywebview `hidden=True` zeigt das Fenster kurz mit `Opacity 0` und blendet es aus (gelesen in
   `webview/platforms/winforms.py`); prüfen, dass nichts aufblitzt und die Seite lädt.
2. Sprechblase erscheint unter Windows 11 als Benachrichtigung mit App-Symbol; Klick liefert
   `NIN_BALLOONUSERCLICK`. Falls die Benachrichtigung im Info-Center statt als Banner landet
   (Fokus-Assistent), ist das Windows-Verhalten und kein Fehler.
3. `window.show()` aus dem Symbol-Thread holt das Fenster nach vorne (sonst `bring_to_front`).
4. Abmelden/Herunterfahren mit verborgenem Fenster: kein Hängen.

## Sicherheit

| Gefahr | Abwehr |
|---|---|
| Fremder Befehl im Autostart | Wert nur aus festen Pfaden (`uvw.exe`, Backend-Ordner) und festen Argumenten; keine Eingabe aus der Oberfläche; `winreg`, keine Shell; Pfade in Anführungszeichen |
| Zugriff anderer Programme auf die neuen Endpunkte | Sitzung, Pflicht-Header und Origin wie überall (Test: 401 ohne Sitzung) |
| Unsinnige Werte | Uhrzeit nur `HH:MM` (00:00–23:59), unbekannte Felder 422; kaputter gespeicherter Wert → Standard |
| Signal von fremden Programmen an das Symbolfenster | Es kann nur „Fenster zeigen“ auslösen – keine Daten, keine Befehle |
| Text in der Benachrichtigung | reiner Text in `szInfo`, Steuerzeichen zu Leerzeichen, auf Windows-Grenzen gekürzt; keine Toast-XML |
| Abhängigkeiten | keine neuen |

Security-Scan der Änderungen vor dem Release (Aufgabe 9, Start nach Bestätigung).

---

## Aufgabe 1: Erinnerungslogik

**Dateien:** neu `backend/meineaufgaben/services/reminder.py`, `backend/tests/test_reminder.py`

- [ ] **Schritt 1: Tests schreiben** – `backend/tests/test_reminder.py`

```python
"""Tägliche Erinnerung: wann sie fällig ist und was sie sagt."""

from dataclasses import dataclass
from datetime import date, datetime

import pytest

from meineaufgaben.schemas import ReminderSetting
from meineaufgaben.services import reminder

TODAY = date(2026, 12, 21)


@dataclass
class FakeTask:
    title: str
    due_date: date | None
    id: int = 0


def at(hour, minute=0, day=TODAY):
    return datetime(day.year, day.month, day.day, hour, minute)


ON = ReminderSetting(enabled=True, time="08:00")


@pytest.mark.parametrize(
    ("now", "last", "expected"),
    [
        (at(7, 59), None, False),  # vor der Uhrzeit
        (at(8, 0), None, True),  # genau zur Uhrzeit
        (at(15, 30), None, True),  # PC war um 8 aus
        (at(9), TODAY, False),  # heute schon erinnert
        (at(9), date(2026, 12, 20), True),  # gestern erinnert
    ],
)
def test_is_due(now, last, expected):
    assert reminder.is_due(now, ON, last) is expected


def test_switched_off_is_never_due():
    assert reminder.is_due(at(9), ReminderSetting(enabled=False, time="08:00"), None) is False


def test_summary_counts_today_and_overdue_but_not_later_or_undated():
    tasks = [
        FakeTask("Später", date(2026, 12, 22), 1),
        FakeTask("Heute", TODAY, 2),
        FakeTask("Ohne", None, 3),
        FakeTask("Alt", date(2026, 12, 1), 4),
    ]
    summary = reminder.summarize(tasks, TODAY)
    assert (summary.due_today, summary.overdue) == (1, 1)
    assert summary.titles == ("Alt", "Heute")  # älteste zuerst


def test_message_lists_counts_and_up_to_three_titles():
    tasks = [FakeTask(f"T{i}", TODAY, i) for i in range(5)] + [
        FakeTask("Alt", date(2026, 12, 1), 9)
    ]
    title, text = reminder.message(reminder.summarize(tasks, TODAY))
    assert title == "Meine Aufgaben"
    assert text == "Heute fällig: 5 · Überfällig: 1\nAlt, T0, T1, …"


def test_message_leaves_out_zero_counts():
    _, text = reminder.message(reminder.summarize([FakeTask("A", TODAY)], TODAY))
    assert text == "Heute fällig: 1\nA"


def test_nothing_due_means_no_message():
    assert reminder.message(reminder.summarize([FakeTask("A", None)], TODAY)) is None


def test_message_is_plain_and_fits_windows_limits():
    long_title = "x" * 300 + "\n\tumgebrochen"
    _, text = reminder.message(reminder.summarize([FakeTask(long_title, TODAY)], TODAY))
    assert len(text) <= reminder.INFO_MAX
    assert "\t" not in text and text.count("\n") == 1
    assert text.endswith("…")


def test_tooltip():
    assert reminder.tooltip(reminder.summarize([], TODAY)) == "Meine Aufgaben"
    tasks = [FakeTask("A", TODAY), FakeTask("B", date(2026, 12, 1))]
    assert (
        reminder.tooltip(reminder.summarize(tasks, TODAY))
        == "Meine Aufgaben – heute 1 fällig, 1 überfällig"
    )
```

- [ ] **Schritt 2: Laufen lassen, muss scheitern** – `cd backend; uv run pytest tests/test_reminder.py -q`
  Erwartet: `ImportError` (`ReminderSetting`, `reminder`).

- [ ] **Schritt 3: Schema ergänzen** – in `schemas.py` hinter `CalendarView`:

```python
ReminderTime = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]


class ReminderSetting(Input):
    """Tägliche Erinnerung: an/aus und Uhrzeit (Ortszeit, HH:MM)."""

    enabled: bool = True
    time: ReminderTime = "08:00"


class AutostartSetting(Input):
    enabled: bool


class AutostartState(Output):
    """available: false im Browserbetrieb oder wenn uvw.exe fehlt – dann kein Schalter."""

    available: bool
    enabled: bool
```

- [ ] **Schritt 4: Umsetzen** – `backend/meineaufgaben/services/reminder.py`

```python
"""Tägliche Erinnerung: reine Logik ohne Windows und ohne Datenbank.

Welche Aufgaben übergeben werden, entscheidet der Aufrufer (offene Aufgaben aktiver Pläne,
services.tasks.list_open_tasks). Gezählt wird nur, was heute oder früher fällig ist.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Protocol

from meineaufgaben.schemas import ReminderSetting

APP_NAME = "Meine Aufgaben"
# Grenzen von NOTIFYICONDATAW (Zeichen ohne abschließende Null)
TIP_MAX = 127
INFO_TITLE_MAX = 63
INFO_MAX = 255
MAX_TITLES = 3


class HasDue(Protocol):
    title: str
    due_date: date | None
    id: int


@dataclass(frozen=True)
class Summary:
    due_today: int
    overdue: int
    titles: tuple[str, ...]  # bis zu MAX_TITLES + 1, älteste Fälligkeit zuerst

    @property
    def total(self) -> int:
        return self.due_today + self.overdue


def is_due(now: datetime, setting: ReminderSetting, last: date | None) -> bool:
    """Ab der Uhrzeit, höchstens einmal am Tag."""
    if not setting.enabled or (last is not None and last >= now.date()):
        return False
    return now.time() >= time.fromisoformat(setting.time)


def summarize(tasks: Iterable[HasDue], today: date) -> Summary:
    due = sorted(
        (t for t in tasks if t.due_date is not None and t.due_date <= today),
        key=lambda t: (t.due_date, t.id),
    )
    overdue = sum(1 for t in due if t.due_date < today)
    titles = tuple(_plain(t.title) for t in due[: MAX_TITLES + 1])
    return Summary(due_today=len(due) - overdue, overdue=overdue, titles=titles)


def message(summary: Summary) -> tuple[str, str] | None:
    """(Titel, Text) der Benachrichtigung; None, wenn nichts fällig ist."""
    if summary.total == 0:
        return None
    counts = []
    if summary.due_today:
        counts.append(f"Heute fällig: {summary.due_today}")
    if summary.overdue:
        counts.append(f"Überfällig: {summary.overdue}")
    names = list(summary.titles[:MAX_TITLES])
    if summary.total > MAX_TITLES:
        names.append("…")
    text = " · ".join(counts) + "\n" + ", ".join(names)
    return APP_NAME, _cut(text, INFO_MAX)


def tooltip(summary: Summary) -> str:
    if summary.total == 0:
        return APP_NAME
    parts = []
    if summary.due_today:
        parts.append(f"heute {summary.due_today} fällig")
    if summary.overdue:
        parts.append(f"{summary.overdue} überfällig")
    return _cut(f"{APP_NAME} – {', '.join(parts)}", TIP_MAX)


def _plain(text: str) -> str:
    """Zeilenumbrüche, Tabs und Mehrfach-Leerzeichen zu einem Leerzeichen."""
    return " ".join(text.split())


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"
```

- [ ] **Schritt 5: Tests grün** – `uv run pytest tests/test_reminder.py -q`, dazu `uv run ruff check .`

---

## Aufgabe 2: Einstellungen und API

**Dateien:** `services/settings.py`, `api/settings.py`, `main.py`,
neu `backend/tests/test_api_settings_reminder.py`

- [ ] **Schritt 1: Tests schreiben** – `backend/tests/test_api_settings_reminder.py`

```python
"""Einstellungen für Erinnerung und Autostart."""

from datetime import date

import pytest
from apiclient import anonymous_client, api_client
from sqlalchemy.orm import Session

from meineaufgaben.db.models import AppSetting
from meineaufgaben.main import create_app
from meineaufgaben.services import settings as settings_service

REMINDER = "/api/settings/reminder"
AUTOSTART = "/api/settings/autostart"


class FakeAutostart:
    def __init__(self, enabled=False, fail=False):
        self.enabled, self.fail = enabled, fail

    def is_enabled(self):
        return self.enabled

    def set_enabled(self, enabled):
        if self.fail:
            raise OSError("Zugriff verweigert")
        self.enabled = enabled


def test_reminder_defaults(client):
    assert client.get(REMINDER).json() == {"enabled": True, "time": "08:00"}


def test_reminder_is_saved(client):
    data = {"enabled": False, "time": "06:45"}
    assert client.put(REMINDER, json=data).json() == data
    assert client.get(REMINDER).json() == data


@pytest.mark.parametrize("value", ["8:00", "24:00", "07:60", "0800", "07:00:00", ""])
def test_invalid_time_is_rejected(client, value):
    assert client.put(REMINDER, json={"enabled": True, "time": value}).status_code == 422


def test_unknown_field_is_rejected(client):
    assert client.put(REMINDER, json={"enabled": True, "time": "08:00", "x": 1}).status_code == 422


def test_broken_stored_value_falls_back_to_default(client, app):
    with Session(app.state.engine) as session:
        session.add(AppSetting(key="reminder", value='{"enabled": true, "time": "99:99"}'))
        session.commit()
    assert client.get(REMINDER).json() == {"enabled": True, "time": "08:00"}


def test_last_date_and_hint_roundtrip(session):
    assert settings_service.reminder_last_date(session) is None
    settings_service.set_reminder_last_date(session, date(2026, 12, 21))
    assert settings_service.reminder_last_date(session) == date(2026, 12, 21)
    assert settings_service.hide_hint_shown(session) is False
    settings_service.set_hide_hint_shown(session)
    assert settings_service.hide_hint_shown(session) is True


def test_autostart_not_available_in_browser_mode(client):
    assert client.get(AUTOSTART).json() == {"available": False, "enabled": False}
    response = client.put(AUTOSTART, json={"enabled": True})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "autostart_unavailable"


@pytest.fixture
def autostart():
    return FakeAutostart()


@pytest.fixture
def window_client(settings, autostart):
    with api_client(create_app(settings, autostart=autostart)) as test_client:
        yield test_client


def test_autostart_switches(window_client, autostart):
    assert window_client.get(AUTOSTART).json() == {"available": True, "enabled": False}
    assert window_client.put(AUTOSTART, json={"enabled": True}).json() == {
        "available": True,
        "enabled": True,
    }
    assert autostart.enabled is True


def test_autostart_failure_is_explained(window_client, autostart):
    autostart.fail = True
    response = window_client.put(AUTOSTART, json={"enabled": True})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "autostart_failed"


@pytest.mark.parametrize("url", [REMINDER, AUTOSTART])
def test_needs_session(settings, url):
    with anonymous_client(create_app(settings)) as anonymous:
        assert anonymous.get(url).status_code == 401
```

  `anonymous_client` gibt es schon in `tests/apiclient.py` (benutzt in `test_api_settings.py`).

- [ ] **Schritt 2: Laufen lassen, muss scheitern** – `uv run pytest tests/test_api_settings_reminder.py -q`

- [ ] **Schritt 3: Dienst** – in `services/settings.py`

```python
# Importe ergänzen
from datetime import date
from meineaufgaben.schemas import ReminderSetting

REMINDER = "reminder"
REMINDER_LAST_DATE = "reminder_last_date"
HIDE_HINT_SHOWN = "hide_hint_shown"
KNOWN_KEYS = frozenset(
    {CURRENT_PLAN, CURRENT_VIEW, THEME, CALENDAR_VIEW, REMINDER, REMINDER_LAST_DATE, HIDE_HINT_SHOWN}
)


def reminder(session: Session) -> ReminderSetting:
    """Tägliche Erinnerung; Standard, wenn nichts (Gültiges) gespeichert ist."""
    stored = _read(session, REMINDER)
    if stored is None:
        return ReminderSetting()
    try:
        return ReminderSetting.model_validate(stored)
    except ValidationError:
        return ReminderSetting()


def set_reminder(session: Session, value: ReminderSetting) -> ReminderSetting:
    _write(session, REMINDER, value.model_dump(mode="json"))
    return value


def reminder_last_date(session: Session) -> date | None:
    """Tag der letzten Erinnerung (auch wenn nichts fällig war und nichts gezeigt wurde)."""
    stored = _read(session, REMINDER_LAST_DATE)
    try:
        return date.fromisoformat(stored) if isinstance(stored, str) else None
    except ValueError:
        return None


def set_reminder_last_date(session: Session, day: date) -> None:
    _write(session, REMINDER_LAST_DATE, day.isoformat())


def hide_hint_shown(session: Session) -> bool:
    return _read(session, HIDE_HINT_SHOWN) is True


def set_hide_hint_shown(session: Session) -> None:
    _write(session, HIDE_HINT_SHOWN, True)
```

- [ ] **Schritt 4: `create_app` bekommt den Autostart** – in `main.py`

```python
def create_app(
    settings: Settings | None = None,
    *,
    port: int = DEV_PORT,
    session_token: str | None = None,
    set_window_title: Callable[[str], None] | None = None,
    autostart: "Autostart | None" = None,
) -> FastAPI:
    # Docstring ergänzen: autostart: Autostart-Schalter – nur im Programmfenster, sonst None.
    ...
    app.state.autostart = autostart
```

  `Autostart` nur unter `TYPE_CHECKING` importieren (`from meineaufgaben.autostart import Autostart`),
  das Modul entsteht in Aufgabe 3. Bis dahin genügt das Protokoll aus Schritt 5.

- [ ] **Schritt 5: Endpunkte** – in `api/settings.py`

```python
from typing import Protocol

from meineaufgaben.errors import DomainError
from meineaufgaben.schemas import AutostartSetting, AutostartState, ReminderSetting


class AutostartSwitch(Protocol):
    def is_enabled(self) -> bool: ...
    def set_enabled(self, enabled: bool) -> None: ...


def _autostart_state(switch: AutostartSwitch | None) -> AutostartState:
    if switch is None:
        return AutostartState(available=False, enabled=False)
    return AutostartState(available=True, enabled=switch.is_enabled())


@router.get("/reminder")
def read_reminder(session: SessionDep) -> ReminderSetting:
    return settings_service.reminder(session)


@router.put("/reminder")
def set_reminder(data: ReminderSetting, session: SessionDep) -> ReminderSetting:
    return settings_service.set_reminder(session, data)


@router.get("/autostart")
def read_autostart(request: Request) -> AutostartState:
    return _autostart_state(request.app.state.autostart)


@router.put("/autostart")
def set_autostart(data: AutostartSetting, request: Request) -> AutostartState:
    switch = request.app.state.autostart
    if switch is None:
        raise DomainError("autostart_unavailable", "Der Autostart geht nur im Programmfenster.")
    try:
        switch.set_enabled(data.enabled)
    except OSError as exc:
        raise DomainError(
            "autostart_failed", f"Windows hat den Autostart nicht geändert: {exc.strerror or exc}"
        ) from exc
    return _autostart_state(switch)
```

  Docstring des Moduls ergänzen: „… tägliche Erinnerung, Autostart“.

- [ ] **Schritt 6: Tests grün** – `uv run pytest -q`, `uv run ruff check .`

---

## Aufgabe 3: Autostart-Eintrag

**Dateien:** neu `backend/meineaufgaben/autostart.py`, `backend/tests/test_autostart.py`

- [ ] **Schritt 1: Tests schreiben** – `backend/tests/test_autostart.py`

```python
"""Autostart über HKCU\\…\\Run – mit nachgebautem winreg."""

from pathlib import Path

import pytest

from meineaufgaben import autostart as autostart_module
from meineaufgaben.autostart import RUN_KEY, VALUE_NAME, Autostart, command_line


class FakeKey:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class FakeRegistry:
    """Das Nötigste von winreg: ein Schlüssel, Werte als dict."""

    HKEY_CURRENT_USER = object()
    KEY_READ, KEY_SET_VALUE, REG_SZ = 1, 2, 1

    def __init__(self):
        self.values: dict[str, str] = {}
        self.opened: list[str] = []

    def OpenKey(self, root, path, reserved, access):  # noqa: N802 – Name wie winreg
        assert root is self.HKEY_CURRENT_USER
        self.opened.append(path)
        return FakeKey()

    def QueryValueEx(self, _key, name):  # noqa: N802
        if name not in self.values:
            raise FileNotFoundError(name)
        return self.values[name], self.REG_SZ

    def SetValueEx(self, _key, name, _reserved, kind, value):  # noqa: N802
        assert kind == self.REG_SZ
        self.values[name] = value

    def DeleteValue(self, _key, name):  # noqa: N802
        if name not in self.values:
            raise FileNotFoundError(name)
        del self.values[name]


UVW = Path(r"C:\Users\Test User\.local\bin\uvw.exe")
BACKEND = Path(r"C:\Projekte\Meine Aufgaben\backend")


@pytest.fixture
def registry():
    return FakeRegistry()


@pytest.fixture
def switch(registry):
    return Autostart(UVW, BACKEND, registry=registry)


def test_command_line_quotes_paths_and_starts_hidden():
    assert command_line(UVW, BACKEND) == (
        r'"C:\Users\Test User\.local\bin\uvw.exe" run --project '
        r'"C:\Projekte\Meine Aufgaben\backend" meineaufgaben-start --hintergrund'
    )


def test_off_by_default(switch):
    assert switch.is_enabled() is False


def test_enable_writes_value_in_run_key(switch, registry):
    switch.set_enabled(True)
    assert registry.values == {VALUE_NAME: command_line(UVW, BACKEND)}
    assert set(registry.opened) == {RUN_KEY}
    assert switch.is_enabled() is True


def test_disable_removes_value_and_tolerates_missing(switch, registry):
    switch.set_enabled(True)
    switch.set_enabled(False)
    assert registry.values == {}
    switch.set_enabled(False)  # schon aus: kein Fehler


def test_entry_of_moved_installation_counts_as_on_and_is_rewritten(switch, registry):
    registry.values[VALUE_NAME] = '"D:\\alt\\uvw.exe" run …'
    assert switch.is_enabled() is True
    switch.set_enabled(True)
    assert registry.values[VALUE_NAME] == command_line(UVW, BACKEND)


def test_for_this_installation_without_uvw_is_none(monkeypatch):
    def missing(_env):
        raise autostart_module.LauncherError("uvw fehlt")

    monkeypatch.setattr(autostart_module, "find_uvw", missing)
    assert Autostart.for_this_installation() is None
```

- [ ] **Schritt 2: muss scheitern** – `uv run pytest tests/test_autostart.py -q`

- [ ] **Schritt 3: Umsetzen** – `backend/meineaufgaben/autostart.py`

```python
"""„Mit Windows starten“: Wert MeineAufgaben unter HKCU\\…\\CurrentVersion\\Run.

Derselbe Weg wie die Desktop-Verknüpfung (uvw → meineaufgaben-start, ohne Konsole), nur mit
--hintergrund: kein Fenster, nur das Symbol im Infobereich. Der Wert entsteht ausschließlich aus
festen Pfaden; was die Oberfläche schickt, ist nur an/aus. Der Zustand steht nur in der
Registry – so zeigt der Schalter auch, was man im Task-Manager (Autostart) geändert hat.
"""

import os
import sys
from pathlib import Path

from meineaufgaben.launcher import BACKEND_DIR, LauncherError, find_uvw, shortcut_arguments

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "MeineAufgaben"
BACKGROUND_ARG = "--hintergrund"


def command_line(uvw: Path, backend_dir: Path) -> str:
    return f'"{uvw}" {shortcut_arguments(backend_dir)} {BACKGROUND_ARG}'


class Autostart:
    def __init__(self, uvw: Path, backend_dir: Path, registry=None) -> None:
        if registry is None:
            import winreg as registry  # nur unter Windows vorhanden
        self._registry = registry
        self._command = command_line(uvw, backend_dir)

    @classmethod
    def for_this_installation(cls) -> "Autostart | None":
        """None außerhalb von Windows oder wenn uvw.exe fehlt (dann kein Schalter)."""
        if sys.platform != "win32":
            return None
        try:
            return cls(find_uvw(os.environ), BACKEND_DIR)
        except LauncherError:
            return None

    def _key(self, access: int):
        r = self._registry
        return r.OpenKey(r.HKEY_CURRENT_USER, RUN_KEY, 0, access)

    def is_enabled(self) -> bool:
        with self._key(self._registry.KEY_READ) as key:
            try:
                self._registry.QueryValueEx(key, VALUE_NAME)
            except FileNotFoundError:
                return False
        return True

    def set_enabled(self, enabled: bool) -> None:
        r = self._registry
        with self._key(r.KEY_SET_VALUE) as key:
            if enabled:
                r.SetValueEx(key, VALUE_NAME, 0, r.REG_SZ, self._command)
            else:
                try:
                    r.DeleteValue(key, VALUE_NAME)
                except FileNotFoundError:
                    pass
```

  `shortcut_arguments` liefert schon `run --project "<backend>" meineaufgaben-start`.
  `find_uvw` liest `UV` aus der Umgebung; unter `uvw run` ist sie gesetzt.

- [ ] **Schritt 4: Tests grün** – `uv run pytest tests/test_autostart.py -q`, `uv run ruff check .`

---

## Aufgabe 4: Symbol im Infobereich

**Dateien:** neu `backend/meineaufgaben/tray.py`, `backend/tests/test_tray.py`

Die Windows-Aufrufe selbst lassen sich nicht sinnvoll automatisch testen. Getestet werden die
reinen Teile: Strukturgröße, Zuordnung der Ereignisse, Kürzen, Rückruf auf die Sprechblase.

- [ ] **Schritt 1: Tests schreiben** – `backend/tests/test_tray.py`

```python
"""Infobereich: alles, was ohne echtes Symbol prüfbar ist."""

import ctypes
import sys

import pytest

from meineaufgaben import tray


def test_notifyicondata_has_the_size_windows_expects():
    expected = 976 if ctypes.sizeof(ctypes.c_void_p) == 8 else 956
    assert ctypes.sizeof(tray.NOTIFYICONDATAW) == expected


@pytest.mark.parametrize(
    ("event", "action"),
    [
        (tray.NIN_SELECT, "open"),
        (tray.NIN_KEYSELECT, "open"),
        (tray.WM_CONTEXTMENU, "menu"),
        (tray.NIN_BALLOONUSERCLICK, "balloon"),
        (0x0200, None),  # Mausbewegung
    ],
)
def test_tray_action_reads_low_word(event, action):
    assert tray.tray_action(event | (1 << 16)) == action  # Hi-Word = Symbol-ID


def test_fill_cuts_to_buffer_size():
    data = tray.NOTIFYICONDATAW()
    tray.fill(data, tip="x" * 500, title="t" * 100, text="y" * 400)
    assert len(data.szTip) == 127 and len(data.szInfoTitle) == 63 and len(data.szInfo) == 255


def test_balloon_click_runs_callback_of_last_balloon_once():
    calls = []
    clicks = tray.BalloonClicks()
    clicks.remember(lambda: calls.append("erste"))
    clicks.remember(lambda: calls.append("zweite"))
    clicks.clicked()
    clicks.clicked()
    assert calls == ["zweite"]


@pytest.mark.skipif(sys.platform != "win32", reason="nur Windows")
def test_no_running_instance_is_found():
    assert tray.signal_running_instance(class_name="MeineAufgaben.Test.Gibtsnicht") is False
```

- [ ] **Schritt 2: muss scheitern** – `uv run pytest tests/test_tray.py -q`

- [ ] **Schritt 3: Umsetzen** – `backend/meineaufgaben/tray.py`

```python
"""Symbol im Infobereich (neben der Uhr) mit Menü und Benachrichtigung – per ctypes.

Windows 10/11 zeigt die „Sprechblase“ eines Symbols (NIF_INFO) als normale Benachrichtigung;
ein Klick darauf kommt als NIN_BALLOONUSERCLICK zurück. So braucht es kein zusätzliches Paket.

Das Symbol gehört zu einem unsichtbaren Fenster der obersten Ebene mit eigener Klasse:
- nur solche Fenster bekommen die Rundrufe TaskbarCreated (Explorer neu gestartet) und
  WM_QUERYENDSESSION;
- ein zweiter Start findet es über den Klassennamen und bittet per WM_SHOW_WINDOW, das
  Programmfenster zu zeigen (signal_running_instance).
Alles Fensterseitige läuft in einem eigenen Thread mit Nachrichtenschleife. Die Rückrufe laufen
in kurzen eigenen Threads, damit Menü und Symbol nie hängen.
"""

import ctypes
import logging
import sys
import threading
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path

logger = logging.getLogger(__name__)

WINDOW_CLASS = "MeineAufgaben.Infobereich"
ICON_ID = 1

WM_APP = 0x8000
WM_TRAY = WM_APP + 1  # Ereignisse am Symbol
WM_SHOW_WINDOW = WM_APP + 2  # zweiter Start: Programmfenster zeigen
WM_NULL = 0x0000
WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_QUERYENDSESSION = 0x0011
WM_CONTEXTMENU = 0x007B
WM_COMMAND = 0x0111
NIN_SELECT = 0x0400
NIN_KEYSELECT = 0x0401
NIN_BALLOONUSERCLICK = 0x0405

NIM_ADD, NIM_MODIFY, NIM_DELETE, NIM_SETVERSION = 0, 1, 2, 4
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO, NIF_SHOWTIP = 0x1, 0x2, 0x4, 0x10, 0x80
NIIF_USER, NIIF_LARGE_ICON = 0x4, 0x20
NOTIFYICON_VERSION_4 = 4

IMAGE_ICON, LR_LOADFROMFILE, LR_DEFAULTSIZE = 1, 0x10, 0x40
MF_STRING = 0
TPM_RIGHTBUTTON, TPM_RETURNCMD, TPM_NONOTIFY = 0x2, 0x100, 0x80
MENU_OPEN, MENU_QUIT = 1, 2

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uVersion", wintypes.UINT),  # Union mit uTimeout
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", GUID),
        ("hBalloonIcon", wintypes.HICON),
    ]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


def tray_action(lparam: int) -> str | None:
    """NOTIFYICON_VERSION_4: Ereignis steht im Low-Word von lParam."""
    event = lparam & 0xFFFF
    if event in (NIN_SELECT, NIN_KEYSELECT):
        return "open"
    if event == WM_CONTEXTMENU:
        return "menu"
    if event == NIN_BALLOONUSERCLICK:
        return "balloon"
    return None


def fill(data: NOTIFYICONDATAW, *, tip=None, title=None, text=None) -> None:
    """Texte setzen, auf die Puffergröße gekürzt (ctypes würde sonst einen Fehler werfen)."""
    if tip is not None:
        data.szTip = tip[:127]
    if title is not None:
        data.szInfoTitle = title[:63]
    if text is not None:
        data.szInfo = text[:255]


class BalloonClicks:
    """Wohin ein Klick auf die Benachrichtigung führt – gilt nur für die zuletzt gezeigte."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._action: Callable[[], None] | None = None

    def remember(self, action: Callable[[], None] | None) -> None:
        with self._lock:
            self._action = action

    def clicked(self) -> None:
        with self._lock:
            action, self._action = self._action, None
        if action is not None:
            _spawn(action)


def _spawn(action: Callable[[], None]) -> None:
    def run() -> None:
        try:
            action()
        except Exception:
            logger.exception("Aktion aus dem Infobereich fehlgeschlagen")

    threading.Thread(target=run, daemon=True).start()


def _api():
    """user32/shell32/kernel32 mit Typangaben (Handles sind unter 64 Bit Zeiger)."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    h, u, w, l_ = wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    sig = {
        (user32, "RegisterClassW"): ([ctypes.POINTER(WNDCLASSW)], wintypes.ATOM),
        (user32, "CreateWindowExW"): (
            [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
             ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
             h, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID],
            h,
        ),
        (user32, "DefWindowProcW"): ([h, u, w, l_], LRESULT),
        (user32, "DestroyWindow"): ([h], wintypes.BOOL),
        (user32, "PostMessageW"): ([h, u, w, l_], wintypes.BOOL),
        (user32, "PostQuitMessage"): ([ctypes.c_int], None),
        (user32, "GetMessageW"): ([ctypes.POINTER(wintypes.MSG), h, u, u], wintypes.BOOL),
        (user32, "TranslateMessage"): ([ctypes.POINTER(wintypes.MSG)], wintypes.BOOL),
        (user32, "DispatchMessageW"): ([ctypes.POINTER(wintypes.MSG)], LRESULT),
        (user32, "RegisterWindowMessageW"): ([wintypes.LPCWSTR], u),
        (user32, "LoadImageW"): (
            [wintypes.HINSTANCE, wintypes.LPCWSTR, u, ctypes.c_int, ctypes.c_int, u],
            wintypes.HANDLE,
        ),
        (user32, "DestroyIcon"): ([wintypes.HICON], wintypes.BOOL),
        (user32, "CreatePopupMenu"): ([], wintypes.HMENU),
        (user32, "AppendMenuW"): ([wintypes.HMENU, u, ctypes.c_size_t, wintypes.LPCWSTR], wintypes.BOOL),
        (user32, "SetMenuDefaultItem"): ([wintypes.HMENU, u, u], wintypes.BOOL),
        (user32, "TrackPopupMenu"): (
            [wintypes.HMENU, u, ctypes.c_int, ctypes.c_int, ctypes.c_int, h, wintypes.LPVOID],
            wintypes.BOOL,
        ),
        (user32, "DestroyMenu"): ([wintypes.HMENU], wintypes.BOOL),
        (user32, "GetCursorPos"): ([ctypes.POINTER(wintypes.POINT)], wintypes.BOOL),
        (user32, "SetForegroundWindow"): ([h], wintypes.BOOL),
        (user32, "FindWindowW"): ([wintypes.LPCWSTR, wintypes.LPCWSTR], h),
        (user32, "GetWindowThreadProcessId"): ([h, ctypes.POINTER(wintypes.DWORD)], wintypes.DWORD),
        (user32, "AllowSetForegroundWindow"): ([wintypes.DWORD], wintypes.BOOL),
        (shell32, "Shell_NotifyIconW"): ([wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)], wintypes.BOOL),
        (kernel32, "GetModuleHandleW"): ([wintypes.LPCWSTR], wintypes.HMODULE),
    }
    for (dll, name), (args, result) in sig.items():
        function = getattr(dll, name)
        function.argtypes, function.restype = args, result
    return user32, shell32, kernel32


def signal_running_instance(class_name: str = WINDOW_CLASS) -> bool:
    """Zweiter Start: laufende Instanz bitten, ihr Fenster zu zeigen. False, wenn keine
    Instanz mit Symbol läuft (dann bleibt der bisherige Weg über bring_process_to_front)."""
    if sys.platform != "win32":
        return False
    user32, _shell32, _kernel32 = _api()
    hwnd = user32.FindWindowW(class_name, None)
    if not hwnd:
        return False
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    # Dieser Prozess kommt vom Doppelklick und darf in den Vordergrund – das Recht weitergeben.
    user32.AllowSetForegroundWindow(pid.value)
    return bool(user32.PostMessageW(hwnd, WM_SHOW_WINDOW, 0, 0))


class Tray:
    """start() legt das Symbol an (False, wenn das nicht geht – dann gibt es keinen
    Infobereich und X beendet wie früher). set_tooltip/notify gehen aus jedem Thread."""

    def __init__(
        self,
        icon_path: Path,
        *,
        on_open: Callable[[], None],
        on_quit: Callable[[], None],
        on_session_end: Callable[[], None],
    ) -> None:
        self._icon_path = icon_path
        self._on_open, self._on_quit, self._on_session_end = on_open, on_quit, on_session_end
        self._clicks = BalloonClicks()
        self._lock = threading.Lock()
        self._ready = threading.Event()
        self._ok = False
        self._hwnd = None
        self._hicon = None
        self._tip = "Meine Aufgaben"
        self._wndproc = WNDPROC(self._window_proc)  # Referenz halten, sonst räumt Python sie ab
        self._taskbar_created = 0

    # --- öffentlich ----------------------------------------------------------------------

    def start(self, timeout: float = 5.0) -> bool:
        if sys.platform != "win32":
            return False
        threading.Thread(target=self._run, name="Infobereich", daemon=True).start()
        self._ready.wait(timeout)
        return self._ok

    def set_tooltip(self, text: str) -> None:
        with self._lock:
            self._tip = text
            if self._hwnd:
                data = self._data(NIF_TIP | NIF_SHOWTIP)
                fill(data, tip=text)
                self._shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(data))

    def notify(self, title: str, text: str, on_click: Callable[[], None] | None = None) -> None:
        with self._lock:
            if not self._hwnd:
                return
            self._clicks.remember(on_click)
            data = self._data(NIF_INFO)
            fill(data, title=title, text=text)
            data.dwInfoFlags = NIIF_USER | NIIF_LARGE_ICON
            data.hBalloonIcon = self._hicon
            self._shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(data))

    def stop(self) -> None:
        if self._hwnd:
            self._user32.PostMessageW(self._hwnd, WM_CLOSE, 0, 0)

    # --- Fenster-Thread ------------------------------------------------------------------

    def _run(self) -> None:
        try:
            self._user32, self._shell32, kernel32 = _api()
            instance = kernel32.GetModuleHandleW(None)
            self._taskbar_created = self._user32.RegisterWindowMessageW("TaskbarCreated")
            window_class = WNDCLASSW(
                lpfnWndProc=self._wndproc, hInstance=instance, lpszClassName=WINDOW_CLASS
            )
            self._user32.RegisterClassW(ctypes.byref(window_class))
            hwnd = self._user32.CreateWindowExW(
                0, WINDOW_CLASS, "Meine Aufgaben", 0, 0, 0, 0, 0, None, None, instance, None
            )
            self._hicon = self._user32.LoadImageW(
                None, str(self._icon_path), IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE
            )
            with self._lock:
                self._hwnd = hwnd
            self._ok = bool(hwnd) and self._add_icon()
        except Exception:
            logger.exception("Symbol im Infobereich konnte nicht angelegt werden")
            self._ok = False
        finally:
            self._ready.set()
        if not self._ok:
            return
        msg = wintypes.MSG()
        while self._user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            self._user32.TranslateMessage(ctypes.byref(msg))
            self._user32.DispatchMessageW(ctypes.byref(msg))

    def _data(self, flags: int) -> NOTIFYICONDATAW:
        data = NOTIFYICONDATAW()
        data.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        data.hWnd = self._hwnd
        data.uID = ICON_ID
        data.uFlags = flags
        return data

    def _add_icon(self) -> bool:
        data = self._data(NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_SHOWTIP)
        data.uCallbackMessage = WM_TRAY
        data.hIcon = self._hicon
        fill(data, tip=self._tip)
        if not self._shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(data)):
            return False
        data.uVersion = NOTIFYICON_VERSION_4
        self._shell32.Shell_NotifyIconW(NIM_SETVERSION, ctypes.byref(data))
        return True

    def _show_menu(self, hwnd) -> None:
        menu = self._user32.CreatePopupMenu()
        try:
            self._user32.AppendMenuW(menu, MF_STRING, MENU_OPEN, "Öffnen")
            self._user32.AppendMenuW(menu, MF_STRING, MENU_QUIT, "Beenden")
            self._user32.SetMenuDefaultItem(menu, MENU_OPEN, 0)
            point = wintypes.POINT()
            self._user32.GetCursorPos(ctypes.byref(point))
            # Sonst schließt das Menü nicht, wenn man daneben klickt (bekannte Windows-Eigenheit).
            self._user32.SetForegroundWindow(hwnd)
            command = self._user32.TrackPopupMenu(
                menu, TPM_RIGHTBUTTON | TPM_RETURNCMD | TPM_NONOTIFY,
                point.x, point.y, 0, hwnd, None,
            )
            self._user32.PostMessageW(hwnd, WM_NULL, 0, 0)
        finally:
            self._user32.DestroyMenu(menu)
        if command == MENU_OPEN:
            _spawn(self._on_open)
        elif command == MENU_QUIT:
            _spawn(self._on_quit)

    def _window_proc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == WM_TRAY:
                action = tray_action(lparam)
                if action == "open":
                    _spawn(self._on_open)
                elif action == "menu":
                    self._show_menu(hwnd)
                elif action == "balloon":
                    self._clicks.clicked()
                return 0
            if msg == WM_SHOW_WINDOW:
                _spawn(self._on_open)
                return 0
            if msg == WM_QUERYENDSESSION:
                self._on_session_end()  # direkt: muss vor dem Schließen des Fensters gelten
                return 1
            if msg == self._taskbar_created and msg:
                self._add_icon()  # Explorer neu gestartet
                return 0
            if msg == WM_CLOSE:
                self._user32.DestroyWindow(hwnd)
                return 0
            if msg == WM_DESTROY:
                self._shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self._data(0)))
                if self._hicon:
                    self._user32.DestroyIcon(self._hicon)
                with self._lock:
                    self._hwnd = None
                self._user32.PostQuitMessage(0)
                return 0
        except Exception:
            logger.exception("Fehler im Infobereich (Nachricht %s)", msg)
        return self._user32.DefWindowProcW(hwnd, msg, wparam, lparam)
```

- [ ] **Schritt 4: Tests grün** – `uv run pytest tests/test_tray.py -q`, `uv run ruff check .`
  (Lange Signaturzeilen ggf. umbrechen, bis ruff zufrieden ist.)

- [ ] **Schritt 5: Kurzer Handtest (Wegwerf-Skript im Scratchpad, nicht im Repo)**

```python
import time
from meineaufgaben.config import ICON_PATH
from meineaufgaben.tray import Tray

t = Tray(ICON_PATH, on_open=lambda: print("öffnen"), on_quit=lambda: print("beenden"),
         on_session_end=lambda: print("abmelden"))
print("gestartet:", t.start())
t.set_tooltip("Meine Aufgaben – heute 1 fällig")
t.notify("Meine Aufgaben", "Heute fällig: 1\nTest", on_click=lambda: print("Klick auf Meldung"))
time.sleep(30)
t.stop()
```

  Erwartet: Symbol neben der Uhr, Benachrichtigung, Klick darauf druckt „Klick auf Meldung“,
  Rechtsklick zeigt Öffnen/Beenden. Ergebnis unter „Beim Umsetzen prüfen“ Punkt 2 vermerken.

---

## Aufgabe 5: Erinnerungs-Thread und Steuerung

**Dateien:** neu `backend/meineaufgaben/background.py`, `backend/tests/test_background.py`

`Background` hält den Zustand („Symbol da?“, „wird beendet?“) und verbindet Fenster, Symbol und
Erinnerung. Fenster und Symbol werden als einfache Objekte übergeben, damit alles ohne Windows
testbar ist.

- [ ] **Schritt 1: Tests schreiben** – `backend/tests/test_background.py`

```python
"""Steuerung im Hintergrund: Erinnerung, Ausblenden, Zeigen, Beenden."""

from datetime import date, datetime

import pytest
from sqlalchemy.orm import sessionmaker

from meineaufgaben.background import Background
from meineaufgaben.schemas import ReminderSetting
from meineaufgaben.services import settings as settings_service


class FakeTray:
    def __init__(self):
        self.tips, self.notes = [], []

    def set_tooltip(self, text):
        self.tips.append(text)

    def notify(self, title, text, on_click=None):
        self.notes.append((title, text, on_click))


class FakeWindow:
    def __init__(self):
        self.calls = []

    def show(self):
        self.calls.append("show")

    def hide(self):
        self.calls.append("hide")

    def evaluate_js(self, script, callback=None):
        self.calls.append(script)


@pytest.fixture
def make_session(engine):
    return sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
def tray():
    return FakeTray()


@pytest.fixture
def window():
    return FakeWindow()


def background(make_session, tray, window, now):
    bg = Background(make_session, window, now=lambda: now, front=lambda: None)
    bg.attach_tray(tray)
    return bg


def add_due_task(session, due):
    from meineaufgaben.db.models import Bucket, Plan, Task

    plan = Plan(name="P", color="blue", sort_order=0)
    session.add(plan)
    session.flush()
    bucket = Bucket(plan_id=plan.id, name="B", sort_order=0)
    session.add(bucket)
    session.flush()
    session.add(Task(plan_id=plan.id, bucket_id=bucket.id, title="Zahnarzt", due_date=due,
                     sort_order=0))
    session.commit()


def test_reminder_is_shown_once_per_day(make_session, tray, window):
    with make_session() as s:
        add_due_task(s, date(2026, 12, 21))
    bg = background(make_session, tray, window, datetime(2026, 12, 21, 8, 5))
    bg.tick()
    bg.tick()
    assert len(tray.notes) == 1
    assert tray.notes[0][1] == "Heute fällig: 1\nZahnarzt"
    assert tray.tips[-1] == "Meine Aufgaben – heute 1 fällig"


def test_nothing_due_marks_day_but_shows_nothing(make_session, tray, window):
    bg = background(make_session, tray, window, datetime(2026, 12, 21, 9))
    bg.tick()
    assert tray.notes == []
    with make_session() as s:
        assert settings_service.reminder_last_date(s) == date(2026, 12, 21)


def test_before_time_nothing_happens(make_session, tray, window):
    with make_session() as s:
        add_due_task(s, date(2026, 12, 21))
        settings_service.set_reminder(s, ReminderSetting(enabled=True, time="10:00"))
    background(make_session, tray, window, datetime(2026, 12, 21, 9, 59)).tick()
    assert tray.notes == []


def test_click_on_reminder_opens_overview(make_session, tray, window):
    with make_session() as s:
        add_due_task(s, date(2026, 12, 1))
    bg = background(make_session, tray, window, datetime(2026, 12, 21, 9))
    bg.tick()
    tray.notes[0][2]()  # Klick
    assert window.calls[0] == "show"
    assert "__meineaufgabenShowOverview" in window.calls[1]
    with make_session() as s:
        assert settings_service.current_view(s) == "my_tasks"


def test_close_hides_and_hints_once(make_session, tray, window):
    bg = background(make_session, tray, window, datetime(2026, 12, 21, 9))
    assert bg.should_hide() is True
    bg.hidden()
    bg.hidden()
    assert len(tray.notes) == 1 and "Infobereich" in tray.notes[0][1]


def test_without_tray_close_quits(make_session, window):
    bg = Background(make_session, window, now=datetime.now, front=lambda: None)
    assert bg.should_hide() is False


def test_quit_and_session_end_stop_hiding(make_session, tray, window):
    bg = background(make_session, tray, window, datetime(2026, 12, 21, 9))
    bg.session_ending()
    assert bg.should_hide() is False


def test_errors_in_tick_are_swallowed(tray, window):
    def broken():
        raise RuntimeError("DB weg")

    bg = Background(broken, window, now=datetime.now, front=lambda: None)
    bg.attach_tray(tray)
    bg.tick()  # kein Fehler nach außen
```

  Hinweis: Ob `Plan`/`Bucket`/`Task` genau diese Pflichtfelder haben, in `db/models.py`
  nachsehen und `add_due_task` anpassen; alternativ den vorhandenen Beispielplan
  (`beispiel.py`) nutzen.

- [ ] **Schritt 2: muss scheitern** – `uv run pytest tests/test_background.py -q`

- [ ] **Schritt 3: Umsetzen** – `backend/meineaufgaben/background.py`

```python
"""Hintergrundbetrieb: Erinnerung, Ausblenden statt Schließen, Zeigen, Beenden.

Verbindet Programmfenster (pywebview), Symbol (tray.Tray) und Erinnerungslogik
(services.reminder). Fenster und Symbol sind einfache Objekte – Tests geben Ersatz.
"""

import logging
import threading
from collections.abc import Callable
from datetime import datetime

from meineaufgaben.services import reminder
from meineaufgaben.services import settings as settings_service
from meineaufgaben.services.tasks import list_open_tasks

logger = logging.getLogger(__name__)

# Haken im Frontend (frontend/src/lib/overview.ts)
SHOW_OVERVIEW_HOOK = "__meineaufgabenShowOverview"
SHOW_OVERVIEW_SCRIPT = f"window.{SHOW_OVERVIEW_HOOK}?.()"
HIDE_HINT = (
    "Meine Aufgaben läuft im Infobereich weiter. "
    "Beenden über das Symbol neben der Uhr (Rechtsklick)."
)
TICK_SECONDS = 60


class Background:
    def __init__(
        self,
        make_session: Callable,
        window,
        *,
        now: Callable[[], datetime] = datetime.now,
        front: Callable[[], None],
    ) -> None:
        self._make_session = make_session
        self._window = window
        self._now = now
        self._front = front  # Fenster nach vorne holen (window.bring_to_front …)
        self._tray = None
        self._quitting = threading.Event()
        self._stop = threading.Event()

    # --- Symbol ------------------------------------------------------------------------

    def attach_tray(self, tray) -> None:
        self._tray = tray

    def should_hide(self) -> bool:
        """X am Fenster: ausblenden, solange es das Symbol gibt und nicht beendet wird."""
        return self._tray is not None and not self._quitting.is_set()

    def quit(self) -> None:
        """„Beenden“ im Symbolmenü: ab jetzt schließt X wirklich; dann schließen."""
        self._quitting.set()
        self._window.destroy()

    def session_ending(self) -> None:
        """Abmelden/Herunterfahren: nicht ausblenden, sondern normal schließen lassen."""
        self._quitting.set()

    def hidden(self) -> None:
        """Nach dem Ausblenden: beim allerersten Mal erklären, wo das Programm geblieben ist."""
        with self._make_session() as session:
            if settings_service.hide_hint_shown(session):
                return
            settings_service.set_hide_hint_shown(session)
        self._tray.notify(reminder.APP_NAME, HIDE_HINT, on_click=self.open)

    def open(self) -> None:
        self._window.show()
        self._front()

    def open_overview(self) -> None:
        with self._make_session() as session:
            settings_service.set_current_view(session, "my_tasks")
        self.open()
        self._window.evaluate_js(SHOW_OVERVIEW_SCRIPT)

    # --- Erinnerung --------------------------------------------------------------------

    def tick(self) -> None:
        try:
            now = self._now()
            with self._make_session() as session:
                summary = reminder.summarize(list_open_tasks(session), now.date())
                due = reminder.is_due(
                    now,
                    settings_service.reminder(session),
                    settings_service.reminder_last_date(session),
                )
                if due:
                    settings_service.set_reminder_last_date(session, now.date())
            if self._tray is None:
                return
            self._tray.set_tooltip(reminder.tooltip(summary))
            text = reminder.message(summary) if due else None
            if text is not None:
                self._tray.notify(*text, on_click=self.open_overview)
        except Exception:
            logger.exception("Erinnerung fehlgeschlagen")

    def run_reminders(self) -> None:
        """Eigener Thread: sofort prüfen (PC war zur Uhrzeit aus), dann jede Minute."""
        while not self._stop.is_set():
            self.tick()
            self._stop.wait(TICK_SECONDS)

    def stop(self) -> None:
        self._stop.set()
```

- [ ] **Schritt 4: Tests grün** – `uv run pytest tests/test_background.py -q`, `uv run ruff check .`

---

## Aufgabe 6: Fenster und Start verdrahten

**Dateien:** `window.py`, `launcher.py`, `tests/test_window.py`, `tests/test_launcher.py`

- [ ] **Schritt 1: Tests ergänzen** – in `tests/test_window.py`

```python
from meineaufgaben.window import close_or_hide


class Controller:
    def __init__(self, hide):
        self.hide, self.hidden_calls = hide, 0

    def should_hide(self):
        return self.hide

    def hidden(self):
        self.hidden_calls += 1


def test_close_hides_when_tray_is_there():
    window, calls = FakeWindow(), []
    handler = close_or_hide(
        window, Controller(True), remember=lambda: calls.append("merken"),
        flush=lambda: calls.append("leeren"),
    )
    assert handler() is False
    wait_for(lambda: window.hidden)  # Ausblenden läuft im eigenen Thread
    assert calls == []


def test_close_quits_without_tray():
    window, calls = FakeWindow(), []
    handler = close_or_hide(
        window, Controller(False), remember=lambda: calls.append("merken"),
        flush=lambda: calls.append("leeren") or False,
    )
    assert handler() is False  # flush bricht das erste Schließen ab, wie bisher
    assert calls == ["merken", "leeren"]
```

  `FakeWindow` in `test_window.py` um `hide()` (setzt `self.hidden = True`) ergänzen; `wait_for`
  als kleine Hilfsfunktion (bis 2 s pollen) anlegen, falls es sie noch nicht gibt.

  In `tests/test_launcher.py`:

```python
def test_background_flag_is_read():
    assert launcher.wants_background(["--hintergrund"]) is True
    assert launcher.wants_background([]) is False


def test_second_start_asks_tray_first(monkeypatch):
    calls = []
    monkeypatch.setattr(launcher, "signal_running_instance", lambda: calls.append("tray") or True)
    monkeypatch.setattr(launcher, "bring_running_to_front", lambda pid: calls.append("alt"))
    launcher.show_running_instance(pid=42)
    assert calls == ["tray"]
```

- [ ] **Schritt 2: muss scheitern** – `uv run pytest tests/test_window.py tests/test_launcher.py -q`

- [ ] **Schritt 3: `window.py` ändern**

  a) Neuer `closing`-Haken, ersetzt das bisherige Anhängen von `remember_placement` und
  `flush_before_close`:

```python
def close_or_hide(window, controller, *, remember, flush) -> Callable[[], bool | None]:
    """Einziger Haken für window.events.closing (pywebview bricht ab, sobald EIN Haken False
    liefert – getrennte Haken würden beim Ausblenden trotzdem leeren und schließen).

    Mit Symbol im Infobereich: ausblenden (in eigenem Thread, hide() wartet auf den
    Fenster-Thread, in dem dieser Haken läuft). Sonst – oder beim Beenden/Abmelden – wie
    bisher: Lage merken, wartendes Löschen abschicken, schließen."""

    def hide() -> None:
        try:
            window.hide()
            controller.hidden()
        except Exception:
            logger.exception("Fenster konnte nicht ausgeblendet werden")

    def on_closing() -> bool | None:
        if controller.should_hide():
            threading.Thread(target=hide, daemon=True).start()
            return False
        remember()
        return flush()

    return on_closing
```

  `remember_placement` bleibt, wird aber nur noch hier aufgerufen. Achtung: `flush_before_close`
  ruft zum Schluss `window.destroy()` – dabei kommt `closing` erneut; dann ist `should_hide()`
  durch `quit()`/fehlendes Symbol schon falsch, und der zweite Durchlauf geht durch.
  **Wichtig:** `remember()` beim zweiten Durchlauf ist harmlos (gleiche Lage).

  b) Abmelden/Herunterfahren erkennen – Unterklassen-Haken am WinForms-Fenster, angelegt im
  `before_show`-Haken (läuft im Fenster-Thread, wie `SetWindowSubclass` es verlangt):

```python
WM_QUERYENDSESSION = 0x0011
SUBCLASS_ID = 0x4D41  # „MA“
SUBCLASSPROC = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
    ctypes.c_size_t, ctypes.c_size_t,
)


def watch_session_end(window, on_session_end: Callable[[], None]) -> Callable[[], None]:
    """Haken für before_show: WinForms löst beim Abmelden FormClosing aus – vorher muss
    feststehen, dass nicht ausgeblendet wird. Die Unterklasse sieht WM_QUERYENDSESSION vor
    WinForms."""
    holder: list = []

    def before_show() -> None:
        try:
            comctl32 = ctypes.WinDLL("comctl32")

            @SUBCLASSPROC
            def proc(hwnd, msg, wparam, lparam, _id, _data):
                if msg == WM_QUERYENDSESSION:
                    on_session_end()
                return comctl32.DefSubclassProc(hwnd, msg, wparam, lparam)

            comctl32.DefSubclassProc.argtypes = [
                wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            comctl32.DefSubclassProc.restype = ctypes.c_ssize_t
            comctl32.SetWindowSubclass.argtypes = [
                wintypes.HWND, SUBCLASSPROC, ctypes.c_size_t, ctypes.c_size_t]
            holder.append(proc)  # Referenz halten
            comctl32.SetWindowSubclass(_native_hwnd(window), proc, SUBCLASS_ID, 0)
        except Exception:
            logger.exception("Abmelden kann nicht erkannt werden")

    return before_show
```

  `_windows_user32` und `_window_of_process` brauchen `from ctypes import wintypes` – oben im
  Modul importieren.

  c) `run_window(on_shown=None, *, background=False)`:

```python
    autostart = Autostart.for_this_installation()
    window = webview.create_window(
        "Meine Aufgaben", session_url(port, token), hidden=background,
        **window_options(placement),
    )
    app = create_app(
        settings, port=port, session_token=token, set_window_title=title_setter(window),
        autostart=autostart,
    )
    ...  # Server starten wie bisher

    def front() -> None:
        user32 = _windows_user32()
        if user32 is not None:
            bring_to_front(user32, _own_window(user32))

    controller = Background(app.state.sessionmaker, window, front=front)
    tray = Tray(
        ICON_PATH, on_open=controller.open, on_quit=controller.quit,
        on_session_end=controller.session_ending,
    )
    if tray.start():
        controller.attach_tray(tray)
    elif background:
        # Ohne Symbol wäre ein verborgenes Fenster unerreichbar – dann doch zeigen.
        threading.Thread(target=window.show, daemon=True).start()
    threading.Thread(target=controller.run_reminders, name="Erinnerung", daemon=True).start()

    set_app_user_model_id(_windows_shell32())
    if placement is not None:
        window.events.before_show += restore_placement(window, placement)
    window.events.before_show += watch_session_end(window, controller.session_ending)
    window.events.closing += close_or_hide(
        window, controller,
        remember=remember_placement(window, saved_placement),
        flush=flush_before_close(window),
    )
    webview.start(front_when_shown, (window, on_shown), icon=str(ICON_PATH))
    controller.stop()
    tray.stop()
    server.should_exit = True
    thread.join(timeout=5)
```

  `set_app_user_model_id` muss vor dem ersten Fenster bleiben – das Symbolfenster ist kein
  Taskleistenfenster; die Reihenfolge Tray vor App-ID ist unkritisch, beim Umsetzen trotzdem
  prüfen, dass die Taskleiste weiter „Meine Aufgaben“ zeigt.

  In `main()` (Befehl `meineaufgaben-fenster`): `run_window(background=wants_background(sys.argv[1:]))`
  und im `AlreadyRunning`-Zweig `show_running_instance`.

- [ ] **Schritt 4: `launcher.py` ändern**

```python
from meineaufgaben.tray import signal_running_instance

BACKGROUND_ARG = "--hintergrund"


def wants_background(args: list[str]) -> bool:
    return BACKGROUND_ARG in args


def show_running_instance(pid: int | None) -> None:
    """Zweiter Start: laufendes Fenster zeigen – erst über das Symbol (klappt auch, wenn das
    Fenster ausgeblendet ist), sonst wie bisher, sonst Hinweis."""
    if signal_running_instance():
        return
    if pid is None or not bring_running_to_front(pid):
        show_info(ALREADY_RUNNING_MESSAGE)
```

  - `main()`: `background = wants_background(sys.argv[1:])`; im `AlreadyRunning`-Zweig
    `show_running_instance(running_pid(data_dir))` – **außer** bei `background`: Dann still
    beenden (Autostart, obwohl schon offen – nichts zeigen).
  - `_start(data_dir, background)`: Ladeanzeige nur ohne `background` (sonst ein Ersatz mit
    `close()`, der nichts tut); `open_window(splash.close, background)`.
  - `autostart.py` nutzt `BACKGROUND_ARG` aus `launcher.py` statt eigener Konstante.

- [ ] **Schritt 5: Alle Tests grün** – `uv run pytest -q`, `uv run ruff check .`

---

## Aufgabe 7: Oberfläche

**Dateien:** neu `frontend/src/components/StartupDialog.svelte`, `frontend/src/lib/overview.ts`
(+ Test), `lib/api/settings.ts` (+ Test), `lib/types.ts`, `lib/labels.de.ts`, `App.svelte`

- [ ] **Schritt 1: Tests** – in `lib/api/settings.test.ts` die Tabelle ergänzen:

```ts
    ['getReminder', () => api.getReminder(), 'GET', '/api/settings/reminder', undefined],
    [
      'setReminder',
      () => api.setReminder({ enabled: false, time: '06:45' }),
      'PUT',
      '/api/settings/reminder',
      { enabled: false, time: '06:45' },
    ],
    ['getAutostart', () => api.getAutostart(), 'GET', '/api/settings/autostart', undefined],
    [
      'setAutostart',
      () => api.setAutostart(true),
      'PUT',
      '/api/settings/autostart',
      { enabled: true },
    ],
```

  Neu `lib/overview.test.ts`:

```ts
import { describe, expect, it, vi } from 'vitest';
import { SHOW_OVERVIEW_HOOK, registerShowOverview } from './overview';

describe('Haken „Übersicht zeigen“', () => {
  it('ruft die Funktion auf und räumt auf', () => {
    const target: Record<string, unknown> = {};
    const show = vi.fn();
    const stop = registerShowOverview(show, target);
    (target[SHOW_OVERVIEW_HOOK] as () => void)();
    expect(show).toHaveBeenCalledOnce();
    stop();
    expect(target[SHOW_OVERVIEW_HOOK]).toBeUndefined();
  });

  it('heißt wie im Backend', () => {
    expect(SHOW_OVERVIEW_HOOK).toBe('__meineaufgabenShowOverview');
  });
});
```

  Und in `backend/tests/test_background.py` als Gegenstück:

```python
def test_hook_name_matches_frontend():
    from pathlib import Path

    from meineaufgaben.background import SHOW_OVERVIEW_HOOK
    from meineaufgaben.config import PROJECT_ROOT

    source = (PROJECT_ROOT / "frontend" / "src" / "lib" / "overview.ts").read_text("utf-8")
    assert f"'{SHOW_OVERVIEW_HOOK}'" in source
```

- [ ] **Schritt 2: muss scheitern** – `cd frontend; npx vitest run src/lib`

- [ ] **Schritt 3: Typen, API, Haken**

  `lib/types.ts`:

```ts
export interface ReminderSetting {
  enabled: boolean;
  time: string; // HH:MM
}

export interface AutostartState {
  available: boolean;
  enabled: boolean;
}
```

  `lib/api/settings.ts` (Kopfkommentar um „Erinnerung, Autostart“ ergänzen):

```ts
export const getReminder = (): Promise<ReminderSetting> => request('GET', '/settings/reminder');
export const setReminder = (value: ReminderSetting): Promise<ReminderSetting> =>
  request('PUT', '/settings/reminder', value);
export const getAutostart = (): Promise<AutostartState> => request('GET', '/settings/autostart');
export const setAutostart = (enabled: boolean): Promise<AutostartState> =>
  request('PUT', '/settings/autostart', { enabled });
```

  `lib/overview.ts`:

```ts
// Klick auf die tägliche Erinnerung: Das Programmfenster (background.py) ruft diesen Haken,
// damit die Übersicht sofort erscheint, auch wenn gerade ein Plan offen ist.

export const SHOW_OVERVIEW_HOOK = '__meineaufgabenShowOverview';

type Target = Record<string, unknown>;

export function registerShowOverview(show: () => void, target: Target): () => void {
  target[SHOW_OVERVIEW_HOOK] = show;
  return () => {
    delete target[SHOW_OVERVIEW_HOOK];
  };
}
```

- [ ] **Schritt 4: Texte** – `lib/labels.de.ts`

```ts
  startup: 'Start und Erinnerung',
  startWithWindows: 'Mit Windows starten',
  startWithWindowsHint:
    'Meine Aufgaben startet bei der Anmeldung unsichtbar und zeigt sein Symbol neben der Uhr.',
  startWithWindowsUnavailable: 'Nur im Programmfenster verfügbar.',
  dailyReminder: 'Tägliche Erinnerung um',
  dailyReminderHint:
    'Einmal am Tag eine Windows-Benachrichtigung, wenn Aufgaben heute fällig oder überfällig sind.',
```

- [ ] **Schritt 5: Dialog** – `components/StartupDialog.svelte` nach dem Muster von
  `BackupDialog.svelte` (`<dialog>` mit `showModal`, `attempt`, Fehlerzeile, Schließen-Knopf):

```svelte
<script lang="ts">
  // Mit Windows starten und tägliche Erinnerung. Speichert jede Änderung sofort.
  import { onMount } from 'svelte';
  import * as api from '../lib/api/settings';
  import { ApiError } from '../lib/api/client';
  import { L } from '../lib/labels.de';
  import type { AutostartState, ReminderSetting } from '../lib/types';

  interface Props {
    onclose: () => void;
  }
  let { onclose }: Props = $props();

  let dialog = $state<HTMLDialogElement>();
  let autostart = $state<AutostartState>({ available: false, enabled: false });
  let reminder = $state<ReminderSetting>({ enabled: true, time: '08:00' });
  let loaded = $state(false);
  let error = $state<string | null>(null);

  $effect(() => {
    dialog?.showModal();
  });

  async function attempt(action: () => Promise<void>) {
    error = null;
    try {
      await action();
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
      // echten Stand zurückholen (z. B. Registry hat abgelehnt)
      autostart = await api.getAutostart().catch(() => autostart);
    }
  }

  onMount(() => {
    attempt(async () => {
      [autostart, reminder] = await Promise.all([api.getAutostart(), api.getReminder()]);
      loaded = true;
    });
  });

  const toggleAutostart = (enabled: boolean) =>
    attempt(async () => {
      autostart = await api.setAutostart(enabled);
    });

  const saveReminder = (changes: Partial<ReminderSetting>) =>
    attempt(async () => {
      reminder = await api.setReminder({ ...reminder, ...changes });
    });
</script>

<dialog bind:this={dialog} aria-labelledby="startup-title" onclose={onclose}>
  <h2 id="startup-title">{L.startup}</h2>
  {#if loaded}
    <label class="row">
      <input
        type="checkbox"
        checked={autostart.enabled}
        disabled={!autostart.available}
        aria-describedby="autostart-hint"
        onchange={(e) => toggleAutostart(e.currentTarget.checked)}
      />
      {L.startWithWindows}
    </label>
    <p id="autostart-hint" class="hint muted">
      {autostart.available ? L.startWithWindowsHint : L.startWithWindowsUnavailable}
    </p>

    <div class="row">
      <label>
        <input
          type="checkbox"
          checked={reminder.enabled}
          aria-describedby="reminder-hint"
          onchange={(e) => saveReminder({ enabled: e.currentTarget.checked })}
        />
        {L.dailyReminder}
      </label>
      <input
        type="time"
        aria-label={L.dailyReminder}
        value={reminder.time}
        disabled={!reminder.enabled}
        required
        onchange={(e) => {
          if (e.currentTarget.value) saveReminder({ time: e.currentTarget.value });
        }}
      />
    </div>
    <p id="reminder-hint" class="hint muted">{L.dailyReminderHint}</p>
  {/if}
  {#if error}<p class="error" role="alert">{error}</p>{/if}
  <div class="actions">
    <button onclick={() => dialog?.close()}>{L.close}</button>
  </div>
</dialog>

<style>
  .row { display: flex; align-items: center; gap: 0.5rem; }
  .hint { font-size: 0.8rem; margin: 0.2rem 0 1rem 1.6rem; }
  .actions { display: flex; justify-content: flex-end; }
</style>
```

  Klassen für Dialog, Fehler und Knöpfe aus `BackupDialog.svelte` übernehmen, damit es gleich
  aussieht (hell/dunkel). `<input type="time">` liefert in WebView2 `HH:MM` – passt zum Server.

- [ ] **Schritt 6: Einbinden** – `App.svelte`
  - `import StartupDialog …`, `import { registerShowOverview } from './lib/overview';`
  - `let showStartup = $state(false);`
  - Fußzeile: `<button class="footer-button" onclick={() => (showStartup = true)}>{L.startup}</button>`
    zwischen „Sicherungen“ und `AppearanceMenu`. Prüfen, dass die Fußzeile einzeilig bleibt;
    sonst Knopftext kürzer („Erinnerung“) und den langen Text als `title`.
  - `{#if showStartup}<StartupDialog onclose={() => (showStartup = false)} />{/if}`
  - in `onMount`: `const stopOverview = registerShowOverview(() => attempt(() => openOverall('my_tasks')), window as unknown as Record<string, unknown>);`
    und im Aufräumen `stopOverview()`.

- [ ] **Schritt 7: Prüfen** – `npx vitest run`, `npm run check`, `npm run build`

- [ ] **Schritt 8: Browserabnahme** (Entwicklungsbetrieb, Testordner wie bei Plan 10): Dialog hell
  und dunkel, Tastatur (Tab-Reihenfolge, Esc schließt), Autostart-Schalter gesperrt mit Hinweis,
  Uhrzeit speichern und nach Neuladen wieder da.

---

## Aufgabe 8: Handtest durch den Nutzer

Kann ich hier nicht vollständig: Diese Claude-App sieht `HKCU` nur als eigene Kopie, und der
Autostart braucht eine echte Anmeldung. Checkliste für den Nutzer:

- [ ] Doppelklick auf die Verknüpfung: Fenster wie gewohnt, Symbol neben der Uhr, Tooltip mit Stand
- [ ] X: Fenster verschwindet, einmalig Hinweis-Benachrichtigung; zweites X: kein Hinweis mehr
- [ ] Klick aufs Symbol und Doppelklick auf die Verknüpfung: Fenster kommt nach vorne
- [ ] Rechtsklick → Beenden: Programm endet, Symbol verschwindet, Fensterlage beim nächsten Start gleich
- [ ] Aufgabe löschen und sofort Beenden: Aufgabe bleibt gelöscht
- [ ] „Mit Windows starten“ an → im Task-Manager unter „Autostart-Apps“ als „MeineAufgaben“ sichtbar
- [ ] Abmelden/Anmelden: nur das Symbol erscheint, kein Fenster, keine Ladeanzeige
- [ ] Erinnerung auf eine Uhrzeit in 2 Minuten stellen (mit einer heute fälligen Aufgabe):
      Benachrichtigung kommt, Klick öffnet die Übersicht; danach heute keine zweite
- [ ] Herunterfahren mit ausgeblendetem Fenster: kein „Diese App verhindert das Herunterfahren“
      über die bisherigen ≤ 3 Sekunden hinaus
- [ ] Explorer im Task-Manager neu starten: Symbol ist danach wieder da

---

## Aufgabe 9: Doku, Security-Scan, Release

- [ ] `docs/anleitung.md`: neuer Abschnitt „Infobereich, Autostart und Erinnerung“ (Verhalten von X,
  Beenden, Dialog „Start und Erinnerung“, Abschalten auch im Task-Manager)
- [ ] `docs/sicherheit.md`: Autostart-Eintrag (was genau drinsteht), Signal an das Symbolfenster
- [ ] `CHANGELOG.md` unter `[Unreleased]` → „Neu: Infobereich und tägliche Erinnerung“
- [ ] `ROADMAP.md`: Zeile „11 – Infobereich und Erinnerungen ✓“; Hinweis auf geplante Pläne 12–15
  (Schnellerfassung, Verschieben/Kopieren zwischen Plänen, ICS-Export, Drucken/PDF)
- [ ] `design.md`, Abschnitt Plan 11: Abweichungen vom Entwurf nachtragen (eigener Dialog statt
  Menüeintrag)
- [ ] Security-Scan der Änderungen seit `c5ed50d` (nach Bestätigung durch den Nutzer), Befunde beheben
- [ ] Version 1.5.0 in `pyproject.toml`/`package.json`, Commit und Tag nur nach Freigabe
