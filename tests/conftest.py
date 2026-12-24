"""Pytest configuration and fixtures."""

import importlib.util
import os
import sys

# Set before any app import, so neither a developer's shell nor .env leaks into tests.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "test-only-secret-key-not-used-anywhere-else"
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["DEBUG"] = "False"

import pytest  # noqa: E402
from sqlalchemy.orm import sessionmaker, Session  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.main import app  # noqa: E402
from app.db.database import get_db, make_engine  # noqa: E402
from tests import fake_check, helpers  # noqa: E402


@pytest.fixture(autouse=True)
def check_service_stand_in(monkeypatch):
    """The real check service is used as soon as it exists."""
    if importlib.util.find_spec("app.services.check_service") is None:
        monkeypatch.setitem(sys.modules, "app.services.check_service", fake_check)


@pytest.fixture
def db_engine():
    """A fresh in-memory database per test, so commit and rollback behave for real."""
    engine = make_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine):
    """Create test database session."""
    session = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)()
    yield session
    session.close()


@pytest.fixture
def client(db_session: Session):
    """Create test client with overridden dependencies."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client):
    """Create a test doctor user and return auth headers."""
    helpers.register(client, "test@example.com", "doctor", "TestPass123!")
    return helpers.login(client, "test@example.com", "TestPass123!")


@pytest.fixture
def nurse_auth_headers(client):
    """Create a nurse user and return auth headers."""
    helpers.register(client, "nurse@example.com", "nurse", "NursePass123!")
    return helpers.login(client, "nurse@example.com", "NursePass123!")


@pytest.fixture
def admin_auth_headers(client):
    """Create an admin user and return auth headers."""
    helpers.register(client, "admin@example.com", "admin", "AdminPass123!")
    return helpers.login(client, "admin@example.com", "AdminPass123!")


@pytest.fixture
def second_doctor_auth_headers(client):
    """Create a second doctor user and return auth headers."""
    helpers.register(client, "doctor2@example.com", "doctor", "DoctorPass123!")
    return helpers.login(client, "doctor2@example.com", "DoctorPass123!")


@pytest.fixture
def file_sessions(tmp_path):
    """Session factory over a database file, so each session has its own connection."""
    engine = make_engine(
        f"sqlite:///{(tmp_path / 'app.db').as_posix()}",
        connect_args={"timeout": 0.2},
    )
    Base.metadata.create_all(bind=engine)
    yield sessionmaker(autocommit=False, autoflush=False, bind=engine)
    engine.dispose()


@pytest.fixture
def file_client(file_sessions):
    """Client that, like production, opens a new session for every request."""

    def override_get_db():
        db = file_sessions()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client

    app.dependency_overrides.clear()
