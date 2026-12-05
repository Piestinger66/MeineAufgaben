# Plan 1 – Fundament: Umsetzungsplan

> **Für ausführende Agenten:** Mit superpowers:executing-plans (oder
> subagent-driven-development) Schritt für Schritt abarbeiten. Schritte sind Checkboxen (`- [ ]`).
> **Commits nur nach Freigabe des Nutzers** (CLAUDE.md): vor dem ersten Commit-Schritt einmal
> fragen, ob je Aufgabe committet werden darf. Gepusht wird nur auf ausdrückliche Anfrage.

**Ziel:** Ein leeres, sicheres Programmfenster „MeineAufgaben“, das per Desktop-Verknüpfung
startet. Darunter liegen das vollständige Datenbankschema, die Tests und die CI.

**Architektur:** Wie Ahnengrün (`C:\Users\piest\ClaudeProjekte\Stammbaum`): Ein FastAPI-Server
läuft nur auf `127.0.0.1`, die Svelte-5-Oberfläche erscheint im pywebview-Fenster. Bausteine
ohne fachliche Unterschiede (Doppelstart-Sperre, Fenster, Launcher) werden **kopiert und
umbenannt**. Abweichend von Ahnengrün ist die Origin-Prüfung **strikt**: Erlaubt ist nur der
eigene Ursprung und optional ein ausdrücklich konfigurierter Dev-Ursprung. Eine
Content-Security-Policy ist von Anfang an gesetzt.

**Tech-Stack:** Python ≥ 3.12 (uv), FastAPI, SQLAlchemy 2, Alembic, pywebview, pytest, ruff ·
Svelte 5, TypeScript, Vite, vitest, svelte-check.

**Namen (überall gleich verwenden):**

| Was | Wert |
|---|---|
| Python-Paket | `meineaufgaben` (in `backend/`) |
| Datenordner (Standard / Umgebungsvariable) | `<Projekt>/data` / `MEINEAUFGABEN_DATA_DIR` |
| Datenbank | `data/aufgaben.db` |
| Pflicht-Header | `X-MeineAufgaben: 1` |
| Sitzungs-Cookie | `meineaufgaben_sitzung` |
| Port Browserbetrieb | `8010` (Ahnengrün nutzt 8000, beide können parallel laufen) |
| Dev-Ursprung (optional) | `MEINEAUFGABEN_DEV_ORIGIN`, z. B. `http://localhost:5173` |
| Befehle | `meineaufgaben-fenster`, `meineaufgaben-verknuepfung`, gui: `meineaufgaben-start` |
| Testdatenordner | `C:\Temp\meineaufgaben-test` – **nie** `data/` für Tests oder Ausprobieren |

**Erkenntnis aus der Planung (gilt für spätere Pläne):** Das Fenster läuft auf einem
**zufälligen Port**. Damit ändert sich der Ursprung bei jedem Start, und `localStorage` ist nach
jedem Neustart leer. Einstellungen wie Hell/Dunkel oder Filter je Plan werden deshalb
**serverseitig** gespeichert (Tabelle `app_setting`, schon im Grundschema).

---

## Chunk 1: Backend-Gerüst, Konfiguration, Sicherheit

### Aufgabe 1: Backend-Projekt anlegen

**Dateien:**
- Neu: `backend/pyproject.toml`, `backend/meineaufgaben/__init__.py`,
  `backend/meineaufgaben/db/__init__.py`, `backend/tests/test_version.py`

- [ ] **Schritt 1: `backend/pyproject.toml` anlegen**

```toml
[project]
name = "meineaufgaben"
version = "0.1.0"
description = "Lokale Aufgabenverwaltung nach dem Vorbild von Microsoft Planner"
requires-python = ">=3.12"
license = "MIT"
dependencies = [
    "fastapi>=0.115",
    "uvicorn>=0.32",
    "sqlalchemy>=2.0",
    "alembic>=1.14",
    "pydantic>=2.9",
    "pywebview>=6.2.1",
]

[project.scripts]
meineaufgaben-fenster = "meineaufgaben.window:main"
meineaufgaben-verknuepfung = "meineaufgaben.launcher:create_shortcut"

# gui-script = pythonw: startet ohne Konsolenfenster (Doppelklick über die Verknüpfung).
[project.gui-scripts]
meineaufgaben-start = "meineaufgaben.launcher:main"

[dependency-groups]
dev = [
    "httpx2>=2.16.0",
    "pytest>=8.3",
    "ruff>=0.8",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["meineaufgaben"]

[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
# Von Alembic generierte Migrationen nicht anfassen.
extend-exclude = ["migrations/versions"]

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

- [ ] **Schritt 2: Paketdateien anlegen**

`backend/meineaufgaben/__init__.py`:
```python
"""MeineAufgaben – lokale Aufgabenverwaltung."""

__version__ = "0.1.0"
```
`backend/meineaufgaben/db/__init__.py`: leere Datei.

- [ ] **Schritt 3: Fehlschlagenden Test schreiben** – `backend/tests/test_version.py`

```python
"""Version steht an genau einer Stelle im Paket und passt zu pyproject.toml."""

import tomllib
from pathlib import Path

from meineaufgaben import __version__


def test_version_matches_pyproject():
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    project = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]
    assert project["version"] == __version__
```

- [ ] **Schritt 4: Umgebung einrichten und Test laufen lassen**

Run: `cd backend; uv sync; uv run pytest -q`
Erwartet: `1 passed`. (Der Test wird sofort grün, weil Schritt 2 die Version schon setzt. Er
sichert ab, dass beide Stellen künftig gemeinsam geändert werden.)

- [ ] **Schritt 5: Commit** (nach Freigabe)

```powershell
git add backend/pyproject.toml backend/uv.lock backend/meineaufgaben backend/tests
git commit -m "Backend-Projekt meineaufgaben anlegen"
```

### Aufgabe 2: Programmsymbol

Das Symbol wird einmalig mit Pillow erzeugt. Pillow wird **nicht** Abhängigkeit des Programms,
`uv run --with pillow` holt es nur für diesen Aufruf. **Dem Nutzer vorher ankündigen.**

**Dateien:**
- Neu: `tools/make_icon.py`, Ergebnis `backend/meineaufgaben/assets/meineaufgaben.ico`

- [ ] **Schritt 1: `tools/make_icon.py` anlegen**

```python
"""Erzeugt das Programmsymbol (einmalig): blaues abgerundetes Quadrat mit weißem Haken.

Aufruf aus dem Ordner backend:  uv run --with pillow python ../tools/make_icon.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

TARGET = Path(__file__).resolve().parents[1] / "backend" / "meineaufgaben" / "assets"
SIZE = 256


def draw_icon() -> Image.Image:
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((8, 8, SIZE - 8, SIZE - 8), radius=48, fill=(37, 99, 235, 255))
    draw.line([(64, 132), (110, 178), (194, 86)], fill="white", width=28, joint="curve")
    return image


if __name__ == "__main__":
    TARGET.mkdir(parents=True, exist_ok=True)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    draw_icon().save(TARGET / "meineaufgaben.ico", sizes=sizes)
    print(f"Symbol geschrieben: {TARGET / 'meineaufgaben.ico'}")
```

- [ ] **Schritt 2: Ausführen**

Run: `cd backend; uv run --with pillow python ../tools/make_icon.py`
Erwartet: `Symbol geschrieben: …\meineaufgaben.ico`. Datei mit dem Read-Werkzeug ansehen.

- [ ] **Schritt 3: Commit** (nach Freigabe)

```powershell
git add tools/make_icon.py backend/meineaufgaben/assets/meineaufgaben.ico
git commit -m "Programmsymbol erzeugen"
```

### Aufgabe 3: Konfiguration

**Dateien:**
- Neu: `backend/meineaufgaben/config.py`, `backend/tests/test_config.py`
- `is_local_origin` liegt in `security.py` (Aufgabe 4). Damit `config.py` importierbar ist,
  wird `security.py` hier mit nur dieser Funktion angelegt und in Aufgabe 4 ergänzt.

- [ ] **Schritt 1: Fehlschlagende Tests** – `backend/tests/test_config.py`

```python
"""Pfade und Einstellungen aus Umgebungsvariablen."""

from pathlib import Path

import pytest

from meineaufgaben.config import DEFAULT_DATA_DIR, Settings, load_settings


def test_default_data_dir_is_project_data():
    assert load_settings({}).data_dir == DEFAULT_DATA_DIR


def test_env_overrides_data_dir(tmp_path):
    settings = load_settings({"MEINEAUFGABEN_DATA_DIR": str(tmp_path)})
    assert settings.data_dir == tmp_path


def test_paths_inside_data_dir(tmp_path):
    settings = Settings(data_dir=tmp_path)
    assert settings.db_path == tmp_path / "aufgaben.db"
    assert settings.db_url == f"sqlite:///{(tmp_path / 'aufgaben.db').as_posix()}"
    assert settings.backup_dir == tmp_path / "backups"
    assert settings.log_dir == tmp_path / "logs"


def test_no_dev_origin_by_default():
    assert load_settings({}).dev_origin is None


def test_dev_origin_is_read():
    settings = load_settings({"MEINEAUFGABEN_DEV_ORIGIN": "http://localhost:5173"})
    assert settings.dev_origin == "http://localhost:5173"


@pytest.mark.parametrize(
    "origin",
    [
        "https://evil.example",
        "http://localhost.evil.example:5173",
        "http://localhost:5173/pfad",
        "null",
        "*",
    ],
)
def test_dev_origin_must_be_a_plain_local_origin(origin):
    with pytest.raises(ValueError):
        load_settings({"MEINEAUFGABEN_DEV_ORIGIN": origin})


def test_frontend_dir_points_to_build():
    assert load_settings({}).frontend_dir == Path(DEFAULT_DATA_DIR).parent / "frontend" / "dist"
```

- [ ] **Schritt 2: Test laufen lassen** – Run: `uv run pytest tests/test_config.py -q`
  Erwartet: FAIL (`ModuleNotFoundError: meineaufgaben.config`).

- [ ] **Schritt 3: Implementierung**

`backend/meineaufgaben/security.py` (erster Teil, wird in Aufgabe 4 ergänzt):
```python
"""Schutz der lokalen API – vollständige Beschreibung siehe Aufgabe 4."""

from urllib.parse import urlsplit

LOCAL_HOSTS = ["127.0.0.1", "localhost"]


def is_local_origin(origin: str) -> bool:
    """True nur für einen schlichten lokalen Ursprung wie http://localhost:5173 –
    ohne Pfad, Abfrage oder fremden Host."""
    parts = urlsplit(origin)
    return (
        parts.scheme == "http"
        and parts.hostname in LOCAL_HOSTS
        and parts.path == ""
        and not parts.query
        and not parts.fragment
    )
```

`backend/meineaufgaben/config.py`:
```python
"""Pfade und Netzwerk-Einstellungen."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from meineaufgaben.security import is_local_origin

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_FRONTEND_DIR = PROJECT_ROOT / "frontend" / "dist"
# Programmsymbol: Desktop-Verknüpfung, Fenster/Taskleiste und Browser-Tab (eine Quelle).
ICON_PATH = Path(__file__).resolve().parent / "assets" / "meineaufgaben.ico"

