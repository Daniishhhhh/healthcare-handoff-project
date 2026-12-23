"""One transaction around one complete change."""

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy.orm import Session


@contextmanager
def unit_of_work(db: Session) -> Iterator[None]:
    """Commit everything done inside the block, or none of it.

    Repositories only flush, so a state change and its audit record stay in the
    same transaction until the block ends. Call this once per mutating request.
    """
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise
