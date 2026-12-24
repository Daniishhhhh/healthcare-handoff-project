"""Custody rules: who holds each task, who is responsible, and when a handoff may move.

One entry point: apply(state, event) -> (new_state, effects), or it raises Rejected.
The services, the tests and experiments/custody/explore_model.py all call this function.

How a service uses it
  1. Lock or compare-and-swap the handoff, then build a State from the rows.
     `active` and `admins` only need to be right for the people named in the state and
     in the event. The user rows they come from must be in the same lock or swap: accepting,
     deciding, reassigning and deactivating all touch the row of the user who gains work or
     is switched off. Otherwise "R accepts" and "admin deactivates R" write different rows,
     both commit, and an inactive R is responsible.
  2. Call apply. On Rejected, answer with its code, message and details.
  3. Copy new_state back to the rows. It holds the complete new value of every field.
  4. Write the effects: Audit and OwnershipChange are one audit row each, TaskNote is a
     text column. Never write a second audit row for an OwnershipChange.

Refusals are decided in a fixed order: the actor is active, the task exists, the actor is
allowed, the status fits, the input is valid, then the business rule.
"""

from dataclasses import dataclass, field, replace
from typing import Any, Callable, Dict, FrozenSet, Iterable, List, Mapping, Optional, Tuple, Union

from app.domain.text import visible_length

from app.domain.types import ACCEPTED, COMPLETED, DRAFT, ESCALATED, PENDING_REVIEW

# transfer_state of a task
NOT_OFFERED, PROPOSED, TAKEN, DECLINED, QUERIED = (
    "NONE", "PROPOSED", "ACCEPTED", "DECLINED", "QUERIED")
# decisions about a proposed task
ACCEPT, DECLINE, QUERY = "ACCEPT", "DECLINE", "QUERY"
DECISIONS = (ACCEPT, DECLINE, QUERY)
# receiver check status
CHECK_OPEN, CHECK_PASSED, CHECK_FAILED, CHECK_VOID, CHECK_CONSUMED = (
    "OPEN", "PASSED", "FAILED", "VOID", "CONSUMED")
# work status of a task; the state only keeps whether it is COMPLETED
WORK_STATUSES = ("OPEN", "IN_PROGRESS", "COMPLETED")
# why an owner changed
CREATED, TOOK, REASSIGNED = "CREATED", "TOOK", "REASSIGNED"

SYSTEM = "SYSTEM"  # the overdue job; it may escalate and nothing else
MIN_OVERRIDE_REASON = 10
MAX_FAILED_CHECKS = 3
# how often the receiver may give up a check on the same content without it counting
FREE_REOPENS = 2


# ---------------------------------------------------------------- state

@dataclass(frozen=True, slots=True)
class Task:
    id: str
    owner: str
    proposed_to: Optional[str] = None  # set only while PROPOSED or QUERIED
    transfer_state: str = NOT_OFFERED
    pending_decision: Optional[str] = None
    done: bool = False


@dataclass(frozen=True, slots=True)
class Check:
    """The latest receiver check of the handoff."""
    status: str
    receiver: str
    content_version: int


@dataclass(frozen=True, slots=True)
class State:
    status: str
    sender: str
    receiver: str
    responsible: str
    active: FrozenSet[str]
    admins: FrozenSet[str]
    content_version: int = 1
    check: Optional[Check] = None
    tasks: Tuple[Task, ...] = ()


def new_handoff(sender: str, receiver: str, active: Iterable[str],
                admins: Iterable[str] = ()) -> State:
    return State(DRAFT, sender, receiver, sender, frozenset(active), frozenset(admins))


# ---------------------------------------------------------------- events
# Every event names its actor. Text the rules must see (reasons, notes) is on the event.

@dataclass(frozen=True, slots=True)
class EditContent:
    """Any change to clinical content of a draft, including the text of its tasks."""
    actor: str


@dataclass(frozen=True, slots=True)
class ChangeReceiver:
    actor: str
    to: str


@dataclass(frozen=True, slots=True)
class AddTask:
    actor: str
    task_id: str


@dataclass(frozen=True, slots=True)
class Submit:
    """`blocks` and `unacknowledged` come from the readiness gate. Both are required so
    that a caller cannot forget to run it."""
    actor: str
    blocks: Tuple[Any, ...]
    unacknowledged: Tuple[Any, ...]


@dataclass(frozen=True, slots=True)
class Return:
    actor: str
    reason: str


@dataclass(frozen=True, slots=True)
class Escalate:
    actor: str
    reason: str


@dataclass(frozen=True, slots=True)
class Resolve:
    actor: str
    action_taken: str


@dataclass(frozen=True, slots=True)
class StartCheck:
    """`failed_attempts`: FAILED checks by this receiver on the current content."""
    actor: str
    failed_attempts: int


