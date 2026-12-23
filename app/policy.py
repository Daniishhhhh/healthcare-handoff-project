"""Who may do what. Every route asks here; nothing else decides.

The table is in docs/API_CONTRACT.md. The require_* functions raise 403.
Role-only rules ("doctor, admin") stay on the route as require_role.
"""

from typing import TYPE_CHECKING

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.exceptions import Forbidden, InvalidAssignee, InvalidReceiver, ResourceNotFound
from app.models.handoff import Handoff
from app.models.handoff_item import HandoffItem
from app.models.patient import Patient
from app.models.user import User

if TYPE_CHECKING:
    from app.dependencies import CurrentUser


def require_patient_access(db: Session, user: "CurrentUser", patient: Patient) -> None:
    """Admin, the creator, or a sender, receiver or task owner on one of its handoffs."""
    if user.is_admin() or patient.created_by == user.user_id:
        return
    involved = (
        db.query(Handoff.id)
        .outerjoin(HandoffItem, HandoffItem.handoff_id == Handoff.id)
        .filter(
            Handoff.patient_id == patient.id,
            or_(
                Handoff.created_by == user.user_id,
                Handoff.assigned_to == user.user_id,
                HandoffItem.assigned_to == user.user_id,
            ),
        )
        .first()
    )
    if involved is None:
        raise Forbidden("Not authorized for this patient")


def _is_participant(user: "CurrentUser", handoff: Handoff) -> bool:
    return user.is_admin() or user.user_id in (handoff.created_by, handoff.assigned_to)


def require_participant(user: "CurrentUser", handoff: Handoff) -> None:
    """Sender, receiver or admin."""
    if not _is_participant(user, handoff):
        raise Forbidden("Not authorized for this handoff")


def require_sender(user: "CurrentUser", handoff: Handoff) -> None:
    """The sender alone: an admin cannot rewrite someone else's handoff."""
    if user.user_id != handoff.created_by:
        raise Forbidden("Only the sender can change this handoff")


def require_receiver(user: "CurrentUser", handoff: Handoff) -> None:
    """The receiver alone: nobody accepts responsibility on someone's behalf."""
    if user.user_id != handoff.assigned_to:
        raise Forbidden("Only the receiver can accept this handoff")


def require_item_access(user: "CurrentUser", handoff: Handoff, item: HandoffItem) -> None:
    """Sender, receiver, admin or the person the task is assigned to."""
    if item.assigned_to != user.user_id and not _is_participant(user, handoff):
        raise Forbidden("Not authorized for this item")


# ── who can be given work ────────────────────────────────────────────────────

def _existing_user(db: Session, user_id: str) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise ResourceNotFound("User", user_id)
    return user


def require_valid_receiver(db: Session, receiver_id: str, sender_id: str) -> None:
    """A handoff goes to another, active user."""
    receiver = _existing_user(db, receiver_id)
    if not receiver.is_active:
        raise InvalidReceiver("The receiver's account is not active")
    if receiver.id == sender_id:
        raise InvalidReceiver("A handoff cannot be sent to its own sender")


def require_valid_assignee(db: Session, assignee_id: str) -> None:
    """A task goes to an active user."""
    if not _existing_user(db, assignee_id).is_active:
        raise InvalidAssignee("The assignee's account is not active")
