"""Programmfenster: eigene Identität in der Taskleiste (ohne echtes Fenster testbar)."""

import ctypes
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

import pytest

from meineaufgaben.window import (
    APP_USER_MODEL_ID,
    FLUSH_HOOK,
    close_or_hide,
    flush_before_close,
    flush_on_session_end,
    set_app_user_model_id,
    watch_session_end,
)


class FakeShell32:
    def __init__(self, result=0):
        self.result = result
        self.calls: list[str] = []

    def SetCurrentProcessExplicitAppUserModelID(self, app_id):  # noqa: N802 (Windows-API-Name)
        self.calls.append(app_id)
        return self.result


def test_sets_own_app_id_so_taskbar_does_not_group_under_python():
    shell32 = FakeShell32()
    assert set_app_user_model_id(shell32) is True
    assert shell32.calls == [APP_USER_MODEL_ID]


def test_failure_is_not_fatal():
    # HRESULT != 0: Fenster öffnet trotzdem, nur mit Python-Gruppierung.
    assert set_app_user_model_id(FakeShell32(result=-2147024809)) is False


def test_without_windows_nothing_happens():
    assert set_app_user_model_id(None) is False


def test_title_setter_does_not_block():
    """pywebview wartet beim Setzen des Titels, bis das Fenster geladen ist. Der erste Aufruf
    kommt aus create_app VOR webview.start – er darf den Start nicht aufhalten."""
    import threading

    from meineaufgaben.window import title_setter

    loaded = threading.Event()
    done = threading.Event()

    class FakeWindow:
        @property
        def title(self):
            return self._title

        @title.setter
        def title(self, value):
            loaded.wait(5)  # wie pywebview: blockiert bis "geladen"
            self._title = value
            done.set()

    window = FakeWindow()
    title_setter(window)("Testfamilie – MeineAufgaben")  # kehrt sofort zurück
    assert not done.is_set()
    loaded.set()
    assert done.wait(5)
    assert window.title == "Testfamilie – MeineAufgaben"


# --- Fenster nach vorne holen --------------------------------------------------------


class FakeUser32:
    """Merkt sich die Aufrufe; Vordergrund-Sperre per `allow_foreground` nachstellbar."""

    def __init__(self, *, foreground=99, minimized=False, allow_foreground=True):
        self.foreground = foreground
        self.minimized = minimized
        self.allow_foreground = allow_foreground
        self.calls: list[tuple] = []

    def IsIconic(self, hwnd):  # noqa: N802
        return self.minimized

    def ShowWindow(self, hwnd, cmd):  # noqa: N802
        self.calls.append(("ShowWindow", hwnd, cmd))
        self.minimized = False
        return 1

    def GetForegroundWindow(self):  # noqa: N802
        return self.foreground

    def GetWindowThreadProcessId(self, hwnd, _pid):  # noqa: N802
        return {99: 7, 42: 3}.get(hwnd, 0)

    def AttachThreadInput(self, a, b, attach):  # noqa: N802
        self.calls.append(("AttachThreadInput", a, b, attach))
        return 1

    def BringWindowToTop(self, hwnd):  # noqa: N802
        self.calls.append(("BringWindowToTop", hwnd))
        return 1

    def SetForegroundWindow(self, hwnd):  # noqa: N802
        self.calls.append(("SetForegroundWindow", hwnd))
        if self.allow_foreground:
            self.foreground = hwnd
        return int(self.allow_foreground)

    def SetWindowPos(self, hwnd, after, *_rest):  # noqa: N802
        self.calls.append(("SetWindowPos", hwnd, after))
        return 1


def _names(user32):
    return [c[0] for c in user32.calls]


def test_bring_to_front_borrows_input_of_foreground_window():
    from meineaufgaben.window import bring_to_front

    user32 = FakeUser32()
    assert bring_to_front(user32, 42) is True
    assert user32.foreground == 42
    # an die Eingabe des bisherigen Vordergrund-Fensters anhängen und wieder lösen
    assert user32.calls[0] == ("AttachThreadInput", 7, 3, True)
    assert user32.calls[-1] == ("AttachThreadInput", 7, 3, False)
    assert "SetWindowPos" not in _names(user32)


def test_minimized_window_is_restored_first():
    from meineaufgaben.window import SW_RESTORE, bring_to_front

    user32 = FakeUser32(minimized=True)
    bring_to_front(user32, 42)
    assert user32.calls[0] == ("ShowWindow", 42, SW_RESTORE)


