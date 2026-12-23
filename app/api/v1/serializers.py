"""Turn ORM objects into response models.

Names and emails are looked up once per list, not once per row.
"""

from typing import List

from sqlalchemy.orm import Session

from app.auth.schemas import UserResponse
from app.models.handoff import Handoff
from app.models.handoff_item import HandoffItem
from app.models.patient import Patient
from app.models.user import User
from app.schemas.handoff import HandoffResponse
from app.schemas.item import ItemResponse
from app.schemas.patient import PatientResponse
from app.times import utc_iso


def user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role.value,
        is_active=user.is_active,
        created_at=utc_iso(user.created_at),
    )


def patient_response(patient: Patient) -> PatientResponse:
    return PatientResponse(
        id=patient.id,
        mrn=patient.mrn,
        name=patient.name,
        date_of_birth=patient.date_of_birth.isoformat() if patient.date_of_birth else None,
        created_by=patient.created_by,
        created_at=utc_iso(patient.created_at),
        updated_at=utc_iso(patient.updated_at),
    )


def _emails(db: Session, user_ids: set) -> dict:
    if not user_ids:
        return {}
    return dict(db.query(User.id, User.email).filter(User.id.in_(user_ids)).all())


def handoff_responses(db: Session, handoffs: List[Handoff]) -> List[HandoffResponse]:
    emails = _emails(db, {u for h in handoffs for u in (h.created_by, h.assigned_to)})
    patient_ids = {h.patient_id for h in handoffs}
    names = {}
    if patient_ids:
        names = dict(
            db.query(Patient.id, Patient.name).filter(Patient.id.in_(patient_ids)).all()
        )

    return [
        HandoffResponse(
            id=h.id,
            patient_id=h.patient_id,
            patient_name=names.get(h.patient_id),
            created_by=h.created_by,
            created_by_email=emails.get(h.created_by),
            assigned_to=h.assigned_to,
            assigned_to_email=emails.get(h.assigned_to),
            status=h.status.value,
            priority=h.priority.value,
            is_ready=h.is_ready,
            diagnosis_summary=h.diagnosis_summary,
            pending_tests=h.pending_tests,
            medication_changes=h.medication_changes,
            follow_up_deadline=utc_iso(h.follow_up_deadline),
            additional_notes=h.additional_notes,
            version=h.version,
            created_at=utc_iso(h.created_at),
            updated_at=utc_iso(h.updated_at),
            accepted_at=utc_iso(h.accepted_at),
            completed_at=utc_iso(h.completed_at),
        )
        for h in handoffs
    ]


def handoff_response(db: Session, handoff: Handoff) -> HandoffResponse:
    return handoff_responses(db, [handoff])[0]


def item_responses(db: Session, items: List[HandoffItem]) -> List[ItemResponse]:
    emails = _emails(db, {item.assigned_to for item in items})
    return [
        ItemResponse(
            id=item.id,
            handoff_id=item.handoff_id,
            title=item.title,
            description=item.description,
            item_type=item.item_type.value,
            assigned_to=item.assigned_to,
            assigned_to_email=emails.get(item.assigned_to),
            due_date=utc_iso(item.due_date),
            status=item.status.value,
            version=item.version,
            created_at=utc_iso(item.created_at),
            updated_at=utc_iso(item.updated_at),
            completed_at=utc_iso(item.completed_at),
        )
        for item in items
    ]


def item_response(db: Session, item: HandoffItem) -> ItemResponse:
    return item_responses(db, [item])[0]
