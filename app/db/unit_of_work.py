"""One transaction around one complete change."""

from contextlib import contextmanager
from typing import Iterator, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.exceptions import VersionConflict
from app.models.handoff import Handoff


@contextmanager
def on_duplicate(column: str, error: Exception) -> Iterator[None]:
    """Raise error if an insert inside loses a race for a unique column.

    The lookup before an insert cannot see a row another request is writing.
    """
    try:
        yield
    except IntegrityError as exc:
        reason = str(exc.orig).lower()
        if "unique" not in reason or column not in reason:
            raise
        raise error from None


@contextmanager
def unit_of_work(
    db: Session, model=None, id: Optional[str] = None, handoff_id: Optional[str] = None
) -> Iterator[None]:
    """Commit everything done inside the block, or none of it.

    Repositories only flush, so a state change and its audit record stay in the
    same transaction until the block ends. Call this once per mutating request.

    Pass the versioned record the request is about: if another transaction
    changed something first, its current version is reported in the 409.
    For an item also pass handoff_id: the stale row may be the parent, so its
    version is reported too.
    """
    try:
        yield
        db.commit()
    except StaleDataError:
        db.rollback()
        if model is None:
            raise
        current = db.query(model.version).filter(model.id == id).scalar()
        parent = None
        if handoff_id is not None:
            parent = db.query(Handoff.version).filter(Handoff.id == handoff_id).scalar()
        raise VersionConflict(current, parent)
    except BaseException:
        db.rollback()
        raise
