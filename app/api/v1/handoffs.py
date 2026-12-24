"""Handoff API endpoints."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.models.handoff import Handoff, HandoffStatusEnum

from app.api.check_lock import ensure_not_locked, locked_stub
from app.api.v1.serializers import handoff_response, handoff_responses, patient_names
from app import policy
from app.db.database import get_db
from app.db.unit_of_work import unit_of_work
from app.dependencies import get_current_user, require_role, CurrentUser
from app.schemas.finding import ReadinessResponse
from app.schemas.common import MAX_OFFSET
from app.schemas.handoff import (
    AcceptRequest,
    EscalateRequest,
    HandoffCreate,
    HandoffList,
    HandoffPatch,
    HandoffResponse,
    ReassignRequest,
    ResolveEscalationRequest,
    ReturnRequest,
    SubmitRequest,
    VersionedRequest,
)
from app.schemas.fact import stored_payload
from app.services.handoff_service import HandoffService
from app.services.escalation_service import EscalationService
from app.exceptions import ResourceNotFound
from typing import Optional
from datetime import datetime
from app.times import utc_iso

router = APIRouter(prefix="/handoffs", tags=["handoffs"])

# Every mutating route keeps the row it authorised in a variable until the write
# is done. The session then hands the service that same object, so the version
# check refuses the write if anyone changed the row after the access check.
# Do not inline it into the policy call.


@router.post("", response_model=HandoffResponse, status_code=status.HTTP_201_CREATED)
async def create_handoff(
    request: HandoffCreate,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_role("doctor", "admin")),
):
    """Create a new handoff (doctor/admin only)."""
    
    service = HandoffService(db)
    
    with unit_of_work(db):
        patient = service.patient_repo.get(request.patient_id)
        if not patient:
            raise ResourceNotFound("Patient", request.patient_id)
        policy.require_patient_access(db, current_user, patient)

        handoff = service.create_handoff(
            patient_id=request.patient_id,
            created_by=current_user.user_id,
            assigned_to=request.assigned_to,
            priority=request.priority.value,
            diagnosis_summary=request.diagnosis_summary,
            pending_tests=request.pending_tests,
            medication_changes=request.medication_changes,
            follow_up_deadline=request.follow_up_deadline,
            additional_notes=request.additional_notes,
            illness_severity=request.illness_severity,
            allergy_status=request.allergy_status,
            facts=[(f.kind, stored_payload(f)) for f in request.facts],
        )
        response = handoff_response(db, handoff)

    return response


@router.get("", response_model=HandoffList)
async def list_handoffs(
    status_filter: Optional[HandoffStatusEnum] = Query(None, alias="status"),
    patient_id: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0, le=MAX_OFFSET),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Handoffs the caller sent, received or has a task in, newest first."""

    query = db.query(Handoff).filter(policy.visible_handoffs(current_user))
    if status_filter:
        query = query.filter(Handoff.status == status_filter)
    if patient_id:
        query = query.filter(Handoff.patient_id == patient_id)
    page = query.order_by(Handoff.created_at.desc(), Handoff.id.desc()).offset(offset).limit(limit)

    rows = page.all()
    locks = {h.id: policy.open_check_id(db, current_user.user_id, h.id) for h in rows}
    full = iter(handoff_responses(db, [h for h in rows if locks[h.id] is None]))
    names = patient_names(db, {h.patient_id for h in rows})

    return HandoffList(
        total=query.count(),
        limit=limit,
        offset=offset,
        items=[next(full) if locks[h.id] is None
               else locked_stub(h, names.get(h.patient_id), locks[h.id]) for h in rows],
    )