@dataclass(frozen=True, slots=True)
class FinishCheck:
    """The last question was answered; app/domain/receiver_check.py decided the result."""
    actor: str
    passed: bool


@dataclass(frozen=True, slots=True)
class ReopenCheck:
    """`missed`: a first answer in this check was already wrong. Giving up then is a failed
    check, or a receiver could guess, give up at each miss and never run out of checks.
    `earlier_reopens`: checks the receiver already gave up without it counting. After
    FREE_REOPENS it counts too, or they could restart until only known facts are asked."""
    actor: str
    missed: bool = False
    earlier_reopens: int = 0


@dataclass(frozen=True, slots=True)
class Accept:
    actor: str
    override: bool = False
    reason: Optional[str] = None


@dataclass(frozen=True, slots=True)
class Complete:
    actor: str


@dataclass(frozen=True, slots=True)
class Decide:
    actor: str
    task_id: str
    decision: str
    note: Optional[str] = None


@dataclass(frozen=True, slots=True)
class Reply:
    actor: str
    task_id: str
    note: str


@dataclass(frozen=True, slots=True)
class Propose:
    actor: str
    task_id: str


@dataclass(frozen=True, slots=True)
class SetTaskStatus:
    actor: str
    task_id: str
    status: str


@dataclass(frozen=True, slots=True)
class ReassignTask:
    actor: str
    task_id: str
    to: str
    reason: str


@dataclass(frozen=True, slots=True)
class ReassignHandoff:
    actor: str
    to: str
    reason: str


@dataclass(frozen=True, slots=True)
class Deactivate:
    """Judges one handoff only. The service must apply it to every unfinished handoff the
    user is responsible for or owns a task in, before it changes the user."""
    actor: str
    user: str


@dataclass(frozen=True, slots=True)
class Activate:
    actor: str
    user: str


Event = Union[
    EditContent, ChangeReceiver, AddTask, Submit, Return, Escalate, Resolve, StartCheck,
    FinishCheck, ReopenCheck, Accept, Complete, Decide, Reply, Propose, SetTaskStatus,
    ReassignTask, ReassignHandoff, Deactivate, Activate]


# ---------------------------------------------------------------- effects

@dataclass(frozen=True, slots=True)
class OwnershipChange:
    """One change of owner, and the only audit record of it. A new task has from_owner None,
    so the records of a task form a chain from its creation to its present owner."""
    task_id: str
    from_owner: Optional[str]
    to_owner: str
    why: str  # CREATED, TOOK or REASSIGNED
    by: str
    reason: Optional[str] = None

    @property
    def action(self) -> str:
        """The audit action to store."""
        return {CREATED: "CREATE", TOOK: "TASK_ACCEPT", REASSIGNED: "TASK_REASSIGN"}[self.why]


@dataclass(frozen=True, slots=True)
class Audit:
    """One audit row for anything that is not a change of owner."""
    action: str
    entity: str  # HANDOFF, HANDOFF_ITEM, RECEIVER_CHECK or USER
    by: str
    entity_id: Optional[str] = None  # None: the handoff, or its latest check
    reason: Optional[str] = None
    old: Mapping[str, Any] = field(default_factory=dict)
    new: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class TaskNote:
    task_id: str
    column: str  # transfer_note or reply_note
    text: Optional[str]


Effect = Union[OwnershipChange, Audit, TaskNote]
Effects = Tuple[Effect, ...]


class Rejected(Exception):
    """The event is refused and nothing changes. `code` is the API error code."""

    def __init__(self, code: str, details: Optional[Mapping[str, Any]] = None, message: str = ""):
        super().__init__(code, details, message)
        self.code = code
        self.details = details or {}
        self.message = message

    def __str__(self) -> str:
        return f"{self.code}: {self.message}" if self.message else self.code


# ---------------------------------------------------------------- guards

def _allow(allowed: bool, message: str) -> None:
    if not allowed:
        raise Rejected("INSUFFICIENT_PERMISSIONS", message=message)


def _in_status(state: State, event: Event, *statuses: str) -> None:
    if state.status not in statuses:
        _wrong_state(state, event, f"Not possible while the handoff is {state.status}")


def _wrong_state(state: State, event: Event, message: str) -> None:
    raise Rejected("INVALID_STATE_TRANSITION",
                   {"status": state.status, "action": type(event).__name__}, message)


def _valid(ok: bool, name: str, message: str) -> None:
    if not ok:
        raise Rejected("VALIDATION_ERROR", {"field": name}, message)


def _has_text(text: Optional[str], at_least: int = 1) -> bool:
    return text is not None and visible_length(text) >= at_least


def _is_admin(state: State, user: str) -> bool:
    return user in state.admins


def _is_party(state: State, user: str) -> bool:
    return (user in (state.sender, state.receiver, state.responsible)
            or _is_admin(state, user))


