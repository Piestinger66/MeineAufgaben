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
