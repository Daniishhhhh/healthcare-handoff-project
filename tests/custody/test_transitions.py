"""Every accepted and refused transition in docs/PLAN.md section 2, one test per rule."""

from dataclasses import replace

import pytest

from app.domain import custody
from app.domain.custody import (
    ACCEPT, CREATED, DECLINE, QUERY, REASSIGNED, SYSTEM, TOOK, Accept, Activate, AddTask, Audit,
    ChangeReceiver, Check, Complete, Deactivate, Decide, EditContent, Escalate, FinishCheck,
    OwnershipChange, Propose, ReassignHandoff, ReassignTask, ReopenCheck, Reply, Resolve, Return,
    SetTaskStatus, StartCheck, Submit, Task, TaskNote, history_problems)
from tests.custody.helpers import (
    A, R, S, WHY, X, accepted, draft, effects_of, escalated, passed, pending, refused, run, task,
    without)

FORBIDDEN, WRONG_STATE, INVALID = (
    "INSUFFICIENT_PERMISSIONS", "INVALID_STATE_TRANSITION", "VALIDATION_ERROR")


def completed():
    return run(accepted("t1"), SetTaskStatus(R, "t1", "COMPLETED"), Complete(R))


ALL_STATUSES = {
    "DRAFT": lambda: draft("t1"),
    "PENDING_REVIEW": lambda: pending("t1"),
    "ACCEPTED": lambda: accepted("t1"),
    "ESCALATED": lambda: escalated("t1"),
    "COMPLETED": completed,
}


def ownership(effects):
    return [e for e in effects if isinstance(e, OwnershipChange)]


def audits(effects):
    return [e.action for e in effects if isinstance(e, Audit)]


def test_the_helpers_reach_the_status_they_name():
    for status, build in ALL_STATUSES.items():
        assert build().status == status


# ---------------------------------------------------------------- which status allows what

@pytest.mark.parametrize("event, allowed", [
    (EditContent(S), {"DRAFT"}),
    (ChangeReceiver(S, X), {"DRAFT"}),
    (Submit(S, (), ()), {"DRAFT"}),
    (AddTask(S, "new"), {"DRAFT", "ACCEPTED"}),
    (Return(R, WHY), {"PENDING_REVIEW"}),
    (StartCheck(R, 0), {"PENDING_REVIEW"}),
    (Accept(R, True, WHY), {"PENDING_REVIEW", "ESCALATED"}),
    (Escalate(S, WHY), {"PENDING_REVIEW", "ACCEPTED"}),
    (Resolve(S, WHY), {"ESCALATED"}),
    (Complete(S), {"ACCEPTED"}),
    (SetTaskStatus(A, "t1", "IN_PROGRESS"), {"ACCEPTED", "ESCALATED"}),
    (ReassignTask(A, "t1", X, WHY), {"DRAFT", "PENDING_REVIEW", "ACCEPTED", "ESCALATED"}),
    (ReassignHandoff(A, X, WHY), {"DRAFT", "PENDING_REVIEW", "ACCEPTED", "ESCALATED"}),
], ids=lambda v: type(v).__name__ if not isinstance(v, set) else "")
def test_status_rules(event, allowed):
    for status, build in ALL_STATUSES.items():
        state = build()
        if status not in allowed:
            assert refused(state, event, WRONG_STATE)["status"] == status
        elif isinstance(event, Complete):
            refused(state, event, "OPEN_ITEMS")  # the status fits, the task is open
        else:
            run(state, event)


# ---------------------------------------------------------------- who may do what

