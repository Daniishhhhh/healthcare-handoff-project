"""Short ways to reach the states the tests need. Every state is reached through apply."""

from dataclasses import replace

import pytest

from app.domain.custody import (
    ACCEPT, Accept, AddTask, Decide, Escalate, FinishCheck, Rejected, StartCheck, Submit, apply,
    new_handoff, violations)

S, R, X, A = "sender", "receiver", "outsider", "admin"
WHY = "a good enough reason"


def run(state, *events):
    """Applies events that must all be accepted and must keep every invariant."""
    for event in events:
        new, effects = apply(state, event)
        assert violations(new, state, event, effects) == {}
        state = new
    return state


def effects_of(state, event):
    new, effects = apply(state, event)
    assert violations(new, state, event, effects) == {}
    return new, effects


def refused(state, event, code):
    with pytest.raises(Rejected) as caught:
        apply(state, event)
    assert caught.value.code == code, caught.value
    return caught.value.details


def draft(*tasks, active=(S, R, X, A)):
    return run(new_handoff(S, R, active, (A,)), *[AddTask(S, t) for t in tasks])


def pending(*tasks):
    return run(draft(*tasks), Submit(S, (), ()))


def passed(state):
    return run(state, StartCheck(R, 0), FinishCheck(R, True))


def accepted(*tasks, decision=ACCEPT):
    """Accepted normally, with the same decision on every task."""
    state = run(pending(*tasks), *[Decide(R, t, decision, WHY) for t in tasks])
    return run(passed(state), Accept(R))


def escalated(*tasks):
    return run(pending(*tasks), Escalate(S, WHY))


def task(state, task_id="t1"):
    return next(t for t in state.tasks if t.id == task_id)


def without(state, *users):
    """The same state with some users inactive."""
    return replace(state, active=state.active - set(users))