def _find(state: State, task_id: str) -> Task:
    for task in state.tasks:
        if task.id == task_id:
            return task
    raise Rejected("HANDOFFITEM_NOT_FOUND", {"item_id": task_id}, "No such task in this handoff")


def _put(state: State, task: Task) -> Tuple[Task, ...]:
    return tuple(task if t.id == task.id else t for t in state.tasks)


def _check_is_good(state: State) -> bool:
    """A passed check by this receiver on exactly the current content."""
    check = state.check
    return (check is not None and check.status == CHECK_PASSED
            and check.receiver == state.receiver
            and check.content_version == state.content_version)


def _undecided(state: State) -> List[str]:
    """Tasks offered to the receiver that wait for a decision. A task the receiver offered
    back to the sender is not the receiver's to decide."""
    return [t.id for t in state.tasks
            if not t.done and t.transfer_state == PROPOSED
            and t.proposed_to == state.receiver and t.pending_decision is None]


def _open_tasks(state: State) -> List[str]:
    return [t.id for t in state.tasks if not t.done]


# ---------------------------------------------------------------- shared steps

def _offer_to_receiver(task: Task, receiver: str) -> Task:
    """In a draft every open task the receiver does not hold is proposed to the receiver."""
    if task.done:
        return task
    if task.owner == receiver:
        if task.transfer_state in (NOT_OFFERED, TAKEN):
            return task
        return replace(task, proposed_to=None, transfer_state=NOT_OFFERED, pending_decision=None)
    return replace(task, proposed_to=receiver, transfer_state=PROPOSED, pending_decision=None)


def _offer_all(state: State, receiver: str) -> Tuple[Tuple[Task, ...], Effects]:
    """Offers all tasks afresh and clears the notes of the round before."""
    tasks = tuple(_offer_to_receiver(t, receiver) for t in state.tasks)
    notes = tuple(TaskNote(new.id, column, None)
                  for old, new in zip(state.tasks, tasks) if new != old
                  for column in ("transfer_note", "reply_note"))
    return tasks, notes


def _give(state: State, task: Task, to: str) -> Task:
    """An admin moves a task. A proposal to somebody else stays open."""
    task = replace(task, owner=to)
    if task.proposed_to is None or task.proposed_to == to:
        task = replace(task, proposed_to=None, transfer_state=NOT_OFFERED, pending_decision=None)
    if state.status == DRAFT and task.proposed_to is None:
        task = _offer_to_receiver(task, state.receiver)
    return task


def _settle(task: Task, decision: str, by: str, note: Optional[str]) -> Tuple[Task, Effect]:
    """A decision takes effect. Only ACCEPT moves the task, and only to the person deciding."""
    if decision == ACCEPT:
        return (replace(task, owner=by, proposed_to=None, transfer_state=TAKEN,
                        pending_decision=None),
                OwnershipChange(task.id, task.owner, by, TOOK, by, note))
    if decision == DECLINE:
        return (replace(task, proposed_to=None, transfer_state=DECLINED, pending_decision=None),
                Audit("TASK_DECLINE", "HANDOFF_ITEM", by, task.id, note))
    return (replace(task, transfer_state=QUERIED, pending_decision=None),
            Audit("TASK_QUERY", "HANDOFF_ITEM", by, task.id, note))


def _status_audit(action: str, state: State, event: Event, to: str,
                  reason: Optional[str] = None) -> Audit:
    return Audit(action, "HANDOFF", event.actor, None, reason,
                 {"status": state.status}, {"status": to})


# ---------------------------------------------------------------- rules: content

def _edit_content(state: State, event: EditContent) -> Tuple[State, Effects]:
    _allow(event.actor == state.sender, "Only the sender can edit a handoff")
    _in_status(state, event, DRAFT)
    version = state.content_version + 1
    return (replace(state, content_version=version),
            (Audit("UPDATE", "HANDOFF", event.actor,
                   old={"content_version": state.content_version},
                   new={"content_version": version}),))


def _change_receiver(state: State, event: ChangeReceiver) -> Tuple[State, Effects]:
    _allow(event.actor == state.sender, "Only the sender can change the receiver")
    _in_status(state, event, DRAFT)
    _valid(event.to in state.active, "to", "The receiver must be an active user")
    _valid(event.to != state.sender, "to", "The receiver cannot be the sender")
    if event.to == state.receiver:
        return state, ()
    tasks, notes = _offer_all(state, event.to)
    return (replace(state, receiver=event.to, tasks=tasks),
            (Audit("UPDATE", "HANDOFF", event.actor,
                   old={"receiver": state.receiver}, new={"receiver": event.to}),) + notes)


