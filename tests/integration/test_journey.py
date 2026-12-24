"""Whole journeys through the API, from the first draft to the last change."""

import pytest

from tests import helpers
from tests.integration.common import Ward, ok, refused


@pytest.fixture
def ward(client, db_session):
    return Ward(client, db_session)


def test_from_draft_to_completed(ward):
    url = ward.create()
    ids = ward.ids
    draft = ward.handoff(url)
    assert (draft["status"], draft["responsible_id"]) == ("DRAFT", ids["sender"])
    assert len(draft["facts"]) == 3

    warnings = refused(ward.call("sender", "POST", f"{url}/submit", {}),
                       409, "WARNINGS_NOT_ACKNOWLEDGED")["warnings"]
    assert "VAGUE_WORDING" in [w["code"] for w in warnings]
    sent = ward.submit(url)
    assert sent["status"] == "PENDING_REVIEW"
    assert {(a["code"], a["field"]) for a in sent["acknowledged_warnings"]} == {
        (w["code"], w["field"]) for w in warnings}

    assert ward.handoff(url, "receiver")["facts"] == sent["facts"]
    for title in ("Repeat chest film", "Ring the family"):
        task = ward.decide(url, title, "ACCEPT")
        # recorded, not yet in effect
        assert (task["owner_id"], task["pending_decision"]) == (ids["sender"], "ACCEPT")

    check = ward.start_check(url)
    refused(ward.call("receiver", "GET", url), 423, "CHECK_IN_PROGRESS")
    first = ward.answer(check, right=False)
    assert first["correct"] is False and first["source_line"]
    failed = ward.finish(first["check"])
    assert failed["status"] == "FAILED"
    seen = ward.handoff(url, "receiver")["check"]
    assert (seen["failed_count"], seen["attempts_left"], seen["passed"]) == (1, 2, False)
    refused(ward.accept(url), 409, "CHECK_REQUIRED")

    ward.pass_check(url)
    accepted = ok(ward.accept(url))
    assert (accepted["status"], accepted["responsible_id"]) == ("ACCEPTED", ids["receiver"])
    assert accepted["override"] is None and accepted["accepted_at"]
    assert {t["owner_id"] for t in ward.items(url).values()} == {ids["receiver"]}

    refused(ward.call("receiver", "POST", f"{url}/complete"), 409, "OPEN_ITEMS")
    ward.complete_tasks(url)
    done = ok(ward.call("receiver", "POST", f"{url}/complete"))
    assert done["status"] == "COMPLETED" and done["completed_at"]

    missed = ok(ward.call("sender", "GET", "/me/missed-facts"))
    assert missed["total_checks"] == 2
    assert sum(row["missed"] for row in missed["by_kind"]) == 1


def test_override_with_undecided_tasks(ward):
    url = ward.create()
    ward.submit(url)

    refused(ward.accept(url, override=True, reason="short"), 422, "VALIDATION_ERROR")
    reason = "Patient deteriorating, no time for the check"
    accepted = ok(ward.accept(url, override=True, reason=reason))

    assert accepted["status"] == "ACCEPTED"
    assert accepted["override"]["reason"] == reason
    assert accepted["override"]["skipped"] == ["CHECK_REQUIRED", "UNDECIDED_TASKS"]
    assert ward.handoff(url)["override"] == accepted["override"]
    # nobody was given a task they had not taken; it can still be taken afterwards
    task = ward.items(url)["Ring the family"]
    assert (task["owner_id"], task["transfer_state"]) == (ward.ids["sender"], "PROPOSED")
    task = ward.decide(url, "Ring the family", "ACCEPT")
    assert task["owner_id"] == ward.ids["receiver"]


def test_return_and_resubmit(ward):
    url = ward.create()
    ward.submit(url)
    ward.decide(url, "Ring the family", "ACCEPT")
    ward.pass_check(url)

    back = ok(ward.call("receiver", "POST", f"{url}/return", {"reason": "Dose looks wrong"}))
    assert back["status"] == "DRAFT" and back["is_ready"] is False
    assert back["check"]["passed"] is False and back["acknowledged_warnings"] == []
    assert ward.items(url)["Ring the family"]["pending_decision"] is None

    changed = ok(ward.call("sender", "PATCH", url, {"additional_notes": "Dose confirmed."}))
    assert changed["content_version"] > back["content_version"]
    assert ward.submit(url)["status"] == "PENDING_REVIEW"
    # the pass before the return does not count
    refused(ward.accept(url), 409, "CHECK_REQUIRED")
    ward.pass_check(url)
    refused(ward.accept(url), 409, "UNDECIDED_TASKS")
    for title in ward.items(url):
        ward.decide(url, title, "ACCEPT")
    assert ok(ward.accept(url))["status"] == "ACCEPTED"