def test_when_windows_refuses_window_is_at_least_shown_on_top():
    """Vordergrund-Sperre: dann wenigstens kurz „immer oben“, damit es sichtbar wird."""
    from meineaufgaben.window import HWND_NOTOPMOST, HWND_TOPMOST, bring_to_front

    user32 = FakeUser32(allow_foreground=False)
    assert bring_to_front(user32, 42) is False
    positions = [c for c in user32.calls if c[0] == "SetWindowPos"]
    assert positions == [("SetWindowPos", 42, HWND_TOPMOST), ("SetWindowPos", 42, HWND_NOTOPMOST)]


def test_already_in_front_does_nothing():
    from meineaufgaben.window import bring_to_front

    user32 = FakeUser32(foreground=42)
    assert bring_to_front(user32, 42) is True
    assert user32.calls == []


def test_bring_to_front_without_windows_or_handle():
    from meineaufgaben.window import bring_to_front

    assert bring_to_front(None, 42) is False
    assert bring_to_front(FakeUser32(), 0) is False


# --- Vor dem Schließen: wartendes Löschen abschicken ------------------------------------
# pywebview ruft den closing-Haken im Fenster-Thread auf; evaluate_js dort würde hängen.
# Daher: erstes Schließen abbrechen, im Hintergrund abschicken, dann selbst schließen.


class ClosingWindow:
    def __init__(self, answer=True, error=None):
        self.answer = answer  # True: Promise löst auf (Callback), False: keine Antwort
        self.error = error
        self.scripts: list[str] = []
        self.destroyed = threading.Event()

    def evaluate_js(self, script, callback=None):
        self.scripts.append(script)
        if self.error:
            raise self.error
        if self.answer:
            callback(None)

    def destroy(self):
        self.destroyed.set()


def test_first_close_is_cancelled_flushes_then_closes():
    window = ClosingWindow()
    on_closing = flush_before_close(window, timeout=5)
    assert on_closing() is False  # pywebview: False bricht das Schließen ab
    assert window.destroyed.wait(5)
    assert FLUSH_HOOK in window.scripts[0]
    assert on_closing() is None  # zweites Schließen (aus destroy) geht durch


def test_repeated_close_while_flushing_flushes_once():
    window = ClosingWindow()
    window.destroy = lambda: None  # Schließen "hängt" noch
    on_closing = flush_before_close(window, timeout=5)
    on_closing()
    on_closing()
    time.sleep(0.2)
    assert len(window.scripts) == 1


def test_javascript_error_does_not_prevent_closing():
    window = ClosingWindow(error=RuntimeError("Seite kaputt"))
    flush_before_close(window, timeout=5)()
    assert window.destroyed.wait(5)


def test_no_answer_closes_after_timeout():
    window = ClosingWindow(answer=False)
    flush_before_close(window, timeout=0.1)()
    assert window.destroyed.wait(5)


def test_hook_name_matches_frontend():
    leave = Path(__file__).parents[2] / "frontend" / "src" / "lib" / "leave.ts"
    assert f"FLUSH_HOOK = '{FLUSH_HOOK}'" in leave.read_text(encoding="utf-8")


class FakeShownEvent:
    def __init__(self, shown: bool):
        self.shown = shown

    def wait(self, timeout=None):
        return self.shown


class FakeWindowWithEvents:
    def __init__(self, shown: bool):
        self.events = type("Events", (), {"shown": FakeShownEvent(shown)})()


def test_front_when_shown_reports_visible_window(monkeypatch):
    """Die Ladeanzeige verschwindet erst, wenn das Programmfenster da ist."""
    from meineaufgaben import window as window_module

    monkeypatch.setattr(window_module, "_windows_user32", lambda: None)
    reported = []
    window_module.front_when_shown(FakeWindowWithEvents(True), lambda: reported.append(True))
    assert reported == [True]


def test_front_when_shown_reports_even_if_window_never_appears(monkeypatch):
    """Sonst bliebe die Ladeanzeige stehen, obwohl nichts mehr kommt."""
    from meineaufgaben import window as window_module

    monkeypatch.setattr(window_module, "_windows_user32", lambda: None)
    reported = []
    window_module.front_when_shown(FakeWindowWithEvents(False), lambda: reported.append(True))
    assert reported == [True]


# --- X am Fenster: ausblenden oder schließen ---------------------------------------------


class Controller:
    def __init__(self, hide):
        self.hide = hide
        self.hidden_calls = 0

    def should_hide(self):
        return self.hide

    def hidden(self):
        self.hidden_calls += 1


class HidingWindow:
    def __init__(self):
        self.was_hidden = threading.Event()

    def hide(self):
        self.was_hidden.set()


