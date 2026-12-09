"""Natives Programmfenster (pywebview) – aus Ahnengrün übernommen.

Start: uv run meineaufgaben-fenster (Standardstart; der Browserbetrieb
`python -m meineaufgaben` bleibt für die Entwicklung)

Der Server läuft wie im Browserbetrieb auf 127.0.0.1 – nur auf einem freien Port und in
einem Hintergrund-Thread; das Fenster zeigt die gewohnte Oberfläche. Das Frontend spricht
nur per HTTP mit dem Backend (keine js_api-Brücke).

Programmsymbol: Das Fenster läuft unter pythonw.exe; ohne eigene App-ID würde Windows es in der
Taskleiste unter „Python“ einsortieren und dessen Symbol zeigen. Daher eigene App-ID + Symbol
am Fenster (pywebview setzt `icon` unter WinForms tatsächlich, obwohl die Doku nur GTK/QT nennt).
"""

import ctypes
import logging
import os
import socket
import sys
import threading
import time
from collections.abc import Callable

import uvicorn

from meineaufgaben.config import HOST, ICON_PATH, load_settings
from meineaufgaben.instance import (
    ALREADY_RUNNING_MESSAGE,
    AlreadyRunning,
    running_pid,
    single_instance,
)
from meineaufgaben.main import create_app
from meineaufgaben.placement import (
    Placement,
    WindowPlacement,
    apply_placement,
    load_placement,
    placement_path,
    read_placement,
    save_placement,
)
from meineaufgaben.security import new_session_token, session_url

logger = logging.getLogger(__name__)

# Haken im Frontend (frontend/src/lib/leave.ts): schickt ein wartendes Löschen ab.
FLUSH_HOOK = "__meineaufgabenFlush"
FLUSH_SCRIPT = f"Promise.resolve(window.{FLUSH_HOOK}?.())"
FLUSH_TIMEOUT = 3.0


