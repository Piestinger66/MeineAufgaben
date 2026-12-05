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
