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
