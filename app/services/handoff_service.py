"""Handoff service for managing patient handoff workflows."""

from datetime import datetime
from typing import Optional, Sequence, Tuple
from sqlalchemy.orm import Session
import uuid

from app import policy
from app.db.versioning import check_version, touch
from app.models.handoff import Handoff, HandoffStatusEnum, HandoffPriorityEnum
from app.models.handoff_item import HandoffItem, ItemStatusEnum, ItemTypeEnum
from app.repositories.fact_repo import HandoffFactRepository
from app.repositories.handoff_repo import HandoffRepository
from app.repositories.item_repo import HandoffItemRepository
from app.repositories.patient_repo import PatientRepository
from app.repositories.user_repo import UserRepository
from app.services.audit_service import AuditService
from app.services.readiness_service import ReadinessService
from app.times import utc_iso
from app.exceptions import (
    ResourceNotFound,
    InvalidStateTransition,
    OpenItems,
)


class HandoffService:
    """Service for managing handoff workflows."""

    # COMPLETED is terminal. An escalation is left only through PENDING_REVIEW,
    # so the receiver has to accept again.
    STATE_TRANSITIONS = {
        HandoffStatusEnum.DRAFT: [HandoffStatusEnum.PENDING_REVIEW, HandoffStatusEnum.ESCALATED],
        HandoffStatusEnum.PENDING_REVIEW: [HandoffStatusEnum.ACCEPTED, HandoffStatusEnum.ESCALATED],
        HandoffStatusEnum.ACCEPTED: [HandoffStatusEnum.COMPLETED, HandoffStatusEnum.ESCALATED],
        HandoffStatusEnum.COMPLETED: [],
        # back to DRAFT if it was never submitted or no longer passes the gate
        HandoffStatusEnum.ESCALATED: [HandoffStatusEnum.PENDING_REVIEW, HandoffStatusEnum.DRAFT],
    }

    def __init__(self, db: Session):
        self.db = db
        self.fact_repo = HandoffFactRepository(db)
        self.handoff_repo = HandoffRepository(db)
        self.item_repo = HandoffItemRepository(db)
        self.patient_repo = PatientRepository(db)
        self.user_repo = UserRepository(db)
        self.audit_service = AuditService(db)

    def require_handoff(self, handoff_id: str) -> Handoff:
        handoff = self.handoff_repo.get(handoff_id)
        if not handoff:
            raise ResourceNotFound("Handoff", handoff_id)
        return handoff

    def require_item(self, handoff_id: str, item_id: str) -> HandoffItem:
        item = self.item_repo.get(item_id)
        if not item or item.handoff_id != handoff_id:
            raise ResourceNotFound("HandoffItem", item_id)
        return item

    def create_handoff(
        self,
        patient_id: str,
        created_by: str,
        assigned_to: str,
        priority: str,
        diagnosis_summary: str,
        pending_tests: Optional[str] = None,
        medication_changes: Optional[str] = None,
        follow_up_deadline: Optional[datetime] = None,
        additional_notes: Optional[str] = None,
        illness_severity: Optional[str] = None,
        allergy_status: str = "UNKNOWN",
        facts: Sequence[Tuple[str, dict]] = (),
    ) -> Handoff:
        """Create a new handoff in DRAFT status."""
        
        # Validate patient exists
        patient = self.patient_repo.get(patient_id)
        if not patient:
            raise ResourceNotFound("Patient", patient_id)
        
        policy.require_valid_receiver(self.db, assigned_to, sender_id=created_by)
        
        # Validate creator exists
        creator = self.user_repo.get(created_by)
        if not creator:
            raise ResourceNotFound("User", created_by)

        handoff = Handoff(
            id=str(uuid.uuid4()),
            patient_id=patient_id,
            created_by=created_by,
            assigned_to=assigned_to,
            status=HandoffStatusEnum.DRAFT,
            priority=HandoffPriorityEnum(priority),
            diagnosis_summary=diagnosis_summary,
            pending_tests=pending_tests,
            medication_changes=medication_changes,
            follow_up_deadline=follow_up_deadline,
            additional_notes=additional_notes,
            is_ready=False,
            illness_severity=illness_severity,
            allergy_status=allergy_status,
        )

        handoff = self.handoff_repo.create(handoff)
        self.fact_repo.replace(handoff.id, facts)

        self.audit_service.log_action(
            user_id=created_by,
            entity_type="HANDOFF",
            entity_id=handoff.id,
            action="CREATE",
            new_values=handoff.to_dict(),
            reason=f"Created handoff for patient {patient_id}",
        )

        return handoff

    def update_handoff(
        self,
        handoff_id: str,
        user_id: str,
        expected_version: Optional[int] = None,
        facts: Optional[Sequence[Tuple[str, dict]]] = None,
        **changes,
    ) -> Handoff:
        """Update handoff (only allowed in DRAFT status). The route authorises the caller."""
        
        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)
        
        # Only allow updates in DRAFT status
        if handoff.status != HandoffStatusEnum.DRAFT:
            raise InvalidStateTransition(handoff.status.value, "UPDATE")

        if "assigned_to" in changes:
            policy.require_valid_receiver(self.db, changes["assigned_to"], handoff.created_by)

        old_values = handoff.to_dict()
        old_receiver = handoff.assigned_to
        
        # Update allowed fields
        allowed_fields = {
            "diagnosis_summary", "pending_tests", "medication_changes",
            "follow_up_deadline", "additional_notes", "priority", "assigned_to",
            "illness_severity", "allergy_status",
        }
        
        for field, value in changes.items():
            if field in allowed_fields:
                setattr(handoff, field, value)
        
        touch(handoff)
        if facts is not None:
            self.fact_repo.replace(handoff.id, facts)  # flushes the handoff too: one version bump
        handoff = self.handoff_repo.create(handoff)

        self.audit_service.log_action(
            user_id=user_id,
            entity_type="HANDOFF",
            entity_id=handoff.id,
            action="UPDATE",
            old_values=old_values,
            new_values=handoff.to_dict(),
            reason="Updated handoff details",
        )

        if handoff.assigned_to != old_receiver:
            self._move_items(handoff, old_receiver, user_id)

        return handoff

    def _move_items(self, handoff: Handoff, old_receiver: str, user_id: str) -> None:
        """A replaced receiver's tasks go to the new one.

        A task gives its owner access to the patient, so leaving them behind
        would leave a wrongly named receiver with access nobody can take back.
        """
        for item in self.item_repo.find_by_handoff(handoff.id):
            if item.assigned_to != old_receiver:
                continue
            item.assigned_to = handoff.assigned_to
            touch(item)
            self.db.flush()
            self.audit_service.log_action(
                user_id=user_id,
                entity_type="HANDOFF_ITEM",
                entity_id=item.id,
                action="REASSIGN",
                old_values={"assigned_to": old_receiver},
                new_values={"assigned_to": handoff.assigned_to},
                reason="The handoff's receiver was replaced",
            )

    def require_transition(self, handoff: Handoff, new_status: HandoffStatusEnum) -> None:
        if new_status not in self.STATE_TRANSITIONS[handoff.status]:
            raise InvalidStateTransition(handoff.status.value, new_status.value)

    def transition_status(
        self,
        handoff_id: str,
        new_status: str,
        user_id: Optional[str],
        reason: Optional[str] = None,
        expected_version: Optional[int] = None,
        audit_action: str = "UPDATE",
    ) -> Handoff:
        """The only place a handoff changes status."""

        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)

        # Convert string to enum if needed
        if isinstance(new_status, str):
            try:
                new_status_enum = HandoffStatusEnum[new_status.upper()]
            except KeyError:
                raise InvalidStateTransition(handoff.status.value, new_status)
        else:
            new_status_enum = new_status

        self.require_transition(handoff, new_status_enum)

        if new_status_enum == HandoffStatusEnum.COMPLETED:
            open_ids = [
                item.id
                for item in self.item_repo.find_by_handoff(handoff_id)
                if item.status != ItemStatusEnum.COMPLETED
            ]
            if open_ids:
                raise OpenItems(open_ids)

        old_status = handoff.status.value
        handoff.status = new_status_enum

        # Set timestamp for accepted/completed
        if new_status_enum == HandoffStatusEnum.ACCEPTED:
            handoff.accepted_at = datetime.utcnow()
        elif new_status_enum == HandoffStatusEnum.COMPLETED:
            handoff.completed_at = datetime.utcnow()
        elif new_status_enum in (HandoffStatusEnum.PENDING_REVIEW, HandoffStatusEnum.DRAFT):
            # back for review or rework, so no longer accepted; the audit trail keeps the history
            handoff.accepted_at = None
        if new_status_enum == HandoffStatusEnum.DRAFT:
            # it has to be submitted again
            handoff.is_ready = False
            handoff.last_readiness_check_at = None
            handoff.readiness_check_result = None

        touch(handoff)
        handoff = self.handoff_repo.create(handoff)

        self.audit_service.log_action(
            user_id=user_id,
            entity_type="HANDOFF",
            entity_id=handoff.id,
            action=audit_action,
            old_values={"status": old_status},
            new_values={"status": new_status_enum.value},
            reason=reason or f"Transitioned from {old_status} to {new_status_enum.value}",
        )

        return handoff

    def submit_handoff(
        self, handoff_id: str, user_id: str, expected_version: Optional[int] = None
    ) -> Handoff:
        """DRAFT to PENDING_REVIEW, through the readiness gate."""
        return self._move_through_gate(
            handoff_id, HandoffStatusEnum.DRAFT, HandoffStatusEnum.PENDING_REVIEW,
            user_id, "Submitted for review", expected_version,
        )

    def accept_handoff(
        self, handoff_id: str, user_id: str, expected_version: Optional[int] = None
    ) -> Handoff:
        """PENDING_REVIEW to ACCEPTED, through the readiness gate again."""
        return self._move_through_gate(
            handoff_id, HandoffStatusEnum.PENDING_REVIEW, HandoffStatusEnum.ACCEPTED,
            user_id, "Accepted after readiness check", expected_version,
        )

    def _move_through_gate(
        self, handoff_id, source, target, user_id, reason, expected_version
    ) -> Handoff:
        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)
        # the source matters: ESCALATED can also reach PENDING_REVIEW, but only by resolving
        if handoff.status != source:
            raise InvalidStateTransition(handoff.status.value, target.value)

        result = ReadinessService(self.db).assert_ready(handoff)
        handoff.is_ready = True
        handoff.last_readiness_check_at = datetime.utcnow()
        handoff.readiness_check_result = result

        return self.transition_status(handoff_id, target, user_id, reason=reason)

    def _require_open(self, handoff: Handoff) -> None:
        """A completed handoff is a closed record."""
        if handoff.status == HandoffStatusEnum.COMPLETED:
            raise InvalidStateTransition(handoff.status.value, "ITEM_CHANGE")

    def add_item(
        self,
        handoff_id: str,
        title: str,
        item_type: str,
        assigned_to: str,
        user_id: str,
        description: Optional[str] = None,
        due_date: Optional[datetime] = None,
        expected_version: Optional[int] = None,
    ) -> HandoffItem:
        """Add a task item to a handoff."""
        
        handoff = self.handoff_repo.get(handoff_id)
        if not handoff:
            raise ResourceNotFound("Handoff", handoff_id)
        check_version(handoff, expected_version)
        self._require_open(handoff)
        
        policy.require_valid_assignee(self.db, assigned_to)

        item = HandoffItem(
            id=str(uuid.uuid4()),
            handoff_id=handoff_id,
            title=title,
            description=description,
            item_type=ItemTypeEnum(item_type),
            assigned_to=assigned_to,
            due_date=due_date,
            status=ItemStatusEnum.OPEN,
        )

        item = self.item_repo.create(item)
        self._bump_parent(handoff)

        self.audit_service.log_action(
            user_id=user_id,
            entity_type="HANDOFF_ITEM",
            entity_id=item.id,
            action="CREATE",
            new_values=item.to_dict(),
            reason=f"Added task item to handoff {handoff_id}",
        )

        return item

    def update_item_status(
        self,
        item_id: str,
        new_status: Optional[str],
        user_id: str,
        reason: Optional[str] = None,
        expected_version: Optional[int] = None,
        description: Optional[str] = None,
        due_date: Optional[datetime] = None,
    ) -> HandoffItem:
        """Move an item between OPEN, IN_PROGRESS and COMPLETED, in any direction,
        and correct its description or due date. None means "keep".

        A finished item can be reopened (a tick made by mistake) for as long as
        the handoff itself is not completed.
        """
        
        item = self.item_repo.get(item_id)
        if not item:
            raise ResourceNotFound("HandoffItem", item_id)
        check_version(item, expected_version)
        handoff = self.handoff_repo.get(item.handoff_id)
        self._require_open(handoff)
        
        old_values = {"status": item.status.value}
        new_values = {}

        if new_status is not None:
            try:
                status_enum = ItemStatusEnum[new_status.upper()]
            except KeyError:
                raise InvalidStateTransition(item.status.value, new_status)
            item.status = status_enum
            new_values["status"] = status_enum.value

            if status_enum != ItemStatusEnum.COMPLETED:
                item.completed_at = None
            elif item.completed_at is None:
                item.completed_at = datetime.utcnow()

        if description is not None:
            old_values["description"] = item.description
            item.description = new_values["description"] = description
        if due_date is not None:
            old_values["due_date"] = utc_iso(item.due_date)
            item.due_date = due_date
            new_values["due_date"] = utc_iso(due_date)

        touch(item)
        item = self.item_repo.create(item)
        self._bump_parent(handoff)

        self.audit_service.log_action(
            user_id=user_id,
            entity_type="HANDOFF_ITEM",
            entity_id=item.id,
            action="UPDATE",
            old_values=old_values,
            new_values=new_values,
            reason=reason or f"Updated task: {', '.join(new_values)}",
        )

        return item

    def _bump_parent(self, handoff: Handoff) -> None:
        """A change to an item is a change to its handoff.

        Without this, "complete the handoff" and "add an item" would write
        different rows and could both succeed.

        Once submitted, is_ready says whether the handoff still passes the gate.
        """
        if handoff.status != HandoffStatusEnum.DRAFT:
            result = ReadinessService(self.db).validate_handoff(handoff)
            handoff.is_ready = result["is_ready"]
        touch(handoff)
        self.db.flush()
