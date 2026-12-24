"""Breadth-first search over every reachable state of app/domain/custody.py.

    python -m experiments.custody.explore_model [--tasks N] [--time-limit SECONDS]

From an empty draft, every event is tried in every state by every actor, allowed or not,
and I1 to I7 are checked on every accepted transition. The people are a sender, a receiver,
an outsider and an admin. It runs the production function itself, not a copy.

What is bounded
- Tasks: at most N. The search says nothing about handoffs with more tasks.
- People: these four, and only the admin is an admin.
- content_version is capped at 2. It only ever grows, so without a cap the search would not
  end. The rules add one to it and compare it for equality with the version of the check,
  and do nothing else with it, so only "same content" or "older content" can matter. The
  explorer therefore rewrites (version of the check, current version) to (1, 1) or (1, 2)
  after every step. That is a renumbering, not a cut-off: no edit is ever left out, and an
  edit after a check always makes the check old. The invariants are checked before it.
- Text is acceptable or blank, failed attempts are 0 or 3, and the gate's answer is clean,
  blocked or unacknowledged. The rules distinguish nothing more.

What counts as one state
Besides version numbers, two more differences are merged because the rules cannot see them:
the order and names of the tasks, and the receiver and version of a check that is FAILED,
VOID or CONSUMED. "states" counts states after merging.
Evidence that this loses nothing: a Hypothesis test compares random states of up to 3 tasks
with the state that stands for them, under every event; another test repeats the search with
no tasks and without merging. The same comparison was run once by hand with one task: 263,484
states without merging the checks, 65,664 after, and the two sets were equal. Merging the
order of tasks rests on the Hypothesis test and on the rules treating all tasks alike.
"""

import argparse
import json
import time
from collections import Counter, deque
from dataclasses import replace
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from app.domain import custody
from app.domain.custody import (
    ACCEPT, DECISIONS, MAX_FAILED_CHECKS, SYSTEM, Accept, Activate, AddTask, ChangeReceiver,
    Check, Complete, Deactivate, Decide, EditContent, Escalate, FinishCheck, Propose,
    ReassignHandoff, ReassignTask, Rejected, ReopenCheck, Reply, Resolve, Return, SetTaskStatus,
    StartCheck, State, Submit, Task)

SENDER, RECEIVER, OUTSIDER, ADMIN = USERS = ("sender", "receiver", "outsider", "admin")
CONTENT_VERSION_CAP = 2
TEXT, BLANK = "a good enough reason", " "

TASK_NAMES = tuple(f"t{i + 1}" for i in range(9))

Path = List[Any]


def start_state() -> State:
    return custody.new_handoff(SENDER, RECEIVER, USERS, (ADMIN,))


def events_for(task_ids: Sequence[str], new_task: Optional[str]) -> List[Any]:
    """Every event worth trying in a state with these tasks, by every actor."""
    events: List[Any] = [Escalate(SYSTEM, TEXT)]
    for a in USERS:
        events += [
            EditContent(a), Complete(a), ReopenCheck(a),
            Submit(a, (), ()), Submit(a, ("BLOCK",), ()), Submit(a, (), ("WARN",)),
            Return(a, TEXT), Return(a, BLANK),
            Escalate(a, TEXT), Escalate(a, BLANK), Resolve(a, TEXT), Resolve(a, BLANK),
            StartCheck(a, 0), StartCheck(a, MAX_FAILED_CHECKS),
            FinishCheck(a, True), FinishCheck(a, False),
            Accept(a), Accept(a, True, TEXT), Accept(a, True, BLANK),
            Decide(a, "no such task", ACCEPT),
        ]
        if new_task is not None:
            events.append(AddTask(a, new_task))
        for u in USERS:
            events += [ChangeReceiver(a, u), ReassignHandoff(a, u, TEXT),
                       Deactivate(a, u), Activate(a, u)]
        events.append(ReassignHandoff(a, OUTSIDER, BLANK))
        for t in task_ids:
            events += [Decide(a, t, d, TEXT) for d in DECISIONS]
            events += [Decide(a, t, custody.QUERY, BLANK), Reply(a, t, TEXT), Reply(a, t, BLANK),
                       Propose(a, t), SetTaskStatus(a, t, "COMPLETED"),
                       SetTaskStatus(a, t, "IN_PROGRESS"), ReassignTask(a, t, OUTSIDER, BLANK)]
            events += [ReassignTask(a, t, u, TEXT) for u in USERS]
    return events


def renumber(state: State) -> State:
    """Replaces the version numbers by the only thing the rules can see: same or older."""
    check = state.check
    if check is None:
        return state if state.content_version == 1 else replace(state, content_version=1)
    current = 1 if check.content_version == state.content_version else CONTENT_VERSION_CAP
    if check.content_version == 1 and state.content_version == current:
        return state
    return replace(state, check=replace(check, content_version=1), content_version=current)


def _task_order(task: Task) -> Tuple:
    return (task.done, task.owner, task.proposed_to or "", task.transfer_state,
            task.pending_decision or "")


