"""Tests for the Alembic setup."""

from pathlib import Path

from alembic import command
from alembic.config import Config

from app.config import settings

ROOT = Path(__file__).resolve().parent.parent


def alembic_config() -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    return config


def test_alembic_ini_holds_no_database_url():
    text = (ROOT / "alembic.ini").read_text()
    # booleans, so a failure does not print whatever credential is in the file
    has_url = "sqlalchemy.url" in text or "://" in text
    assert not has_url


def test_migrations_use_the_url_from_app_settings(tmp_path, monkeypatch):
    database = tmp_path / "from_settings.db"
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{database.as_posix()}")

    command.current(alembic_config())

    assert database.exists()
