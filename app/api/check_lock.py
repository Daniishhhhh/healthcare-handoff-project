"""While a user's receiver check is open, they see nothing of that handoff."""

from typing import Optional

from sqlalchemy.orm import Session

from app import policy
from app.dependencies import CurrentUser
from app.models.handoff import Handoff
from app.schemas.handoff import LockedHandoff


def ensure_not_locked(db: Session, handoff: Handoff, current_user: CurrentUser) -> None:
    """423 CHECK_IN_PROGRESS with details {check_id}. Admins are locked like anyone else."""
    policy.require_no_open_check(db, current_user.user_id, handoff.id)


def locked_stub(handoff: Handoff, patient_name: Optional[str], check_id: str) -> LockedHandoff:
    """The whole list entry of a locked handoff."""
    return LockedHandoff(id=handoff.id, patient_name=patient_name,
                         status=handoff.status.value, check_id=check_id)