@pytest.mark.parametrize("build, make_event, allowed", [
    (draft, lambda a: EditContent(a), {S}),
    (draft, lambda a: ChangeReceiver(a, X), {S}),
    (draft, lambda a: Submit(a, (), ()), {S}),
    (draft, lambda a: AddTask(a, "t1"), {S, R, A}),
    (accepted, lambda a: AddTask(a, "t1"), {S, R, A}),
    (pending, lambda a: Return(a, WHY), {S, R}),
    (pending, lambda a: StartCheck(a, 0), {R}),
    (pending, lambda a: Accept(a, True, WHY), {R}),
    (lambda: passed(pending()), lambda a: Accept(a), {R}),
    (lambda: run(pending(), StartCheck(R, 0)), lambda a: FinishCheck(a, True), {R}),
    (lambda: run(pending(), StartCheck(R, 0)), lambda a: ReopenCheck(a), {R}),
    (pending, lambda a: Escalate(a, WHY), {S, R, A, SYSTEM}),
    (escalated, lambda a: Resolve(a, WHY), {S, R, A}),
    (accepted, lambda a: Complete(a), {S, R, A}),
    (lambda: pending("t1"), lambda a: Decide(a, "t1", ACCEPT), {R}),
    (lambda: accepted("t1", decision=QUERY), lambda a: Reply(a, "t1", WHY), {S}),
    (lambda: accepted("t1", decision=DECLINE), lambda a: Propose(a, "t1"), {S}),
    (lambda: accepted("t1"), lambda a: SetTaskStatus(a, "t1", "COMPLETED"), {R, A}),
    (lambda: accepted("t1"), lambda a: ReassignTask(a, "t1", X, WHY), {A}),
    (accepted, lambda a: ReassignHandoff(a, X, WHY), {A}),
    (draft, lambda a: Deactivate(a, X), {A}),
    (draft, lambda a: Activate(a, X), {A}),
])
def test_permission_rules(build, make_event, allowed):
    state = build()
    for actor in (S, R, X, A, SYSTEM):
        event = make_event(actor)
        if actor in allowed:
            run(state, event)
        else:
            refused(state, event, "UNAUTHORIZED" if actor == SYSTEM else FORBIDDEN)


@pytest.mark.parametrize("event", [
    AddTask(X, "new"), Escalate(X, WHY)])
def test_a_responsible_person_named_by_an_admin_counts_as_part_of_the_handoff(event):
    refused(accepted(), event, FORBIDDEN)
    run(accepted(), ReassignHandoff(A, X, WHY), event)


def test_a_responsible_person_can_resolve_and_complete():
    state = run(accepted(), ReassignHandoff(A, X, WHY))
    run(state, Complete(X))
    run(state, Escalate(X, WHY), Resolve(X, WHY))


def test_an_inactive_user_can_do_nothing():
    refused(without(pending(), R), Return(R, WHY), "UNAUTHORIZED")


def test_an_unknown_task_is_reported_before_permissions():
    assert refused(pending(), Decide(X, "nope", ACCEPT), "HANDOFFITEM_NOT_FOUND") == {
        "item_id": "nope"}


def test_an_unknown_event_is_a_programming_error():
    with pytest.raises(KeyError):
        custody.apply(draft(), "submit")


# ---------------------------------------------------------------- drafts and content

def test_a_new_handoff_is_a_draft_the_sender_is_responsible_for():
    state = draft()
    assert (state.status, state.responsible, state.check, state.tasks) == ("DRAFT", S, None, ())


def test_editing_bumps_the_content_version():
    assert run(draft(), EditContent(S)).content_version == draft().content_version + 1


@pytest.mark.parametrize("creator", [S, A])
def test_a_task_in_a_draft_belongs_to_its_creator_and_is_proposed_to_the_receiver(creator):
    before = draft()
    state, effects = effects_of(before, AddTask(creator, "t1"))
    assert state.tasks == (Task("t1", creator, R, "PROPOSED"),)
    assert state.content_version == before.content_version + 1
    assert effects == (OwnershipChange("t1", None, creator, CREATED, creator),)
    assert effects[0].action == "CREATE"


def test_a_task_the_receiver_adds_is_not_proposed_to_the_receiver():
    assert run(draft(), AddTask(R, "t1")).tasks == (Task("t1", R),)


def test_a_task_added_after_acceptance_belongs_to_its_creator_and_is_not_proposed():
    before = accepted()
    state = run(before, AddTask(R, "t1"))
    assert state.tasks == (Task("t1", R),)
    # not new content: the receiver must not be able to reset their failed checks this way
    assert state.content_version == before.content_version


def test_a_task_id_is_used_once():
    refused(draft("t1"), AddTask(S, "t1"), INVALID)