# Nur lokal erreichbar. Das Fenster nimmt einen freien Port, der Browserbetrieb diesen festen
# (Vite-Proxy und sitzung.url brauchen eine bekannte Adresse).
HOST = "127.0.0.1"
DEV_PORT = 8010


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    frontend_dir: Path | None = None  # gebautes Frontend (npm run build); None = keins
    # Zusätzlich erlaubter Ursprung für ändernde Anfragen (Vite-Dev-Server). Nie aus dem
    # Host-Header ableiten – nur ausdrücklich per Umgebungsvariable.
    dev_origin: str | None = None

    @property
    def db_path(self) -> Path:
        return self.data_dir / "aufgaben.db"

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path.as_posix()}"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def log_dir(self) -> Path:
        return self.data_dir / "logs"


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Einstellungen aus MEINEAUFGABEN_DATA_DIR und MEINEAUFGABEN_DEV_ORIGIN."""
    env = os.environ if env is None else env
    dev_origin = env.get("MEINEAUFGABEN_DEV_ORIGIN") or None
    if dev_origin is not None and not is_local_origin(dev_origin):
        raise ValueError(
            f"MEINEAUFGABEN_DEV_ORIGIN muss ein lokaler Ursprung sein, z. B. "
            f"http://localhost:5173 – nicht {dev_origin!r}."
        )
    return Settings(
        data_dir=Path(env.get("MEINEAUFGABEN_DATA_DIR", DEFAULT_DATA_DIR)),
        frontend_dir=DEFAULT_FRONTEND_DIR,
        dev_origin=dev_origin,
    )
```

- [ ] **Schritt 4: Tests laufen lassen** – Run: `uv run pytest tests/test_config.py -q`
  Erwartet: alle grün.

- [ ] **Schritt 5: Commit** (nach Freigabe) – `git commit -m "Konfiguration mit Datenordner und Dev-Ursprung"`

### Aufgabe 4: Sicherheits-Middleware und Sitzung

Übernahme aus Ahnengrün `backend/stammbaum/security.py`, **mit drei Abweichungen**:
1. `OriginMiddleware` statt `LocalOriginMiddleware`: Erlaubt ist nur eine feste Menge von
   Ursprüngen, nicht „jeder localhost-Port“.
2. Neu: `SecurityHeadersMiddleware` setzt CSP, `nosniff` und `no-referrer` auf **jede**
   Antwort, auch auf 401/403.
3. Namen: Header `X-MeineAufgaben`, Cookie `meineaufgaben_sitzung`, Meldungstexte mit
   „MeineAufgaben“.

Die Tests dazu stehen in Aufgabe 8 (App-Fabrik), weil sie eine laufende App brauchen. Hier
werden die reinen Funktionen getestet.

**Dateien:**
- Ändern: `backend/meineaufgaben/security.py` (vollständig ersetzen)
- Neu: `backend/tests/test_security_units.py`

- [ ] **Schritt 1: Fehlschlagende Tests** – `backend/tests/test_security_units.py`

```python
"""Bausteine der Sicherheit ohne laufende App."""

from meineaufgaben.security import (
    SESSION_FILE,
    SessionStore,
    is_valid_token,
    new_session_token,
    own_origin,
    session_url,
    write_session_url,
)


def test_own_origin_uses_loopback_ip():
    assert own_origin(8010) == "http://127.0.0.1:8010"


def test_tokens_are_random_and_long():
    first, second = new_session_token(), new_session_token()
    assert first != second
    assert len(first) >= 40


def test_token_comparison():
    assert is_valid_token("abc", "abc")
    assert not is_valid_token("abd", "abc")
    assert not is_valid_token(None, "abc")
    assert not is_valid_token("äöü", "abc")  # Nicht-ASCII darf nicht abstürzen


def test_session_store_knows_only_its_ids():
    store = SessionStore()
    session_id = store.create()
    assert store.is_valid(session_id)
    assert not store.is_valid("erfunden")
    assert not store.is_valid(None)
    assert not SessionStore().is_valid(session_id)


def test_session_url():
    assert session_url(8010, "geheim") == "http://127.0.0.1:8010/api/session?token=geheim"


def test_session_url_is_written_to_the_data_dir(tmp_path):
    path = write_session_url(tmp_path / "neu", 8010, "geheim")
    assert path == tmp_path / "neu" / SESSION_FILE
    assert path.read_text(encoding="utf-8").strip() == session_url(8010, "geheim")
```

- [ ] **Schritt 2: Test laufen lassen** – erwartet FAIL (`ImportError`).

- [ ] **Schritt 3: Implementierung** – `backend/meineaufgaben/security.py` vollständig:

```python
"""Schutz der lokalen API vor Zugriffen fremder Webseiten und Prozesse.

Die App lauscht nur auf 127.0.0.1. Das allein reicht nicht (Erfahrung aus Ahnengrün,
Security-Befunde F1, F2, F7):

- DNS-Rebinding: Eine fremde Domain wird auf 127.0.0.1 umgebogen. Abwehr: nur lokale
  Host-Header (TrustedHostMiddleware, main.py).
- CSRF von fremden Webseiten UND von anderen localhost-Ports (Dev-Server, Jupyter …):
  Ändernde Anfragen brauchen (a) einen Origin aus einer festen Liste – den eigenen Ursprung
  und höchstens einen ausdrücklich konfigurierten Dev-Ursprung – und (b) den Header
  X-MeineAufgaben: 1. Einen eigenen Header darf eine fremde Seite nur nach einem
  CORS-Preflight setzen, und den erlaubt dieser Server nie (keine CORS-Middleware).
- Andere lokale Prozesse erreichen 127.0.0.1 direkt. Abwehr: Geheimnis je Serverstart. Nur
  wer es kennt (Programmfenster bzw. wer den Datenordner lesen darf), bekommt über
  /api/session ein Sitzungs-Cookie; jede andere /api-Anfrage ohne Cookie → 401.
- Cookies auf localhost sind nicht port-isoliert. Darum steht im Cookie nicht das Geheimnis,
  sondern eine eigene zufällige Sitzungs-ID, die nur bis Programmende gilt.
- Eingeschleuster Code in der Oberfläche (XSS): Content-Security-Policy auf jeder Antwort.
"""

import secrets
from collections.abc import Iterable
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

SESSION_COOKIE = "meineaufgaben_sitzung"
SESSION_PATH = "/api/session"
SESSION_FILE = "sitzung.url"
# Ohne Sitzung erreichbar: die Anmeldung selbst und der Lebenszeichen-Check (keine Daten).
OPEN_API_PATHS = {SESSION_PATH, "/api/health"}

LOCAL_HOSTS = ["127.0.0.1", "localhost"]
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
APP_HEADER = "X-MeineAufgaben"

CONTENT_SECURITY_POLICY = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        # Svelte setzt style-Attribute (z. B. Planfarben); Skripte bleiben streng.
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data:",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
)
_SECURITY_HEADERS = [
    (b"content-security-policy", CONTENT_SECURITY_POLICY.encode("ascii")),
    (b"x-content-type-options", b"nosniff"),
    (b"referrer-policy", b"no-referrer"),
]


def is_local_origin(origin: str) -> bool:
    """True nur für einen schlichten lokalen Ursprung wie http://localhost:5173 –
    ohne Pfad, Abfrage oder fremden Host."""
    parts = urlsplit(origin)
    return (
        parts.scheme == "http"
        and parts.hostname in LOCAL_HOSTS
        and parts.path == ""
        and not parts.query
        and not parts.fragment
    )


def own_origin(port: int) -> str:
    """Ursprung der Oberfläche: Fenster und sitzung.url verwenden immer 127.0.0.1."""
    return f"http://127.0.0.1:{port}"


def _forbidden(code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=403, content={"detail": {"code": code, "message": message}})


class OriginMiddleware:
    """Lehnt ändernde Anfragen ab, deren Origin nicht in allowed_origins steht oder denen der
    Header X-MeineAufgaben: 1 fehlt.

    Anfragen ohne Origin-Header (curl, Tests) bestehen die Origin-Prüfung – Browser setzen den
    Header bei fremden POST/PUT/PATCH/DELETE immer, und ohne Sitzung hilft es ohnehin nicht.
    """

    def __init__(self, app: ASGIApp, allowed_origins: Iterable[str]) -> None:
        self.app = app
        self.allowed_origins = frozenset(allowed_origins)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] not in SAFE_METHODS:
            headers = dict(scope["headers"])
            origin = headers.get(b"origin")
            response = None
            if origin is not None and origin.decode("latin-1") not in self.allowed_origins:
                response = _forbidden(
                    "foreign_origin", "Anfragen von fremden Webseiten sind nicht erlaubt."
                )
            elif headers.get(APP_HEADER.lower().encode()) != b"1":
                response = _forbidden(
                    "missing_app_header", "Ändernde Anfragen sind nur aus MeineAufgaben erlaubt."
                )
            if response is not None:
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


class SecurityHeadersMiddleware:
    """Hängt CSP und weitere Schutz-Header an jede HTTP-Antwort (auch Fehlerantworten)."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                message["headers"] = [*message.get("headers", []), *_SECURITY_HEADERS]
            await send(message)

        await self.app(scope, receive, send_with_headers)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def is_valid_token(candidate: str | None, token: str) -> bool:
    """Vergleich in konstanter Zeit – die Antwortzeit verrät nichts über das Geheimnis."""
    return candidate is not None and secrets.compare_digest(
        candidate.encode("utf-8", "replace"), token.encode("utf-8")
    )


