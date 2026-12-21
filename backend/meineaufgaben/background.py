"""Hintergrundbetrieb: Erinnerung, Ausblenden statt Schließen, Zeigen, Beenden.

Verbindet Programmfenster (pywebview), Symbol (tray.Tray) und Erinnerungslogik
(services.reminder). Fenster und Symbol sind einfache Objekte – Tests geben Ersatz.
Die Erinnerung läuft hier im Server-Prozess, nicht in der Oberfläche: Sie muss auch bei
ausgeblendetem Fenster und noch nicht geladener Seite kommen.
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
        self._front = front  # Fenster nach vorne holen
        self._tray = None
        self._quitting = threading.Event()
        self._stop = threading.Event()

    # --- Fenster und Symbol --------------------------------------------------------------

    def attach_tray(self, tray) -> None:
        self._tray = tray

    def should_hide(self) -> bool:
        """X am Fenster: ausblenden, solange es das Symbol gibt und nicht beendet wird."""
        return self._tray is not None and not self._quitting.is_set()

    def quit(self) -> None:
        """„Beenden“ im Symbolmenü: Ab jetzt schließt das Fenster wirklich."""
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
        if self._tray is not None:
            self._tray.notify(reminder.APP_NAME, HIDE_HINT, on_click=self.open)

    def open(self) -> None:
        self._window.show()
        self._front()

    def open_overview(self) -> None:
        """Klick auf die Erinnerung. Die gemerkte Ansicht wirkt beim (nächsten) Laden der Seite,
        der Haken sofort, falls sie schon geladen ist."""
        with self._make_session() as session:
            settings_service.set_current_view(session, "my_tasks")
        self.open()
        self._window.evaluate_js(SHOW_OVERVIEW_SCRIPT)

    # --- Erinnerung ----------------------------------------------------------------------

    def tick(self) -> None:
        try:
            now = self._now()
            with self._make_session() as session:
                summary = reminder.summarize(list_open_tasks(session), now.date())
                setting = settings_service.reminder(session)
                due = reminder.is_due(now, setting, settings_service.reminder_last(session))
                if due:
                    settings_service.set_reminder_last(session, reminder.slot(now, setting))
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
