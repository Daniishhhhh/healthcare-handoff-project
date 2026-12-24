"""Handoff and task workflows.

Status, owners and content_version are changed by CustodyService only; this module
prepares the events and writes the other columns. Services flush, routes commit.
"""

from datetime import datetime
from typing import Iterable, List, Optional, Sequence, Tuple
from sqlalchemy.orm import Session
import uuid

from app import policy
from app.db.versioning import check_version, touch
from app.domain import custody, gate
from app.exceptions import Forbidden, InvalidStateTransition, ResourceNotFound
from app.models.handoff import Handoff, HandoffStatusEnum, HandoffPriorityEnum
from app.models.handoff_item import HandoffItem, ItemStatusEnum, ItemTypeEnum
from app.repositories.fact_repo import HandoffFactRepository
from app.repositories.handoff_repo import HandoffRepository
from app.repositories.item_repo import HandoffItemRepository
from app.repositories.patient_repo import PatientRepository
from app.repositories.user_repo import UserRepository
from app.services.audit_service import AuditService
from app.services.custody_service import CustodyService
from app.services.views import handoff_view
from app.times import utc_iso

# columns that are clinical content; changing one bumps content_version
CONTENT_FIELDS = (
    "diagnosis_summary", "pending_tests", "medication_changes", "follow_up_deadline",
    "additional_notes", "illness_severity", "allergy_status",
)


def finding_dict(finding) -> dict:
    return {name: getattr(finding, name) for name in ("code", "level", "field", "message", "fix")}


def _trim(value):
    """For comparing: rows stored before texts were trimmed may have spaces around them."""
    return (value.strip() or None) if isinstance(value, str) else value


def _facts(facts: Sequence[Tuple[str, dict]]) -> List[dict]:
    return [{"kind": kind, "payload": payload} for kind, payload in facts]


