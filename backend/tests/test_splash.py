"""Ladeanzeige beim Start: eigener kleiner Prozess, endet, wenn der Starter die Leitung schließt."""

import io
import threading
from pathlib import Path

from meineaufgaben import splash


class FakeStdin:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class FakeProcess:
    def __init__(self, exits=True):
        self.stdin = FakeStdin()
        self.exits = exits
        self.killed = False

    def wait(self, timeout=None):
        if not self.exits:
            raise splash.subprocess.TimeoutExpired("splash", timeout)
        return 0

    def kill(self):
        self.killed = True


def test_command_prefers_pythonw_so_no_console_appears(tmp_path):
    python = tmp_path / "python.exe"
    pythonw = tmp_path / "pythonw.exe"
    python.write_text("")
    pythonw.write_text("")
    assert splash.splash_command(python) == [str(pythonw), "-m", "meineaufgaben.splash"]


def test_command_falls_back_to_given_interpreter(tmp_path):
    python = tmp_path / "python3"
    assert splash.splash_command(python) == [str(python), "-m", "meineaufgaben.splash"]


def test_start_passes_a_pipe_and_close_ends_it():
    calls = []
    process = FakeProcess()

    def popen(args, **kwargs):
        calls.append((args, kwargs))
        return process

    shown = splash.Splash.start(Path("pythonw.exe"), popen=popen)
    assert calls[0][1]["stdin"] == splash.subprocess.PIPE
    shown.close()
    assert process.stdin.closed
    assert not process.killed


def test_close_is_idempotent_and_kills_a_stuck_splash():
    process = FakeProcess(exits=False)
    shown = splash.Splash.start(Path("pythonw.exe"), popen=lambda args, **kw: process)
    shown.close()
    shown.close()
    assert process.killed


def test_start_failure_never_blocks_the_program():
    def broken(args, **kwargs):
        raise OSError("kein Python")

    shown = splash.Splash.start(Path("pythonw.exe"), popen=broken)
    shown.close()  # darf nichts tun und nicht scheitern


def test_watch_sets_event_when_pipe_closes():
    done = threading.Event()
    splash.watch_pipe(io.StringIO("irgendwas\n"), done)
    assert done.is_set()


def test_watch_without_stdin_ends_splash_at_once():
    done = threading.Event()
    splash.watch_pipe(None, done)
    assert done.is_set()


def test_message_uses_display_name():
    assert splash.MESSAGE == "Meine Aufgaben startet …"