def _add_task(state: State, event: AddTask) -> Tuple[State, Effects]:
    _allow(_is_party(state, event.actor), "Only people on this handoff can add tasks")
    _in_status(state, event, DRAFT, ACCEPTED)
    _valid(all(t.id != event.task_id for t in state.tasks), "task_id", "The task already exists")
    task = Task(event.task_id, event.actor)
    version = state.content_version
    if state.status == DRAFT:
        task = _offer_to_receiver(task, state.receiver)
        # Only what is added before review is new content. A task added after acceptance
        # must not be a way to start the count of failed checks again.
        version += 1
    return (replace(state, tasks=state.tasks + (task,), content_version=version),
            (OwnershipChange(task.id, None, event.actor, CREATED, event.actor),))


# ---------------------------------------------------------------- rules: status

def _submit(state: State, event: Submit) -> Tuple[State, Effects]:
    _allow(event.actor == state.sender, "Only the sender can submit a handoff")
    _in_status(state, event, DRAFT)
    if event.blocks:
        raise Rejected("HANDOFF_NOT_READY", {"blocks": list(event.blocks)},
                       "The handoff has problems that must be fixed first")
    if event.unacknowledged:
        raise Rejected("WARNINGS_NOT_ACKNOWLEDGED", {"warnings": list(event.unacknowledged)},
                       "Each warning needs a reason")
    return (replace(state, status=PENDING_REVIEW),
            (_status_audit("SUBMIT", state, event, PENDING_REVIEW),))


def _return(state: State, event: Return) -> Tuple[State, Effects]:
    _allow(event.actor in (state.sender, state.receiver),
           "Only the sender or the receiver can return a handoff")
    _in_status(state, event, PENDING_REVIEW)
    _valid(_has_text(event.reason), "reason", "A reason is needed")
    check, voided = _void_live_check(state, event.actor)
    tasks, notes = _offer_all(state, state.receiver)
    return (replace(state, status=DRAFT, check=check, tasks=tasks),
            (_status_audit("RETURN", state, event, DRAFT, event.reason),) + voided + notes)


def _escalate(state: State, event: Escalate) -> Tuple[State, Effects]:
    _allow(event.actor == SYSTEM or _is_party(state, event.actor),
           "Only people on this handoff can escalate it")
    _in_status(state, event, PENDING_REVIEW, ACCEPTED)
    _valid(_has_text(event.reason), "reason", "A reason is needed")
    return (replace(state, status=ESCALATED),
            (_status_audit("ESCALATE", state, event, ESCALATED, event.reason),))


def _resolve(state: State, event: Resolve) -> Tuple[State, Effects]:
    _allow(_is_party(state, event.actor), "Only people on this handoff can resolve it")
    _in_status(state, event, ESCALATED)
    _valid(_has_text(event.action_taken), "action_taken", "Say what was done")
    return (replace(state, status=PENDING_REVIEW),
            (_status_audit("RESOLVE", state, event, PENDING_REVIEW, event.action_taken),))


def _accept(state: State, event: Accept) -> Tuple[State, Effects]:
    _allow(event.actor == state.receiver, "Only the receiver can accept a handoff")
    undecided = _undecided(state)
    skipped = []
    if event.override:
        _in_status(state, event, PENDING_REVIEW, ESCALATED)
        _valid(_has_text(event.reason, MIN_OVERRIDE_REASON), "reason",
               f"An override needs a reason of at least {MIN_OVERRIDE_REASON} characters")
        if state.status == ESCALATED:
            skipped.append("ESCALATION_OPEN")
        if not _check_is_good(state):
            skipped.append("CHECK_REQUIRED")
        if undecided:
            skipped.append("UNDECIDED_TASKS")
    else:
        _in_status(state, event, PENDING_REVIEW)
        # The check comes first: while it is open no answer may name the tasks.
        if not _check_is_good(state):
            raise Rejected("CHECK_REQUIRED", message="Pass the receiver check first")
        if undecided:
            raise Rejected("UNDECIDED_TASKS", {"item_ids": undecided},
                           "Accept, decline or query every task first")

    tasks, changes = [], []
    for task in state.tasks:
        if task.pending_decision is not None and task.proposed_to == event.actor:
            task, effect = _settle(task, task.pending_decision, event.actor, None)
            changes.append(effect)
        tasks.append(task)

    if _check_is_good(state):
        check, ended = replace(state.check, status=CHECK_CONSUMED), ()
    elif state.check is not None and state.check.status == CHECK_OPEN:
        # Only an override gets here. The check was not passed, and it counts, or a receiver
        # could override, escalate, resolve and start again without running out of checks.
        given_up, ended = _end_check(state, event, CHECK_FAILED, "CHECK_FAIL")
        check = given_up.check
    else:
        check, ended = _void_live_check(state, event.actor)

    new = {"status": ACCEPTED, "responsible_id": event.actor}
    if event.override:
        new["skipped"] = skipped
    audit = Audit("ACCEPT_OVERRIDE" if event.override else "ACCEPT", "HANDOFF", event.actor,
                  None, event.reason,
                  {"status": state.status, "responsible_id": state.responsible}, new)
    return (replace(state, status=ACCEPTED, responsible=event.actor, check=check,
                    tasks=tuple(tasks)),
            (audit,) + ended + tuple(changes))