def test_changing_the_receiver_proposes_the_tasks_to_the_new_one():
    state = run(draft("t1", "t2"), ChangeReceiver(S, X))
    assert state.receiver == X
    assert [(t.owner, t.proposed_to, t.transfer_state) for t in state.tasks] == [
        (S, X, "PROPOSED")] * 2


def test_a_task_the_new_receiver_already_owns_is_not_proposed():
    state = run(draft("t1"), ReassignTask(A, "t1", X, WHY), ChangeReceiver(S, X))
    assert state.tasks == (Task("t1", X),)


def test_a_task_of_the_old_receiver_is_proposed_to_the_new_one_but_stays_put():
    state = run(draft(), AddTask(R, "t1"), ChangeReceiver(S, X))
    assert state.tasks == (Task("t1", R, X, "PROPOSED"),)


def test_naming_the_same_receiver_again_changes_nothing():
    state = draft("t1")
    assert custody.apply(state, ChangeReceiver(S, R)) == (state, ())


def test_the_receiver_must_be_active_and_not_the_sender():
    refused(draft(), ChangeReceiver(S, S), INVALID)
    refused(without(draft(), X), ChangeReceiver(S, X), INVALID)


# ---------------------------------------------------------------- submit, return, escalate

def test_submit_is_refused_while_the_gate_blocks():
    assert refused(draft(), Submit(S, ("NO_DEADLINE",), ("VAGUE",)), "HANDOFF_NOT_READY") == {
        "blocks": ["NO_DEADLINE"]}


def test_submit_is_refused_while_a_warning_has_no_reason():
    assert refused(draft(), Submit(S, (), ("VAGUE",)), "WARNINGS_NOT_ACKNOWLEDGED") == {
        "warnings": ["VAGUE"]}


def test_submit_changes_no_owner():
    state, effects = effects_of(draft("t1"), Submit(S, (), ()))
    assert state.status == "PENDING_REVIEW"
    assert task(state).owner == S
    assert audits(effects) == ["SUBMIT"] and not ownership(effects)


@pytest.mark.parametrize("actor", [S, R])
def test_return_voids_the_check_and_the_decisions_and_moves_nothing(actor):
    before = passed(run(pending("t1", "t2"), Decide(R, "t1", ACCEPT), Decide(R, "t2", QUERY, WHY)))
    state, effects = effects_of(before, Return(actor, WHY))
    assert state.status == "DRAFT"
    assert state.check.status == "VOID"
    assert state.tasks == (Task("t1", S, R, "PROPOSED"), Task("t2", S, R, "PROPOSED"))
    assert audits(effects) == ["RETURN", "CHECK_VOID"] and not ownership(effects)
    assert effects[0].reason == WHY
    assert TaskNote("t2", "transfer_note", None) in effects


def test_return_keeps_a_failed_check_as_it_is():
    state = run(pending(), StartCheck(R, 0), FinishCheck(R, False), Return(S, WHY))
    assert state.check.status == "FAILED"


def test_return_after_an_earlier_acceptance_keeps_responsibility_and_tasks():
    before = run(accepted("t1", "t2"), Propose(R, "t2"), Escalate(S, WHY), Resolve(S, WHY))
    state = run(before, Return(S, WHY))
    assert state.responsible == R
    assert state.tasks == (Task("t1", R, transfer_state="ACCEPTED"), Task("t2", R))


@pytest.mark.parametrize("event", [
    Return(S, " "), Escalate(S, ""), Resolve(S, " "), ReassignTask(A, "t1", X, " "),
    ReassignHandoff(A, X, "")], ids=lambda e: type(e).__name__)
def test_a_blank_reason_is_refused(event):
    refused(escalated("t1") if isinstance(event, Resolve) else pending("t1"), event, INVALID)


def test_escalating_and_resolving_change_only_the_status():
    before = run(pending("t1"), Decide(R, "t1", ACCEPT))
    state, effects = effects_of(before, Escalate(R, WHY))
    assert state == replace(before, status="ESCALATED") and audits(effects) == ["ESCALATE"]
    state, effects = effects_of(state, Resolve(S, WHY))
    assert state == before and audits(effects) == ["RESOLVE"]


