"""Turn ORM objects into response models."""

from app.auth.schemas import UserResponse
from app.models.handoff import Handoff
from app.models.handoff_item import HandoffItem
from app.models.user import User
from app.schemas.handoff import HandoffResponse
from app.schemas.item import ItemResponse
from app.times import utc_iso


def user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role.value,
        is_active=user.is_active,
        created_at=utc_iso(user.created_at),
    )


def handoff_response(handoff: Handoff) -> HandoffResponse:
    return HandoffResponse(
        id=handoff.id,
        patient_id=handoff.patient_id,
        created_by=handoff.created_by,
        assigned_to=handoff.assigned_to,
        status=handoff.status.value,
        priority=handoff.priority.value,
        is_ready=handoff.is_ready,
        diagnosis_summary=handoff.diagnosis_summary,
        pending_tests=handoff.pending_tests,
        medication_changes=handoff.medication_changes,
        follow_up_deadline=utc_iso(handoff.follow_up_deadline),
        additional_notes=handoff.additional_notes,
        version=handoff.version,
        created_at=utc_iso(handoff.created_at),
        updated_at=utc_iso(handoff.updated_at),
        accepted_at=utc_iso(handoff.accepted_at),
        completed_at=utc_iso(handoff.completed_at),
    )


def item_response(item: HandoffItem) -> ItemResponse:
    return ItemResponse(
        id=item.id,
        handoff_id=item.handoff_id,
        title=item.title,
        description=item.description,
        item_type=item.item_type.value,
        assigned_to=item.assigned_to,
        due_date=utc_iso(item.due_date),
        status=item.status.value,
        version=item.version,
        created_at=utc_iso(item.created_at),
        updated_at=utc_iso(item.updated_at),
        completed_at=utc_iso(item.completed_at),
    )
