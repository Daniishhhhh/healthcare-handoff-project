"""Tests for settings, password hashing cost and test isolation."""

from app.config import Settings, settings
from app.db.database import engine
from app.utils import hash_password


def test_password_hash_uses_configured_rounds():
    """The test environment asks for the minimum cost so the suite stays fast."""
    assert hash_password("SomePassword1!").split("$")[2] == "04"


def test_bcrypt_rounds_default_is_12(monkeypatch):
    monkeypatch.delenv("BCRYPT_ROUNDS", raising=False)
    assert Settings().bcrypt_rounds == 12


def test_bcrypt_rounds_has_a_floor_of_4(monkeypatch):
    monkeypatch.setenv("BCRYPT_ROUNDS", "1")
    assert Settings().bcrypt_rounds == 4


def test_suite_does_not_use_a_database_file():
    assert settings.database_url == "sqlite:///:memory:"
    assert engine.url.database == ":memory:"