def _complete(state: State, event: Complete) -> Tuple[State, Effects]:
    _allow(_is_party(state, event.actor), "Only people on this handoff can complete it")
    _in_status(state, event, ACCEPTED)
    still_open = _open_tasks(state)
    if still_open:
        raise Rejected("OPEN_ITEMS", {"item_ids": still_open}, "Some tasks are not completed")
    return (replace(state, status=COMPLETED),
            (_status_audit("COMPLETE", state, event, COMPLETED),))


# ---------------------------------------------------------------- rules: receiver check

def _void_live_check(state: State, by: str) -> Tuple[Optional[Check], Effects]:
    check = state.check
    if check is None or check.status not in (CHECK_OPEN, CHECK_PASSED):
        return check, ()
    return (replace(check, status=CHECK_VOID),
            (Audit("CHECK_VOID", "RECEIVER_CHECK", by,
                   old={"status": check.status}, new={"status": CHECK_VOID}),))


def _start_check(state: State, event: StartCheck) -> Tuple[State, Effects]:
    """Returns the state unchanged, with no effects, if a check is open or already passed."""
    _allow(event.actor == state.receiver, "Only the receiver can take the check")
    _in_status(state, event, PENDING_REVIEW)
    if (state.check is not None and state.check.status == CHECK_OPEN) or _check_is_good(state):
        return state, ()
    if event.failed_attempts >= MAX_FAILED_CHECKS:
        raise Rejected("CHECK_ATTEMPTS_USED", {"failed_attempts": event.failed_attempts},
                       "Return the handoff to the sender or use the override")
    return (replace(state, check=Check(CHECK_OPEN, event.actor, state.content_version)),
            (Audit("CHECK_START", "RECEIVER_CHECK", event.actor, new={"status": CHECK_OPEN}),))


def _end_check(state: State, event: Event, status: str, action: str) -> Tuple[State, Effects]:
    _allow(event.actor == state.receiver, "Only the receiver can take the check")
    if state.check is None or state.check.status != CHECK_OPEN:
        _wrong_state(state, event, "There is no open check")
    return (replace(state, check=replace(state.check, status=status)),
            (Audit(action, "RECEIVER_CHECK", event.actor,
                   old={"status": CHECK_OPEN}, new={"status": status}),))


def _finish_check(state: State, event: FinishCheck) -> Tuple[State, Effects]:
    if event.passed:
        return _end_check(state, event, CHECK_PASSED, "CHECK_PASS")
    return _end_check(state, event, CHECK_FAILED, "CHECK_FAIL")


def _reopen_check(state: State, event: ReopenCheck) -> Tuple[State, Effects]:
    if event.missed or event.earlier_reopens >= FREE_REOPENS:
        return _end_check(state, event, CHECK_FAILED, "CHECK_FAIL")
    return _end_check(state, event, CHECK_VOID, "CHECK_VOID")


# ---------------------------------------------------------------- rules: tasks

def _settled_by(state: State, task: Task, user: str) -> bool:
    """The task carries the result of this user's own decision."""
    if task.proposed_to is not None:
        return False
    if task.transfer_state == TAKEN:
        return task.owner == user
    # a declined task stays with the party who offered it; the other one declined
    offered_to = state.sender if task.owner == state.receiver else state.receiver
    return task.transfer_state == DECLINED and user == offered_to != task.owner


def _decide(state: State, event: Decide) -> Tuple[State, Effects]:
    task = _find(state, event.task_id)
    if _settled_by(state, task, event.actor):  # a second click, not an intruder
        _wrong_state(state, event, "You have already decided this task")
    _allow(event.actor == task.proposed_to, "This task is not proposed to you")
    _in_status(state, event, PENDING_REVIEW, ACCEPTED)
    if task.transfer_state != PROPOSED:
        _wrong_state(state, event, "The task waits for an answer from its owner")
    if state.status == PENDING_REVIEW and event.actor != state.receiver:
        # Recorded decisions take effect when the receiver accepts, so only the receiver
        # records them. Anyone else would get a task through somebody else's act.
        _wrong_state(state, event, "Only the receiver decides tasks during review")
    _valid(event.decision in DECISIONS, "decision", "Use ACCEPT, DECLINE or QUERY")
    _valid(event.decision == ACCEPT or _has_text(event.note), "note",
           "Declining or querying a task needs a note")
    note = TaskNote(task.id, "transfer_note", event.note)
    if state.status == PENDING_REVIEW:
        audit = Audit("UPDATE", "HANDOFF_ITEM", event.actor, task.id, event.note,
                      {"pending_decision": task.pending_decision},
                      {"pending_decision": event.decision})
        task = replace(task, pending_decision=event.decision)
        return replace(state, tasks=_put(state, task)), (audit, note)
    task, effect = _settle(task, event.decision, event.actor, event.note)
    return replace(state, tasks=_put(state, task)), (effect, note)


