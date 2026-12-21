"""Bequemer Start per Doppelklick (aus Ahnengrün übernommen).

Die Desktop-Verknüpfung ruft `uvw run --project <backend> meineaufgaben-start`
auf. uvw ist uv ohne Konsolenfenster, und meineaufgaben-start ist ein gui-script (pythonw) –
beides zusammen sorgt dafür, dass kein schwarzes Fenster aufgeht.

Ablauf: Ladeanzeige öffnen (splash.py), Frontend nur dann installieren/bauen, wenn sich
seit dem letzten Build etwas geändert hat (Vergleich der Dateizeiten), dann das
Programmfenster öffnen; sobald es sichtbar ist, verschwindet die Ladeanzeige. Weil es keine
Konsole gibt, landet alle Ausgabe in data/logs/start.log, und Fehler erscheinen als
Windows-Meldungsfenster.

Verknüpfung einmalig anlegen: uv run meineaufgaben-verknuepfung
"""

import os
import shutil
import subprocess
import sys
import traceback
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime
from pathlib import Path
from typing import TextIO

from meineaufgaben.config import ICON_PATH, PROJECT_ROOT, load_settings
from meineaufgaben.instance import (
    ALREADY_RUNNING_MESSAGE,
    AlreadyRunning,
    running_pid,
    single_instance,
)
from meineaufgaben.splash import Splash
from meineaufgaben.tray import signal_running_instance

FRONTEND_DIR = PROJECT_ROOT / "frontend"
BACKEND_DIR = PROJECT_ROOT / "backend"

# Start aus dem Windows-Autostart (autostart.py): ohne Fenster und Ladeanzeige, nur mit Symbol.
BACKGROUND_ARG = "--hintergrund"

# Alles, was in den Build eingeht. Fehlende Einträge werden übersprungen.
BUILD_INPUTS = (
    "src",
    "public",
    "index.html",
    "package.json",
    "package-lock.json",
    "vite.config.ts",
    "svelte.config.js",
    "tsconfig.json",
    "tsconfig.app.json",
    "tsconfig.node.json",
)


class LauncherError(Exception):
    """Fehler, den der Anwender verstehen und beheben kann – Text erscheint im Meldungsfenster."""


# --- Was ist zu tun? -----------------------------------------------------------------


def newest_mtime(paths: Iterable[Path]) -> float:
    """Jüngste Änderungszeit aller Dateien (Ordner werden durchlaufen); 0, wenn keine da ist."""
    newest = 0.0
    for path in paths:
        if path.is_dir():
            files = (p for p in path.rglob("*") if p.is_file())
        elif path.is_file():
            files = (path,)
        else:
            continue
        for file in files:
            newest = max(newest, file.stat().st_mtime)
    return newest


def _mtime(path: Path) -> float | None:
    return path.stat().st_mtime if path.is_file() else None


def needs_install(frontend: Path) -> bool:
    """npm schreibt bei jeder Installation node_modules/.package-lock.json – ist die älter als
    package-lock.json (oder fehlt), haben sich die Abhängigkeiten geändert."""
    installed = _mtime(frontend / "node_modules" / ".package-lock.json")
    return installed is None or installed < newest_mtime([frontend / "package-lock.json"])


def needs_build(frontend: Path) -> bool:
    built = _mtime(frontend / "dist" / "index.html")
    return built is None or built < newest_mtime(frontend / name for name in BUILD_INPUTS)


def prepare_frontend(frontend: Path, run: Callable[[list[str]], None], npm: str | None) -> None:
    """Installiert und baut nur, was nötig ist. npm wird nur gebraucht, wenn es etwas zu tun
    gibt – ein fertig gebautes Frontend startet also auch ohne Node.js."""
    install = needs_install(frontend)
    build = install or needs_build(frontend)
    if not build:
        return
    if npm is None:
        raise LauncherError(
            "Das Frontend muss neu gebaut werden, aber Node.js (npm) wurde nicht gefunden.\n"
            "Bitte Node.js installieren oder einmal im Ordner frontend „npm run build“ ausführen."
        )
    if install:
        run([npm, "ci"])
    run([npm, "run", "build"])