def test_decline_and_propose_again(ward):
    url = ward.create(tasks=("Ring the family",))
    ward.submit(url)
    ward.decide(url, "Ring the family", "DECLINE", "Day team should do this")
    ward.pass_check(url)
    ok(ward.accept(url))

    task = ward.items(url)["Ring the family"]
    assert (task["owner_id"], task["transfer_state"]) == (ward.ids["sender"], "DECLINED")
    assert task["transfer_note"] == "Day team should do this"
    task = ok(ward.call("sender", "POST", f"{url}/items/{task['id']}/propose"))
    assert (task["proposed_to"], task["transfer_state"]) == (ward.ids["receiver"], "PROPOSED")
    assert [t["id"] for t in
            ok(ward.call("receiver", "GET", "/me/tasks"))["proposed"]] == [task["id"]]
    assert ward.decide(url, "Ring the family", "ACCEPT")["owner_id"] == ward.ids["receiver"]


def test_query_and_reply(ward):
    url = ward.create(tasks=("Ring the family",))
    ward.submit(url)
    ward.decide(url, "Ring the family", "QUERY", "Which number?")
    ward.pass_check(url)
    ok(ward.accept(url))

    task = ward.items(url)["Ring the family"]
    assert (task["owner_id"], task["transfer_state"]) == (ward.ids["sender"], "QUERIED")
    task = ok(ward.call("sender", "POST", f"{url}/items/{task['id']}/reply",
                        {"note": "The daughter, listed first"}))
    assert (task["transfer_state"], task["reply_note"]) == (
        "PROPOSED", "The daughter, listed first")
    assert ward.decide(url, "Ring the family", "ACCEPT")["owner_id"] == ward.ids["receiver"]


def test_escalate_and_resolve(ward):
    url = ward.create(tasks=())
    ward.submit(url)

    raised = ok(ward.call("receiver", "POST", f"{url}/escalate", {"reason": "New chest pain"}))
    assert raised["handoff_status"] == "ESCALATED"
    refused(ward.call("receiver", "POST", f"{url}/escalate", {"reason": "Again"}),
            409, "INVALID_STATE_TRANSITION")
    resolved = ok(ward.call("sender", "POST", f"{url}/resolve-escalation",
                            {"action_taken": "Seen by the registrar"}))
    assert resolved["status"] == "PENDING_REVIEW"
    ward.pass_check(url)
    assert ok(ward.accept(url))["status"] == "ACCEPTED"


def test_admin_reassigns_and_then_deactivates(ward):
    url = ward.create()
    ward.submit(url)
    for title in ward.items(url):
        ward.decide(url, title, "ACCEPT")
    ward.pass_check(url)
    ok(ward.accept(url))
    deactivate = ("PATCH", f"/users/{ward.ids['receiver']}", {"is_active": False})

    details = refused(ward.call("admin", *deactivate), 409, "OWNS_OPEN_WORK")
    assert len(details["item_ids"]) == 2 and len(details["responsible"]) == 1

    moved = ok(ward.call("admin", "POST", f"{url}/reassign",
                         {"to": ward.ids["colleague"], "reason": "Off sick"}))
    assert moved["responsible_id"] == ward.ids["colleague"]
    assert {t["owner_id"] for t in ward.items(url).values()} == {ward.ids["colleague"]}

    assert ok(ward.call("admin", *deactivate))["is_active"] is False
    refused(ward.call("receiver", "GET", url), 401, "UNAUTHORIZED")
    refused(ward.client.post("/auth/login", json={
        "email": "receiver@example.com", "password": helpers.PASSWORD}),
        401, "INVALID_CREDENTIALS")

    ward.complete_tasks(url)
    assert ok(ward.call("colleague", "POST", f"{url}/complete"))["status"] == "COMPLETED"