class SessionStore:
    """Sitzungs-IDs dieses Serverstarts – nur im Arbeitsspeicher, nach Programmende wertlos."""

    def __init__(self) -> None:
        self._ids: set[str] = set()

    def create(self) -> str:
        session_id = new_session_token()
        self._ids.add(session_id)
        return session_id

    def is_valid(self, candidate: str | None) -> bool:
        if candidate is None:
            return False
        return any(is_valid_token(candidate, known) for known in tuple(self._ids))


def session_url(port: int, token: str) -> str:
    """Anmelde-Adresse: öffnet das Programmfenster beim Start bzw. steht in sitzung.url."""
    return f"{own_origin(port)}{SESSION_PATH}?token={token}"


def write_session_url(data_dir: Path, port: int, token: str) -> Path:
    """Anmelde-Adresse für Browserbetrieb/Vorschau. Liegt im Datenordner, den nur das eigene
    Windows-Konto lesen kann – genau die Schutzgrenze."""
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / SESSION_FILE
    path.write_text(session_url(port, token) + "\n", encoding="utf-8")
    return path


def _session_cookie(headers: dict[bytes, bytes]) -> str | None:
    raw = headers.get(b"cookie")
    if raw is None:
        return None
    try:
        morsel = SimpleCookie(raw.decode("latin-1")).get(SESSION_COOKIE)
    except CookieError:
        return None
    return None if morsel is None else morsel.value


class SessionMiddleware:
    """Verlangt für /api-Anfragen das Sitzungs-Cookie (außer OPEN_API_PATHS). Das statische
    Frontend bleibt offen – es enthält keine Daten."""

    def __init__(self, app: ASGIApp, sessions: SessionStore) -> None:
        self.app = app
        self.sessions = sessions

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path", "") if scope["type"] == "http" else ""
        if (
            (path == "/api" or path.startswith("/api/"))
            and path not in OPEN_API_PATHS
            and not self.sessions.is_valid(_session_cookie(dict(scope["headers"])))
        ):
            response = JSONResponse(
                status_code=401,
                content={
                    "detail": {
                        "code": "no_session",
                        "message": "Keine gültige Sitzung – bitte MeineAufgaben neu starten.",
                    }
                },
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)
```

- [ ] **Schritt 4: Tests laufen lassen** – Run: `uv run pytest -q` – erwartet: alle grün.
- [ ] **Schritt 5: ruff** – Run: `uv run ruff check meineaufgaben tests; uv run ruff format meineaufgaben tests`
- [ ] **Schritt 6: Commit** (nach Freigabe) – `git commit -m "Sicherheit: strikte Origin, Sitzungsgeheimnis, CSP"`

### Aufgabe 5: Doppelstart-Sperre (Kopie aus Ahnengrün)

**Dateien:**
- Neu: `backend/meineaufgaben/instance.py` ← Kopie von `Stammbaum/backend/stammbaum/instance.py`
- Neu: `backend/tests/test_instance.py` ← Kopie von `Stammbaum/backend/tests/test_instance.py`

- [ ] **Schritt 1: Test kopieren und umbenennen** (zuerst den Test – er muss fehlschlagen)

```powershell
$src = "C:\Users\piest\ClaudeProjekte\Stammbaum\backend"
(Get-Content "$src\tests\test_instance.py" -Raw) -replace 'stammbaum', 'meineaufgaben' |
  Set-Content backend\tests\test_instance.py -Encoding utf8NoBOM
```
Run: `uv run pytest tests/test_instance.py -q` → FAIL (`ModuleNotFoundError`).

- [ ] **Schritt 2: Modul kopieren und umbenennen**

```powershell
(Get-Content "$src\stammbaum\instance.py" -Raw) `
  -replace 'stammbaum\.lock', 'meineaufgaben.lock' `
  -replace 'stammbaum\.pid', 'meineaufgaben.pid' `
  -replace 'Ahnengrün', 'MeineAufgaben' |
  Set-Content backend\meineaufgaben\instance.py -Encoding utf8NoBOM
```
Danach die Datei lesen: Die Docstring-Beispiele („Kartenpositionen“) auf Aufgaben umformulieren.
Es darf kein `stammbaum` oder `Ahnengrün` übrig bleiben:
`Select-String -Path backend\meineaufgaben\instance.py -Pattern 'stammbaum|Ahnengr'` → keine Treffer.

- [ ] **Schritt 3: Tests** – Run: `uv run pytest tests/test_instance.py -q` → grün.
- [ ] **Schritt 4: Commit** (nach Freigabe) – `git commit -m "Doppelstart-Sperre aus Ahnengrün übernehmen"`

---

## Chunk 2: Datenbank

### Aufgabe 6: Engine und Modelle

**Dateien:**
- Neu: `backend/meineaufgaben/db/session.py`, `backend/meineaufgaben/db/models.py`
- Test kommt in Aufgabe 7 (braucht die Migration, damit das Schema **aus der Migration**
  getestet wird und nicht aus `create_all`).

- [ ] **Schritt 1: `db/session.py`**

```python
"""Engine-Erzeugung für SQLite."""

from sqlalchemy import Engine, create_engine, event


def make_engine(url: str) -> Engine:
    engine = create_engine(url)

    @event.listens_for(engine, "connect")
    def _configure(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        # SQLite prüft Fremdschlüssel (inkl. ON DELETE CASCADE) nur, wenn es pro Verbindung
        # eingeschaltet wird.
        cursor.execute("PRAGMA foreign_keys=ON")
        # Schema-Code (Trigger, Views, Defaults) darf keine nicht als harmlos markierten
        # Funktionen aufrufen – wichtig für fremde Datenbanken aus Sicherungen (Ahnengrün F6).
        cursor.execute("PRAGMA trusted_schema=OFF")
        # WAL: Lesen und Schreiben blockieren sich nicht gegenseitig.
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    return engine
```

- [ ] **Schritt 2: `db/models.py`**

```python
"""Datenmodell (docs/design.md, Abschnitt „Datenmodell“).

Löschregeln liegen in der Datenbank (ON DELETE CASCADE) UND im ORM (passive_deletes): So
löscht auch ein direktes SQL-DELETE alle abhängigen Zeilen, und das ORM lädt sie vorher
nicht unnötig.
"""

import uuid
from datetime import UTC, date, datetime
from enum import StrEnum

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# Feste Namen für Constraints – nötig, damit Alembic sie bei späteren Tabellen-Umbauten
# (SQLite „batch“) wiederfindet.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

TITLE_MAX = 255
NAME_MAX = 100
LABEL_NAME_MAX = 50
COLOR_MAX = 20


def utcnow() -> datetime:
    """UTC ohne Zeitzonen-Angabe: SQLite speichert keine Zeitzone, so bleibt es eindeutig."""
    return datetime.now(UTC).replace(tzinfo=None)


def new_uid() -> str:
    return str(uuid.uuid4())


class Progress(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class Priority(StrEnum):
    URGENT = "urgent"
    IMPORTANT = "important"
    MEDIUM = "medium"
    LOW = "low"


def _enum(enum_class: type[StrEnum], name: str) -> Enum:
    """Als Text mit CHECK-Constraint speichern (Werte, nicht Python-Namen)."""
    return Enum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda members: [member.value for member in members],
        validate_strings=True,
    )


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class AppSetting(Base):
    """Einstellungen als Schlüssel/JSON-Wert (Hell/Dunkel, Filter je Plan …). Serverseitig,
    weil localStorage bei zufälligem Port nach jedem Start leer wäre."""

    __tablename__ = "app_setting"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class Plan(Base):
    __tablename__ = "plan"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX))
    color: Mapped[str] = mapped_column(String(COLOR_MAX))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    archived: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    buckets: Mapped[list["Bucket"]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Bucket.sort_order",
    )
    labels: Mapped[list["Label"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan", passive_deletes=True
    )


class Bucket(Base):
    __tablename__ = "bucket"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plan.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    plan: Mapped[Plan] = relationship(back_populates="buckets")
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="bucket",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Task.sort_order",
    )


class Label(Base):
    __tablename__ = "label"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plan.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(LABEL_NAME_MAX))
    color: Mapped[str] = mapped_column(String(COLOR_MAX))

    plan: Mapped[Plan] = relationship(back_populates="labels")


task_label = Table(
    "task_label",
    Base.metadata,
    Column("task_id", ForeignKey("task.id", ondelete="CASCADE"), primary_key=True),
    Column("label_id", ForeignKey("label.id", ondelete="CASCADE"), primary_key=True),
)


class Task(Base):
    __tablename__ = "task"
    __table_args__ = (Index("ix_task_bucket_order", "bucket_id", "sort_order"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # Stabile, weltweit eindeutige ID – für den späteren ICS-Austausch mit dem Kalender.
    uid: Mapped[str] = mapped_column(String(36), unique=True, default=new_uid)
    # plan_id doppelt zu bucket.plan_id: schnelle plan-übergreifende Abfragen. Die Services
    # halten beide stimmig (Aufgabe wandert nur zwischen Buckets desselben Plans).
    plan_id: Mapped[int] = mapped_column(ForeignKey("plan.id", ondelete="CASCADE"), index=True)
    bucket_id: Mapped[int] = mapped_column(ForeignKey("bucket.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(TITLE_MAX))
    notes: Mapped[str] = mapped_column(Text, default="")
    progress: Mapped[Progress] = mapped_column(
        _enum(Progress, "progress"), default=Progress.NOT_STARTED
    )
    priority: Mapped[Priority] = mapped_column(_enum(Priority, "priority"), default=Priority.MEDIUM)
    start_date: Mapped[date | None] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    bucket: Mapped[Bucket] = relationship(back_populates="tasks")
    labels: Mapped[list[Label]] = relationship(secondary=task_label, passive_deletes=True)
    checklist_items: Mapped[list["ChecklistItem"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ChecklistItem.sort_order",
    )


class ChecklistItem(Base):
    __tablename__ = "checklist_item"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(String(TITLE_MAX))
    done: Mapped[bool] = mapped_column(default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    task: Mapped[Task] = relationship(back_populates="checklist_items")
```