@router.get("/{handoff_id}", response_model=HandoffResponse)
async def get_handoff(
    handoff_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Get handoff by ID."""
    
    service = HandoffService(db)
    handoff = service.require_handoff(handoff_id)
    policy.require_participant(current_user, handoff)
    ensure_not_locked(db, handoff, current_user)

    return handoff_response(db, handoff)


@router.patch("/{handoff_id}", response_model=HandoffResponse)
async def update_handoff(
    handoff_id: str,
    request: HandoffPatch,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Update handoff (only in DRAFT status)."""
    
    service = HandoffService(db)
    
    with unit_of_work(db, Handoff, handoff_id):
        authorised = service.require_handoff(handoff_id)
        policy.require_sender(current_user, authorised)
        ensure_not_locked(db, authorised, current_user)
        handoff = service.update_handoff(
            handoff_id=handoff_id,
            user_id=current_user.user_id,
            expected_version=request.expected_version,
            facts=None if request.facts is None
            else [(f.kind, stored_payload(f)) for f in request.facts],
            **request.model_dump(exclude_unset=True, exclude={"expected_version", "facts"}),
        )
        response = handoff_response(db, handoff)

    return response


@router.post("/{handoff_id}/readiness-check", response_model=ReadinessResponse)
async def check_readiness(
    handoff_id: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """What the readiness gate says about this handoff now."""

    service = HandoffService(db)
    handoff = service.require_handoff(handoff_id)
    policy.require_participant(current_user, handoff)
    ensure_not_locked(db, handoff, current_user)
    blocks, warnings = service.findings(handoff)
    return ReadinessResponse(handoff_id=handoff.id, is_ready=not blocks, blocks=blocks,
                             warnings=warnings, checked_at=utc_iso(datetime.utcnow()))


def _expected(request: Optional[VersionedRequest]) -> Optional[int]:
    return request.expected_version if request else None


@router.post("/{handoff_id}/submit", response_model=HandoffResponse)
async def submit_handoff(
    handoff_id: str,
    request: Optional[SubmitRequest] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Send a draft to its receiver (sender only; must pass the readiness gate)."""

    service = HandoffService(db)
    with unit_of_work(db, Handoff, handoff_id):
        authorised = service.require_handoff(handoff_id)
        policy.require_sender(current_user, authorised)
        ensure_not_locked(db, authorised, current_user)
        handoff = service.submit_handoff(
            handoff_id, current_user.user_id, _expected(request),
            [(a.code, a.field, a.reason) for a in (request.acknowledgements if request else [])])
        response = handoff_response(db, handoff)

    return response


@router.post("/{handoff_id}/accept", response_model=HandoffResponse)
async def accept_handoff(
    handoff_id: str,
    request: Optional[AcceptRequest] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Take over a submitted handoff (receiver only)."""

    service = HandoffService(db)
    request = request or AcceptRequest()
    with unit_of_work(db, Handoff, handoff_id):
        authorised = service.require_handoff(handoff_id)
        policy.require_receiver(current_user, authorised)
        # the override is the way out that never depends on the check
        if not request.override:
            ensure_not_locked(db, authorised, current_user)
        handoff = service.accept_handoff(
            handoff_id, current_user.user_id, request.expected_version,
            request.override, request.reason)
        response = handoff_response(db, handoff)

    return response


@router.post("/{handoff_id}/return", response_model=HandoffResponse)
async def return_handoff(
    handoff_id: str,
    request: ReturnRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Send a submitted handoff back to draft (sender or receiver)."""

    service = HandoffService(db)
    with unit_of_work(db, Handoff, handoff_id):
        authorised = service.require_handoff(handoff_id)
        policy.require_participant(current_user, authorised)
        ensure_not_locked(db, authorised, current_user)
        handoff = service.return_handoff(
            handoff_id, current_user.user_id, request.reason, request.expected_version)
        response = handoff_response(db, handoff)

    return response


@router.post("/{handoff_id}/reassign", response_model=HandoffResponse)
async def reassign_handoff(
    handoff_id: str,
    request: ReassignRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_role("admin")),
):
    """Move responsibility and that person's open tasks (admin only)."""

    service = HandoffService(db)
    with unit_of_work(db, Handoff, handoff_id):
        authorised = service.require_handoff(handoff_id)
        ensure_not_locked(db, authorised, current_user)
        handoff = service.reassign_handoff(
            handoff_id, current_user.user_id, request.to, request.reason,
            request.expected_version)
        response = handoff_response(db, handoff)

    return response


@router.post("/{handoff_id}/resolve-escalation", response_model=HandoffResponse)
async def resolve_escalation(
    handoff_id: str,
    request: ResolveEscalationRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Put an escalated handoff back up for review."""

    service = HandoffService(db)
    with unit_of_work(db, Handoff, handoff_id):
        authorised = service.require_handoff(handoff_id)
        policy.require_participant(current_user, authorised)
        ensure_not_locked(db, authorised, current_user)
        handoff = service.resolve_escalation(
            handoff_id, current_user.user_id, request.action_taken, request.expected_version)
        response = handoff_response(db, handoff)

    return response


@router.post("/{handoff_id}/escalate", status_code=status.HTTP_200_OK)
async def escalate_handoff(
    handoff_id: str,
    request: EscalateRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Manually escalate a handoff."""
    
    service = EscalationService(db)
    handoff_service = HandoffService(db)
    
    with unit_of_work(db, Handoff, handoff_id):
        authorised = handoff_service.require_handoff(handoff_id)
        policy.require_participant(current_user, authorised)
        ensure_not_locked(db, authorised, current_user)
        event = service.escalate_handoff(
            handoff_id=handoff_id,
            triggered_by="MANUAL",
            reason=request.reason,
            user_id=current_user.user_id,
            # the column holds 255 characters
            action_taken=f"Escalated by {current_user.email}"[:255],
            expected_version=request.expected_version,
        )
        response = {
            "escalation_event": {
                "id": event.id,
                "handoff_id": event.handoff_id,
                "triggered_by": event.triggered_by,
                "reason": event.reason,
                "action_taken": event.action_taken,
                "created_at": utc_iso(event.created_at),
            },
            "handoff_status": authorised.status.value,
        }

    return response


@router.post("/{handoff_id}/complete", response_model=HandoffResponse)
async def complete_handoff(
    handoff_id: str,
    request: Optional[VersionedRequest] = None,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Mark handoff as completed."""
    
    service = HandoffService(db)
    with unit_of_work(db, Handoff, handoff_id):
        authorised = service.require_handoff(handoff_id)
        policy.require_participant(current_user, authorised)
        ensure_not_locked(db, authorised, current_user)
        handoff = service.complete_handoff(
            handoff_id, current_user.user_id, _expected(request))
        response = handoff_response(db, handoff)

    return response
