"""Times are stored as naive UTC and leave the API ending in Z."""

from datetime import datetime, timezone
from typing import Annotated, Optional

from pydantic import AfterValidator


def to_naive_utc(value: datetime) -> datetime:
    """Convert to naive UTC; a value with no offset is already UTC."""
    if value.tzinfo is None:
        return value
    try:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    except OverflowError:
        raise ValueError("Datetime is out of range")


def utc_iso(value: Optional[datetime]) -> Optional[str]:
    """Format a stored datetime for a response."""
    if value is None:
        return None
    return to_naive_utc(value).isoformat() + "Z"


# Use for every datetime a request may send.
UtcDatetime = Annotated[datetime, AfterValidator(to_naive_utc)]
