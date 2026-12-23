"""One transaction around one complete change."""

from contextlib import contextmanager
from typing import Iterator, Optional

from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.exceptions import VersionConflict


@contextmanager
def unit_of_work(db: Session, model=None, id: Optional[str] = None) -> Iterator[None]:
    """Commit everything done inside the block, or none of it.

    Repositories only flush, so a state change and its audit record stay in the
    same transaction until the block ends. Call this once per mutating request.

    Pass the versioned record the request is about: if another transaction
    changed something first, its current version is reported in the 409.
    """
    try:
        yield
        db.commit()
    except StaleDataError:
        db.rollback()
        if model is None:
            raise
        raise VersionConflict(db.query(model.version).filter(model.id == id).scalar())
    except BaseException:
        db.rollback()
        raise