# --- Befehle ausführen ---------------------------------------------------------------


def run_logged(args: list[str], log: TextIO, cwd: Path) -> None:
    """Führt einen Befehl ohne eigenes Konsolenfenster aus; Ausgabe kommt ins Protokoll."""
    command = " ".join([Path(args[0]).name, *args[1:]])
    log.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] {command}\n")
    log.flush()
    try:
        result = subprocess.run(
            args,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            env={**os.environ, "NO_COLOR": "1"},  # keine Farbcodes im Protokoll
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            # Unter pythonw würde sonst für npm ein Konsolenfenster aufpoppen.
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except FileNotFoundError as exc:
        raise LauncherError(f"Programm nicht gefunden: {args[0]}") from exc
    log.write(result.stdout)
    log.write(result.stderr)
    log.flush()
    if result.returncode != 0:
        where = getattr(log, "name", "dem Startprotokoll")
        raise LauncherError(
            f"„{command}“ ist fehlgeschlagen (Code {result.returncode}).\nDetails stehen in {where}"
        )


# --- Start insgesamt -----------------------------------------------------------------


# Windows-Meldungsfenster (MessageBoxW). Ohne Konsole verliert der Start über
# Verknüpfung → uvw → pythonw das Recht, sich in den Vordergrund zu holen; das Fenster
# bliebe dann unbemerkt hinter anderen. MB_TOPMOST legt es über alle normalen Fenster,
# MB_SETFOREGROUND versucht zusätzlich, ihm den Fokus zu geben.
MB_ICONERROR = 0x10
MB_ICONINFORMATION = 0x40
MB_SETFOREGROUND = 0x10000
MB_TOPMOST = 0x40000


def message_box_flags(icon: int) -> int:
    return icon | MB_SETFOREGROUND | MB_TOPMOST


def _message_box(message: str, icon: int) -> None:
    import ctypes

    ctypes.windll.user32.MessageBoxW(None, message, "Meine Aufgaben", message_box_flags(icon))


def show_error(message: str) -> None:
    """Meldungsfenster unter Windows, sonst Fehlerausgabe."""
    if sys.platform == "win32":
        _message_box(message, MB_ICONERROR)
    else:
        print(message, file=sys.stderr)


def show_info(message: str) -> None:
    """Hinweisfenster unter Windows, sonst normale Ausgabe."""
    if sys.platform == "win32":
        _message_box(message, MB_ICONINFORMATION)
    else:
        print(message)


def start_splash() -> Splash:
    """Ladeanzeige als eigener kleiner Prozess – erscheint, während hier noch geladen wird."""
    return Splash.start(Path(sys.executable))


class _NoSplash:
    """Hintergrundstart: keine Ladeanzeige – aber dieselbe Schnittstelle."""

    def close(self) -> None:
        pass


def open_window(on_shown: Callable[[], None], background: bool = False) -> None:
    from meineaufgaben.window import run_window

    run_window(on_shown=on_shown, background=background)


def bring_running_to_front(pid: int) -> bool:
    from meineaufgaben.window import bring_process_to_front

    return bring_process_to_front(pid)


def wants_background(args: list[str]) -> bool:
    return BACKGROUND_ARG in args


def show_running_instance(pid: int | None) -> None:
    """Zweiter Start: laufendes Fenster zeigen – erst über das Symbol im Infobereich (klappt
    auch, wenn das Fenster ausgeblendet ist), sonst direkt. Der Hinweis ist nur Notlösung
    (Browserbetrieb, Fenster öffnet sich noch) – er kann hinter anderen Fenstern landen."""
    if signal_running_instance():
        return
    if pid is None or not bring_running_to_front(pid):
        show_info(ALREADY_RUNNING_MESSAGE)


def main() -> None:
    data_dir = load_settings().data_dir
    background = wants_background(sys.argv[1:])
    # Sperre zuerst: Ein zweiter Start darf weder bauen noch das Protokoll der laufenden
    # Instanz überschreiben.
    try:
        with single_instance(data_dir):
            _start(data_dir, background)
    except AlreadyRunning:
        # Autostart, obwohl das Programm schon läuft (z. B. von Hand gestartet): nichts zeigen.
        if not background:
            show_running_instance(running_pid(data_dir))


def _start(data_dir: Path, background: bool = False) -> None:
    log_path = data_dir / "logs" / "start.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as log:
        # Unter pythonw gibt es weder stdout noch stderr – Ausgaben (z. B. Server-Warnungen)
        # würden sonst verloren gehen oder Fehler auslösen.
        if sys.stdout is None:
            sys.stdout = log
        if sys.stderr is None:
            sys.stderr = log
        # Zuerst die Ladeanzeige: Alles danach (Frontend-Build, Importe, .NET/WebView2) kann
        # beim ersten Start nach dem Hochfahren einige Sekunden dauern.
        splash = _NoSplash() if background else start_splash()
        try:
            prepare_frontend(
                FRONTEND_DIR,
                lambda args: run_logged(args, log, FRONTEND_DIR),
                shutil.which("npm"),
            )
            if background:
                open_window(splash.close, background=True)
            else:
                open_window(splash.close)
        except LauncherError as exc:
            log.write(f"\nFEHLER: {exc}\n")
            splash.close()  # sonst läge die Anzeige („immer oben“) über der Meldung
            show_error(str(exc))
        except SystemExit as exc:
            # run_window beendet sich bei Problemen mit sys.exit("Meldung").
            if exc.code not in (None, 0):
                log.write(f"\nFEHLER: {exc.code}\n")
                splash.close()
                show_error(str(exc.code))
        except Exception:
            traceback.print_exc(file=log)
            splash.close()
            show_error(f"Unerwarteter Fehler beim Start.\nDetails stehen in {log_path}")
        finally:
            splash.close()


# --- Verknüpfung ---------------------------------------------------------------------


def shortcut_arguments(backend_dir: Path) -> str:
    return f'run --project "{backend_dir}" meineaufgaben-start'


def find_uvw(env: Mapping[str, str]) -> Path:
    """uvw.exe liegt neben uv.exe; `uv run` verrät dessen Pfad in der Variable UV."""
    if "UV" in env:
        candidate = Path(env["UV"]).with_name("uvw.exe")
        if candidate.is_file():
            return candidate
    found = shutil.which("uvw")
    if found:
        return Path(found)
    raise LauncherError("uvw.exe wurde nicht gefunden – ist uv vollständig installiert?")


# PowerShell legt die .lnk-Datei an. Die Werte kommen über Umgebungsvariablen, damit
# Leerzeichen oder Anführungszeichen in Pfaden das Skript nicht verändern können.
_SHORTCUT_SCRIPT = r"""
$desktop = [Environment]::GetFolderPath('Desktop')
$path = Join-Path $desktop 'MeineAufgaben.lnk'
$link = (New-Object -ComObject WScript.Shell).CreateShortcut($path)
$link.TargetPath = $env:MA_TARGET
$link.Arguments = $env:MA_ARGS
$link.WorkingDirectory = $env:MA_WORKDIR
$link.IconLocation = $env:MA_ICON
$link.Description = 'Meine Aufgaben starten'
$link.Save()
Write-Output $path
"""


def create_shortcut() -> None:
    """Befehl meineaufgaben-verknuepfung: Desktop-Verknüpfung „MeineAufgaben“ anlegen."""
    if sys.platform != "win32":
        sys.exit("Die Verknüpfung gibt es nur unter Windows.")
    try:
        uvw = find_uvw(os.environ)
    except LauncherError as exc:
        sys.exit(str(exc))
    env = {
        **os.environ,
        "MA_TARGET": str(uvw),
        "MA_ARGS": shortcut_arguments(BACKEND_DIR),
        "MA_WORKDIR": str(BACKEND_DIR),
        "MA_ICON": str(ICON_PATH),
    }
    result = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", _SHORTCUT_SCRIPT],
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        sys.exit(f"Verknüpfung konnte nicht angelegt werden:\n{result.stderr}")
    print(f"Verknüpfung angelegt: {result.stdout.strip()}")