- [ ] **Schritt 3: Import prüfen** – Run: `uv run python -c "import meineaufgaben.db.models"` → keine Ausgabe.

### Aufgabe 7: Migrationen und Grundschema

**Dateien:**
- Neu: `backend/alembic.ini`, `backend/migrations/env.py`, `backend/migrations/script.py.mako`,
  `backend/migrations/versions/<rev>_grundschema.py` (generiert),
  `backend/meineaufgaben/db/migrate.py`
- Neu: `backend/tests/conftest.py`, `backend/tests/test_migrations.py`, `backend/tests/test_models.py`

- [ ] **Schritt 1: Alembic-Dateien**

`backend/alembic.ini` ← Kopie aus Ahnengrün, unverändert (enthält nichts Projektspezifisches).

`backend/migrations/script.py.mako` ← Kopie aus Ahnengrün, **Zeile `import stammbaum.db.types`
entfernen**.

`backend/migrations/env.py`:
```python
"""Alembic-Umgebung. URL: aus der Alembic-Config (Tests/App) oder aus meineaufgaben.config."""

from logging.config import fileConfig

from alembic import context

from meineaufgaben.config import load_settings
from meineaufgaben.db.models import Base
from meineaufgaben.db.session import make_engine

config = context.config
if config.config_file_name is not None:
    # disable_existing_loggers=False: sonst schaltet Alembic die Logger von App/pytest ab.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _database_url() -> str:
    return config.get_main_option("sqlalchemy.url") or load_settings().db_url


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = make_engine(_database_url())
    with engine.connect() as connection:
        # Fremdschlüssel während der Migration AUS: Ein Tabellen-Neuaufbau (batch) löscht die
        # alte Tabelle per DROP TABLE – mit Fremdschlüsseln würde das ON DELETE CASCADE
        # auslösen und abhängige Daten löschen (Regression in Ahnengrün 2026-11-13).
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        context.configure(
            connection=connection, target_metadata=target_metadata, render_as_batch=True
        )
        with context.begin_transaction():
            context.run_migrations()
            broken = connection.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
            if broken:
                raise RuntimeError(f"Migration hinterlässt ungültige Verweise: {broken[:5]}")
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

`backend/meineaufgaben/db/migrate.py`:
```python
"""Datenbank programmatisch auf den neuesten Stand bringen."""

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from meineaufgaben.config import PROJECT_ROOT

BACKEND_DIR = PROJECT_ROOT / "backend"


def alembic_config(db_url: str | None = None) -> Config:
    """Alembic-Konfiguration mit absoluten Pfaden – unabhängig vom Arbeitsverzeichnis."""
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    if db_url is not None:
        config.set_main_option("sqlalchemy.url", db_url)
    return config


def upgrade_to_head(db_url: str) -> None:
    command.upgrade(alembic_config(db_url), "head")


def head_revision() -> str:
    head = ScriptDirectory.from_config(alembic_config()).get_current_head()
    assert head is not None  # es gibt immer mindestens eine Migration
    return head
```

- [ ] **Schritt 2: Grundschema-Migration erzeugen** – **im Testordner, nie in `data/`**

```powershell
cd backend
$env:MEINEAUFGABEN_DATA_DIR = "C:\Temp\meineaufgaben-migration"
New-Item -ItemType Directory -Force $env:MEINEAUFGABEN_DATA_DIR | Out-Null
uv run alembic revision --autogenerate -m "Grundschema"
Remove-Item -Recurse -Force $env:MEINEAUFGABEN_DATA_DIR
Remove-Item Env:MEINEAUFGABEN_DATA_DIR
```
Erwartet: `Generating …\migrations\versions\<rev>_grundschema.py … done` und erkannte Tabellen
`app_setting, plan, bucket, label, task, task_label, checklist_item`. Die Datei lesen und
prüfen: alle sieben Tabellen, `ondelete='CASCADE'` an allen Fremdschlüsseln, CHECK-Constraints
für `progress`/`priority`, Unique auf `task.uid`, Index `ix_task_bucket_order`. Dann nur diese
Datei formatieren: `uv run ruff format migrations/versions`.

- [ ] **Schritt 3: Testgerüst** – `backend/tests/conftest.py`

```python
import pytest
from sqlalchemy.orm import Session

from meineaufgaben.config import Settings
from meineaufgaben.db.migrate import upgrade_to_head
from meineaufgaben.db.session import make_engine


@pytest.fixture
def settings(tmp_path):
    """Jeder Test bekommt einen eigenen, leeren Datenordner."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    return Settings(data_dir=data_dir)


@pytest.fixture
def engine(settings):
    """Datenbank, deren Schema aus den Migrationen stammt (nicht aus create_all)."""
    upgrade_to_head(settings.db_url)
    engine = make_engine(settings.db_url)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as db_session:
        yield db_session
```

- [ ] **Schritt 4: Tests** – `backend/tests/test_migrations.py`

```python
"""Die Migrationen erzeugen genau das Schema der Modelle."""

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text

from meineaufgaben.db.migrate import head_revision
from meineaufgaben.db.models import Base

TABLES = {"app_setting", "plan", "bucket", "label", "task", "task_label", "checklist_item"}


def test_fresh_database_has_all_tables(engine):
    assert TABLES <= set(inspect(engine).get_table_names())


def test_database_is_at_head(engine):
    with engine.connect() as connection:
        version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    assert version == head_revision()


def test_migrations_match_models(engine):
    """Schlägt fehl, wenn ein Modell geändert, aber keine Migration erzeugt wurde."""
    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"render_as_batch": True})
        assert compare_metadata(context, Base.metadata) == []
```

`backend/tests/test_models.py`:
```python
"""Datenmodell: Standardwerte und Löschregeln – auf dem Schema aus der Migration."""

import uuid

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError

from meineaufgaben.db.models import (
    Bucket,
    ChecklistItem,
    Label,
    Plan,
    Priority,
    Progress,
    Task,
    task_label,
)


def make_task(session, title="Steuererklärung") -> Task:
    plan = Plan(name="Haushalt", color="blau")
    bucket = Bucket(plan=plan, name="Zu erledigen")
    session.add(plan)
    session.flush()  # erst IDs vergeben – task braucht plan_id und bucket_id
    task = Task(plan_id=plan.id, bucket_id=bucket.id, title=title)
    session.add(task)
    session.flush()
    return task


def count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_new_task_gets_uid_and_defaults(session):
    task = make_task(session)
    session.commit()
    assert uuid.UUID(task.uid).version == 4
    assert task.progress is Progress.NOT_STARTED
    assert task.priority is Priority.MEDIUM
    assert task.notes == ""
    assert task.completed_at is None
    assert task.created_at is not None


def test_uid_is_unique(session):
    first = make_task(session, "A")
    second = make_task(session, "B")
    second.uid = first.uid
    with pytest.raises(IntegrityError):
        session.flush()


def test_deleting_plan_removes_everything(session):
    task = make_task(session)
    plan = session.get(Plan, task.plan_id)
    label = Label(plan=plan, name="Steuer", color="rot")
    session.add(label)
    task.labels.append(label)
    task.checklist_items.append(ChecklistItem(text="Belege sammeln"))
    session.commit()

    session.delete(plan)
    session.commit()

    for model in (Plan, Bucket, Label, Task, ChecklistItem):
        assert count(session, model) == 0, model.__name__
    assert count(session, task_label) == 0


def test_sql_delete_of_bucket_cascades_in_database(session):
    """ON DELETE CASCADE steht im Schema – nicht nur im ORM."""
    task = make_task(session)
    task.checklist_items.append(ChecklistItem(text="Punkt"))
    session.commit()

    session.execute(delete(Bucket))
    session.commit()

    assert count(session, Task) == 0
    assert count(session, ChecklistItem) == 0


def test_database_rejects_unknown_progress(session):
    task = make_task(session)
    session.commit()
    with pytest.raises(IntegrityError):
        session.execute(
            text("UPDATE task SET progress = 'bogus' WHERE id = :id"), {"id": task.id}
        )
```

- [ ] **Schritt 5: Tests laufen lassen** – Run: `uv run pytest -q` → alle grün. Schlägt
  `test_migrations_match_models` fehl, zeigt die Meldung die Abweichung. Dann das Modell bzw.
  die generierte Migration korrigieren (vor dem ersten Release darf die Grundschema-Migration
  neu erzeugt werden).

- [ ] **Schritt 6: Commit** (nach Freigabe) – `git commit -m "Datenmodell und Grundschema-Migration"`

---

## Chunk 3: App, Browserbetrieb, Fenster, Start

### Aufgabe 8: App-Fabrik

**Dateien:**
- Neu: `backend/meineaufgaben/main.py`, `backend/tests/apiclient.py`, `backend/tests/test_app.py`,
  `backend/tests/test_security.py`
- Ändern: `backend/tests/conftest.py` (Fixtures `app`, `client`)

- [ ] **Schritt 1: Test-Client** – `backend/tests/apiclient.py`

```python
"""Test-Client wie die Oberfläche: eigener Ursprung, Pflicht-Header, Sitzungs-Cookie."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from meineaufgaben.config import DEV_PORT
from meineaufgaben.security import APP_HEADER, SESSION_COOKIE, own_origin

