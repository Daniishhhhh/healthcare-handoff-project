"""Readiness validation service for handoff acceptance."""

import re
from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from app.models.handoff import Handoff, HandoffPriorityEnum
from app.models.handoff_item import HandoffItem, ItemTypeEnum, ItemStatusEnum
from app.models.user import User
from app.repositories.handoff_repo import HandoffRepository
from app.repositories.item_repo import HandoffItemRepository
from app.exceptions import HandoffNotReady
from app.times import utc_iso


class ReadinessService:
    """Service for validating handoff readiness before acceptance."""

    # Vague language to reject, matched as whole words. "PRN" and "as needed"
    # are not here: they are ordinary prescribing instructions.
    VAGUE_PHRASES = (
        "check soon",
        "review later",
        "monitor closely",
        "asap",
        "when possible",
        "follow up soon",
        "check later",
        "see how it goes",
    )
    # words may be joined by spaces or any hyphen, and "asap" may be dotted
    VAGUE_PATTERNS = tuple(
        (
            phrase,
            re.compile(
                r"\b(?:a\.s\.a\.p|asap)\b"
                if phrase == "asap"
                else r"\b" + r"[\s\-\u2010\u2011]+".join(phrase.split()) + r"\b",
                re.IGNORECASE,
            ),
        )
        for phrase in VAGUE_PHRASES
    )

    def __init__(self, db: Session):
        self.db = db
        self.handoff_repo = HandoffRepository(db)
        self.item_repo = HandoffItemRepository(db)

    def validate_handoff(self, handoff: Handoff) -> Dict[str, Any]:
        """
        Validate handoff readiness against 7 rules.
        
        Returns:
            {
                "is_ready": bool,
                "failures": list of failure reasons,
                "warnings": list of warnings (non-blocking)
            }
        """
        
        failures = []
        warnings = []

        # Rule 1: diagnosis_summary provided and not empty
        if not handoff.diagnosis_summary or len(handoff.diagnosis_summary.strip()) == 0:
            failures.append("Diagnosis summary is required")
        elif len(handoff.diagnosis_summary) > 500:
            failures.append("Diagnosis summary must be ≤500 characters")

        # Rule 2: follow_up_deadline is in the future
        if not handoff.follow_up_deadline:
            failures.append("Follow-up deadline is required")
        elif handoff.follow_up_deadline <= datetime.utcnow():
            failures.append("Follow-up deadline must be in the future")

        # somebody has to be able to accept it
        if not self._active_users({handoff.assigned_to}):
            failures.append("The receiver's account is not active")

        # Get all items for this handoff
        items = self.item_repo.find_by_handoff(handoff.id)

        # An owner who cannot sign in is no owner. Finished tasks need none.
        unfinished = [i for i in items if i.status != ItemStatusEnum.COMPLETED]
        active = self._active_users({i.assigned_to for i in unfinished})
        ownerless = [i for i in unfinished if i.assigned_to not in active]

        # Rule 3: every unfinished FOLLOW_UP item has an active owner
        follow_ups = [i for i in ownerless if i.item_type == ItemTypeEnum.FOLLOW_UP]
        if follow_ups:
            failures.append(
                f"{len(follow_ups)} follow-up items are unassigned or assigned to an inactive user"
            )

        # Rule 4: All MEDICATION items must have rationale (description >20 chars)
        med_items = [i for i in items if i.item_type == ItemTypeEnum.MEDICATION]
        for med in med_items:
            if len((med.description or "").strip()) < 20:
                failures.append(f"Medication '{med.title}' requires rationale (≥20 characters)")

        # Rule 5: All LAB_TEST items must have due_date
        lab_items = [i for i in items if i.item_type == ItemTypeEnum.LAB_TEST]
        undated_labs = [i for i in lab_items if not i.due_date]
        if undated_labs:
            failures.append(f"{len(undated_labs)} lab test items are missing due dates")

        # Rule 6: on a CRITICAL handoff every unfinished item has an active owner
        if handoff.priority == HandoffPriorityEnum.CRITICAL and ownerless:
            failures.append(
                f"CRITICAL handoff: {len(ownerless)} items are unassigned "
                "or assigned to an inactive user"
            )

        # Rule 7: No vague language in diagnosis summary or item descriptions
        vague_found = self._check_vague_language(handoff, items)
        if vague_found:
            failures.extend(vague_found)

        # Warnings (non-blocking)
        if len(items) == 0:
            warnings.append("Handoff has no items")

        open_items = [i for i in items if i.status == ItemStatusEnum.OPEN]
        if open_items:
            warnings.append(f"{len(open_items)} items are still open")

        return {
            "is_ready": len(failures) == 0,
            "failures": failures,
            "warnings": warnings,
        }

    def _check_vague_language(self, handoff: Handoff, items: List[HandoffItem]) -> List[str]:
        """Check for vague language in diagnosis and items."""
        
        texts = [("Diagnosis", handoff.diagnosis_summary)]
        texts += [(f"Item '{item.title}'", item.description) for item in items]

        return [
            f"{where} contains vague language: '{phrase}'"
            for where, text in texts
            if text
            for phrase, pattern in self.VAGUE_PATTERNS
            if pattern.search(text)
        ]

    def _active_users(self, user_ids: set) -> set:
        if not user_ids:
            return set()
        rows = self.db.query(User.id).filter(User.id.in_(user_ids), User.is_active.is_(True))
        return {row.id for row in rows}

    def get_readiness_summary(self, handoff: Handoff) -> Dict[str, Any]:
        """Get human-readable readiness check summary."""
        
        result = self.validate_handoff(handoff)
        items = self.item_repo.find_by_handoff(handoff.id)

        return {
            "handoff_id": handoff.id,
            "patient_id": handoff.patient_id,
            "status": handoff.status.value,
            "is_ready": result["is_ready"],
            "total_items": len(items),
            "items_by_status": {
                "open": len([i for i in items if i.status == ItemStatusEnum.OPEN]),
                "in_progress": len([i for i in items if i.status == ItemStatusEnum.IN_PROGRESS]),
                "completed": len([i for i in items if i.status == ItemStatusEnum.COMPLETED]),
            },
            "failures": result["failures"],
            "warnings": result["warnings"],
            "checked_at": utc_iso(datetime.utcnow()),
        }

    def assert_ready(self, handoff: Handoff) -> Dict[str, Any]:
        """Return the passing result, or raise if the handoff is not ready."""
        
        result = self.validate_handoff(handoff)
        if not result["is_ready"]:
            raise HandoffNotReady(result["failures"])
        return result