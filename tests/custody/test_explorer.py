"""The explorer finds nothing wrong with the real rules, and does find broken ones."""

import json
from dataclasses import replace

import pytest

from app.domain import custody
from app.domain.custody import (
    ACCEPT, DECLINE, Accept, Deactivate, Escalate, OwnershipChange, Propose, Resolve, SetTaskStatus,
    Submit)
from experiments.custody.explore_model import (
    CONTENT_VERSION_CAP, explore, main, merge_equivalent, start_state)
from tests.custody.shape import shape_problems

NONE_BROKEN = {f"I{n}": 0 for n in range(1, 8)}


def test_the_explorer_runs_the_production_function():
    assert explore.__defaults__[2] is custody.apply


def test_no_reachable_state_breaks_an_invariant():
    """One task here, to keep the suite quick. The two-task run is the experiment."""
    wrong = []
    report = explore(1, on_state=lambda s: wrong.extend(shape_problems(s)))
    assert report["complete"] and report["violations"] == NONE_BROKEN and wrong == []
    # The silence means something only if the search went everywhere.
    assert set(report["states_by_status"]) == {
        "DRAFT", "PENDING_REVIEW", "ACCEPTED", "ESCALATED", "COMPLETED"}
    assert all(report["accepted_by_event"].values())
    assert set(report["refused_by_code"]) == {
        "UNAUTHORIZED", "INSUFFICIENT_PERMISSIONS", "HANDOFFITEM_NOT_FOUND",
        "INVALID_STATE_TRANSITION", "VALIDATION_ERROR", "HANDOFF_NOT_READY",
        "WARNINGS_NOT_ACKNOWLEDGED", "CHECK_REQUIRED", "UNDECIDED_TASKS", "OPEN_ITEMS",
        "CHECK_ATTEMPTS_USED", "OWNS_OPEN_WORK"}


def test_command_line_prints_the_report_and_a_time_limit_is_never_called_complete(capsys):
    report = main(["--tasks", "3", "--time-limit", "0.2"])
    assert json.loads(capsys.readouterr().out) == report
    assert report["complete"] is False and report["states_waiting"] > 0
    assert report["content_version_cap"] == CONTENT_VERSION_CAP
    assert {"states", "transitions_tried", "transitions_accepted", "violations",
            "seconds"} <= set(report)


def test_merging_equivalent_states_loses_no_state():
    """Searches again on the raw states, up to content version 2, and compares."""
    merged, raw = set(), set()
    explore(0, on_state=merged.add)
    report = explore(0, on_state=lambda s: raw.add(merge_equivalent(s)),
                     normalise=lambda s: s if s.content_version <= 2 else None)
    assert report["complete"] and report["states"] > len(merged)
    assert raw == merged


# ---------------------------------------------------------------- broken rules
# Each variant is made here, by replacing a guard or wrapping apply. The production module
# has no switch for any of this.

def accept_without_a_passed_check(patch):
    patch.setattr(custody, "_check_is_good", lambda state: state.check is not None)


def accept_ignores_the_version(patch):
    patch.setattr(custody, "_check_is_good",
                  lambda s: s.check is not None and s.check.status == custody.CHECK_PASSED)


def return_keeps_the_check(patch):
    patch.setattr(custody, "_void_live_check", lambda state, by: (state.check, ()))


def accept_on_content_changed_after_the_check(patch):
    accept_ignores_the_version(patch)
    return_keeps_the_check(patch)


def declining_clears_the_owner(patch):
    settle = custody._settle

    def broken(task, decision, by, note):
        task, effect = settle(task, decision, by, note)
        return (replace(task, owner=None) if decision == DECLINE else task), effect
    patch.setattr(custody, "_settle", broken)


def complete_with_open_tasks(patch):
    patch.setattr(custody, "_open_tasks", lambda state: [])


def wrapped(change):
    """A variant that replaces apply by change(real_apply, state, event)."""
    def install(patch):
        real = custody.apply
        patch.setattr(custody, "apply", lambda state, event: change(real, state, event))
    install.__name__ = change.__name__
    return install


@wrapped
def accepting_takes_the_undecided_tasks_too(real, state, event):
    if type(event) is Accept:
        state = replace(state, tasks=tuple(
            replace(t, pending_decision=t.pending_decision or ACCEPT)
            if t.proposed_to == state.receiver else t for t in state.tasks))
    return real(state, event)