def _reply(state: State, event: Reply) -> Tuple[State, Effects]:
    task = _find(state, event.task_id)
    _allow(event.actor == task.owner, "Only the owner can answer a query")
    _in_status(state, event, ACCEPTED)
    if task.transfer_state != QUERIED:
        _wrong_state(state, event, "The task has no open query")
    _valid(_has_text(event.note), "note", "An answer is needed")
    _valid(task.proposed_to in state.active, "proposed_to", "That user is no longer active")
    task = replace(task, transfer_state=PROPOSED)
    return (replace(state, tasks=_put(state, task)),
            (Audit("TASK_REPLY", "HANDOFF_ITEM", event.actor, task.id, event.note),
             TaskNote(task.id, "reply_note", event.note)))


def _propose(state: State, event: Propose) -> Tuple[State, Effects]:
    task = _find(state, event.task_id)
    _allow(event.actor == task.owner, "Only the owner can propose a task")
    _in_status(state, event, ACCEPTED)
    if task.done or task.transfer_state in (PROPOSED, QUERIED):
        _wrong_state(state, event, "The task is completed or already proposed")
    # An owner put in by an admin is neither party; the receiver has the patient now.
    to = state.sender if task.owner == state.receiver else state.receiver
    _valid(to in state.active, "proposed_to", "That user is no longer active")
    task = replace(task, proposed_to=to, transfer_state=PROPOSED)
    return (replace(state, tasks=_put(state, task)),
            (Audit("TASK_PROPOSE", "HANDOFF_ITEM", event.actor, task.id, new={"proposed_to": to}),
             TaskNote(task.id, "transfer_note", None),
             TaskNote(task.id, "reply_note", None)))


def _set_task_status(state: State, event: SetTaskStatus) -> Tuple[State, Effects]:
    task = _find(state, event.task_id)
    _allow(event.actor == task.owner or _is_admin(state, event.actor),
           "Only the owner or an admin can change the work status")
    # ESCALATED too: the overdue job escalates because a task is late, and its owner must
    # still be able to finish it.
    _in_status(state, event, ACCEPTED, ESCALATED)
    _valid(event.status in WORK_STATUSES, "status", "Use OPEN, IN_PROGRESS or COMPLETED")
    done = event.status == "COMPLETED"
    if task.done and not done and task.owner not in state.active:
        _wrong_state(state, event, "The owner is no longer active; add a new task instead")
    if done and not task.done and task.proposed_to is not None:
        # Finished work is no longer on offer.
        task = replace(task, proposed_to=None, transfer_state=NOT_OFFERED, pending_decision=None)
    task = replace(task, done=done)
    return (replace(state, tasks=_put(state, task)),
            (Audit("UPDATE", "HANDOFF_ITEM", event.actor, task.id, new={"status": event.status}),))


def _reassign_task(state: State, event: ReassignTask) -> Tuple[State, Effects]:
    task = _find(state, event.task_id)
    _allow(_is_admin(state, event.actor), "Only an admin can reassign a task")
    _in_status(state, event, DRAFT, PENDING_REVIEW, ACCEPTED, ESCALATED)
    if task.done:
        _wrong_state(state, event, "The task is completed")
    _valid(_has_text(event.reason), "reason", "A reason is needed")
    _valid(event.to in state.active, "to", "The new owner must be an active user")
    _valid(event.to != task.owner, "to", "That user already owns the task")
    return (replace(state, tasks=_put(state, _give(state, task, event.to))),
            (OwnershipChange(task.id, task.owner, event.to, REASSIGNED, event.actor,
                             event.reason),))


# ---------------------------------------------------------------- rules: people

def _reassign_handoff(state: State, event: ReassignHandoff) -> Tuple[State, Effects]:
    _allow(_is_admin(state, event.actor), "Only an admin can reassign a handoff")
    _in_status(state, event, DRAFT, PENDING_REVIEW, ACCEPTED, ESCALATED)
    _valid(_has_text(event.reason), "reason", "A reason is needed")
    _valid(event.to in state.active, "to", "The new responsible person must be an active user")
    _valid(event.to != state.responsible, "to", "That user is already responsible")
    old = state.responsible
    moves = [t for t in state.tasks if t.owner == old and not t.done]
    tasks = tuple(_give(state, t, event.to) if t in moves else t for t in state.tasks)
    return (replace(state, responsible=event.to, tasks=tasks),
            (Audit("REASSIGN", "HANDOFF", event.actor, None, event.reason,
                   {"responsible_id": old}, {"responsible_id": event.to}),)
            + tuple(OwnershipChange(t.id, old, event.to, REASSIGNED, event.actor, event.reason)
                    for t in moves))


