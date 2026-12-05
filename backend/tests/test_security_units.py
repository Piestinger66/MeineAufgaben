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
