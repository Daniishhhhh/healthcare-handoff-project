"""Turn ORM objects into response models."""

from app.models.handoff import Handoff
from app.models.handoff_item import HandoffItem
from app.schemas.handoff import HandoffResponse
from app.schemas.item import ItemResponse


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
        follow_up_deadline=handoff.follow_up_deadline.isoformat() if handoff.follow_up_deadline else None,
        additional_notes=handoff.additional_notes,
        version=handoff.version,
        created_at=handoff.created_at.isoformat(),
        updated_at=handoff.updated_at.isoformat(),
        accepted_at=handoff.accepted_at.isoformat() if handoff.accepted_at else None,
        completed_at=handoff.completed_at.isoformat() if handoff.completed_at else None,
    )


def item_response(item: HandoffItem) -> ItemResponse:
    return ItemResponse(
        id=item.id,
        handoff_id=item.handoff_id,
        title=item.title,
        description=item.description,
        item_type=item.item_type.value,
        assigned_to=item.assigned_to,
        due_date=item.due_date.isoformat() if item.due_date else None,
        status=item.status.value,
        version=item.version,
        created_at=item.created_at.isoformat(),
        updated_at=item.updated_at.isoformat(),
        completed_at=item.completed_at.isoformat() if item.completed_at else None,
    )