def _deactivate(state: State, event: Deactivate) -> Tuple[State, Effects]:
    _allow(_is_admin(state, event.actor), "Only an admin can deactivate a user")
    owned = [t.id for t in state.tasks if t.owner == event.user and not t.done]
    responsible = state.responsible == event.user and state.status != COMPLETED
    if owned or responsible:
        raise Rejected("OWNS_OPEN_WORK", {"item_ids": owned, "responsible": responsible},
                       "Reassign this person's work first")
    return (replace(state, active=state.active - {event.user}),
            (Audit("UPDATE", "USER", event.actor, event.user, new={"is_active": False}),))


def _activate(state: State, event: Activate) -> Tuple[State, Effects]:
    _allow(_is_admin(state, event.actor), "Only an admin can activate a user")
    return (replace(state, active=state.active | {event.user}),
            (Audit("UPDATE", "USER", event.actor, event.user, new={"is_active": True}),))


_RULES: Dict[type, Callable[[State, Any], Tuple[State, Effects]]] = {
    EditContent: _edit_content, ChangeReceiver: _change_receiver, AddTask: _add_task,
    Submit: _submit, Return: _return, Escalate: _escalate, Resolve: _resolve,
    StartCheck: _start_check, FinishCheck: _finish_check, ReopenCheck: _reopen_check,
    Accept: _accept, Complete: _complete, Decide: _decide, Reply: _reply, Propose: _propose,
    SetTaskStatus: _set_task_status, ReassignTask: _reassign_task,
    ReassignHandoff: _reassign_handoff, Deactivate: _deactivate, Activate: _activate,
}
EVENT_TYPES = tuple(_RULES)


def apply(state: State, event: Event) -> Tuple[State, Effects]:
    """Returns the new state and what to record, or raises Rejected. Never changes `state`."""
    rule = _RULES[type(event)]
    if event.actor not in state.active and not (event.actor == SYSTEM and type(event) is Escalate):
        raise Rejected("UNAUTHORIZED", message="The user is not active")
    return rule(state, event)


# ---------------------------------------------------------------- invariants
# Each takes the state after an event and, where the rule is about a change, the state
# before, the event and its effects. Called with a state alone, it checks what a state
# alone can show. Each returns a list of problems, empty when the invariant holds.
# They read the plain fields and share no helper with the rules above, so a broken guard
# cannot hide itself.

def i1_open_tasks_have_an_active_owner(after, before=None, event=None, effects=()) -> List[str]:
    return [f"open task {t.id} is owned by inactive {t.owner}"
            for t in after.tasks if not t.done and t.owner not in after.active]


def i2_owner_took_it_knowingly(after, before=None, event=None, effects=()) -> List[str]:
    """Checked on every change of owner. An owner who has not changed took the task at an
    earlier change, so this covers every state reached from a new handoff."""
    if before is None:
        return []
    old = {t.id: t for t in before.tasks}
    problems = []
    for t in after.tasks:
        was = old.get(t.id)
        if was is not None and was.owner == t.owner:
            continue
        kind = type(event)
        if was is None:
            knowingly = kind is AddTask and event.actor == t.owner and event.task_id == t.id
        elif kind is Accept:
            knowingly = (event.actor == t.owner and was.proposed_to == t.owner
                         and was.pending_decision == "ACCEPT")
        elif kind is Decide:
            knowingly = (event.actor == t.owner and was.proposed_to == t.owner
                         and event.task_id == t.id and event.decision == "ACCEPT"
                         and before.status == "ACCEPTED")
        elif kind is ReassignTask:
            knowingly = (event.actor in before.admins and event.to == t.owner
                         and event.task_id == t.id)
        elif kind is ReassignHandoff:
            knowingly = (event.actor in before.admins and event.to == t.owner
                         and was.owner == before.responsible)
        else:
            knowingly = False
        if not knowingly:
            problems.append(f"{t.owner} got task {t.id} without taking it ({kind.__name__})")
    return problems


def i3_completed_is_closed_and_final(after, before=None, event=None, effects=()) -> List[str]:
    problems = []
    if after.status == "COMPLETED":
        problems += [f"completed with open task {t.id}" for t in after.tasks if not t.done]
    if before is not None and before.status == "COMPLETED" and after.status != "COMPLETED":
        problems.append(f"left COMPLETED for {after.status}")
    return problems


