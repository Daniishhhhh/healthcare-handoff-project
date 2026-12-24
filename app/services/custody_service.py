"""The only code that changes who holds a handoff or a task, and in which status.

Rows are loaded into app.domain.custody.State, the pure rules decide, and the new state
and one audit record per effect are written back. Everything flushes and nothing commits:
the caller commits once.

Every run that changes something also writes the handoff row, whose version column is a
compare-and-swap: two requests that read the same handoff cannot both succeed. The users
involved are locked on a server database; SQLite has no row locks, so people who gain work
are looked at again after our write holds its lock.
"""

from dataclasses import replace
from datetime import datetime
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence

from sqlalchemy.orm import Session

from app.db.versioning import touch
from app.domain import custody
from app.exceptions import (
    CheckAttemptsUsed, CheckRequired, Forbidden, HandoffNotReady, InvalidStateTransition,
    OpenItems, OwnsOpenWork, ResourceNotFound, Unauthorized, UndecidedTasks, ValidationError, VersionConflict,
    WarningsNotAcknowledged,
)
from app.models.handoff import Handoff, HandoffStatusEnum
from app.models.handoff_item import (
    DecisionEnum, HandoffItem, ItemStatusEnum, TransferStateEnum,
)
from app.models.user import RoleEnum, User
from app.repositories.item_repo import HandoffItemRepository
from app.services.audit_service import AuditService
from app.services.check_service import CheckService


def refusal(rejected: custody.Rejected) -> Exception:
    """The API error of a refused event."""
    code, details = rejected.code, rejected.details
    if code == "UNAUTHORIZED":  # the actor was switched off after signing in
        return Unauthorized(rejected.message)
    if code == "INSUFFICIENT_PERMISSIONS":
        return Forbidden(rejected.message)
    if code == "INVALID_STATE_TRANSITION":
        return InvalidStateTransition(details.get("status"), details.get("action"))
    if code == "VALIDATION_ERROR":
        return ValidationError(rejected.message, dict(details))
    if code == "HANDOFF_NOT_READY":
        return HandoffNotReady(blocks=details["blocks"])
    if code == "WARNINGS_NOT_ACKNOWLEDGED":
        return WarningsNotAcknowledged(details["warnings"])
    if code == "CHECK_REQUIRED":
        return CheckRequired()
    if code == "UNDECIDED_TASKS":
        return UndecidedTasks(details["item_ids"])
    if code == "OPEN_ITEMS":
        return OpenItems(details["item_ids"])
    if code == "CHECK_ATTEMPTS_USED":
        return CheckAttemptsUsed(details.get("failed_attempts"))
    if code == "HANDOFFITEM_NOT_FOUND":
        return ResourceNotFound("HandoffItem", details.get("item_id"))
    raise rejected


def _task(item: HandoffItem) -> custody.Task:
    return custody.Task(
        id=item.id,
        owner=item.owner_id,
        proposed_to=item.proposed_to,
        transfer_state=item.transfer_state.value if item.transfer_state else custody.NOT_OFFERED,
        pending_decision=item.pending_decision.value if item.pending_decision else None,
        done=item.status == ItemStatusEnum.COMPLETED,
    )