BASE_URL = own_origin(DEV_PORT)  # Der Server akzeptiert nur lokale Host-Angaben.


def anonymous_client(app: FastAPI) -> TestClient:
    """Wie ein fremder lokaler Prozess: kennt den Header, aber nicht das Sitzungsgeheimnis."""
    return TestClient(app, base_url=BASE_URL, headers={APP_HEADER: "1"})


def api_client(app: FastAPI) -> TestClient:
    """Angemeldeter Client – wie das Programmfenster nach /api/session."""
    client = anonymous_client(app)
    client.cookies.set(SESSION_COOKIE, app.state.sessions.create())
    return client
```

In `conftest.py` ergänzen:
```python
from apiclient import api_client

from meineaufgaben.main import create_app


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with api_client(app) as test_client:
        yield test_client
```

- [ ] **Schritt 2: Fehlschlagende Tests** – `backend/tests/test_app.py`

```python
"""App-Fabrik: Datenbank beim Start, Lebenszeichen, Version, Oberfläche ausliefern."""

from dataclasses import replace

from apiclient import api_client
from sqlalchemy import create_engine, text

from meineaufgaben import __version__
from meineaufgaben.db.migrate import head_revision
from meineaufgaben.main import create_app


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_info_returns_version(client):
    assert client.get("/api/info").json() == {"version": __version__}


def test_database_is_created_and_migrated(settings):
    create_app(settings)
    engine = create_engine(settings.db_url)
    with engine.connect() as connection:
        version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    engine.dispose()
    assert version == head_revision()


def test_favicon(client):
    response = client.get("/favicon.ico")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/x-icon"


