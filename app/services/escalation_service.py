"""Escalation service for handling handoff escalations."""

import logging
from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
import uuid

from app.db.unit_of_work import unit_of_work
from app.db.versioning import check_version, touch
from app.models.handoff import Handoff, HandoffStatusEnum
from app.models.handoff_item import ItemStatusEnum
from app.models.escalation_event import EscalationEvent
from app.repositories.handoff_repo import HandoffRepository
from app.repositories.item_repo import HandoffItemRepository
from app.repositories.escalation_repo import EscalationEventRepository
from app.services.handoff_service import HandoffService
from app.services.readiness_service import ReadinessService
from app.exceptions import InvalidStateTransition, ResourceNotFound, VersionConflict

logger = logging.getLogger(__name__)

# Same statuses as HandoffRepository.find_active_handoffs
ACTIVE_STATUSES = (HandoffStatusEnum.ACCEPTED, HandoffStatusEnum.PENDING_REVIEW)


class EscalationService:
    """Service for handling handoff escalations."""

    def __init__(self, db: Session):
        self.db = db
        self.handoff_repo = HandoffRepository(db)
        self.item_repo = HandoffItemRepository(db)
        self.escalation_repo = EscalationEventRepository(db)
        self.handoffs = HandoffService(db)

    def escalate_handoff(
        self,
        handoff_id: str,
        triggered_by: str,
        reason: str,
        user_id: str,
        action_taken: str = None, # type: ignore
        expected_version: Optional[int] = None,
    ) -> EscalationEvent:
        """
        Escalate a handoff to ESCALATED status.
        
        Args:
            handoff_id: ID of handoff to escalate
            triggered_by: "MANUAL" or "AUTO" (from background job)
            reason: Human-readable reason for escalation
            user_id: User performing the escalation
            action_taken: Optional action description
        """
        
        handoff = self.handoff_repo.get(handoff_id)
        if not handoff:
            raise ResourceNotFound("Handoff", handoff_id)
        check_version(handoff, expected_version)
        # A repeat escalation is allowed; it records an event and changes no status
        repeat = handoff.status == HandoffStatusEnum.ESCALATED
        if not repeat:
            self.handoffs.require_transition(handoff, HandoffStatusEnum.ESCALATED)

        # Record escalation event
        event = EscalationEvent(
            id=str(uuid.uuid4()),
            handoff_id=handoff_id,
            triggered_by=triggered_by,
            reason=reason,
            action_taken=action_taken,
        )
        event = self.escalation_repo.create(event)

        if repeat:
            # still a write to the handoff
            touch(handoff)
            self.db.flush()
            self.handoffs.audit_service.log_action(
                user_id=user_id,
                entity_type="HANDOFF",
                entity_id=handoff_id,
                action="ESCALATE",
                new_values={"escalation_event_id": event.id},
                reason=reason,
            )
        else:
            self.handoffs.transition_status(
                handoff_id,
                HandoffStatusEnum.ESCALATED,
                user_id,
                reason=reason,
                audit_action="ESCALATE",
            )

        return event

    def check_and_escalate_overdue(self) -> List[EscalationEvent]:
        """
        Background job: Check for overdue items in ACCEPTED handoffs.
        Escalate any handoff with items past their due date.

        Not called from a request, so it commits itself, one handoff at a time.
        
        Returns: List of escalation events created
        """
        
        active_handoffs = self.handoff_repo.find_active_handoffs()
        overdue_items = self.item_repo.find_overdue()
        
        escalated_events = []
        escalated_handoff_ids = set()

        for item in overdue_items:
            handoff = next(
                (h for h in active_handoffs if h.id == item.handoff_id),
                None
            )
            
            if not handoff:
                continue
            
            # Avoid escalating same handoff multiple times in one job run
            if handoff.id in escalated_handoff_ids:
                continue

            try:
                with unit_of_work(self.db, Handoff, handoff.id):
                    # Earlier commits expired the loaded rows, so this reads the
                    # status as it is now, not as it was when the job started.
                    if handoff.status not in ACTIVE_STATUSES:
                        continue
                    # the task may have been finished or moved since it was listed
                    self.db.refresh(item)
                    if (
                        item.status == ItemStatusEnum.COMPLETED
                        or item.due_date is None
                        or item.due_date >= datetime.utcnow()
                    ):
                        continue
                    event = self.escalate_handoff(
                        handoff_id=handoff.id,
                        triggered_by="AUTO",
                        # the column holds 255 characters
                        reason=f"Item '{item.title}' overdue since {item.due_date}"[:255],
                        user_id=None,  # System action
                        action_taken="Auto-escalated by background job",
                    )
            except (VersionConflict, InvalidStateTransition):
                logger.warning("Handoff %s changed during the overdue job; left for the next run", handoff.id)
                continue

            escalated_events.append(event)
            escalated_handoff_ids.add(handoff.id)

        return escalated_events

    def get_escalation_history(self, handoff_id: str) -> List[EscalationEvent]:
        """Get all escalation events for a handoff."""
        
        handoff = self.handoff_repo.get(handoff_id)
        if not handoff:
            raise ResourceNotFound("Handoff", handoff_id)
        
        return self.escalation_repo.find_by_handoff(handoff_id)

    def get_recent_escalations(self, limit: int = 50) -> List[EscalationEvent]:
        """Get recent escalation events."""
        return self.escalation_repo.find_recent(limit)

    def resolve_escalation(
        self,
        handoff_id: str,
        user_id: str,
        action_taken: str,
        expected_version: Optional[int] = None,
    ) -> Handoff:
        """ESCALATED back to PENDING_REVIEW, so the receiver must accept again.

        A handoff the sender never submitted, or one that no longer passes the
        gate, goes back to DRAFT: only submit takes it to review from there, and
        the sender can correct it.
        """

        handoff = self.handoffs.require_handoff(handoff_id)
        check_version(handoff, expected_version)
        # DRAFT can also reach PENDING_REVIEW, but only by submitting
        if handoff.status != HandoffStatusEnum.ESCALATED:
            raise InvalidStateTransition(
                handoff.status.value, HandoffStatusEnum.PENDING_REVIEW.value
            )

        target = HandoffStatusEnum.DRAFT
        # set only by submit and accept, and cleared on the way back to DRAFT
        if handoff.last_readiness_check_at is not None:
            result = ReadinessService(self.db).validate_handoff(handoff)
            if result["is_ready"]:
                target = HandoffStatusEnum.PENDING_REVIEW
                handoff.is_ready = True
                handoff.readiness_check_result = result

        return self.handoffs.transition_status(
            handoff_id,
            target,
            user_id,
            reason=f"Escalation resolved. Action: {action_taken}",
        )
