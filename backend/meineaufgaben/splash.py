"""Ladeanzeige „Meine Aufgaben startet …“ für die Zeit bis zum Programmfenster.

Der erste Start nach dem Hochfahren dauert einige Sekunden (Dateicache leer, Virenscanner,
.NET/WebView2 laden). Damit man sofort sieht, dass etwas passiert, öffnet der Starter als
Erstes diesen kleinen eigenen Prozess – er lädt nur tkinter und ist daher schnell da.

Ende: Der Starter hält die Standardeingabe des Prozesses offen und schließt sie, sobald das
Programmfenster sichtbar ist. Stürzt der Starter ab, schließt Windows die Leitung ebenfalls –
die Anzeige bleibt also nie stehen. Zusätzlich gibt es ein Zeitlimit.

Die Anzeige nimmt keine Eingaben von außen an: Text und Befehlszeile sind fest.
"""

import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

MESSAGE = "Meine Aufgaben startet …"
MAX_SECONDS = 120  # Notbremse, falls die Leitung aus irgendeinem Grund offen bleibt
CLOSE_WAIT = 2.0


def splash_command(executable: Path) -> list[str]:
    """pythonw neben dem Interpreter bevorzugen – sonst ginge ein Konsolenfenster auf."""
    pythonw = executable.with_name("pythonw.exe")
    program = pythonw if pythonw.is_file() else executable
    return [str(program), "-m", "meineaufgaben.splash"]


class Splash:
    """Laufende Ladeanzeige aus Sicht des Starters. Fehler hier halten den Start nie auf."""

    def __init__(self, process=None):
        self._process = process

    @classmethod
    def start(cls, executable: Path, popen: Callable = subprocess.Popen) -> "Splash":
        try:
            process = popen(
                splash_command(executable),
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError:
            return cls(None)
        return cls(process)

    def close(self) -> None:
        process, self._process = self._process, None
        if process is None:
            return
        try:
            process.stdin.close()
            process.wait(timeout=CLOSE_WAIT)
        except subprocess.TimeoutExpired:
            process.kill()
        except OSError:
            pass


def watch_pipe(stream: TextIO | None, done: threading.Event) -> None:
    """Liest, bis die Leitung zu ist (oder es keine gibt), und meldet dann das Ende."""
    try:
        if stream is not None:
            while stream.read(1024):
                pass
    except (OSError, ValueError):
        pass
    finally:
        done.set()


def show() -> None:  # pragma: no cover – echtes Fenster, von Hand geprüft
    import tkinter as tk

    from meineaufgaben.config import ICON_PATH

    done = threading.Event()
    threading.Thread(target=watch_pipe, args=(sys.stdin, done), daemon=True).start()

    root = tk.Tk()
    root.title("Meine Aufgaben")
    root.overrideredirect(True)  # ohne Titelleiste
    root.attributes("-topmost", True)
    try:
        root.iconbitmap(str(ICON_PATH))
    except tk.TclError:
        pass
    frame = tk.Frame(root, bg="#2563eb", padx=2, pady=2)
    frame.pack(fill="both", expand=True)
    inner = tk.Frame(frame, bg="#ffffff", padx=36, pady=24)
    inner.pack(fill="both", expand=True)
    tk.Label(inner, text=MESSAGE, bg="#ffffff", fg="#1f1f1f", font=("Segoe UI", 14)).pack()
    tk.Label(
        inner,
        text="Beim ersten Start nach dem Hochfahren dauert es etwas länger.",
        bg="#ffffff",
        fg="#5f5f5f",
        font=("Segoe UI", 9),
    ).pack(pady=(6, 0))

    root.update_idletasks()
    width, height = root.winfo_reqwidth(), root.winfo_reqheight()
    x = (root.winfo_screenwidth() - width) // 2
    y = (root.winfo_screenheight() - height) // 3
    root.geometry(f"{width}x{height}+{x}+{y}")

    def check() -> None:
        if done.is_set():
            root.destroy()
        else:
            root.after(100, check)

    root.after(100, check)
    root.after(MAX_SECONDS * 1000, root.destroy)
    root.mainloop()


if __name__ == "__main__":  # pragma: no cover
    show()
