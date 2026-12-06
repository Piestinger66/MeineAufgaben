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
    # finally: Auch wenn die Migration scheitert, muss die Datei geschlossen werden – sonst
    # lässt Windows sie nicht löschen (Befund F4 des Security-Scans).
    try:
        _migrate(engine)
    finally:
        engine.dispose()


def _migrate(engine) -> None:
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


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
