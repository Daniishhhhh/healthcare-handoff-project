"""Hypothesis: long random sequences with up to 3 tasks, raw version numbers, and casts in
which the sender or the receiver is an admin as well."""

from collections import Counter

from hypothesis import given, settings
from hypothesis import strategies as st

from app.domain import custody
from app.domain.custody import (
    AddTask, Audit, EditContent, OwnershipChange, Rejected, apply, history_problems, new_handoff,
    violations)
from experiments.custody.explore_model import (
    ADMIN, RECEIVER, SENDER, TASK_NAMES, USERS, events_for, merge_equivalent)
from tests.custody.shape import shape_problems

MAX_TASKS = 3
MENUS = [events_for(TASK_NAMES[:n], TASK_NAMES[n] if n < MAX_TASKS else None)
         for n in range(MAX_TASKS + 1)]
CASTS = st.sampled_from([(ADMIN,), (ADMIN, SENDER), (ADMIN, RECEIVER)])
quick = settings(max_examples=60, deadline=None, database=None)


def outcome(state, event):
    """The new state and effects, or the refusal."""
    try:
        return apply(state, event)
    except Rejected as refusal:
        return refusal


def walk(data, steps):
    """Yields (before, event, after, effects). At each step draws a kind of event that is
    possible now, then one event of that kind, so that long lives are common."""
    state = new_handoff(SENDER, RECEIVER, USERS, data.draw(CASTS))
    for _ in range(data.draw(st.integers(1, steps))):
        possible = {}
        for event in MENUS[len(state.tasks)]:
            result = outcome(state, event)
            if not isinstance(result, Rejected) and result[0] != state:
                possible.setdefault(type(event), []).append((event, result))
        if not possible:
            return
        kind = data.draw(st.sampled_from(sorted(possible, key=lambda t: t.__name__)))
        event, (after, effects) = data.draw(st.sampled_from(possible[kind]))
        yield state, event, after, effects
        state = after


@quick
@given(st.data())
def test_long_random_lives_keep_every_rule(data):
    history, state = [], None
    for before, event, state, effects in walk(data, 40):
        assert violations(state, before, event, effects) == {}
        assert shape_problems(state) == []
        history += [e for e in effects if isinstance(e, OwnershipChange)]
        # Every change leaves a trace that names who did it.
        assert any(e.by == event.actor for e in effects if isinstance(e, (Audit, OwnershipChange)))
        # Content changes only by editing a draft or adding a task to it.
        assert (state.content_version != before.content_version) == (
            isinstance(event, EditContent)
            or isinstance(event, AddTask) and before.status == "DRAFT")
    assert history_problems(state, history) == []


@quick
@given(st.lists(st.tuples(st.integers(0, MAX_TASKS), st.integers(0, 10**6)), max_size=60), CASTS)
def test_arbitrary_events_are_applied_or_refused_and_never_crash(choices, admins):
    state = new_handoff(SENDER, RECEIVER, USERS, admins)
    for menu, choice in choices:
        event = MENUS[menu][choice % len(MENUS[menu])]
        result = outcome(state, event)
        if isinstance(result, Rejected):
            assert result.code and isinstance(result.details, dict)
            continue
        assert violations(result[0], state, event, result[1]) == {}
        state = result[0]
        assert shape_problems(state) == []


@quick
@given(st.data())
def test_the_explorer_only_merges_states_that_behave_the_same(data):
    """For a random reachable state and the one that stands for it, all events together have
    the same refusals and lead to the same states. Task names may be swapped, so the outcomes
    are compared as a whole."""
    state = new_handoff(SENDER, RECEIVER, USERS, (ADMIN,))
    for _, _, state, _ in walk(data, 25):
        pass

    def outcomes(s):
        found = Counter()
        for event in MENUS[len(s.tasks)]:
            result = outcome(s, event)
            if isinstance(result, Rejected):
                found[type(event).__name__, result.code] += 1
            else:
                broken = tuple(violations(result[0], s, event, result[1]))
                found[type(event).__name__, merge_equivalent(result[0]), broken] += 1
        return found

    assert merge_equivalent(merge_equivalent(state)) == merge_equivalent(state)
    assert outcomes(state) == outcomes(merge_equivalent(state))


def test_the_same_event_twice_gives_the_same_result():
    state = new_handoff(SENDER, RECEIVER, USERS, (ADMIN,))
    assert custody.apply(state, AddTask(SENDER, "t1")) == custody.apply(
        state, AddTask(SENDER, "t1"))