def i4_one_record_per_ownership_change(after, before=None, event=None, effects=()) -> List[str]:
    """Each record starts at the previous owner and ends at the new one, so the records of a
    task form an unbroken chain. history_problems checks a whole stored chain."""
    if before is None:
        return []
    old = {t.id: t.owner for t in before.tasks}
    new = {t.id: t.owner for t in after.tasks}
    problems = [f"task {task_id} disappeared" for task_id in old if task_id not in new]
    records = [e for e in effects if type(e) is OwnershipChange]
    for task_id, owner in new.items():
        expected = [] if old.get(task_id) == owner else [(old.get(task_id), owner, event.actor)]
        found = [(r.from_owner, r.to_owner, r.by) for r in records if r.task_id == task_id]
        if found != expected:
            problems.append(f"task {task_id}: records {found}, expected {expected}")
    problems += [f"record for unknown task {r.task_id}" for r in records if r.task_id not in new]
    return problems


def i5_accepted_only_after_check_or_override(after, before=None, event=None,
                                             effects=()) -> List[str]:
    if before is None or after.status != "ACCEPTED" or before.status == "ACCEPTED":
        return []
    if type(event) is not Accept or event.actor != before.receiver:
        return [f"accepted by {type(event).__name__} from {event.actor}"]
    if event.override:
        records = [e for e in effects if type(e) is Audit and e.action == "ACCEPT_OVERRIDE"]
        if len(records) == 1 and len((records[0].reason or "").strip()) >= 10:
            return []
        return ["override without an audited reason"]
    check = before.check
    if check is None or check.status != "PASSED":
        return ["accepted without a passed check"]
    if (check.receiver, check.content_version) != (before.receiver, before.content_version):
        return ["accepted on a check of another receiver or other content"]
    if after.content_version != before.content_version:
        return ["the content changed during acceptance"]
    return []


def i6_responsible_is_active_and_moves_openly(after, before=None, event=None,
                                              effects=()) -> List[str]:
    """After COMPLETED nobody has to act, so the person may be deactivated."""
    problems = []
    if after.status != "COMPLETED" and after.responsible not in after.active:
        problems.append(f"responsible {after.responsible} is inactive")
    if before is not None and before.responsible != after.responsible:
        if type(event) is Accept:
            fine = after.status == "ACCEPTED" and after.responsible == event.actor
        elif type(event) is ReassignHandoff:
            records = [e for e in effects if type(e) is Audit and e.action == "REASSIGN"]
            fine = (event.actor in before.admins and after.responsible == event.to
                    and len(records) == 1 and bool((records[0].reason or "").strip()))
        else:
            fine = False
        if not fine:
            problems.append(f"responsibility moved by {type(event).__name__}")
    return problems


def i7_review_starts_with_a_clean_submit(after, before=None, event=None, effects=()) -> List[str]:
    """A handoff leaves DRAFT only through a submit without BLOCK findings. Every other way
    into PENDING_REVIEW is a resolved escalation of a handoff that was submitted before."""
    if before is None or before.status == after.status:
        return []
    if before.status == "DRAFT":
        if after.status == "PENDING_REVIEW" and type(event) is Submit and not event.blocks:
            return []
        return [f"left DRAFT for {after.status} by {type(event).__name__}"]
    if after.status == "PENDING_REVIEW" and not (
            before.status == "ESCALATED" and type(event) is Resolve):
        return [f"entered review from {before.status} by {type(event).__name__}"]
    return []


INVARIANTS: Dict[str, Callable[..., List[str]]] = {
    "I1": i1_open_tasks_have_an_active_owner,
    "I2": i2_owner_took_it_knowingly,
    "I3": i3_completed_is_closed_and_final,
    "I4": i4_one_record_per_ownership_change,
    "I5": i5_accepted_only_after_check_or_override,
    "I6": i6_responsible_is_active_and_moves_openly,
    "I7": i7_review_starts_with_a_clean_submit,
}


def violations(after: State, before: Optional[State] = None, event: Optional[Event] = None,
               effects: Effects = ()) -> Dict[str, List[str]]:
    """Runs all invariants and returns only the broken ones. Empty means all hold."""
    found = {}
    for name, invariant in INVARIANTS.items():
        problems = invariant(after, before, event, effects)
        if problems:
            found[name] = problems
    return found


def history_problems(state: State, changes: Iterable[OwnershipChange]) -> List[str]:
    """I4 over a whole stored history, oldest first: every task has one unbroken chain of
    records from its creation to its present owner."""
    owner: Dict[str, str] = {}
    problems = []
    for c in changes:
        if owner.get(c.task_id) != c.from_owner:
            problems.append(f"task {c.task_id}: record starts at {c.from_owner}, "
                            f"but the owner was {owner.get(c.task_id)}")
        owner[c.task_id] = c.to_owner
    present = {t.id: t.owner for t in state.tasks}
    if owner != present:
        problems.append(f"records end at {owner}, but the owners are {present}")
    return problems
