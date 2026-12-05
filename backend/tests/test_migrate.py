"""Schema-Stand vorhandener Datenbankdateien lesen."""

from meineaufgaben.db.migrate import database_revision, head_revision, known_revisions


def test_missing_file_has_no_revision(tmp_path):
    assert database_revision(tmp_path / "fehlt.db") is None


def test_empty_file_has_no_revision(tmp_path):
    path = tmp_path / "leer.db"
    path.write_bytes(b"")
    assert database_revision(path) is None


def test_migrated_database_is_at_head(settings, engine):
    assert database_revision(settings.db_path) == head_revision()


def test_head_is_known():
    assert head_revision() in known_revisions()
