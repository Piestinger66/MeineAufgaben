"""Symbol im Infobereich (neben der Uhr) mit Menü und Benachrichtigung – per ctypes.

Windows 10/11 zeigt die „Sprechblase“ eines Symbols (NIF_INFO) als normale Benachrichtigung;
ein Klick darauf kommt als NIN_BALLOONUSERCLICK zurück. So braucht es kein zusätzliches Paket.

Das Symbol gehört zu einem unsichtbaren Fenster der obersten Ebene mit eigener Klasse:
- nur solche Fenster bekommen die Rundrufe TaskbarCreated (Explorer neu gestartet) und
  WM_QUERYENDSESSION;
- ein zweiter Start findet es über den Klassennamen und bittet per WM_SHOW_WINDOW, das
  Programmfenster zu zeigen (signal_running_instance). Mehr als „zeigen“ kann dieses Signal
  nicht auslösen.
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
NIN_SELECT = 0x0400
NIN_KEYSELECT = 0x0401
NIN_BALLOONUSERCLICK = 0x0405

NIM_ADD, NIM_MODIFY, NIM_DELETE, NIM_SETVERSION = 0, 1, 2, 4
NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO, NIF_SHOWTIP = 0x1, 0x2, 0x4, 0x10, 0x80
NIIF_USER, NIIF_LARGE_ICON = 0x4, 0x20
NOTIFYICON_VERSION_4 = 4

IMAGE_ICON, LR_LOADFROMFILE, LR_DEFAULTSIZE = 1, 0x10, 0x40
MF_STRING = 0
TPM_RIGHTBUTTON, TPM_NONOTIFY, TPM_RETURNCMD = 0x2, 0x80, 0x100
MENU_OPEN, MENU_QUIT = 1, 2

# Puffergrößen in NOTIFYICONDATAW, ohne abschließende Null
TIP_LEN, INFO_TITLE_LEN, INFO_LEN = 127, 63, 255

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(
    LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)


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
    """NOTIFYICON_VERSION_4: Das Ereignis steht im Low-Word von lParam."""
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
        data.szTip = tip[:TIP_LEN]
    if title is not None:
        data.szInfoTitle = title[:INFO_TITLE_LEN]
    if text is not None:
        data.szInfo = text[:INFO_LEN]


def _spawn(action: Callable[[], None]) -> None:
    def run() -> None:
        try:
            action()
        except Exception:
            logger.exception("Aktion aus dem Infobereich fehlgeschlagen")

    threading.Thread(target=run, daemon=True).start()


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


def _api():
    """user32/shell32/kernel32 mit Typangaben (Handles sind unter 64 Bit Zeiger)."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    hwnd, uint, wparam, lparam = wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    msg_p = ctypes.POINTER(wintypes.MSG)
    signatures = {
        (user32, "RegisterClassW"): ([ctypes.POINTER(WNDCLASSW)], wintypes.ATOM),
        (user32, "CreateWindowExW"): (
            [
                wintypes.DWORD,
                wintypes.LPCWSTR,
                wintypes.LPCWSTR,
                wintypes.DWORD,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_int,
                hwnd,
                wintypes.HMENU,
                wintypes.HINSTANCE,
                wintypes.LPVOID,
            ],
            hwnd,
        ),
        (user32, "DefWindowProcW"): ([hwnd, uint, wparam, lparam], LRESULT),
        (user32, "DestroyWindow"): ([hwnd], wintypes.BOOL),
        (user32, "PostMessageW"): ([hwnd, uint, wparam, lparam], wintypes.BOOL),
        (user32, "PostQuitMessage"): ([ctypes.c_int], None),
        (user32, "GetMessageW"): ([msg_p, hwnd, uint, uint], wintypes.BOOL),
        (user32, "TranslateMessage"): ([msg_p], wintypes.BOOL),
        (user32, "DispatchMessageW"): ([msg_p], LRESULT),
        (user32, "RegisterWindowMessageW"): ([wintypes.LPCWSTR], uint),
        (user32, "LoadImageW"): (
            [wintypes.HINSTANCE, wintypes.LPCWSTR, uint, ctypes.c_int, ctypes.c_int, uint],
            wintypes.HANDLE,
        ),
        (user32, "DestroyIcon"): ([wintypes.HICON], wintypes.BOOL),
        (user32, "CreatePopupMenu"): ([], wintypes.HMENU),
        (user32, "AppendMenuW"): (
            [wintypes.HMENU, uint, ctypes.c_size_t, wintypes.LPCWSTR],
            wintypes.BOOL,
        ),
        (user32, "SetMenuDefaultItem"): ([wintypes.HMENU, uint, uint], wintypes.BOOL),
        (user32, "TrackPopupMenu"): (
            [wintypes.HMENU, uint, ctypes.c_int, ctypes.c_int, ctypes.c_int, hwnd, wintypes.LPVOID],
            wintypes.BOOL,
        ),
        (user32, "DestroyMenu"): ([wintypes.HMENU], wintypes.BOOL),
        (user32, "GetCursorPos"): ([ctypes.POINTER(wintypes.POINT)], wintypes.BOOL),
        (user32, "SetForegroundWindow"): ([hwnd], wintypes.BOOL),
        (user32, "FindWindowW"): ([wintypes.LPCWSTR, wintypes.LPCWSTR], hwnd),
        (user32, "GetWindowThreadProcessId"): (
            [hwnd, ctypes.POINTER(wintypes.DWORD)],
            wintypes.DWORD,
        ),
        (user32, "AllowSetForegroundWindow"): ([wintypes.DWORD], wintypes.BOOL),
        (shell32, "Shell_NotifyIconW"): (
            [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)],
            wintypes.BOOL,
        ),
        (kernel32, "GetModuleHandleW"): ([wintypes.LPCWSTR], wintypes.HMODULE),
    }
    for (dll, name), (args, result) in signatures.items():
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
        self._user32 = self._shell32 = None
        self._tip = "Meine Aufgaben"
        self._taskbar_created = 0
        self._wndproc = WNDPROC(self._window_proc)  # Referenz halten, sonst räumt Python sie ab

    # --- öffentlich --------------------------------------------------------------------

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
        with self._lock:
            hwnd = self._hwnd
        if hwnd:
            self._user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)

    # --- Fenster-Thread ----------------------------------------------------------------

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
        user32 = self._user32
        menu = user32.CreatePopupMenu()
        try:
            user32.AppendMenuW(menu, MF_STRING, MENU_OPEN, "Öffnen")
            user32.AppendMenuW(menu, MF_STRING, MENU_QUIT, "Beenden")
            user32.SetMenuDefaultItem(menu, MENU_OPEN, 0)
            point = wintypes.POINT()
            user32.GetCursorPos(ctypes.byref(point))
            # Sonst schließt das Menü nicht, wenn man daneben klickt (bekannte Windows-Eigenheit).
            user32.SetForegroundWindow(hwnd)
            command = user32.TrackPopupMenu(
                menu,
                TPM_RIGHTBUTTON | TPM_RETURNCMD | TPM_NONOTIFY,
                point.x,
                point.y,
                0,
                hwnd,
                None,
            )
            user32.PostMessageW(hwnd, WM_NULL, 0, 0)
        finally:
            user32.DestroyMenu(menu)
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
            if self._taskbar_created and msg == self._taskbar_created:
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