def test_the_overdue_job_can_escalate_and_nothing_else():
    assert run(accepted(), Escalate(SYSTEM, WHY)).status == "ESCALATED"
    refused(escalated(), Resolve(SYSTEM, WHY), "UNAUTHORIZED")


def test_an_open_check_survives_an_escalation():
    state = run(pending(), StartCheck(R, 0), Escalate(S, WHY), FinishCheck(R, True))
    assert state.check.status == "PASSED"
    refused(state, Accept(R), WRONG_STATE)
    run(state, Resolve(S, WHY), Accept(R))


# ---------------------------------------------------------------- receiver check

def test_a_check_is_bound_to_the_receiver_and_the_content():
    state, effects = effects_of(pending("t1"), StartCheck(R, 0))
    assert state.check == Check("OPEN", R, state.content_version)
    assert audits(effects) == ["CHECK_START"]


def test_starting_again_returns_the_open_check_and_ignores_the_attempts():
    state = run(pending(), StartCheck(R, 0))
    assert custody.apply(state, StartCheck(R, 3)) == (state, ())


def test_a_passed_check_is_not_replaced():
    state = passed(pending())
    assert custody.apply(state, StartCheck(R, 0)) == (state, ())


@pytest.mark.parametrize("end, status, action", [
    (FinishCheck(R, True), "PASSED", "CHECK_PASS"),
    (FinishCheck(R, False), "FAILED", "CHECK_FAIL"),
    (ReopenCheck(R), "VOID", "CHECK_VOID"),
    (ReopenCheck(R, missed=True), "FAILED", "CHECK_FAIL"),
])
def test_ending_a_check(end, status, action):
    state, effects = effects_of(run(pending(), StartCheck(R, 0)), end)
    assert state.check.status == status and audits(effects) == [action]
    refused(state, end, WRONG_STATE)


@pytest.mark.parametrize("end", [FinishCheck(R, True), ReopenCheck(R)])
def test_a_check_that_was_never_started_cannot_end(end):
    refused(pending(), end, WRONG_STATE)


def test_a_new_check_can_follow_a_failed_or_reopened_one_until_three_failures():
    for end in (FinishCheck(R, False), ReopenCheck(R)):
        state = run(pending(), StartCheck(R, 0), end)
        assert run(state, StartCheck(R, 2)).check.status == "OPEN"
        assert refused(state, StartCheck(R, 3), "CHECK_ATTEMPTS_USED") == {"failed_attempts": 3}


# ---------------------------------------------------------------- accept

def test_accept_applies_every_decision_at_once():
    before = passed(run(pending("t1", "t2", "t3"), Decide(R, "t1", ACCEPT),
                        Decide(R, "t2", DECLINE, WHY), Decide(R, "t3", QUERY, WHY)))
    assert [t.owner for t in before.tasks] == [S, S, S]
    state, effects = effects_of(before, Accept(R))
    assert (state.status, state.responsible, state.check.status) == ("ACCEPTED", R, "CONSUMED")
    assert state.tasks == (
        Task("t1", R, None, "ACCEPTED"), Task("t2", S, None, "DECLINED"),
        Task("t3", S, R, "QUERIED"))
    assert audits(effects) == ["ACCEPT", "TASK_DECLINE", "TASK_QUERY"]
    assert ownership(effects) == [OwnershipChange("t1", S, R, TOOK, R)]
    assert ownership(effects)[0].action == "TASK_ACCEPT"


def test_a_decision_can_change_until_accepting():
    state = run(pending("t1"), Decide(R, "t1", ACCEPT), Decide(R, "t1", DECLINE, WHY))
    assert task(run(passed(state), Accept(R))).owner == S


def test_accept_needs_every_task_decided():
    state = passed(run(pending("t1", "t2", "t3"), Decide(R, "t2", ACCEPT)))
    assert refused(state, Accept(R), "UNDECIDED_TASKS") == {"item_ids": ["t1", "t3"]}