class HandoffService:
    """Service for managing handoff workflows."""

    def __init__(self, db: Session):
        self.db = db
        self.fact_repo = HandoffFactRepository(db)
        self.handoff_repo = HandoffRepository(db)
        self.item_repo = HandoffItemRepository(db)
        self.patient_repo = PatientRepository(db)
        self.user_repo = UserRepository(db)
        self.audit_service = AuditService(db)
        self.custody = CustodyService(db)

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
        # Our write holds the lock now: a deactivation committed before it is visible, and
        # one that comes after it will see this handoff.
        policy.require_still_active(self.db, sender_id=created_by, receiver_id=assigned_to)
        self.fact_repo.replace(handoff.id, facts)

        self.audit_service.log_action(
            user_id=created_by,
            entity_type="HANDOFF",
            entity_id=handoff.id,
            action="CREATE",
            new_values={**handoff.to_dict(), "facts": _facts(facts)},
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
        """Update a draft. The route authorises the caller."""

        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)
        if handoff.status != HandoffStatusEnum.DRAFT:
            raise InvalidStateTransition(handoff.status.value, "UPDATE")

        receiver = changes.pop("assigned_to", None)
        if receiver is not None:
            policy.require_valid_receiver(self.db, receiver, handoff.created_by)

        old_values = handoff.to_dict()
        stored = [(f.kind.value, f.payload) for f in self.fact_repo.find_by_handoff(handoff.id)]
        facts_changed = facts is not None and [(k, p) for k, p in facts] != stored
        content_changed = facts_changed
        for field, value in changes.items():
            if field not in CONTENT_FIELDS and field != "priority":
                continue
            if field in CONTENT_FIELDS and _trim(getattr(handoff, field)) != _trim(value):
                content_changed = True
            setattr(handoff, field, value)

        events = []
        new_values = handoff.to_dict()
        if receiver is not None and receiver != handoff.assigned_to:
            events.append(custody.ChangeReceiver(user_id, receiver))
            new_values["assigned_to"] = receiver
        if facts_changed:  # the record of a changed allergy or dose says what it was
            old_values["facts"], new_values["facts"] = _facts(stored), _facts(facts)
        if content_changed:
            events.append(custody.EditContent(user_id))

        if events:
            self.custody.run(handoff, events, old_values=old_values, new_values=new_values,
                             reason="Updated handoff details")
        else:
            touch(handoff)
            self.db.flush()
            self.audit_service.log_action(
                user_id, "HANDOFF", handoff.id, "UPDATE", old_values=old_values,
                new_values=new_values, reason="Updated handoff details")
        if facts_changed:
            self.fact_repo.replace(handoff.id, facts)
        return handoff

    # ---------------------------------------------------------------- status

    def findings(self, handoff: Handoff) -> Tuple[List[dict], List[dict]]:
        """(blocks, warnings) of the readiness gate, on the rows as they are."""
        found = gate.evaluate(handoff_view(self.db, handoff), datetime.utcnow())
        return ([finding_dict(f) for f in found if f.level == "BLOCK"],
                [finding_dict(f) for f in found if f.level == "WARN"])

    def submit_handoff(
        self,
        handoff_id: str,
        user_id: str,
        expected_version: Optional[int] = None,
        acknowledgements: Iterable[Tuple[str, str, str]] = (),
    ) -> Handoff:
        """DRAFT to PENDING_REVIEW. `acknowledgements` are (code, field, reason)."""
        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)
        blocks, warnings = self.findings(handoff)
        reasons = {(code, field): reason for code, field, reason in acknowledgements}
        missing = [w for w in warnings if (w["code"], w["field"]) not in reasons]

        now = datetime.utcnow()
        handoff.acknowledged_warnings = [
            {"code": w["code"], "field": w["field"], "reason": reasons[(w["code"], w["field"])],
             "user_id": user_id, "at": utc_iso(now)}
            for w in warnings if (w["code"], w["field"]) in reasons]
        handoff.is_ready = True
        handoff.last_readiness_check_at = now
        handoff.readiness_check_result = {"blocks": blocks, "warnings": warnings}
        self.custody.run(
            handoff, [custody.Submit(user_id, tuple(blocks), tuple(missing))],
            new_values={"acknowledged_warnings": handoff.acknowledged_warnings},
            reason="Submitted for review")
        return handoff

    def accept_handoff(
        self,
        handoff_id: str,
        user_id: str,
        expected_version: Optional[int] = None,
        override: bool = False,
        reason: Optional[str] = None,
    ) -> Handoff:
        """The receiver takes over, after a passed check or with an audited override."""
        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)

        def record_override(effects):
            if not override:
                return  # an earlier override stays on record for the sender to see
            audit = next(e for e in effects if getattr(e, "action", None) == "ACCEPT_OVERRIDE")
            handoff.override = {"reason": reason, "at": utc_iso(datetime.utcnow()),
                                "skipped": audit.new["skipped"]}

        self.custody.run(
            handoff, [custody.Accept(user_id, override, reason if override else None)],
            finish=record_override)
        return handoff

    def return_handoff(self, handoff_id: str, user_id: str, reason: str,
                       expected_version: Optional[int] = None) -> Handoff:
        """PENDING_REVIEW back to DRAFT; it has to be submitted again."""
        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)
        def forget_the_submission(_effects):
            handoff.is_ready = False
            handoff.last_readiness_check_at = None
            handoff.readiness_check_result = None
            handoff.acknowledged_warnings = []

        self.custody.run(handoff, [custody.Return(user_id, reason)], reason=reason,
                         finish=forget_the_submission)
        return handoff

    def resolve_escalation(self, handoff_id: str, user_id: str, action_taken: str,
                           expected_version: Optional[int] = None) -> Handoff:
        """ESCALATED back to PENDING_REVIEW, so the receiver must accept again."""
        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)
        self.custody.run(handoff, [custody.Resolve(user_id, action_taken)])
        return handoff

    def complete_handoff(self, handoff_id: str, user_id: str,
                         expected_version: Optional[int] = None) -> Handoff:
        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)
        self.custody.run(handoff, [custody.Complete(user_id)], reason="Handoff completed")
        return handoff

    def reassign_handoff(self, handoff_id: str, user_id: str, to: str, reason: str,
                         expected_version: Optional[int] = None) -> Handoff:
        """An admin moves responsibility and that person's open tasks."""
        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)
        policy.require_valid_assignee(self.db, to)
        self.custody.run(handoff, [custody.ReassignHandoff(user_id, to, reason)])
        return handoff

    # ---------------------------------------------------------------- tasks

    def _ready_again(self, handoff: Handoff, new_item: Optional[HandoffItem] = None):
        """Once submitted, is_ready says whether the handoff still passes the gate."""
        def finish(_effects):
            if new_item is not None:
                # the gate reads with queries and autoflush is off. Only the new row: a
                # full flush here would bump the handoff's version twice.
                self.db.flush([new_item])
            if handoff.status != HandoffStatusEnum.DRAFT:
                handoff.is_ready = not self.findings(handoff)[0]
        return finish

    def add_item(
        self,
        handoff_id: str,
        title: str,
        item_type: str,
        user_id: str,
        description: Optional[str] = None,
        due_date: Optional[datetime] = None,
        expected_version: Optional[int] = None,
    ) -> HandoffItem:
        """The creator owns a new task; in a draft it is proposed to the receiver.

        Only the sender or an admin writes a draft: a wrongly named receiver must not be
        able to make themselves a task owner and keep access after being replaced.
        """
        handoff = self.require_handoff(handoff_id)
        check_version(handoff, expected_version)
        if handoff.status == HandoffStatusEnum.DRAFT and user_id == handoff.assigned_to:
            raise Forbidden("Only the sender can add tasks to a draft")
        item = HandoffItem(
            id=str(uuid.uuid4()),
            handoff_id=handoff_id,
            title=title,
            description=description,
            item_type=ItemTypeEnum(item_type),
            due_date=due_date,
            status=ItemStatusEnum.OPEN,
        )
        self.custody.run(handoff, [custody.AddTask(user_id, item.id)], new_item=item,
                         finish=self._ready_again(handoff, item))
        return item

    def update_item(
        self,
        handoff_id: str,
        item_id: str,
        user_id: str,
        status: Optional[str] = None,
        expected_version: Optional[int] = None,
        **content,
    ) -> HandoffItem:
        """Work status (owner or admin) and, in a draft, the text of a task (sender).

        `content` holds title, description, item_type and due_date; None means "keep".
        """
        handoff = self.require_handoff(handoff_id)
        item = self.require_item(handoff_id, item_id)
        check_version(item, expected_version)

        events, old, new = [], {}, {}
        content = {k: v for k, v in content.items() if v is not None}
        if content:
            if handoff.status != HandoffStatusEnum.DRAFT:
                raise InvalidStateTransition(handoff.status.value, "UPDATE")
            if user_id != handoff.created_by:  # also when nothing would change
                raise Forbidden("Only the sender can edit a handoff")
            # what is sent as it already is changes nothing: it is no new content
            content = {k: v for k, v in content.items()
                       if (getattr(item, k).value if k == "item_type" else _trim(getattr(item, k))) != _trim(v)}
        if content:
            events.append(custody.EditContent(user_id))
            for field, value in content.items():
                current = getattr(item, field)
                if field == "item_type":
                    current, value = current.value, ItemTypeEnum(value).value
                old[field], new[field] = current, value
                if field == "due_date":
                    old[field], new[field] = utc_iso(current), utc_iso(value)
                setattr(item, field, ItemTypeEnum(value) if field == "item_type" else value)
            touch(item)
        if status is not None:
            events.append(custody.SetTaskStatus(user_id, item_id, status))
        if not events:  # everything sent is already so: no new version, nothing to record
            return item

        self.custody.run(handoff, events, finish=self._ready_again(handoff))
        if content:
            self.audit_service.log_action(
                user_id, "HANDOFF_ITEM", item.id, "UPDATE", old_values=old, new_values=new,
                reason="Task corrected in draft")
        return item

    def _task_event(self, handoff_id: str, item_id: str, event,
                    expected_version: Optional[int]) -> HandoffItem:
        handoff = self.require_handoff(handoff_id)
        item = self.require_item(handoff_id, item_id)
        check_version(item, expected_version)
        self.custody.run(handoff, [event], finish=self._ready_again(handoff))
        return item

    def decide(self, handoff_id, item_id, user_id, decision, note=None, expected_version=None):
        return self._task_event(
            handoff_id, item_id, custody.Decide(user_id, item_id, decision, note),
            expected_version)

    def reply(self, handoff_id, item_id, user_id, note, expected_version=None):
        return self._task_event(
            handoff_id, item_id, custody.Reply(user_id, item_id, note), expected_version)

    def propose(self, handoff_id, item_id, user_id, expected_version=None):
        return self._task_event(
            handoff_id, item_id, custody.Propose(user_id, item_id), expected_version)

    def reassign_item(self, handoff_id, item_id, user_id, to, reason, expected_version=None):
        policy.require_valid_assignee(self.db, to)
        return self._task_event(
            handoff_id, item_id, custody.ReassignTask(user_id, item_id, to, reason),
            expected_version)
