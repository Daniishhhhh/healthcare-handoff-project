"""Tests for the Alembic setup."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, inspect
from sqlalchemy.pool import NullPool

import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.config import settings
from app.db.base import Base
from app.main import create_app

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


@pytest.fixture
def empty_database(tmp_path, monkeypatch):
    """An empty file database that both Alembic and the test can reach."""
    url = f"sqlite:///{(tmp_path / 'migrated.db').as_posix()}"
    monkeypatch.setattr(settings, "database_url", url)
    engine = create_engine(url, poolclass=NullPool)
    yield engine
    engine.dispose()


def schema_differences(engine) -> list:
    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_server_default": True})
        return compare_metadata(context, Base.metadata)


def test_upgrade_head_matches_the_models(empty_database):
    command.upgrade(alembic_config(), "head")

    assert schema_differences(empty_database) == []
    columns = {c["name"] for c in inspect(empty_database).get_columns("handoff_items")}
    assert "version" in columns


def test_downgrade_to_base_and_back(empty_database):
    command.upgrade(alembic_config(), "head")
    command.downgrade(alembic_config(), "base")
    assert inspect(empty_database).get_table_names() == ["alembic_version"]

    command.upgrade(alembic_config(), "head")
    assert schema_differences(empty_database) == []


def test_command_line_upgrade_uses_database_url(tmp_path):
    database = tmp_path / "cli.db"
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{database.as_posix()}"}

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=ROOT, env=env, check=True, capture_output=True,
    )

    engine = create_engine(env["DATABASE_URL"], poolclass=NullPool)
    assert "handoffs" in inspect(engine).get_table_names()
    engine.dispose()


def test_creating_the_app_does_not_touch_the_schema(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("the schema belongs to Alembic, not to create_app")

    monkeypatch.setattr(Base.metadata, "create_all", fail)
    create_app()