@pytest.mark.parametrize("events", [
    (), (StartCheck(R, 0),), (StartCheck(R, 0), FinishCheck(R, False)),
    (StartCheck(R, 0), ReopenCheck(R)),
], ids=["none", "open", "failed", "void"])
def test_accept_needs_a_passed_check_and_does_not_name_tasks_while_it_is_missing(events):
    assert refused(run(pending("t1"), *events), Accept(R), "CHECK_REQUIRED") == {}


@pytest.mark.parametrize("change", [
    {"content_version": 9}, {"receiver": X}, {"status": "CONSUMED"}])
def test_accept_refuses_a_check_that_does_not_fit(change):
    """These states are not reachable; the guard must hold even so."""
    state = passed(pending())
    refused(replace(state, check=replace(state.check, **change)), Accept(R), "CHECK_REQUIRED")


def test_a_check_is_used_once():
    state = run(accepted(), Escalate(S, WHY), Resolve(S, WHY))
    refused(state, Accept(R), "CHECK_REQUIRED")
    run(passed(state), Accept(R))


def test_accept_leaves_a_task_offered_back_to_the_sender_alone():
    state = run(accepted("t1"), Propose(R, "t1"), Escalate(S, WHY), Resolve(S, WHY))
    refused(state, Decide(S, "t1", ACCEPT), WRONG_STATE)
    state = run(passed(state), Accept(R))
    assert state.tasks == (Task("t1", R, S, "PROPOSED"),)
    assert task(run(state, Decide(S, "t1", ACCEPT))).owner == S


# ---------------------------------------------------------------- override

@pytest.mark.parametrize("build, skipped, check", [
    (lambda: pending("t1"), ["CHECK_REQUIRED", "UNDECIDED_TASKS"], None),
    (lambda: run(pending("t1"), StartCheck(R, 0)), ["CHECK_REQUIRED", "UNDECIDED_TASKS"], "FAILED"),
    (lambda: run(pending(), StartCheck(R, 0), FinishCheck(R, False)), ["CHECK_REQUIRED"], "FAILED"),
    (lambda: passed(pending("t1")), ["UNDECIDED_TASKS"], "CONSUMED"),
    (escalated, ["ESCALATION_OPEN", "CHECK_REQUIRED"], None),
], ids=["no check", "open check", "failed check", "passed check", "escalated"])
def test_override_works_whatever_the_check_says_and_records_what_was_skipped(
        build, skipped, check):
    state, effects = effects_of(build(), Accept(R, True, WHY))
    assert (state.status, state.responsible) == ("ACCEPTED", R)
    assert (state.check and state.check.status) == check
    audit = effects[0]
    assert (audit.action, audit.reason, audit.new["skipped"]) == ("ACCEPT_OVERRIDE", WHY, skipped)


def test_override_gives_nobody_a_task_they_did_not_decide_on():
    state = run(pending("t1", "t2"), Decide(R, "t1", ACCEPT), Accept(R, True, WHY))
    assert state.tasks == (Task("t1", R, None, "ACCEPTED"), Task("t2", S, R, "PROPOSED"))
    assert task(run(state, Decide(R, "t2", ACCEPT)), "t2").owner == R


@pytest.mark.parametrize("reason", [None, "", "too short", "         x         "])
def test_override_needs_a_real_reason(reason):
    refused(pending(), Accept(R, True, reason), INVALID)


# ---------------------------------------------------------------- tasks

def test_a_decision_during_review_is_only_recorded():
    state, effects = effects_of(pending("t1"), Decide(R, "t1", QUERY, WHY))
    assert state.tasks == (Task("t1", S, R, "PROPOSED", QUERY),)
    assert effects[0].new == {"pending_decision": QUERY}
    assert effects[1] == TaskNote("t1", "transfer_note", WHY)


@pytest.mark.parametrize("decision", [DECLINE, QUERY])
def test_declining_and_querying_need_a_note(decision):
    refused(pending("t1"), Decide(R, "t1", decision), INVALID)
    refused(pending("t1"), Decide(R, "t1", decision, " "), INVALID)


def test_an_unknown_decision_is_refused():
    refused(pending("t1"), Decide(R, "t1", "MAYBE", WHY), INVALID)


@pytest.mark.parametrize("build", [lambda: draft("t1"), lambda: escalated("t1")])
def test_tasks_are_not_decided_in_a_draft_or_an_escalation(build):
    refused(build(), Decide(R, "t1", ACCEPT), WRONG_STATE)


