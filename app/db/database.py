"""SQLAlchemy database configuration and session management."""

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from app.config import settings

SQLITE_BUSY_TIMEOUT_SECONDS = 5


def _enable_foreign_keys(dbapi_connection, connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def make_engine(url: str, **kwargs) -> Engine:
    """Create an engine.

    Pool sizing only applies to server databases. SQLite gets enforced foreign
    keys and waits for a competing writer before giving up.
    """
    kwargs.setdefault("pool_pre_ping", True)
    # bound values are patient data and password hashes: never in logs or errors
    kwargs.setdefault("hide_parameters", True)
    if not url.startswith("sqlite"):
        kwargs.setdefault("pool_size", 10)
        kwargs.setdefault("max_overflow", 20)
        return create_engine(url, **kwargs)

    kwargs["connect_args"] = {"timeout": SQLITE_BUSY_TIMEOUT_SECONDS, **kwargs.get("connect_args", {})}
    sqlite_engine = create_engine(url, **kwargs)
    event.listen(sqlite_engine, "connect", _enable_foreign_keys)
    return sqlite_engine


engine = make_engine(settings.database_url, echo=settings.debug)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db() -> Session:
    """Dependency: Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