def free_port() -> int:
    """Vom Betriebssystem einen freien Port geben lassen (Port 0 = beliebig)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


def main() -> None:
    """Befehl meineaufgaben-fenster: mit Schutz gegen doppelten Start."""
    try:
        with single_instance(load_settings().data_dir):
            run_window()
    except AlreadyRunning:
        pid = running_pid(load_settings().data_dir)
        if pid is None or not bring_process_to_front(pid):
            sys.exit(ALREADY_RUNNING_MESSAGE)


APP_USER_MODEL_ID = "MeineAufgaben.Programm"


def set_app_user_model_id(shell32) -> bool:
    """Eigene Taskleisten-Identität setzen; muss vor dem ersten Fenster passieren.

    `shell32` ist ctypes.windll.shell32 (oder ein Ersatz im Test), None außerhalb von Windows.
    Scheitert der Aufruf, öffnet das Fenster trotzdem – nur mit Python-Gruppierung.
    """
    if shell32 is None:
        return False
    return shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID) == 0


def _windows_shell32():
    return ctypes.windll.shell32 if sys.platform == "win32" else None


# --- Fenster nach vorne holen --------------------------------------------------------
# Windows lässt ein neues Fenster nur nach vorne, wenn sein Programm dazu berechtigt ist
# („Vordergrund-Sperre“). Beim Doppelklick aufs Desktop-Symbol startet erst uvw, dann Python;
# dauert der Start länger (Datenbank-Update, Sicherung) oder klickt man inzwischen woanders
# hin, verfällt die Berechtigung – das Fenster blinkt dann nur in der Taskleiste.

SW_RESTORE = 9
HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
_SWP_NOSIZE_NOMOVE_SHOW = 0x0001 | 0x0002 | 0x0040


def bring_to_front(user32, hwnd: int) -> bool:
    """Fenster sichtbar nach vorne holen; True, wenn es danach im Vordergrund ist.

    `user32` ist ctypes.windll.user32 (oder ein Ersatz im Test), None außerhalb von Windows.
    Trick: kurz an die Eingabe des bisherigen Vordergrund-Fensters anhängen – dann erlaubt
    Windows SetForegroundWindow. Klappt es trotzdem nicht, wenigstens kurz „immer oben“,
    damit das Fenster nicht hinter anderen versteckt bleibt.
    """
    if user32 is None or not hwnd:
        return False
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    foreground = user32.GetForegroundWindow()
    if foreground == hwnd:
        return True
    other = user32.GetWindowThreadProcessId(foreground, None) if foreground else 0
    own = user32.GetWindowThreadProcessId(hwnd, None)
    attached = bool(other and own and other != own and user32.AttachThreadInput(other, own, True))
    try:
        user32.BringWindowToTop(hwnd)
        in_front = bool(user32.SetForegroundWindow(hwnd))
    finally:
        if attached:
            user32.AttachThreadInput(other, own, False)
    if not in_front:
        for after in (HWND_TOPMOST, HWND_NOTOPMOST):
            user32.SetWindowPos(hwnd, after, 0, 0, 0, 0, _SWP_NOSIZE_NOMOVE_SHOW)
    return in_front


def _windows_user32():
    """user32 mit Typangaben (Fenster-Handles sind unter 64 Bit Zeiger, kein int)."""
    if sys.platform != "win32":
        return None
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    hwnd, dword, boolean = wintypes.HWND, wintypes.DWORD, wintypes.BOOL
    signatures = {
        "IsIconic": ([hwnd], boolean),
        "ShowWindow": ([hwnd, ctypes.c_int], boolean),
        "GetForegroundWindow": ([], hwnd),
        "GetWindowThreadProcessId": ([hwnd, ctypes.POINTER(dword)], dword),
        "AttachThreadInput": ([dword, dword, boolean], boolean),
        "BringWindowToTop": ([hwnd], boolean),
        "SetForegroundWindow": ([hwnd], boolean),
        "SetWindowPos": (
            [hwnd, hwnd, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT],
            boolean,
        ),
        "IsWindowVisible": ([hwnd], boolean),
        "GetWindowPlacement": ([hwnd, ctypes.POINTER(WindowPlacement)], boolean),
        "SetWindowPlacement": ([hwnd, ctypes.POINTER(WindowPlacement)], boolean),
    }
    for name, (args, result) in signatures.items():
        function = getattr(user32, name)
        function.argtypes, function.restype = args, result
    return user32


def _own_window(user32) -> int:
    """Sichtbares Hauptfenster dieses Prozesses (pywebview verrät das Handle nicht threadsicher)."""
    return _window_of_process(user32, os.getpid())


def _window_of_process(user32, pid: int) -> int:
    """Erstes sichtbares Fenster des Prozesses; 0, wenn er (noch) keines hat."""
    from ctypes import wintypes

    pid = ctypes.c_ulong(pid).value
    found: list[int] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _lparam):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(hwnd):
            found.append(hwnd)
            return False
        return True

    user32.EnumWindows(visit, 0)
    return found[0] if found else 0


def bring_process_to_front(pid: int) -> bool:
    """Fenster einer anderen (laufenden) Instanz nach vorne holen; False, wenn es keins gibt
    (z. B. Browserbetrieb oder das Fenster öffnet sich gerade erst)."""
    user32 = _windows_user32()
    if user32 is None:
        return False
    hwnd = _window_of_process(user32, pid)
    if not hwnd:
        return False
    bring_to_front(user32, hwnd)  # klappt der Fokus nicht, liegt es wenigstens kurz oben
    return True


def front_when_shown(window, on_shown: Callable[[], None] | None = None) -> None:
    """Läuft in eigenem Thread (webview.start(func)): wartet aufs Fenster, holt es nach vorne.

    Danach kommt on_shown (Ladeanzeige schließen) – auch wenn das Fenster nie erscheint,
    damit die Anzeige nicht stehen bleibt."""
    try:
        if not window.events.shown.wait(30):
            return
        user32 = _windows_user32()
        if user32 is not None:
            bring_to_front(user32, _own_window(user32))
    finally:
        if on_shown is not None:
            on_shown()


# --- Fensterposition merken (Details in placement.py) ----------------------------------

DEFAULT_SIZE = (1400, 900)
MIN_SIZE = (900, 560)


def window_options(placement: Placement | None) -> dict:
    """Argumente für create_window. Mit gespeicherter Lage: x/y schalten pywebview von
    „mittig“ auf „manuell“ um (die genaue Lage setzt danach restore_placement)."""
    options = {"width": DEFAULT_SIZE[0], "height": DEFAULT_SIZE[1], "min_size": MIN_SIZE}
    if placement is not None:
        options.update(x=placement.left, y=placement.top, maximized=placement.maximized)
    return options


def _native_hwnd(window) -> int:
    """Handle des WinForms-Fensters hinter pywebview; 0, wenn es (noch) keins gibt."""
    try:
        return int(window.native.Handle.ToInt64())
    except Exception:
        return 0


def restore_placement(window, placement: Placement, user32_factory=None) -> Callable[[], None]:
    """Haken für window.events.before_show: läuft im Fenster-Thread, nachdem das Fenster
    angelegt, aber bevor es gezeigt wird – es erscheint also gleich an der richtigen Stelle."""
    user32_factory = user32_factory or _windows_user32

    def before_show() -> None:
        try:
            if apply_placement(user32_factory(), _native_hwnd(window), placement) and (
                placement.maximized
            ):
                # SetWindowPlacement setzt den Zustand des WinForms-Fensters auf „normal“
                # zurück – „maximiert“ aus create_window daher erneut setzen.
                _maximize_native(window)
        except Exception:
            logger.exception("Fensterposition konnte nicht wiederhergestellt werden")

    return before_show


def _maximize_native(window) -> None:
    from System.Windows.Forms import FormWindowState  # pythonnet, nur unter Windows

    window.native.WindowState = FormWindowState.Maximized


def remember_placement(window, path, user32_factory=None) -> Callable[[], None]:
    """Haken für window.events.closing: Lage merken, solange das Fenster noch existiert.
    Gibt nichts zurück – das Schließen hält er nie auf."""
    user32_factory = user32_factory or _windows_user32

    def on_closing() -> None:
        try:
            placement = read_placement(user32_factory(), _native_hwnd(window))
        except Exception:
            logger.exception("Fensterposition konnte nicht gelesen werden")
            return
        if placement is not None:
            save_placement(path, placement)

    return on_closing


def title_setter(window) -> Callable[[str], None]:
    """Fenstertitel setzen, ohne zu blockieren: pywebview wartet beim Setzen, bis das Fenster
    geladen ist – der erste Aufruf kommt aber schon aus create_app, VOR webview.start."""

    def set_title(title: str) -> None:
        threading.Thread(target=setattr, args=(window, "title", title), daemon=True).start()

    return set_title


def flush_before_close(window, timeout: float = FLUSH_TIMEOUT) -> Callable[[], bool | None]:
    """Haken für window.events.closing: Ein Löschen in der Rückgängig-Frist wartet nur im
    Frontend – mit dem Fenster endet auch der Server, das Löschen ginge verloren.

    pywebview ruft den Haken im Fenster-Thread auf; evaluate_js dort wartet auf denselben
    Thread und hängt. Daher: erstes Schließen abbrechen (False), im Hintergrund den Haken
    des Frontends aufrufen und auf sein Promise warten (höchstens timeout), dann das Fenster
    selbst schließen. Das zweite Schließen (aus destroy) geht durch. Fehler oder keine
    Antwort halten das Schließen nie auf."""
    flushed = threading.Event()
    started = threading.Lock()

    def ask_frontend(done: threading.Event) -> None:
        try:
            window.evaluate_js(FLUSH_SCRIPT, lambda _result: done.set())
        except Exception:
            logger.exception("Wartendes Löschen vor dem Schließen fehlgeschlagen")
            done.set()

    def flush_then_close() -> None:
        done = threading.Event()
        threading.Thread(target=ask_frontend, args=(done,), daemon=True).start()
        done.wait(timeout)
        flushed.set()
        window.destroy()

    def on_closing() -> bool | None:
        if flushed.is_set():
            return None
        if started.acquire(blocking=False):
            threading.Thread(target=flush_then_close, daemon=True).start()
        return False

    return on_closing


def run_window(on_shown: Callable[[], None] | None = None) -> None:
    """Server + Fenster; blockiert, bis das Fenster geschlossen wird. Die Sperre gegen
    doppelten Start muss der Aufrufer halten (main bzw. launcher.main)."""
    try:
        import webview
    except ImportError:
        sys.exit("pywebview fehlt. Bitte im Ordner backend „uv sync“ ausführen.")

    port = free_port()
    # Sitzungsgeheimnis: Das Fenster öffnet die Anmelde-Adresse, bekommt dort das
    # Cookie und wird auf die Oberfläche umgeleitet. Nur dieses Fenster kennt das Geheimnis.
    token = new_session_token()
    settings = load_settings()
    saved_placement = placement_path(settings.data_dir)
    placement = load_placement(saved_placement)
    window = webview.create_window(
        "Meine Aufgaben", session_url(port, token), **window_options(placement)
    )
    app = create_app(
        settings, port=port, session_token=token, set_window_title=title_setter(window)
    )
    server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    # Erst das Fenster öffnen, wenn der Server Anfragen annimmt.
    while not server.started:
        if not thread.is_alive():
            sys.exit("Server konnte nicht starten.")
        time.sleep(0.05)

    set_app_user_model_id(_windows_shell32())
    if placement is not None:
        window.events.before_show += restore_placement(window, placement)
    # vor flush_before_close: merken, solange das Fenster noch steht
    window.events.closing += remember_placement(window, saved_placement)
    window.events.closing += flush_before_close(window)
    # blockiert, bis das Fenster geschlossen wird; front_when_shown läuft daneben im Thread
    webview.start(front_when_shown, (window, on_shown), icon=str(ICON_PATH))
    server.should_exit = True
    thread.join(timeout=5)


if __name__ == "__main__":
    main()
