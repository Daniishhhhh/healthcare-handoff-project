"""python -m app.seed: the first admin, and synthetic demo data."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app import seed
from app.db.database import get_db, make_engine
from app.main import app
from app.models.audit_log import AuditLog
from app.models.handoff import Handoff, HandoffStatusEnum
from app.models.handoff_item import HandoffItem, ItemStatusEnum
from app.models.patient import Patient
from app.models.user import RoleEnum, User
from tests import helpers

PASSWORD = "Seeded-Admin-123"
ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def no_password_in_the_environment(monkeypatch):
    monkeypatch.delenv(seed.PASSWORD_VARIABLE, raising=False)


def admin(db_engine, *extra, email="boss@example.com"):
    return seed.main(["admin", "--email", email, *extra], engine=db_engine)


def test_admin_password_comes_from_the_environment(
    client, db_session, db_engine, monkeypatch, capsys
):
    monkeypatch.setenv(seed.PASSWORD_VARIABLE, PASSWORD)

    assert admin(db_engine) == 0

    user = db_session.query(User).one()
    assert (user.email, user.role, user.is_active) == ("boss@example.com", RoleEnum.ADMIN, True)
    assert db_session.query(AuditLog).one().entity_id == user.id
    assert helpers.login(client, "boss@example.com", PASSWORD)
    assert PASSWORD not in capsys.readouterr().out


def test_admin_password_can_be_typed_at_a_hidden_prompt(db_session, db_engine, monkeypatch):
    monkeypatch.setattr(seed.getpass, "getpass", lambda prompt="": PASSWORD)

    assert admin(db_engine) == 0
    assert db_session.query(User).count() == 1


def test_mistyped_password_creates_nothing(db_session, db_engine, monkeypatch):
    typed = iter([PASSWORD, PASSWORD + "x"])
    monkeypatch.setattr(seed.getpass, "getpass", lambda prompt="": next(typed))

    assert admin(db_engine) != 0
    assert db_session.query(User).count() == 0


@pytest.mark.parametrize("argv", [["--password", PASSWORD], ["--pass=" + PASSWORD]])
def test_password_is_never_taken_from_the_command_line(db_session, db_engine, argv):
    with pytest.raises(SystemExit):
        admin(db_engine, *argv)
    assert db_session.query(User).count() == 0


@pytest.mark.parametrize(
    "email,password", [("boss@example.com", "weak"), ("not-an-email", PASSWORD)]
)
def test_admin_needs_a_valid_email_and_a_strong_password(
    db_session, db_engine, monkeypatch, capsys, email, password
):
    monkeypatch.setenv(seed.PASSWORD_VARIABLE, password)

    assert admin(db_engine, email=email) != 0
    assert db_session.query(User).count() == 0
    assert capsys.readouterr().err


def test_admin_refuses_an_existing_email(db_session, db_engine, monkeypatch, capsys):
    monkeypatch.setenv(seed.PASSWORD_VARIABLE, PASSWORD)
    admin(db_engine)

    assert admin(db_engine) != 0
    assert "already registered" in capsys.readouterr().err
    assert db_session.query(User).count() == 1


def test_missing_tables_are_explained(monkeypatch, capsys):
    monkeypatch.setenv(seed.PASSWORD_VARIABLE, PASSWORD)

    assert admin(make_engine("sqlite:///:memory:")) != 0
    assert "alembic upgrade head" in capsys.readouterr().err


def test_demo_refuses_a_server_database_without_force(capsys):
    # never connects: the refusal comes first
    server = make_engine("postgresql://nobody:nothing@127.0.0.1:1/none")

    assert seed.main(["demo"], engine=server) != 0
    assert "--force" in capsys.readouterr().err


def printed_accounts(output: str) -> dict:
    """email -> (role, password)"""
    rows = [line.split() for line in output.splitlines() if "@example.com" in line]
    return {email: (role, password) for email, role, password in rows}


def test_demo_data_is_complete_and_runs_only_once(db_session, db_engine, capsys):
    assert seed.main(["demo"], engine=db_engine) == 0

    accounts = printed_accounts(capsys.readouterr().out)
    roles = sorted(role for role, _ in accounts.values())
    assert roles == ["admin", "doctor", "doctor", "intern", "nurse"]
    assert len({password for _, password in accounts.values()}) == 5
    assert db_session.query(Patient).count() == 3
    assert {h.status for h in db_session.query(Handoff)} == set(HandoffStatusEnum)
    assert {i.status for i in db_session.query(HandoffItem)} == set(ItemStatusEnum)

    assert seed.main(["demo"], engine=db_engine) != 0
    assert db_session.query(User).count() == 5
    assert "@example.com" not in capsys.readouterr().out


def test_demo_on_a_migrated_database_gives_accounts_that_can_sign_in(tmp_path):
    url = f"sqlite:///{(tmp_path / 'demo.db').as_posix()}"
    env = {**os.environ, "DATABASE_URL": url}

    def run(*args):
        done = subprocess.run(
            [sys.executable, "-m", *args], cwd=ROOT, env=env, capture_output=True, text=True
        )
        assert done.returncode == 0, done.stderr
        return done.stdout

    run("alembic", "upgrade", "head")
    accounts = printed_accounts(run("app.seed", "demo"))

    engine = make_engine(url, connect_args={"check_same_thread": False})
    sessions = sessionmaker(bind=engine)

    def override_get_db():
        with sessions() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            for email, (role, password) in accounts.items():
                me = client.get("/auth/me", headers=helpers.login(client, email, password))
                assert me.json()["role"] == role
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
    assert len(accounts) == 5
