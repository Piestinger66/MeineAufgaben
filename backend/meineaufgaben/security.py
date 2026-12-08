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
                    "missing_app_header", "Ändernde Anfragen sind nur aus Meine Aufgaben erlaubt."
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
                        "message": "Keine gültige Sitzung – bitte Meine Aufgaben neu starten.",
                    }
                },
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)