class CustodyService:
    def __init__(self, db: Session):
        self.db = db
        self.items = HandoffItemRepository(db)
        self.audit = AuditService(db)

    # ---------------------------------------------------------------- reading

    def _users(self, ids: Iterable[str]):
        """(active, admins) among ids, read from the database now and locked where possible."""
        rows = (self.db.query(User.id, User.is_active, User.role)
                .filter(User.id.in_(sorted({i for i in ids if i})))
                .order_by(User.id).with_for_update().all())
        return (frozenset(r.id for r in rows if r.is_active),
                frozenset(r.id for r in rows if r.role == RoleEnum.ADMIN))

    def _check(self, handoff: Handoff) -> Optional[custody.Check]:
        checks = CheckService(self.db)
        receiver = handoff.assigned_to
        if checks.open_check_id(handoff.id, receiver) is not None:
            status = custody.CHECK_OPEN
        elif checks.has_passed(handoff, receiver):
            status = custody.CHECK_PASSED
        else:
            return None
        return custody.Check(status, receiver, handoff.content_version)

    def load(self, handoff: Handoff, items: Sequence[HandoffItem],
             people: Iterable[str] = ()) -> custody.State:
        ids = {handoff.created_by, handoff.assigned_to, handoff.responsible_id, *people}
        for item in items:
            ids.update((item.owner_id, item.proposed_to))
        active, admins = self._users(ids)
        return custody.State(
            status=handoff.status.value,
            sender=handoff.created_by,
            receiver=handoff.assigned_to,
            responsible=handoff.responsible_id,
            active=active,
            admins=admins,
            content_version=handoff.content_version,
            check=self._check(handoff),
            tasks=tuple(_task(i) for i in items if i.owner_id is not None),
        )

    # ---------------------------------------------------------------- writing

    def run(
        self,
        handoff: Handoff,
        events: Sequence[Any],
        *,
        new_item: Optional[HandoffItem] = None,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        reason: Optional[str] = None,
        finish: Optional[Callable[[custody.Effects], None]] = None,
    ) -> List[custody.Effects]:
        """Apply the events one after the other and write the result once.

        `new_item` is the unsaved task of an AddTask event. `old_values`, `new_values` and
        `reason` are added to the audit records of the handoff's own effects. `finish` sets
        other columns before the one flush, so that a run bumps each version only once.
        """
        items = self.items.find_by_handoff(handoff.id)
        people = [getattr(e, name) for e in events for name in ("actor", "to")
                  if getattr(e, name, None) not in (None, custody.SYSTEM)]
        before = self.load(handoff, items, people)

        state, effects = before, []
        for event in events:
            try:
                state, produced = custody.apply(state, event)
            except custody.Rejected as rejected:
                raise refusal(rejected)
            effects.extend(produced)

        self._write_check(handoff, before, state, events, reason)
        changed = self._write(handoff, before, state, items, events, new_item)
        for note in effects:
            if isinstance(note, custody.TaskNote):
                item = changed.get(note.task_id) or self.items.get(note.task_id)
                setattr(item, note.column, note.text)
        if finish is not None:
            finish(effects)
        self.db.flush()  # compare-and-swap; on SQLite this takes the write lock
        self._still_allowed(before, events)
        self._still_active(before, state)
        if state.status != before.status and state.status in (custody.DRAFT, custody.ACCEPTED):
            # a check started since the read above is not in `before`, and none may stay
            self._end_checks(handoff, events, reason or "The handoff moved on")
        elif state.status != before.status and state.status == custody.ESCALATED:
            CheckService(self.db).void_for_escalation(handoff, events[-1].actor)
        self._write_effects(handoff, effects, changed, old_values, new_values, reason)
        self.db.flush()
        return effects

    def _write_check(self, handoff, before, state, events, reason) -> None:
        """Runs before the handoff changes: the check service matches on its content."""
        if before.check is None or state.check == before.check:
            return
        checks = CheckService(self.db)
        if state.check.status == custody.CHECK_CONSUMED:
            if not checks.consume_passed(handoff, state.receiver):
                raise CheckRequired()  # used or voided since it was read
        elif state.check.status in (custody.CHECK_VOID, custody.CHECK_FAILED):
            self._end_checks(handoff, events, reason or "The handoff changed")

    def _end_checks(self, handoff, events, reason: str) -> None:
        """A return voids what is live. An override ends an open check as a failed one."""
        overrider = next((e.actor for e in events
                          if isinstance(e, custody.Accept) and e.override), None)
        CheckService(self.db).end_live(handoff, reason, failed_by=overrider)

    def _write(self, handoff, before, state, items, events, new_item) -> Dict[str, HandoffItem]:
        now = datetime.utcnow()
        if state.status != before.status:
            handoff.status = HandoffStatusEnum(state.status)
            if state.status == custody.ACCEPTED:
                handoff.accepted_at = now
            elif state.status == custody.COMPLETED:
                handoff.completed_at = now
            elif state.status in (custody.DRAFT, custody.PENDING_REVIEW):
                handoff.accepted_at = None
        handoff.assigned_to = state.receiver
        handoff.responsible_id = state.responsible
        handoff.content_version = state.content_version
        touch(handoff)

        rows = {item.id: item for item in items}
        if new_item is not None:
            rows[new_item.id] = new_item
        old = {task.id: task for task in before.tasks}
        # the task an event is about is written even when nothing differs, so that its
        # version moves and a second request working from the old copy is refused
        named = {e.task_id for e in events if hasattr(e, "task_id")}
        statuses = {e.task_id: e.status for e in events if isinstance(e, custody.SetTaskStatus)}

        changed: Dict[str, HandoffItem] = {}
        for task in state.tasks:
            if old.get(task.id) == task and task.id not in named:
                continue
            item = rows[task.id]
            item.owner_id = task.owner
            item.proposed_to = task.proposed_to
            item.transfer_state = TransferStateEnum(task.transfer_state)
            item.pending_decision = (
                None if task.pending_decision is None else DecisionEnum(task.pending_decision))
            if task.id in statuses:
                item.status = ItemStatusEnum(statuses[task.id])
                if item.status != ItemStatusEnum.COMPLETED:
                    item.completed_at = None
                elif item.completed_at is None:
                    item.completed_at = now
            if item is new_item:
                self.db.add(item)
            else:
                touch(item)
            changed[item.id] = item
        return changed

    def _still_allowed(self, before: custody.State, events) -> None:
        """The people acting may have been switched off or demoted since they were read."""
        actors = {e.actor for e in events if getattr(e, "actor", None) != custody.SYSTEM}
        active, admins = self._users(actors)
        if actors & before.active - active:
            raise VersionConflict(None)
        if actors & before.admins - admins:
            raise Forbidden("This account is no longer an admin")

    def _still_active(self, before: custody.State, state: custody.State) -> None:
        def holders(s: custody.State):
            return ({(None, "responsible", s.responsible), (None, "receiver", s.receiver)}
                    # a finished task that is reopened is new work for its owner
                    | {(t.id, "owner", t.owner) for t in s.tasks if not t.done}
                    | {(t.id, "proposed", t.proposed_to) for t in s.tasks})

        gaining = {user for _, _, user in holders(state) - holders(before)
                   if user is not None and user in before.active}
        if state.status != before.status and state.status == custody.ACCEPTED:
            gaining.add(state.responsible)
        if gaining and not gaining <= self._users(gaining)[0]:
            raise VersionConflict(None)

    def _write_effects(self, handoff, effects, changed, old_values, new_values, reason) -> None:
        for effect in effects:
            if isinstance(effect, custody.OwnershipChange):
                new = {"owner_id": effect.to_owner, "why": effect.why}
                if effect.why == custody.CREATED:
                    new = {**changed[effect.task_id].to_dict(), **new}
                self.audit.log_action(
                    effect.by, "HANDOFF_ITEM", effect.task_id, effect.action,
                    old_values={"owner_id": effect.from_owner}, new_values=new,
                    reason=effect.reason)
            elif isinstance(effect, custody.Audit) and effect.entity in ("HANDOFF", "HANDOFF_ITEM"):
                own = effect.entity == "HANDOFF"
                self.audit.log_action(
                    None if effect.by == custody.SYSTEM else effect.by,
                    effect.entity,
                    effect.entity_id or handoff.id,
                    effect.action,
                    old_values={**((old_values if own else None) or {}), **effect.old},
                    new_values={**((new_values if own else None) or {}), **effect.new},
                    reason=effect.reason or (reason if own else None))
            # RECEIVER_CHECK records are written by the check service, USER by the user service

    # ---------------------------------------------------------------- people

    def require_no_open_work(self, user_id: str, actor_id: str,
                             hidden: Iterable[str] = ()) -> None:
        """Run after the user row is written as inactive, so no new work can slip in.

        Task ids of the handoffs in `hidden` are left out of the error.
        """
        owned = self.db.query(HandoffItem.handoff_id).filter(HandoffItem.owner_id == user_id)
        handoffs = self.db.query(Handoff).filter(
            (Handoff.responsible_id == user_id) | Handoff.id.in_(owned)
        ).order_by(Handoff.id).populate_existing().all()

        item_ids, responsible, hidden = [], [], set(hidden)
        for handoff in handoffs:
            items = self.items.find_by_handoff(handoff.id)
            state = self.load(handoff, items, (actor_id, user_id))
            # an admin deactivating themselves already reads as inactive here
            state = replace(state, active=state.active | {actor_id})
            try:
                custody.apply(state, custody.Deactivate(actor_id, user_id))
            except custody.Rejected as rejected:
                if rejected.code != "OWNS_OPEN_WORK":
                    raise refusal(rejected)
                if handoff.id not in hidden:
                    item_ids.extend(rejected.details["item_ids"])
                if rejected.details["responsible"] or handoff.id in hidden:
                    responsible.append(handoff.id)
        if item_ids or responsible:
            raise OwnsOpenWork(item_ids, responsible)
