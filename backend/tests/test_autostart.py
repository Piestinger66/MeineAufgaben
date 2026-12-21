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