def test_close_hides_when_tray_is_there():
    window, calls, controller = HidingWindow(), [], Controller(True)
    handler = close_or_hide(
        window,
        controller,
        remember=lambda: calls.append("merken"),
        flush=lambda: calls.append("leeren"),
    )
    assert handler() is False
    assert window.was_hidden.wait(2)  # Ausblenden läuft im eigenen Thread
    deadline = time.monotonic() + 2
    while controller.hidden_calls == 0 and time.monotonic() < deadline:
        time.sleep(0.01)
    assert controller.hidden_calls == 1
    assert calls == []


def test_close_quits_without_tray():
    calls = []
    handler = close_or_hide(
        HidingWindow(),
        Controller(False),
        remember=lambda: calls.append("merken"),
        flush=lambda: calls.append("leeren") or False,
    )
    assert handler() is False  # flush bricht das erste Schließen ab, wie bisher
    assert calls == ["merken", "leeren"]


# --- Herunterfahren und Abmelden ---------------------------------------------------------
# Windows fragt erst (WM_QUERYENDSESSION, 0 = abgelehnt) und meldet dann das Ergebnis
# (WM_ENDSESSION, wParam 0 = doch nicht). Abgebrochenes Schließen gilt als Ablehnung.

WM_QUERYENDSESSION, WM_ENDSESSION = 0x0011, 0x0016


@pytest.fixture
def refusing_window():
    """Echtes Windows-Fenster, das wie WinForms bei abgebrochenem FormClosing mit 0 antwortet."""
    if sys.platform != "win32":
        pytest.skip("nur Windows")
    user32 = ctypes.WinDLL("user32")
    proc_type = ctypes.WINFUNCTYPE(
        ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    )
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, proc_type]
    user32.SetWindowLongPtrW.restype = ctypes.c_void_p
    user32.DefWindowProcW.argtypes = user32.SendMessageW.argtypes = [
        wintypes.HWND,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM,
    ]
    user32.DefWindowProcW.restype = user32.SendMessageW.restype = ctypes.c_ssize_t
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    seen = []

    @proc_type
    def refuse(hwnd, msg, wparam, lparam):
        if msg in (WM_QUERYENDSESSION, WM_ENDSESSION):
            seen.append(msg)
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    hwnd = user32.CreateWindowExW(0, "Static", "", 0, 0, 0, 0, 0, None, None, None, None)
    user32.SetWindowLongPtrW(hwnd, -4, refuse)  # GWLP_WNDPROC
    handle = type("Handle", (), {"ToInt64": lambda self: hwnd})()
    window = type("Window", (), {"native": type("Native", (), {"Handle": handle})()})()
    yield window, lambda msg, wparam=0: user32.SendMessageW(hwnd, msg, wparam, 0), seen
    user32.DestroyWindow(hwnd)


def install(window, on_session_end):
    window.hook = watch_session_end(window, on_session_end)  # hält den Rückruf wie pywebview
    window.hook()


def test_shutdown_is_never_refused(refusing_window):
    window, send, seen = refusing_window
    ended = []
    install(window, lambda: ended.append(True))
    assert send(WM_QUERYENDSESSION) == 1
    assert seen == []  # WinForms sieht die Frage nicht – kein FormClosing, kein Abbruch
    assert ended == []  # noch offen, ob es wirklich dazu kommt


def test_session_end_runs_hook_only_when_really_ending(refusing_window):
    window, send, seen = refusing_window
    ended = []
    install(window, lambda: ended.append(True))
    send(WM_ENDSESSION, 0)  # ein anderes Programm hat abgelehnt
    assert ended == []
    send(WM_ENDSESSION, 1)
    assert ended == [True]
    assert seen == [WM_ENDSESSION, WM_ENDSESSION]  # WinForms schließt danach selbst


def test_failing_hook_does_not_stop_session_end(refusing_window):
    window, send, seen = refusing_window

    def broken():
        raise RuntimeError("kaputt")

    install(window, broken)
    send(WM_ENDSESSION, 1)
    assert seen == [WM_ENDSESSION]


def test_session_end_flushes_while_messages_keep_flowing():
    """evaluate_js braucht den Fenster-Thread: Beim Warten müssen Nachrichten weiterlaufen."""
    window, pumped, calls = ClosingWindow(), threading.Event(), []
    answer = window.evaluate_js

    def evaluate_js(script, callback=None):
        assert pumped.wait(5)
        answer(script, callback)

    window.evaluate_js = evaluate_js
    flush_on_session_end(window, remember=lambda: calls.append("merken"), pump=pumped.set)()
    assert calls == ["merken"]
    assert FLUSH_HOOK in window.scripts[0]
    assert not window.destroyed.is_set()  # Schließen übernimmt WinForms


def test_session_end_does_not_wait_forever():
    window = ClosingWindow(answer=False)
    started = time.monotonic()
    flush_on_session_end(window, remember=lambda: None, pump=lambda: None, timeout=0.1)()
    assert time.monotonic() - started < 2
