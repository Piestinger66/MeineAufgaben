"""App-Fabrik: erzeugt die FastAPI-Anwendung für einen Datenordner."""

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import sessionmaker
from starlette.middleware.trustedhost import TrustedHostMiddleware

from meineaufgaben import __version__
from meineaufgaben.api import backups, buckets, calendar_export, labels, plans, tasks
from meineaufgaben.api import settings as settings_api
from meineaufgaben.config import DEV_PORT, ICON_PATH, Settings, load_settings
from meineaufgaben.db.session import make_engine
from meineaufgaben.errors import DomainError, NotFoundError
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
from meineaufgaben.services.startup import prepare_database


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
    set_window_title: Callable[[str], None] | None = None,
    autostart: settings_api.AutostartSwitch | None = None,
) -> FastAPI:
    """settings: Datenordner. port: Port, unter dem die Oberfläche läuft (bestimmt den
    erlaubten Ursprung). session_token: Geheimnis vorgeben (window.py braucht es schon beim
    Anlegen des Fensters), sonst ein neues. set_window_title: Fenstertitel setzen – nur im
    pywebview-Fenster. autostart: Schalter „Mit Windows starten“ – nur im
    Programmfenster, sonst None."""
    settings = settings or load_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    # Vor einer Migration sichern, migrieren, einmal täglich sichern (services/startup.py).
    prepare_database(settings)
    engine = make_engine(settings.db_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()

    app = FastAPI(title="Meine Aufgaben", version=__version__, lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.sessionmaker = sessionmaker(engine, expire_on_commit=False)
    app.state.session_token = session_token or new_session_token()
    app.state.sessions = SessionStore()
    app.state.set_window_title = set_window_title or (lambda _title: None)
    app.state.autostart = autostart

    allowed_origins = {own_origin(port)}
    if settings.dev_origin is not None:
        allowed_origins.add(settings.dev_origin)

    # Die zuletzt hinzugefügte Middleware läuft zuerst: Schutz-Header (umschließt alles, auch
    # Fehlerantworten), dann Host (DNS-Rebinding), Origin + Pflicht-Header (CSRF), Sitzung.
    app.add_middleware(SessionMiddleware, sessions=app.state.sessions)
    app.add_middleware(OriginMiddleware, allowed_origins=allowed_origins)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)
    app.add_middleware(SecurityHeadersMiddleware)

    @app.exception_handler(NotFoundError)
    async def _not_found(_request: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=404, content={"detail": {"code": "not_found", "message": str(exc)}}
        )

    @app.exception_handler(DomainError)
    async def _domain_error(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=422, content={"detail": {"code": exc.code, "message": exc.message}}
        )

    @app.exception_handler(OverflowError)
    async def _too_large(_request: Request, _exc: OverflowError) -> JSONResponse:
        # SQLite kennt nur 64-Bit-Ganzzahlen; eine größere ID bricht im Treiber ab, bevor
        # etwas gespeichert ist – klare Meldung statt Fehler 500.
        return JSONResponse(
            status_code=422,
            content={"detail": {"code": "number_too_large", "message": "Eine Zahl ist zu groß."}},
        )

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
                        "message": "Ungültige Anmelde-Adresse – bitte Meine Aufgaben neu starten.",
                    }
                },
            )
        response = RedirectResponse("/", status_code=303)
        # Ohne max_age: Das Cookie gilt nur, solange Fenster bzw. Browser offen sind.
        response.set_cookie(
            SESSION_COOKIE, app.state.sessions.create(), httponly=True, samesite="strict", path="/"
        )
        return response

    for router in (
        plans.router,
        buckets.router,
        labels.router,
        tasks.router,
        settings_api.router,
        backups.router,
        calendar_export.router,
    ):
        app.include_router(router)

    if settings.frontend_dir is not None and settings.frontend_dir.is_dir():
        # Zuletzt einbinden: /api/... hat Vorrang vor den statischen Dateien.
        app.mount("/", FrontendFiles(directory=settings.frontend_dir, html=True), name="frontend")
    return app
