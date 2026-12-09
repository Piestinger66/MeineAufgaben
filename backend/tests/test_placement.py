"""Fensterposition merken: Datei, Windows-Aufrufe (ersetzt) und Haken am Fenster."""

import json
import sys

import pytest

from meineaufgaben.placement import (
    SW_HIDE,
    SW_SHOWMAXIMIZED,
    SW_SHOWMINIMIZED,
    WPF_RESTORETOMAXIMIZED,
    Placement,
    apply_placement,
    load_placement,
    read_placement,
    save_placement,
)
from meineaufgaben.window import (
    DEFAULT_SIZE,
    MIN_SIZE,
    remember_placement,
    restore_placement,
    window_options,
)

NORMAL = Placement(100, 50, 1300, 850)


class FakeUser32:
    """Ersatz für user32: hält eine WINDOWPLACEMENT-ähnliche Lage pro Fenster."""

    def __init__(self, rect=(100, 50, 1300, 850), show_cmd=1, flags=0, ok=True):
        self.rect, self.show_cmd, self.flags, self.ok = rect, show_cmd, flags, ok
        self.set_calls: list[tuple[int, tuple, int]] = []

    def GetWindowPlacement(self, hwnd, ref):  # noqa: N802 (Windows-API-Name)
        wp = ref._obj
        assert wp.length > 0  # Windows verlangt die Strukturgröße
        wp.showCmd, wp.flags = self.show_cmd, self.flags
        r = wp.rcNormalPosition
        r.left, r.top, r.right, r.bottom = self.rect
        return self.ok

    def SetWindowPlacement(self, hwnd, ref):  # noqa: N802
        wp = ref._obj
        r = wp.rcNormalPosition
        self.set_calls.append((hwnd, (r.left, r.top, r.right, r.bottom), wp.showCmd))
        return self.ok


class FakeHandle:
    def __init__(self, value):
        self.value = value

    def ToInt64(self):  # noqa: N802 (.NET-Name)
        return self.value


class FakeWindow:
    def __init__(self, hwnd=4711):
        self.native = type("Form", (), {"Handle": FakeHandle(hwnd)})()


# --- Datei ---------------------------------------------------------------------------


def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "fenster.json"
    placement = Placement(-1800, 20, -200, 1000, maximized=True)
    save_placement(path, placement)
    assert load_placement(path) == placement
    assert not path.with_suffix(".tmp").exists()


def test_missing_file_means_default(tmp_path):
    assert load_placement(tmp_path / "fenster.json") is None


@pytest.mark.parametrize(
    "content",
    [
        "kein json",
        "[]",
        json.dumps({"left": 0, "top": 0, "right": 10}),
        json.dumps({"left": 0, "top": 0, "right": "10", "bottom": 10}),
        json.dumps({"left": 0, "top": 0, "right": 10, "bottom": 10, "maximized": "ja"}),
        json.dumps({"left": 10, "top": 0, "right": 10, "bottom": 10}),  # Breite 0
        json.dumps({"left": 0, "top": 0, "right": 10**9, "bottom": 10}),
        json.dumps({"left": 0, "top": 0, "right": True, "bottom": 10}),
    ],
)
def test_broken_file_means_default(tmp_path, content):
    path = tmp_path / "fenster.json"
    path.write_text(content, encoding="utf-8")
    assert load_placement(path) is None


def test_oversized_file_is_ignored(tmp_path):
    path = tmp_path / "fenster.json"
    path.write_text(" " * 10_000 + json.dumps({"left": 0}), encoding="utf-8")
    assert load_placement(path) is None


def test_save_failure_is_not_fatal(tmp_path):
    blocker = tmp_path / "datei"
    blocker.write_text("x")
    save_placement(blocker / "fenster.json", NORMAL)  # Elternordner ist eine Datei


# --- Windows-Aufrufe -----------------------------------------------------------------


def test_read_normal_window():
    assert read_placement(FakeUser32(), 1) == NORMAL


def test_read_maximized_window_keeps_normal_bounds():
    placement = read_placement(FakeUser32(show_cmd=SW_SHOWMAXIMIZED), 1)
    assert placement == Placement(100, 50, 1300, 850, maximized=True)


def test_minimized_window_remembers_whether_it_was_maximized():
    before_max = FakeUser32(show_cmd=SW_SHOWMINIMIZED, flags=WPF_RESTORETOMAXIMIZED)
    assert read_placement(before_max, 1).maximized is True
    assert read_placement(FakeUser32(show_cmd=SW_SHOWMINIMIZED), 1).maximized is False


def test_read_fails_quietly():
    assert read_placement(None, 1) is None
    assert read_placement(FakeUser32(), 0) is None
    assert read_placement(FakeUser32(ok=False), 1) is None
    assert read_placement(FakeUser32(rect=(0, 0, 0, 0)), 1) is None


def test_apply_sets_normal_bounds_without_showing():
    user32 = FakeUser32()
    assert apply_placement(user32, 7, NORMAL) is True
    assert user32.set_calls == [(7, (100, 50, 1300, 850), SW_HIDE)]


def test_apply_without_windows_or_handle():
    assert apply_placement(None, 7, NORMAL) is False
    assert apply_placement(FakeUser32(), 0, NORMAL) is False


# --- Haken am Fenster ----------------------------------------------------------------


def test_window_options_default_is_centered():
    assert window_options(None) == {
        "width": DEFAULT_SIZE[0],
        "height": DEFAULT_SIZE[1],
        "min_size": MIN_SIZE,
    }


def test_window_options_with_saved_placement():
    options = window_options(Placement(10, 20, 1000, 800, maximized=True))
    assert options["x"] == 10 and options["y"] == 20 and options["maximized"] is True


def test_restore_hook_applies_placement_to_native_window():
    user32 = FakeUser32()
    restore_placement(FakeWindow(hwnd=99), NORMAL, lambda: user32)()
    assert user32.set_calls == [(99, (100, 50, 1300, 850), SW_HIDE)]


def test_restore_hook_maximizes_again_after_setting_bounds(monkeypatch):
    """SetWindowPlacement setzt WinForms auf „normal“ zurück – maximiert erneut setzen."""
    import meineaufgaben.window as window_module

    maximized: list[object] = []
    monkeypatch.setattr(window_module, "_maximize_native", maximized.append)
    window = FakeWindow()
    restore_placement(window, Placement(0, 0, 10, 10, maximized=True), lambda: FakeUser32())()
    restore_placement(window, NORMAL, lambda: FakeUser32())()
    assert maximized == [window]


def test_restore_hook_never_raises():
    def broken():
        raise OSError("kaputt")

    restore_placement(FakeWindow(), NORMAL, broken)()


def test_remember_hook_saves_and_never_blocks_closing(tmp_path):
    path = tmp_path / "fenster.json"
    hook = remember_placement(FakeWindow(), path, lambda: FakeUser32(show_cmd=SW_SHOWMAXIMIZED))
    assert hook() is None  # False würde das Schließen abbrechen
    assert load_placement(path) == Placement(100, 50, 1300, 850, maximized=True)


def test_remember_hook_without_native_window_writes_nothing(tmp_path):
    path = tmp_path / "fenster.json"

    class NoNative:
        native = None

    remember_placement(NoNative(), path, lambda: FakeUser32())()
    assert not path.exists()


@pytest.mark.skipif(sys.platform != "win32", reason="nur unter Windows")
def test_real_user32_has_placement_signatures():
    from meineaufgaben.window import _windows_user32

    user32 = _windows_user32()
    assert user32.GetWindowPlacement.argtypes and user32.SetWindowPlacement.argtypes
