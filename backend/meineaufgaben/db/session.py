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