@wrapped
def being_named_makes_you_the_owner(real, state, event):
    new, effects = real(state, event)
    if type(event) is Propose:
        new = replace(new, tasks=tuple(
            replace(t, owner=t.proposed_to) if t.id == event.task_id else t for t in new.tasks))
    return new, effects


@wrapped
def people_with_open_work_can_be_deactivated(real, state, event):
    if type(event) is Deactivate and event.actor in state.active & state.admins:
        return replace(state, active=state.active - {event.user}), ()
    return real(state, event)


@wrapped
def a_finished_task_reopens_for_an_inactive_owner(real, state, event):
    if type(event) is SetTaskStatus:
        new, effects = real(replace(state, active=state.active | {
            t.owner for t in state.tasks}), event)
        return replace(new, active=state.active), effects
    return real(state, event)


@wrapped
def ownership_changes_leave_no_record(real, state, event):
    new, effects = real(state, event)
    return new, tuple(e for e in effects
                      if type(e) is not OwnershipChange or e.why != custody.REASSIGNED)


@wrapped
def submit_ignores_the_gate(real, state, event):
    return real(state, replace(event, blocks=()) if type(event) is Submit else event)


@wrapped
def a_draft_can_be_escalated(real, state, event):
    if type(event) is Escalate and state.status == "DRAFT":
        return replace(state, status="ESCALATED"), ()
    return real(state, event)


@wrapped
def resolving_an_escalation_makes_you_responsible(real, state, event):
    new, effects = real(state, event)
    return (replace(new, responsible=event.actor) if type(event) is Resolve else new), effects


@wrapped
def a_completed_handoff_can_be_reopened(real, state, event):
    if type(event) is Resolve and state.status == "COMPLETED":
        state = replace(state, status="ESCALATED")
    return real(state, event)


BROKEN = [
    (accept_without_a_passed_check, "I5"),
    (accept_on_content_changed_after_the_check, "I5"),
    (declining_clears_the_owner, "I1"),
    (complete_with_open_tasks, "I3"),
    (accepting_takes_the_undecided_tasks_too, "I2"),
    (being_named_makes_you_the_owner, "I2"),
    (people_with_open_work_can_be_deactivated, "I6"),
    (a_finished_task_reopens_for_an_inactive_owner, "I1"),
    (ownership_changes_leave_no_record, "I4"),
    (submit_ignores_the_gate, "I7"),
    (a_draft_can_be_escalated, "I7"),
    (resolving_an_escalation_makes_you_responsible, "I6"),
    (a_completed_handoff_can_be_reopened, "I3"),
]


@pytest.mark.parametrize("break_it, invariant", BROKEN, ids=lambda v: getattr(v, "__name__", v))
def test_the_explorer_catches_a_broken_rule(break_it, invariant, monkeypatch):
    break_it(monkeypatch)
    report = explore(1, apply=custody.apply, stop_at_first=True)
    assert report["violations"][invariant] > 0
    # The reported path is real: replaying it breaks the same invariant at its last step.
    state = start_state()
    path = [eval(text, vars(custody)) for text in report["examples"][invariant]["path"]]
    for event in path:
        before = merge_equivalent(state)
        state, effects = custody.apply(before, event)
    assert invariant in custody.violations(state, before, path[-1], effects)


def test_every_invariant_is_broken_by_some_variant():
    assert {invariant for _, invariant in BROKEN} == set(custody.INVARIANTS)


@pytest.mark.parametrize("half", [accept_ignores_the_version, return_keeps_the_check])
def test_two_guards_protect_the_checked_content(half, monkeypatch):
    """Content cannot change under a passed check, because returning a handoff voids the
    check AND accepting compares the version. Either guard alone is enough, so the explorer
    is rightly silent when only one is missing. test_transitions.py tests each by itself."""
    half(monkeypatch)
    report = explore(0, apply=custody.apply)
    assert report["complete"] and report["violations"] == NONE_BROKEN
    stale = report["states_with_passed_check_on_old_content"]
    assert (stale > 0) == (half is return_keeps_the_check)


def test_only_refusals_are_swallowed():
    def crashing(state, event):
        raise ZeroDivisionError
    with pytest.raises(ZeroDivisionError):
        explore(0, apply=crashing)


def test_a_wrong_start_state_would_be_reported():
    bad = replace(start_state(), active=frozenset())
    assert set(custody.violations(bad)) == {"I6"}
