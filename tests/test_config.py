"""Tests for .env loading, secret key policy and CORS configuration."""

import logging
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings

ROOT = Path(__file__).resolve().parent.parent
PG = "postgresql://app@db.invalid:5432/handoff"
GOOD = secrets.token_urlsafe(32)
KNOWN = [
    "change_me_in_production",
    "your_super_secret_key_change_in_production_12345",
    "replace-with-a-random-string-of-at-least-32-characters",
]


def _env(monkeypatch, **values):
    for name in ("SECRET_KEY", "DEBUG", "DATABASE_URL", "ALLOWED_ORIGINS"):
        monkeypatch.delenv(name, raising=False)
    for name, value in values.items():
        monkeypatch.setenv(name, value)


def test_dotenv_file_is_loaded_and_real_environment_wins(tmp_path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "__init__.py").write_text("")
    shutil.copy(ROOT / "app" / "config.py", tmp_path / "app" / "config.py")
    (tmp_path / ".env").write_text("APP_NAME=From Dotenv\nLOG_LEVEL=DEBUG\n")
    env = {k: v for k, v in os.environ.items() if k != "APP_NAME"}
    env["LOG_LEVEL"] = "ERROR"

    out = subprocess.run(
        [sys.executable, "-c",
         "from app.config import settings; print(settings.app_name); print(settings.log_level)"],
        cwd=tmp_path, env=env, capture_output=True, text=True, check=True,
    ).stdout.splitlines()

    assert out == ["From Dotenv", "ERROR"]


@pytest.mark.parametrize("secret", [None, "", "short-secret", *KNOWN])
def test_weak_secret_refuses_to_start_outside_development(monkeypatch, secret):
    values = {"DATABASE_URL": PG}
    if secret is not None:
        values["SECRET_KEY"] = secret
    _env(monkeypatch, **values)

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        Settings()


@pytest.mark.parametrize("values", [{}, {"DATABASE_URL": PG, "DEBUG": "true"}])
@pytest.mark.parametrize("secret", ["", "short-secret", *KNOWN])
def test_weak_secret_is_replaced_in_development(monkeypatch, caplog, values, secret):
    _env(monkeypatch, SECRET_KEY=secret, **values)

    with caplog.at_level(logging.WARNING, logger="app.config"):
        first, second = Settings(), Settings()

    assert len(first.secret_key) >= 32
    assert first.secret_key not in [secret, *KNOWN]
    assert first.secret_key != second.secret_key
    assert "SECRET_KEY" in caplog.text


def test_strong_secret_is_used_as_is(monkeypatch):
    _env(monkeypatch, SECRET_KEY=GOOD, DATABASE_URL=PG)
    assert Settings().secret_key == GOOD


def test_allowed_origins_come_from_the_environment(monkeypatch):
    _env(monkeypatch, ALLOWED_ORIGINS=" https://a.example , https://b.example,")
    assert Settings().allowed_origins == ["https://a.example", "https://b.example"]


def test_app_cors_uses_the_configured_origins(monkeypatch):
    from app import main

    monkeypatch.setattr(main.settings, "allowed_origins", ["https://a.example"])
    client = TestClient(main.create_app())

    def preflight(origin):
        return client.options(
            "/auth/login",
            headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
        ).headers.get("access-control-allow-origin")

    assert preflight("https://a.example") == "https://a.example"
    assert preflight("http://localhost:3001") is None


def test_env_example_holds_no_usable_secret_or_password():
    lines = dict(
        line.split("=", 1)
        for line in (ROOT / ".env.example").read_text().splitlines()
        if "=" in line and not line.startswith("#")
    )
    assert lines["SECRET_KEY"] in KNOWN
    assert "dev_password" not in (ROOT / ".env.example").read_text()


@pytest.mark.parametrize("secret", [
    "test-only-secret-key-not-used-anywhere-else",
    "custody-experiment-secret-key-not-used-anywhere-else",
    "k" * 32,
    "ab" * 24,
])
def test_a_key_anyone_can_read_or_guess_is_refused(monkeypatch, secret):
    _env(monkeypatch, SECRET_KEY=secret, DATABASE_URL=PG)

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        Settings()