def merge_equivalent(state: State) -> State:
    """Picks one state to stand for all states the rules cannot tell apart. Because tasks may
    be renamed, a path in the report uses the names each state has after merging."""
    check = state.check
    if check is not None and check.status not in (custody.CHECK_OPEN, custody.CHECK_PASSED):
        ended = Check(check.status, state.receiver, 1)
        if check != ended or state.content_version != 1:
            state = replace(state, check=ended, content_version=1)
    else:
        state = renumber(state)
    if len(state.tasks) > 1:
        ordered = sorted(state.tasks, key=_task_order)
        tasks = tuple(t if t.id == name else replace(t, id=name)
                      for t, name in zip(ordered, TASK_NAMES))
        if tasks != state.tasks:
            state = replace(state, tasks=tasks)
    return state


class _Store:
    """Numbers each distinct state exactly (no hashing shortcuts) in little memory: a state
    is packed as the number of its head and the numbers of its tasks."""
    BITS = 24

    def __init__(self) -> None:
        self.numbers: Dict[Any, int] = {}
        self.parts: List[Any] = []

    def _number(self, part: Any) -> int:
        n = self.numbers.get(part)
        if n is None:
            n = self.numbers[part] = len(self.parts)
            self.parts.append(part)
        return n

    def pack(self, state: State) -> int:
        key = 1
        for task in state.tasks:
            key = key << self.BITS | self._number(task)
        head = state if not state.tasks else replace(state, tasks=())
        return key << self.BITS | self._number(head)

    def unpack(self, key: int) -> State:
        mask = (1 << self.BITS) - 1
        head = self.parts[key & mask]
        key >>= self.BITS
        tasks = []
        while key > 1:
            tasks.append(self.parts[key & mask])
            key >>= self.BITS
        return replace(head, tasks=tuple(reversed(tasks))) if tasks else head


def explore(tasks: int = 2,
            time_limit: Optional[float] = None,
            apply: Callable = custody.apply,
            stop_at_first: bool = False,
            normalise: Callable[[State], Optional[State]] = merge_equivalent,
            on_state: Optional[Callable[[State], None]] = None) -> Dict[str, Any]:
    """Searches and returns the report as plain data.

    `apply` lets a test put in a broken variant. `normalise` maps a new state to the one to
    store, or to None to leave it out. `on_state` sees every distinct state once.
    """
    began = time.perf_counter()
    menus = [events_for(TASK_NAMES[:n], TASK_NAMES[n] if n < tasks else None)
             for n in range(tasks + 1)]
    store = _Store()
    start = start_state()
    first = store.pack(start)
    came_from: Dict[int, Tuple[int, int]] = {first: (0, 0)}
    queue = deque([first])
    tried = accepted = 0
    broken: Counter = Counter()
    examples: Dict[str, Any] = {}
    refusals: Counter = Counter()
    accepted_types: Counter = Counter()
    statuses: Counter = Counter()
    stale_passed = 0
    complete = True

    def path_to(key: int) -> Path:
        steps = []
        while key != first:
            key, choice = came_from[key]
            steps.append((key, choice))
        return [menus[len(store.unpack(k).tasks)][c] for k, c in reversed(steps)]

    def note(problems: Dict[str, List[str]], path: Callable[[], Path]) -> None:
        for name, texts in problems.items():
            broken[name] += 1
            if name not in examples:
                examples[name] = {"problem": texts[0], "path": [repr(e) for e in path()]}

    note(custody.violations(start), lambda: [])
    while queue:
        if time_limit is not None and time.perf_counter() - began > time_limit:
            complete = False
            break
        if stop_at_first and broken:
            complete = False
            break
        key = queue.popleft()
        state = store.unpack(key)
        statuses[state.status] += 1
        if (state.check is not None and state.check.status == custody.CHECK_PASSED
                and state.check.content_version != state.content_version):
            stale_passed += 1
        if on_state is not None:
            on_state(state)
        for choice, event in enumerate(menus[len(state.tasks)]):
            tried += 1
            try:
                new, effects = apply(state, event)
            except Rejected as refusal:
                refusals[refusal.code] += 1
                continue
            accepted += 1
            accepted_types[type(event).__name__] += 1
            problems = custody.violations(new, state, event, effects)
            if problems:
                note(problems, lambda: path_to(key) + [event])
            if new is state:
                continue
            new = normalise(new)
            if new is None:
                continue
            new_key = store.pack(new)
            if new_key not in came_from:
                came_from[new_key] = (key, choice)
                queue.append(new_key)

    return {
        "tasks": tasks,
        "users": list(USERS),
        "complete": complete,
        "states": sum(statuses.values()),
        "states_waiting": len(queue),
        "transitions_tried": tried,
        "transitions_accepted": accepted,
        "violations": {name: broken[name] for name in custody.INVARIANTS},
        "examples": examples,
        "seconds": round(time.perf_counter() - began, 1),
        "content_version_cap": CONTENT_VERSION_CAP,
        "counted_as_one_state": "same up to version numbers, task order and names, and the "
                                "receiver and version of a finished check",
        "states_with_passed_check_on_old_content": stale_passed,
        "states_by_status": dict(sorted(statuses.items())),
        "accepted_by_event": {t.__name__: accepted_types[t.__name__] for t in custody.EVENT_TYPES},
        "refused_by_code": dict(sorted(refusals.items())),
    }


def main(argv: Optional[List[str]] = None) -> Dict[str, Any]:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tasks", type=int, default=2)
    parser.add_argument("--time-limit", type=float, default=None,
                        help="stop after this many seconds and report complete: false")
    args = parser.parse_args(argv)
    report = explore(args.tasks, args.time_limit)
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    main()
