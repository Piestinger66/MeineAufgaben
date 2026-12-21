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


def test_balloon_click_runs_callback_of_last_balloon_once(monkeypatch):
    monkeypatch.setattr(tray, "_spawn", lambda action: action())  # ohne Thread
    calls = []
    clicks = tray.BalloonClicks()
    clicks.remember(lambda: calls.append("erste"))
    clicks.remember(lambda: calls.append("zweite"))
    clicks.clicked()
    clicks.clicked()
    assert calls == ["zweite"]


def test_without_windows_tray_does_not_start(monkeypatch):
    monkeypatch.setattr(tray.sys, "platform", "linux")
    icon = tray.Tray(tray.Path("x.ico"), on_open=print, on_quit=print, on_session_end=print)
    assert icon.start() is False
    icon.set_tooltip("geht ins Leere")  # kein Fehler
    icon.notify("Titel", "Text")


@pytest.mark.skipif(sys.platform != "win32", reason="nur Windows")
def test_no_running_instance_is_found():
    assert tray.signal_running_instance(class_name="MeineAufgaben.Test.Gibtsnicht") is False
