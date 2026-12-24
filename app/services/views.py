"""Database rows to the read-only views of app.domain."""

from enum import Enum
from typing import Optional

from sqlalchemy.orm import Session

from app.domain.types import FactView, HandoffView, TaskView
from app.models.handoff import Handoff
from app.models.handoff_item import ItemStatusEnum
from app.models.user import User
from app.repositories.fact_repo import HandoffFactRepository
from app.repositories.item_repo import HandoffItemRepository


def _value(member: Optional[Enum]) -> Optional[str]:
    return None if member is None else member.value


def handoff_view(db: Session, handoff: Handoff) -> HandoffView:
    """Facts in their listed order, tasks oldest first, users looked up once."""
    facts = HandoffFactRepository(db).find_by_handoff(handoff.id)
    items = sorted(HandoffItemRepository(db).find_by_handoff(handoff.id),
                   key=lambda i: (i.created_at, i.id))
    users = {u.id: u for u in db.query(User).order_by(User.email).all()}

    def active(user_id: str) -> bool:
        return user_id in users and bool(users[user_id].is_active)

    def label(user_id: str) -> Optional[str]:
        return users[user_id].email if user_id in users else None

    involved = {handoff.created_by, handoff.assigned_to} | {i.owner_id for i in items}
    return HandoffView(
        id=handoff.id,
        summary=handoff.diagnosis_summary or "",
        priority=handoff.priority.value,
        illness_severity=_value(handoff.illness_severity),
        allergy_status=handoff.allergy_status.value,
        follow_up_deadline=handoff.follow_up_deadline,
        facts=tuple(FactView(f.id, f.kind.value, dict(f.payload)) for f in facts),
        tasks=tuple(
            TaskView(
                id=i.id, title=i.title, item_type=i.item_type.value,
                description=i.description, due_date=i.due_date,
                owner_id=i.owner_id, owner_label=label(i.owner_id),
                owner_active=active(i.owner_id), proposed_to=i.proposed_to,
                done=i.status == ItemStatusEnum.COMPLETED,
            )
            for i in items
        ),
        medication_notes=handoff.medication_changes,
        pending_test_notes=handoff.pending_tests,
        additional_notes=handoff.additional_notes,
        sender_id=handoff.created_by,
        receiver_id=handoff.assigned_to,
        sender_active=active(handoff.created_by),
        receiver_active=active(handoff.assigned_to),
        staff_labels=tuple(u.email for u in users.values() if u.is_active and u.id not in involved),
    )
