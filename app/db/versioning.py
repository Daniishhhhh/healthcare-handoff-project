"""Helpers for the version columns on handoffs and handoff items."""

from datetime import datetime
from typing import Optional

from sqlalchemy.orm.attributes import flag_modified

from app.exceptions import VersionConflict


def check_version(obj, expected_version: Optional[int]) -> None:
    """Reject a caller who is working from an old copy of obj."""
    if expected_version is not None and expected_version != obj.version:
        raise VersionConflict(obj.version)


def touch(obj) -> None:
    """Make the next flush UPDATE obj, which bumps and checks its version.

    Forced, because a new timestamp can equal the old one on a coarse clock.
    """
    obj.updated_at = datetime.utcnow()
    flag_modified(obj, "updated_at")