def test_after_acceptance_a_decision_takes_effect_at_once():
    offered = run(accepted("t1", decision=DECLINE), Propose(S, "t1"))
    assert task(offered) == Task("t1", S, R, "PROPOSED")
    state, effects = effects_of(offered, Decide(R, "t1", ACCEPT))
    assert task(state) == Task("t1", R, None, "ACCEPTED")
    assert ownership(effects) == [OwnershipChange("t1", S, R, TOOK, R)]
    state, effects = effects_of(offered, Decide(R, "t1", DECLINE, WHY))
    assert task(state) == Task("t1", S, None, "DECLINED") and audits(effects) == ["TASK_DECLINE"]


def test_query_reply_accept():
    state = accepted("t1", decision=QUERY)
    refused(state, Decide(R, "t1", ACCEPT), WRONG_STATE)
    refused(state, Reply(S, "t1", " "), INVALID)
    refused(state, Propose(S, "t1"), WRONG_STATE)
    state, effects = effects_of(state, Reply(S, "t1", WHY))
    assert task(state) == Task("t1", S, R, "PROPOSED") and audits(effects) == ["TASK_REPLY"]
    assert TaskNote("t1", "reply_note", WHY) in effects
    refused(state, Reply(S, "t1", WHY), WRONG_STATE)
    assert task(run(state, Decide(R, "t1", ACCEPT))).owner == R


def test_a_query_is_not_answered_outside_an_accepted_handoff():
    refused(run(accepted("t1", decision=QUERY), Escalate(S, WHY)), Reply(S, "t1", WHY), WRONG_STATE)


def test_the_receiver_can_offer_a_task_back_to_the_sender():
    state = run(accepted("t1"), Propose(R, "t1"))
    assert task(state) == Task("t1", R, S, "PROPOSED")
    refused(state, Propose(R, "t1"), WRONG_STATE)


def test_an_owner_put_in_by_an_admin_offers_to_the_receiver():
    state = run(accepted("t1"), ReassignTask(A, "t1", X, WHY), Propose(X, "t1"))
    assert task(state) == Task("t1", X, R, "PROPOSED")


def test_a_draft_or_reviewed_task_cannot_be_proposed_by_hand():
    refused(draft("t1"), Propose(S, "t1"), WRONG_STATE)
    refused(pending("t1"), Propose(S, "t1"), WRONG_STATE)


def test_nothing_is_proposed_to_an_inactive_user():
    declined = accepted("t1", decision=DECLINE)
    handed_over = run(declined, ReassignHandoff(A, X, WHY), Deactivate(A, R))
    refused(handed_over, Propose(S, "t1"), INVALID)
    queried = run(accepted("t1", decision=QUERY), ReassignHandoff(A, X, WHY), Deactivate(A, R))
    refused(queried, Reply(S, "t1", WHY), INVALID)


@pytest.mark.parametrize("status, done", [("OPEN", False), ("IN_PROGRESS", False),
                                          ("COMPLETED", True)])
def test_work_status(status, done):
    state = run(accepted("t1"), SetTaskStatus(R, "t1", status))
    assert task(state).done is done
    refused(accepted("t1"), SetTaskStatus(R, "t1", "PAUSED"), INVALID)


def test_a_finished_task_is_no_longer_on_offer():
    state = run(accepted("t1"), Propose(R, "t1"), SetTaskStatus(R, "t1", "COMPLETED"))
    assert task(state) == Task("t1", R, done=True)
    refused(state, Decide(S, "t1", ACCEPT), FORBIDDEN)
    refused(state, Propose(R, "t1"), WRONG_STATE)
    refused(state, ReassignTask(A, "t1", X, WHY), WRONG_STATE)


def test_a_finished_task_reopens_only_for_an_active_owner():
    state = run(accepted("t1"), ReassignTask(A, "t1", X, WHY), SetTaskStatus(X, "t1", "COMPLETED"))
    run(state, SetTaskStatus(X, "t1", "OPEN"))
    refused(run(state, Deactivate(A, X)), SetTaskStatus(A, "t1", "OPEN"), WRONG_STATE)