def _frontend(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>MeineAufgaben</title>", "utf-8")
    (dist / "assets" / "index-abc123.js").write_text("console.log(1)", "utf-8")
    return dist


def test_frontend_is_served_with_cache_rules(settings, tmp_path):
    app = create_app(replace(settings, frontend_dir=_frontend(tmp_path)))
    with api_client(app) as client:
        index = client.get("/")
        asset = client.get("/assets/index-abc123.js")
    assert "MeineAufgaben" in index.text
    assert index.headers["cache-control"] == "no-cache"
    assert "immutable" in asset.headers["cache-control"]


def test_api_takes_precedence_over_frontend(settings, tmp_path):
    app = create_app(replace(settings, frontend_dir=_frontend(tmp_path)))
    with api_client(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
```

`backend/tests/test_security.py` (Sicherheit an der laufenden App; als ändernde Anfrage dient
`POST /api/info` – besteht sie alle Prüfungen, antwortet FastAPI mit 405, weil die Route nur
GET kennt):

```python
"""Schutz der lokalen API – an der laufenden App geprüft."""

from dataclasses import replace

import pytest
from apiclient import BASE_URL, anonymous_client, api_client
from fastapi.testclient import TestClient

from meineaufgaben.main import create_app
from meineaufgaben.security import APP_HEADER, CONTENT_SECURITY_POLICY, SESSION_COOKIE

CHANGE = "/api/info"  # POST → 405, sobald Host, Origin, Header und Sitzung stimmen
PASSED = 405


def code(response) -> str:
    return response.json()["detail"]["code"]


# --- Host (DNS-Rebinding) ---------------------------------------------------------------


def test_foreign_host_is_rejected(client):
    assert client.get("/api/health", headers={"host": "evil.example"}).status_code == 400


@pytest.mark.parametrize("host", ["127.0.0.1:8010", "localhost:8010"])
def test_local_hosts_are_accepted(client, host):
    assert client.get("/api/health", headers={"host": host}).status_code == 200


# --- Origin (CSRF) ---------------------------------------------------------------------


def test_own_origin_passes(client):
    assert client.post(CHANGE, headers={"origin": BASE_URL}).status_code == PASSED


def test_request_without_origin_passes(client):
    assert client.post(CHANGE).status_code == PASSED


@pytest.mark.parametrize(
    "origin",
    [
        "https://evil.example",
        "null",
        "http://127.0.0.1:5173",  # anderer lokaler Port – in Ahnengrün noch erlaubt (F2)
        "http://localhost:8010",  # eigener Port, aber nicht der eigene Ursprung
    ],
)
def test_other_origins_cannot_change_data(client, origin):
    response = client.post(CHANGE, headers={"origin": origin})
    assert response.status_code == 403
    assert code(response) == "foreign_origin"


def test_configured_dev_origin_passes(settings):
    app = create_app(replace(settings, dev_origin="http://localhost:5173"))
    with api_client(app) as client:
        response = client.post(CHANGE, headers={"origin": "http://localhost:5173"})
    assert response.status_code == PASSED


# --- Pflicht-Header ----------------------------------------------------------------------


def test_change_without_app_header_is_refused(app):
    client = TestClient(app, base_url=BASE_URL)
    client.cookies.set(SESSION_COOKIE, app.state.sessions.create())
    response = client.post(CHANGE)
    assert response.status_code == 403
    assert code(response) == "missing_app_header"


def test_wrong_app_header_value_is_refused(client):
    assert client.post(CHANGE, headers={APP_HEADER: "0"}).status_code == 403


def test_reading_needs_no_app_header(app):
    client = TestClient(app, base_url=BASE_URL)
    client.cookies.set(SESSION_COOKIE, app.state.sessions.create())
    assert client.get("/api/info").status_code == 200


# --- Sitzung -----------------------------------------------------------------------------


def test_api_without_session_is_refused(app):
    response = anonymous_client(app).get("/api/info")
    assert response.status_code == 401
    assert code(response) == "no_session"


def test_wrong_session_cookie_is_refused(app):
    client = anonymous_client(app)
    client.cookies.set(SESSION_COOKIE, "geraten")
    assert client.get("/api/info").status_code == 401


def test_health_needs_no_session(app):
    assert anonymous_client(app).get("/api/health").status_code == 200


def test_session_with_wrong_token_sets_no_cookie(app):
    response = anonymous_client(app).get("/api/session?token=falsch", follow_redirects=False)
    assert response.status_code == 401
    assert "set-cookie" not in response.headers


def test_session_sets_strict_cookie_and_redirects(app):
    token = app.state.session_token
    response = anonymous_client(app).get(f"/api/session?token={token}", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{SESSION_COOKIE}=")
    assert "HttpOnly" in cookie
    assert "samesite=strict" in cookie.lower()
    assert token not in cookie  # im Cookie steht eine Sitzungs-ID, nicht das Geheimnis


def test_login_works_end_to_end(app):
    client = anonymous_client(app)
    client.get(f"/api/session?token={app.state.session_token}")
    assert client.get("/api/info").status_code == 200


def test_secret_as_cookie_is_refused(app):
    client = anonymous_client(app)
    client.cookies.set(SESSION_COOKIE, app.state.session_token)
    assert client.get("/api/info").status_code == 401


def test_every_app_gets_its_own_secret(settings):
    assert create_app(settings).state.session_token != create_app(settings).state.session_token


def test_start_code_can_choose_the_secret(settings):
    assert create_app(settings, session_token="vorgegeben").state.session_token == "vorgegeben"


# --- Schutz-Header -----------------------------------------------------------------------


@pytest.mark.parametrize("path", ["/api/health", "/api/info"])
def test_security_headers_on_every_response(app, path):
    response = anonymous_client(app).get(path)  # /api/info → 401, trotzdem mit Headern
    assert response.headers["content-security-policy"] == CONTENT_SECURITY_POLICY
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_no_cors_headers(client):
    response = client.options(
        CHANGE,
        headers={"origin": "https://evil.example", "access-control-request-method": "POST"},
    )
    assert "access-control-allow-origin" not in response.headers
```

- [ ] **Schritt 3: Tests laufen lassen** – erwartet FAIL (`meineaufgaben.main` fehlt).

- [ ] **Schritt 4: Implementierung** – `backend/meineaufgaben/main.py`

```python
"""App-Fabrik: erzeugt die FastAPI-Anwendung für einen Datenordner."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import sessionmaker
from starlette.middleware.trustedhost import TrustedHostMiddleware

from meineaufgaben import __version__
from meineaufgaben.config import DEV_PORT, ICON_PATH, Settings, load_settings
from meineaufgaben.db.migrate import upgrade_to_head
from meineaufgaben.db.session import make_engine
from meineaufgaben.security import (
    LOCAL_HOSTS,
    SESSION_COOKIE,
    SESSION_PATH,
    OriginMiddleware,
    SecurityHeadersMiddleware,
    SessionMiddleware,
    SessionStore,
    is_valid_token,
    new_session_token,
    own_origin,
)


class FrontendFiles(StaticFiles):
    """Gebaute Oberfläche mit passenden Cache-Regeln: index.html immer neu prüfen (sonst
    zeigt das Fenster nach einem Update die alte Oberfläche), assets/ tragen einen Hash im
    Namen und dürfen dauerhaft im Cache bleiben."""

    async def get_response(self, path: str, scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code == 200 and path.replace("\\", "/").startswith("assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache"
        return response


def create_app(
    settings: Settings | None = None,
    *,
    port: int = DEV_PORT,
    session_token: str | None = None,
) -> FastAPI:
    """settings: Datenordner. port: Port, unter dem die Oberfläche läuft (bestimmt den
    erlaubten Ursprung). session_token: Geheimnis vorgeben (window.py braucht es schon beim
    Anlegen des Fensters), sonst ein neues."""
    settings = settings or load_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    # Beim Start auf den neuesten Stand bringen. Ab Plan 5: vorher automatisch sichern.
    upgrade_to_head(settings.db_url)
    engine = make_engine(settings.db_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()

    app = FastAPI(title="MeineAufgaben", version=__version__, lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.sessionmaker = sessionmaker(engine, expire_on_commit=False)
    app.state.session_token = session_token or new_session_token()
    app.state.sessions = SessionStore()

    allowed_origins = {own_origin(port)}
    if settings.dev_origin is not None:
        allowed_origins.add(settings.dev_origin)

    # Die zuletzt hinzugefügte Middleware läuft zuerst: Schutz-Header (umschließt alles, auch
    # Fehlerantworten), dann Host (DNS-Rebinding), Origin + Pflicht-Header (CSRF), Sitzung.
    app.add_middleware(SessionMiddleware, sessions=app.state.sessions)
    app.add_middleware(OriginMiddleware, allowed_origins=allowed_origins)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        return FileResponse(ICON_PATH, media_type="image/x-icon")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/info")
    def info() -> dict[str, str]:
        return {"version": __version__}

    @app.get(SESSION_PATH, include_in_schema=False)
    def session(token: str = "") -> Response:
        """Tauscht das Geheimnis gegen ein Sitzungs-Cookie und leitet auf die Oberfläche um –
        danach steht das Geheimnis nicht mehr in der Adresszeile."""
        if not is_valid_token(token, app.state.session_token):
            return JSONResponse(
                status_code=401,
                content={
                    "detail": {
                        "code": "invalid_session_token",
                        "message": "Ungültige Anmelde-Adresse – bitte MeineAufgaben neu starten.",
                    }
                },
            )
        response = RedirectResponse("/", status_code=303)
        # Ohne max_age: Das Cookie gilt nur, solange Fenster bzw. Browser offen sind.
        response.set_cookie(
            SESSION_COOKIE, app.state.sessions.create(), httponly=True, samesite="strict", path="/"
        )
        return response

    if settings.frontend_dir is not None and settings.frontend_dir.is_dir():
        # Zuletzt einbinden: /api/... hat Vorrang vor den statischen Dateien.
        app.mount("/", FrontendFiles(directory=settings.frontend_dir, html=True), name="frontend")
    return app
```

- [ ] **Schritt 5: Tests laufen lassen** – Run: `uv run pytest -q` → alle grün.
  Hinweis: Schlägt `test_session_sets_strict_cookie_and_redirects` an der Schreibweise
  `SameSite=strict`/`Strict` fehl, prüft der Test bewusst ohne Groß/Klein-Unterschied – dann
  lieber die Meldung genau lesen statt den Test aufzuweichen.
- [ ] **Schritt 6: ruff** (check + format)
- [ ] **Schritt 7: Commit** (nach Freigabe) – `git commit -m "App-Fabrik mit Sitzung, Schutz-Headern und Oberfläche"`

### Aufgabe 9: Browserbetrieb

**Dateien:** Neu: `backend/meineaufgaben/__main__.py`

- [ ] **Schritt 1: Implementierung**

```python
"""Browserbetrieb für Entwicklung und Vorschau: uv run python -m meineaufgaben"""

import sys

import uvicorn

from meineaufgaben.config import DEV_PORT, HOST, load_settings
from meineaufgaben.instance import ALREADY_RUNNING_MESSAGE, AlreadyRunning, single_instance
from meineaufgaben.main import create_app
from meineaufgaben.security import write_session_url


def main() -> None:
    settings = load_settings()
    try:
        # Auch der Browserbetrieb zählt: Server und Fenster teilen sich die Datenbank.
        with single_instance(settings.data_dir):
            app = create_app(settings, port=DEV_PORT)
            # Kein Fenster, das sich anmeldet: Anmelde-Adresse in den Datenordner schreiben –
            # einmal im Browser öffnen, dann gilt das Sitzungs-Cookie.
            url_file = write_session_url(settings.data_dir, DEV_PORT, app.state.session_token)
            print(f"Anmelde-Adresse steht in {url_file}", flush=True)
            try:
                uvicorn.run(app, host=HOST, port=DEV_PORT)
            finally:
                url_file.unlink(missing_ok=True)  # kein veraltetes Geheimnis liegen lassen
    except AlreadyRunning:
        sys.exit(ALREADY_RUNNING_MESSAGE)


if __name__ == "__main__":
    main()
```

- [ ] **Schritt 2: Von Hand prüfen** (Testordner!)

```powershell
cd backend
$env:MEINEAUFGABEN_DATA_DIR = "C:\Temp\meineaufgaben-test"
uv run python -m meineaufgaben
```
In einem zweiten Terminal: `curl.exe -s http://127.0.0.1:8010/api/health` → `{"status":"ok"}`,
`curl.exe -s http://127.0.0.1:8010/api/info` → 401 `no_session`. Server mit Strg+C beenden.
Danach darf `C:\Temp\meineaufgaben-test\sitzung.url` nicht mehr existieren.

- [ ] **Schritt 3: Commit** (nach Freigabe) – `git commit -m "Browserbetrieb mit Anmelde-Adresse"`

### Aufgabe 10: Programmfenster (Kopie aus Ahnengrün, gekürzt)

**Dateien:**
- Neu: `backend/meineaufgaben/window.py` ← `Stammbaum/backend/stammbaum/window.py`
- Neu: `backend/tests/test_window.py` ← `Stammbaum/backend/tests/test_window.py`

- [ ] **Schritt 1: Test kopieren** (muss zuerst fehlschlagen)

```powershell
$src = "C:\Users\piest\ClaudeProjekte\Stammbaum\backend"
(Get-Content "$src\tests\test_window.py" -Raw) `
  -replace 'stammbaum', 'meineaufgaben' -replace 'Ahnengrün', 'MeineAufgaben' |
  Set-Content backend\tests\test_window.py -Encoding utf8NoBOM
```
Run: `uv run pytest tests/test_window.py -q` → FAIL.

- [ ] **Schritt 2: Modul kopieren und anpassen**

```powershell
(Get-Content "$src\stammbaum\window.py" -Raw) `
  -replace 'stammbaum-fenster', 'meineaufgaben-fenster' `
  -replace 'from stammbaum\.', 'from meineaufgaben.' `
  -replace 'Stammbaum\.Programm', 'MeineAufgaben.Programm' `
  -replace 'Ahnengrün', 'MeineAufgaben' |
  Set-Content backend\meineaufgaben\window.py -Encoding utf8NoBOM
```
Dann von Hand:
1. **Entfernen:** `_run_in_sta_thread`, `make_save_dialog`, `make_open_dialog` und den Satz zum
   „Speichern unter“-Dialog im Modul-Docstring (Dateidialoge braucht der MVP nicht; bei Bedarf
   samt STA-Erklärung aus Ahnengrün holen).
2. **`run_window`** – den `create_app`-Aufruf ersetzen durch:
   ```python
   app = create_app(load_settings(), port=port, session_token=token)
   ```
   `title_setter` bleibt (Plan 2 setzt damit den Planname in den Fenstertitel).
3. Fenstergröße: `width=1400, height=900, min_size=(900, 560)`.
4. Kommentare mit Ahnengrün-Planverweisen („Plan 15“, „Spike 2026-11-11“) zu „(aus Ahnengrün
   übernommen)“ umformulieren.
5. Prüfen: `Select-String -Path backend\meineaufgaben\window.py -Pattern 'stammbaum|Ahnengr|save_dialog|open_dialog'`
   → keine Treffer.

- [ ] **Schritt 3: Tests** – Run: `uv run pytest -q` → grün.
- [ ] **Schritt 4: Commit** (nach Freigabe) – `git commit -m "Programmfenster aus Ahnengrün übernehmen"`

### Aufgabe 11: Launcher und Desktop-Verknüpfung (Kopie aus Ahnengrün)

**Dateien:**
- Neu: `backend/meineaufgaben/launcher.py` ← `Stammbaum/backend/stammbaum/launcher.py`
- Neu: `backend/tests/test_launcher.py` ← `Stammbaum/backend/tests/test_launcher.py`

- [ ] **Schritt 1: Test kopieren** (zuerst, muss fehlschlagen)

```powershell
(Get-Content "$src\tests\test_launcher.py" -Raw) -creplace 'STAMMBAUM_', 'MEINEAUFGABEN_' `
  -replace 'stammbaum', 'meineaufgaben' |
  Set-Content backend\tests\test_launcher.py -Encoding utf8NoBOM
```

- [ ] **Schritt 2: Modul kopieren**

```powershell
(Get-Content "$src\stammbaum\launcher.py" -Raw) `
  -replace 'stammbaum-start', 'meineaufgaben-start' `
  -replace 'stammbaum-verknuepfung', 'meineaufgaben-verknuepfung' `
  -replace 'from stammbaum\.', 'from meineaufgaben.' `
  -replace 'Ahnengrün', 'MeineAufgaben' |
  Set-Content backend\meineaufgaben\launcher.py -Encoding utf8NoBOM
```
Von Hand: Docstring-Verweis „ROADMAP Phase 4“ entfernen; die Umgebungsvariablen `SB_TARGET`,
`SB_ARGS`, `SB_WORKDIR`, `SB_ICON` in `_SHORTCUT_SCRIPT` und `create_shortcut` einheitlich in
`MA_…` umbenennen. Die Verknüpfung heißt danach `MeineAufgaben.lnk`. Prüfen:
`Select-String -Path backend\meineaufgaben\launcher.py -Pattern 'stammbaum|Ahnengr|SB_'` → keine Treffer.

- [ ] **Schritt 3: Tests** – Run: `uv run pytest -q` → grün.
- [ ] **Schritt 4: Commit** (nach Freigabe) – `git commit -m "Launcher und Desktop-Verknüpfung übernehmen"`

---

## Chunk 4: Frontend-Gerüst

**Vor Aufgabe 12 dem Nutzer ankündigen:** `npm install` installiert die npm-Pakete unten. Das
sind dieselben wie in Ahnengrün, ohne `elkjs`, `jspdf` und `svg2pdf.js`. Es gibt keine
Laufzeit-Abhängigkeiten.

### Aufgabe 12: Vite/Svelte-Projekt

**Dateien:**
- Neu: `frontend/package.json`, `frontend/vite.config.ts`, `frontend/index.html`,
  `frontend/src/main.ts`
- Kopien aus Ahnengrün (unverändert): `frontend/svelte.config.js`, `frontend/tsconfig.json`,
  `frontend/tsconfig.app.json`, `frontend/tsconfig.node.json`

- [ ] **Schritt 1: `frontend/package.json`**

```json
{
  "name": "meineaufgaben-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
    "check": "svelte-check --tsconfig ./tsconfig.app.json && tsc -p tsconfig.node.json",
    "test": "vitest run"
  },
  "devDependencies": {
    "@sveltejs/vite-plugin-svelte": "^7.3.2",
    "@tsconfig/svelte": "^5.0.9",
    "@types/node": "^26.6.11",
    "svelte": "^5.59.2",
    "svelte-check": "^4.7.9",
    "typescript": "~6.0.3",
    "vite": "^8.4.1",
    "vitest": "^5.1.2"
  }
}
```

- [ ] **Schritt 2: `frontend/vite.config.ts`**

```ts
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [svelte()],
  server: {
    port: 5173,
    strictPort: true,
    // Im Entwicklungsmodus leitet Vite /api an den Browserbetrieb weiter. changeOrigin setzt
    // den Host-Header auf 127.0.0.1:8010 (das Backend prüft den Host). Der Origin-Header
    // bleibt http://localhost:5173 – das Backend muss mit MEINEAUFGABEN_DEV_ORIGIN laufen.
    proxy: {
      '/api': { target: 'http://127.0.0.1:8010', changeOrigin: true },
      '/favicon.ico': { target: 'http://127.0.0.1:8010', changeOrigin: true },
    },
  },
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts'],
  },
});
```

- [ ] **Schritt 3: `frontend/index.html`**

```html
<!doctype html>
<html lang="de">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="color-scheme" content="light dark" />
    <link rel="icon" href="/favicon.ico" />
    <title>MeineAufgaben</title>
  </head>
  <body>
    <div id="app"></div>
    <script type="module" src="/src/main.ts"></script>
  </body>
</html>
```

- [ ] **Schritt 4: `frontend/src/main.ts`**

```ts
import { mount } from 'svelte';
import './app.css';
import App from './App.svelte';

export default mount(App, { target: document.getElementById('app')! });
```

- [ ] **Schritt 5: Konfigurationsdateien kopieren**

```powershell
$fe = "C:\Users\piest\ClaudeProjekte\Stammbaum\frontend"
Copy-Item "$fe\svelte.config.js", "$fe\tsconfig.json", "$fe\tsconfig.app.json", "$fe\tsconfig.node.json" frontend\
```

- [ ] **Schritt 6: Installieren** – Run: `cd frontend; npm install`
  Erwartet: `package-lock.json` entsteht, `found 0 vulnerabilities`. (Build und Check folgen
  nach Aufgabe 14, wenn `App.svelte` existiert.)

### Aufgabe 13: API-Client

**Dateien:**
- Neu: `frontend/src/lib/labels.de.ts`, `frontend/src/lib/api/client.ts`,
  `frontend/src/lib/api/client.test.ts`

- [ ] **Schritt 1: Oberflächentexte** – `frontend/src/lib/labels.de.ts`

```ts
// Alle Oberflächentexte an einer Stelle (docs/design.md, Abschnitt „Oberfläche“).
export const L = {
  appName: 'MeineAufgaben',
  plans: 'Pläne',
  noPlans: 'Noch keine Pläne.',
  version: (version: string) => `Version ${version}`,
  errors: {
    unknown: 'Unbekannter Fehler.',
    network: 'Keine Verbindung zum Programm – bitte MeineAufgaben neu starten.',
    status: (status: number) => `Fehler ${status} vom Programm.`,
  },
} as const;
```

- [ ] **Schritt 2: Fehlschlagende Tests** – `frontend/src/lib/api/client.test.ts`

```ts
import { afterEach, describe, expect, it, vi } from 'vitest';
import { L } from '../labels.de';
import { ApiError, errorFromResponse, request } from './client';

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

describe('request', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('schickt bei jeder Anfrage den Pflicht-Header', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal('fetch', fetchMock);
    await request('DELETE', '/plans/3');
    expect(fetchMock.mock.calls[0][0]).toBe('/api/plans/3');
    expect(fetchMock.mock.calls[0][1].headers).toEqual({ 'X-MeineAufgaben': '1' });
  });

  it('schickt JSON mit passendem Content-Type', async () => {
    const fetchMock = vi.fn().mockResolvedValue(json({ id: 1 }, 201));
    vi.stubGlobal('fetch', fetchMock);
    const result = await request<{ id: number }>('POST', '/plans', { name: 'Haushalt' });
    expect(result).toEqual({ id: 1 });
    const init = fetchMock.mock.calls[0][1];
    expect(init.headers).toEqual({ 'X-MeineAufgaben': '1', 'Content-Type': 'application/json' });
    expect(init.body).toBe('{"name":"Haushalt"}');
  });

  it('liefert bei 204 undefined', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
    expect(await request('DELETE', '/plans/3')).toBeUndefined();
  });

  it('meldet Fehler des Backends', async () => {
    const body = { detail: { code: 'no_session', message: 'Keine gültige Sitzung.' } };
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(json(body, 401)));
    await expect(request('GET', '/info')).rejects.toMatchObject({
      status: 401,
      code: 'no_session',
      message: 'Keine gültige Sitzung.',
    });
  });

  it('meldet fehlende Verbindung verständlich', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    await expect(request('GET', '/info')).rejects.toMatchObject({
      status: 0,
      code: 'network',
      message: L.errors.network,
    });
  });
});

describe('errorFromResponse', () => {
  it('fasst Pydantic-Validierungsfehler zusammen', () => {
    const error = errorFromResponse(422, {
      detail: [{ msg: 'Value error, Name fehlt' }, { msg: 'Farbe unbekannt' }],
    });
    expect(error).toBeInstanceOf(ApiError);
    expect(error.message).toBe('Name fehlt Farbe unbekannt');
  });

  it('hat eine Meldung, auch wenn die Antwort kein JSON ist', () => {
    expect(errorFromResponse(500, null).message).toBe(L.errors.status(500));
  });
});
```

Run: `cd frontend; npm test` → FAIL (`client` fehlt).

- [ ] **Schritt 3: Implementierung** – `frontend/src/lib/api/client.ts`

```ts
// Einziger Zugang des Frontends zur HTTP-API.
import { L } from '../labels.de';

/** Pflicht-Header für alle Anfragen – ändernde Anfragen ohne ihn lehnt das Backend ab. */
export const APP_HEADERS = { 'X-MeineAufgaben': '1' } as const;

export class ApiError extends Error {
  readonly status: number;
  readonly code: string | null;

  constructor(status: number, code: string | null, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

/** Übersetzt eine Fehlerantwort des Backends in eine verständliche Meldung. */
export function errorFromResponse(status: number, body: unknown): ApiError {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (detail && typeof detail === 'object' && !Array.isArray(detail) && 'message' in detail) {
    const { code, message } = detail as { code?: string; message: string };
    return new ApiError(status, code ?? null, message);
  }
  if (Array.isArray(detail)) {
    // Pydantic-Validierungsfehler: eigene Meldungen tragen den Vorspann "Value error, ".
    const message = detail
      .map((item) => String((item as { msg?: unknown }).msg ?? '').replace(/^Value error, /, ''))
      .filter(Boolean)
      .join(' ');
    return new ApiError(status, 'validation', message || L.errors.status(status));
  }
  return new ApiError(status, null, L.errors.status(status));
}

type Method = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';

export async function request<T>(method: Method, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> =
    body === undefined ? { ...APP_HEADERS } : { ...APP_HEADERS, 'Content-Type': 'application/json' };
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, 'network', L.errors.network);
  }
  if (!response.ok) {
    throw errorFromResponse(response.status, await response.json().catch(() => null));
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export interface AppInfo {
  version: string;
}

export const getInfo = (): Promise<AppInfo> => request('GET', '/info');
```

- [ ] **Schritt 4: Tests** – Run: `npm test` → grün.

### Aufgabe 14: Farbschema (hell/dunkel) und App-Hülle

Alle Farben stehen als CSS-Variablen in `app.css`. Mit `light-dark()` (WebView2/Chromium
unterstützt das) steht jede Farbe **einmal** mit beiden Varianten da. Das Attribut
`data-theme` auf `<html>` ist für die Umschaltung in Plan 4 vorbereitet. Ohne Attribut folgt
die App der Windows-Einstellung.

**Dateien:**
- Neu: `frontend/src/app.css`, `frontend/src/App.svelte`

- [ ] **Schritt 1: `frontend/src/app.css`**

```css
/* Farben: immer über diese Variablen (docs/design.md – Dunkelmodus). light-dark() wählt je
   nach color-scheme; ohne data-theme folgt die App der Windows-Einstellung. */
:root {
  color-scheme: light dark;
  --bg: light-dark(#f5f5f4, #1c1c1e);
  --sidebar: light-dark(#ebebea, #252528);
  --panel: light-dark(#ffffff, #2c2c30);
  --card: light-dark(#ffffff, #323236);
  --border: light-dark(#d4d4d2, #45454b);
  --text: light-dark(#1f1f1f, #ececec);
  --muted: light-dark(#5f5f5f, #a8a8ad);
  --accent: light-dark(#2563eb, #6b9bff);
  --danger: light-dark(#b3261e, #ff8a80);
  --warning: light-dark(#9a6700, #f2c14e);
  --focus: light-dark(#1d4ed8, #9db8ff);
  font-family: system-ui, 'Segoe UI', sans-serif;
  color: var(--text);
  background: var(--bg);
}
:root[data-theme='light'] { color-scheme: light; }
:root[data-theme='dark'] { color-scheme: dark; }

* { box-sizing: border-box; }
html, body, #app { height: 100%; margin: 0; }

button {
  font: inherit;
  color: inherit;
  padding: 0.35rem 0.8rem;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--panel);
  cursor: pointer;
}
button:disabled { opacity: 0.5; cursor: default; }
:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }

input, select, textarea {
  font: inherit;
  color: inherit;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 0.3rem 0.4rem;
}

.muted { color: var(--muted); }
.error { color: var(--danger); }
```

- [ ] **Schritt 2: `frontend/src/App.svelte`**

```svelte
<script lang="ts">
  import { onMount } from 'svelte';
  import { ApiError, getInfo } from './lib/api/client';
  import { L } from './lib/labels.de';

  let version = $state<string | null>(null);
  let error = $state<string | null>(null);

  onMount(async () => {
    try {
      version = (await getInfo()).version;
    } catch (e) {
      error = e instanceof ApiError ? e.message : L.errors.unknown;
    }
  });
</script>

<div class="layout">
  <aside class="sidebar">
    <h1>{L.appName}</h1>
    <h2>{L.plans}</h2>
    <p class="muted">{L.noPlans}</p>
    <footer class="muted">{#if version}{L.version(version)}{/if}</footer>
  </aside>
  <main>
    {#if error}<p class="error" role="alert">{error}</p>{/if}
  </main>
</div>

<style>
  .layout { display: grid; grid-template-columns: 240px 1fr; height: 100%; }
  .sidebar {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    padding: 1rem;
    background: var(--sidebar);
    border-right: 1px solid var(--border);
  }
  h1 { font-size: 1.2rem; margin: 0 0 1rem; }
  h2 { font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; margin: 0; }
  footer { margin-top: auto; font-size: 0.8rem; }
  main { padding: 1rem; overflow: auto; }
</style>
```

- [ ] **Schritt 3: Prüfen und bauen**

Run: `cd frontend; npm test; npm run check; npm run build`
Erwartet: Tests grün, `svelte-check found 0 errors and 0 warnings`, `frontend/dist/index.html`
existiert.

- [ ] **Schritt 4: CSP-Probe** – `frontend/dist/index.html` lesen. Es darf **kein** Inline-
  `<script>` ohne `src` enthalten (sonst würde die CSP `script-src 'self'` die Oberfläche
  blockieren).

- [ ] **Schritt 5: Commit** (nach Freigabe) – `git add frontend; git commit -m "Frontend-Gerüst mit API-Client und Hell/Dunkel-Farben"`

---

## Chunk 5: CI, Dokumentation, Abnahme

### Aufgabe 15: CI und Dependabot

**Dateien:**
- Neu: `.github/workflows/tests.yml` ← Kopie aus Ahnengrün, darin `stammbaum tests` →
  `meineaufgaben tests` (zweimal: ruff check und ruff format) und den Kopfkommentar anpassen
- Neu: `.github/dependabot.yml` ← Kopie aus Ahnengrün, unverändert

```powershell
$sb = "C:\Users\piest\ClaudeProjekte\Stammbaum\.github"
New-Item -ItemType Directory -Force .github\workflows | Out-Null
(Get-Content "$sb\workflows\tests.yml" -Raw) -replace 'stammbaum tests', 'meineaufgaben tests' `
  -replace 'Ahnengrün', 'MeineAufgaben' |
  Set-Content .github\workflows\tests.yml -Encoding utf8NoBOM
Copy-Item "$sb\dependabot.yml" .github\dependabot.yml
```
- [ ] Prüfen: `Select-String -Path .github\workflows\tests.yml -Pattern 'stammbaum|Ahnengr'` → keine Treffer.
- [ ] Commit (nach Freigabe) – `git commit -m "CI (Windows) und Dependabot"`

### Aufgabe 16: README, AGENTS.md, Anleitung

**Dateien:** Neu: `README.md`, `AGENTS.md`, `docs/anleitung.md`, `LICENSE` (MIT, wie Ahnengrün –
**Nutzer fragen**, ob MIT auch hier passt, da das Repo privat ist).

- [ ] **`README.md`**: Zweck (zwei Sätze), Hinweis „läuft komplett lokal“, Schnellstart Windows.
  Werkzeuge per `winget` (uv, Node.js LTS, Git) wie in Ahnengrün, dann:
  ```powershell
  cd frontend; npm ci; npm run build
  cd ..\backend; uv sync
  uv run meineaufgaben-verknuepfung
  ```
  Verweis auf `docs/anleitung.md` und `ROADMAP.md`.
- [ ] **`AGENTS.md`**: nach dem Muster von Ahnengrün (`Stammbaum/AGENTS.md`) mit den Abschnitten
  Projekt, Einrichten/Starten, Tests/Prüfungen, Daten des Nutzers, Konventionen. Projektspezifisch:
  - Browserbetrieb: `$env:MEINEAUFGABEN_DATA_DIR = "C:\Temp\meineaufgaben-test"; uv run python -m meineaufgaben`,
    Anmelde-Adresse in `<Datenordner>\sitzung.url`
  - Vite-Dev: Backend mit `$env:MEINEAUFGABEN_DEV_ORIGIN = "http://localhost:5173"` starten, in
    der Anmelde-Adresse `http://127.0.0.1:8010` durch `http://localhost:5173` ersetzen und öffnen
  - Einstellungen nie in `localStorage` (zufälliger Port), sondern in `app_setting`
  - Bis Plan 5 nur die Grundschema-Migration
  - kein prettier, ruff für Python, Oberfläche deutsch/Code englisch, Texte in `labels.de.ts`
- [ ] **`docs/anleitung.md`**: Überschrift, Abschnitt „Starten“ (Desktop-Verknüpfung, „bereits
  geöffnet“-Hinweis), Abschnitt „Hell und dunkel“ (folgt Windows). Wächst mit jedem Plan.
- [ ] Commit (nach Freigabe) – `git commit -m "README, AGENTS.md und Anleitung"`

### Aufgabe 17: Abnahme Ende-zu-Ende

- [ ] **Alle Prüfungen**
  ```powershell
  cd backend;  uv run ruff check meineaufgaben tests; uv run ruff format --check meineaufgaben tests; uv run pytest -q
  cd ..\frontend; npm test; npm run check; npm run build
  ```
  Erwartet: alles grün.
- [ ] **Browser-Vorschau** (Testordner): Browserbetrieb starten (Aufgabe 9), `.claude/launch.json`
  (gitignored) für die Vorschau anlegen, die Anmelde-Adresse aus `sitzung.url` öffnen. Prüfen:
  Seitenleiste mit „MeineAufgaben“, „Version 0.1.0“ unten, keine Konsolenfehler (insbesondere
  keine CSP-Verstöße). Hell und dunkel per `resize_window colorScheme` ansehen und Screenshots
  dem Nutzer zeigen.
- [ ] **Programmfenster** (Testordner): `$env:MEINEAUFGABEN_DATA_DIR = "C:\Temp\meineaufgaben-test"; uv run meineaufgaben-fenster`
  → Fenster mit Symbol, Taskleiste nicht unter „Python“. Zweiter Start holt das Fenster nach vorne.
- [ ] **Verknüpfung**: `uv run meineaufgaben-verknuepfung` legt die Verknüpfung
  „MeineAufgaben“ auf dem Desktop an. **Vorher den Nutzer fragen** (sie startet mit dem echten
  Datenordner `data/`, der dabei angelegt wird – unkritisch, weil noch leer). Doppelklick
  öffnet das Fenster ohne Konsolenfenster.
- [ ] **Push** nur auf Anfrage. Danach prüfen, ob die CI auf GitHub grün ist.
- [ ] **Memory** `projektstand.md` aktualisieren: Plan 1 erledigt, nächster Schritt Plan 2.

---

## Sicherheit in diesem Plan (Checkliste `sicheres-programmieren.md`)

| Punkt | Umsetzung |
|---|---|
| Lokale API | Sitzungsgeheimnis je Start, Cookie mit eigener Sitzungs-ID, `compare_digest`, Pflicht-Header, **strikte** Origin-Liste, TrustedHost, keine CORS-Middleware – Tests in `test_security.py` |
| XSS | CSP auf jeder Antwort (`script-src 'self'`, `object-src 'none'`, `frame-ancestors 'none'`); Prüfung, dass der Build kein Inline-Skript enthält |
| SQL-Injection | nur ORM; noch keine Sortier-/Filterfelder (Positivliste ab Plan 4) |
| Fremde DB-Dateien | `trusted_schema=OFF` ab Start; Prüfkette beim Wiederherstellen folgt in Plan 5 |
| Command-Injection | Launcher übergibt Verknüpfungswerte per Umgebungsvariablen, `subprocess` nur mit Argumentlisten (aus Ahnengrün) |
| Geheimnisse | `sitzung.url` nur im Datenordner, wird beim Beenden gelöscht; `data/`, `.env` gitignored |
| Abhängigkeiten | Dependabot ab dem ersten Push; Pillow nur einmalig per `--with` |
| Nicht betroffen | Parser für Fremddateien, Pfad-Traversal, Deserialisierung – kein Import/Upload in Plan 1 |
