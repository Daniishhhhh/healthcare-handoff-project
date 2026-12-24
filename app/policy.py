"""Who may do what. Every route asks here; nothing else decides.

The table is in docs/API_CONTRACT.md. The require_* functions raise 403.
Role-only rules ("doctor, admin") stay on the route as require_role.
"""

from typing import TYPE_CHECKING

from sqlalchemy import or_, select, true
from sqlalchemy.orm import Session

from app.exceptions import CheckInProgress, Forbidden, InvalidAssignee, InvalidReceiver, ResourceNotFound, Unauthorized
from app.models.handoff import Handoff
from app.models.handoff_item import HandoffItem
from app.models.patient import Patient
from app.models.receiver_check import CheckStatusEnum, ReceiverCheck
from app.models.user import User

if TYPE_CHECKING:
    from app.dependencies import CurrentUser


def _involves(user_id: str):
    """Handoffs the user sent, received or has a task in."""
    return or_(
        Handoff.created_by == user_id,
        Handoff.assigned_to == user_id,
        Handoff.responsible_id == user_id,
        Handoff.id.in_(select(HandoffItem.handoff_id).where(HandoffItem.assigned_to == user_id)),
    )


def visible_handoffs(user: "CurrentUser"):
    """Filter for a handoff list: everything for an admin."""
    return true() if user.is_admin() else _involves(user.user_id)


def visible_patients(user: "CurrentUser"):
    """Filter for patients: those the user created or meets in a handoff."""
    if user.is_admin():
        return true()
    return or_(
        Patient.created_by == user.user_id,
        Patient.id.in_(select(Handoff.patient_id).where(_involves(user.user_id))),
    )


def require_patient_access(db: Session, user: "CurrentUser", patient: Patient) -> None:
    """The same rule as the patient list, for one patient."""
    found = db.query(Patient.id).filter(Patient.id == patient.id, visible_patients(user)).first()
    if found is None:
        raise Forbidden("Not authorized for this patient")


def _is_participant(user: "CurrentUser", handoff: Handoff) -> bool:
    return user.is_admin() or user.user_id in (
        handoff.created_by, handoff.assigned_to, handoff.responsible_id)


is_participant = _is_participant


def require_participant(user: "CurrentUser", handoff: Handoff) -> None:
    """Sender, receiver, responsible person or admin."""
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


def open_check_id(db: Session, user_id: str, handoff_id: str):
    """The id of this user's open check on the handoff, or None."""
    return db.query(ReceiverCheck.id).filter(
        ReceiverCheck.handoff_id == handoff_id,
        ReceiverCheck.receiver_id == user_id,
        ReceiverCheck.status == CheckStatusEnum.OPEN,
    ).scalar()


def open_checks(db: Session, user_id: str, handoff_ids: list) -> dict:
    """{handoff_id: check_id} of this user's open checks among the handoffs."""
    if not handoff_ids:
        return {}
    return dict(db.query(ReceiverCheck.handoff_id, ReceiverCheck.id).filter(
        ReceiverCheck.handoff_id.in_(handoff_ids),
        ReceiverCheck.receiver_id == user_id,
        ReceiverCheck.status == CheckStatusEnum.OPEN,
    ).all())


def require_no_open_check(db: Session, user_id: str, handoff_id: str) -> None:
    """While a user's check is open they may not read the handoff, admin or not."""
    check_id = open_check_id(db, user_id, handoff_id)
    if check_id is not None:
        raise CheckInProgress(check_id)


# ── who can be given work ────────────────────────────────────────────────────

def _existing_user(db: Session, user_id: str) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise ResourceNotFound("User", user_id)
    return user


def require_still_active(db: Session, sender_id: str, receiver_id: str) -> None:
    """Read from the database, not from the session: for use after a write has its lock."""
    rows = db.query(User.id).filter(
        User.id.in_((sender_id, receiver_id)), User.is_active.is_(True)).with_for_update()
    active = {row.id for row in rows}
    if sender_id not in active:
        raise Unauthorized("This account is no longer active")
    if receiver_id not in active:
        raise InvalidReceiver("The receiver's account is not active")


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