# ---------------------------------------------------------------- complete

def test_complete_needs_every_task_done():
    state = run(accepted("t1", "t2"), SetTaskStatus(R, "t1", "COMPLETED"))
    assert refused(state, Complete(R), "OPEN_ITEMS") == {"item_ids": ["t2"]}
    state, effects = effects_of(run(state, SetTaskStatus(R, "t2", "COMPLETED")), Complete(R))
    assert state.status == "COMPLETED" and audits(effects) == ["COMPLETE"]


# ---------------------------------------------------------------- admin

def test_an_admin_reassigns_a_task_with_one_record():
    state, effects = effects_of(accepted("t1"), ReassignTask(A, "t1", X, WHY))
    assert task(state) == Task("t1", X) and state.responsible == R
    assert effects == (OwnershipChange("t1", R, X, REASSIGNED, A, WHY),)
    assert effects[0].action == "TASK_REASSIGN"


def test_reassigning_keeps_an_offer_to_somebody_else_and_ends_one_to_the_new_owner():
    before = run(pending("t1"), Decide(R, "t1", ACCEPT))
    assert task(run(before, ReassignTask(A, "t1", X, WHY))) == Task(
        "t1", X, R, "PROPOSED", ACCEPT)
    assert task(run(before, ReassignTask(A, "t1", R, WHY))) == Task("t1", R)


def test_a_task_reassigned_away_from_the_receiver_in_a_draft_is_proposed_again():
    state = run(draft(), AddTask(R, "t1"), ReassignTask(A, "t1", S, WHY))
    assert task(state) == Task("t1", S, R, "PROPOSED")


def test_reassigning_a_handoff_moves_responsibility_and_open_tasks_together():
    before = run(accepted("t1", "t2"), SetTaskStatus(R, "t2", "COMPLETED"), AddTask(S, "t3"))
    state, effects = effects_of(before, ReassignHandoff(A, X, WHY))
    assert state.responsible == X
    assert [t.owner for t in state.tasks] == [X, R, S]
    assert audits(effects) == ["REASSIGN"]
    assert ownership(effects) == [OwnershipChange("t1", R, X, REASSIGNED, A, WHY)]


def test_the_new_owner_must_be_active_and_new():
    state = without(accepted("t1"), X)
    refused(state, ReassignTask(A, "t1", X, WHY), INVALID)
    refused(state, ReassignHandoff(A, X, WHY), INVALID)
    refused(state, ReassignTask(A, "t1", R, WHY), INVALID)
    refused(state, ReassignHandoff(A, R, WHY), INVALID)


def test_a_person_with_open_work_cannot_be_deactivated():
    state = accepted("t1", decision=DECLINE)
    assert refused(state, Deactivate(A, S), "OWNS_OPEN_WORK") == {
        "item_ids": ["t1"], "responsible": False}
    assert refused(state, Deactivate(A, R), "OWNS_OPEN_WORK") == {
        "item_ids": [], "responsible": True}
    state = run(state, ReassignTask(A, "t1", R, WHY), Deactivate(A, S))
    assert S not in state.active
    state = run(state, ReassignHandoff(A, X, WHY), Deactivate(A, R))
    assert state.active == {X, A}
    assert R in run(state, Activate(A, R)).active


def test_finished_work_does_not_block_a_deactivation():
    state = run(completed(), Deactivate(A, R))
    assert R not in state.active


# ---------------------------------------------------------------- stored history

def test_history_of_a_task_is_one_unbroken_chain():
    state, changes = draft(), []
    for event in (AddTask(S, "t1"), Submit(S, (), ()), Decide(R, "t1", ACCEPT),
                  Accept(R, True, WHY), ReassignTask(A, "t1", X, WHY)):
        state, effects = effects_of(state, event)
        changes += ownership(effects)
    assert [(c.from_owner, c.to_owner) for c in changes] == [(None, S), (S, R), (R, X)]
    assert history_problems(state, changes) == []
    assert history_problems(state, changes[:-1])
    assert history_problems(state, changes[:1] + changes[2:])
    assert history_problems(state, changes + changes[-1:])
