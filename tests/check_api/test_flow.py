"""A whole check through the API: what it shows, how it ends, what it records."""

import json

import pytest

from app.models.audit_log import AuditLog
from app.models.receiver_check import ReceiverCheckQuestion
from app.services.check_service import CheckService
from tests import helpers
from tests.check_api.conftest import correct_option, wrong_option

CHECK_KEYS = {"id", "handoff_id", "status", "asked", "budget", "question"}
QUESTION_KEYS = {"id", "prompt", "is_follow_up", "options"}


def rows(db, check_id):
    db.expire_all()
    return db.query(ReceiverCheckQuestion).filter_by(check_id=check_id).all()


def assert_shows_only_current(db, check: dict, source_line=None):
    assert set(check) == CHECK_KEYS
    text = json.dumps(check)
    question = check["question"]
    current = None if question is None else question["id"]
    if question is not None:
        assert set(question) == QUESTION_KEYS
        assert all(set(o) == {"id", "text"} for o in question["options"])
        assert question["options"][-1]["text"] == "I am not sure"
    for row in rows(db, check["id"]):
        if row.id == current:
            continue
        assert row.id not in text
        assert row.correct_option_id not in text
        if row.asked_at is None:
            assert row.prompt not in text


@pytest.mark.parametrize("facts", [2, 3, 4])
def test_no_response_shows_answers_or_later_questions(api, facts):
    handoff_id = api.handoff(facts)
    check = api.start(handoff_id).json()
    assert check["budget"] == facts and check["asked"] == 1 and check["status"] == "OPEN"
    step = 0
    while check["question"] is not None:
        assert_shows_only_current(api.db, check)
        assert api.get(check["id"]).json() == check
        assert api.start(handoff_id).json() == check  # a refresh returns the same one
        question = check["question"]
        miss = step % 2 == 0
        step += 1
        pick = wrong_option if miss else correct_option
        option = pick(api.db, question["id"])
        body = api.answer(check["id"], question["id"], option).json()
        assert set(body) == {"correct", "source_line", "check"}
        assert body["correct"] is not miss
        assert (body["source_line"] is None) is not miss
        check = body["check"]
    assert_shows_only_current(api.db, check)


@pytest.mark.parametrize("facts, wrong, status", [
    (2, (), "PASSED"), (2, (0,), "FAILED"),
    (3, (), "PASSED"), (3, (1,), "FAILED"),
    (4, (), "PASSED"), (4, (2,), "FAILED"), (4, (0, 3), "FAILED"),
])
def test_only_first_answers_decide(api, facts, wrong, status):
    check = api.run(api.start(api.handoff(facts)).json(), wrong)
    assert check["status"] == status and check["asked"] == facts
    row = api.check_row(check["id"])  # stored, not rolled back
    assert row.status.value == status
    assert row.first_correct == facts - len(wrong)
    assert row.finished_at is not None
    missed = [q for q in rows(api.db, check["id"])
              if q.is_correct is False and not q.is_follow_up]
    assert len(missed) == len(wrong)


def test_answering_changes_nothing_on_the_handoff(api):
    handoff_id = api.handoff()
    before = api.row(handoff_id)
    before = (before.version, before.content_version, before.updated_at)
    first = api.start(handoff_id).json()
    api.reopen(first["id"])
    api.run(api.start(handoff_id).json(), wrong=(0,))
    after = api.row(handoff_id)
    assert (after.version, after.content_version, after.updated_at) == before


def test_stale_foreign_and_unknown_answers(api):
    check = api.start(api.handoff(3)).json()
    other = api.start(api.handoff(3)).json()
    first = check["question"]
    option = first["options"][0]["id"]
    later = next(r.id for r in rows(api.db, check["id"]) if r.asked_at is None)
    for question_id in ("0" * 16, later, other["question"]["id"]):
        response = api.answer(check["id"], question_id, option)
        assert response.status_code == 409
        assert response.json() == {"error": "NOT_CURRENT_QUESTION",
                                   "message": response.json()["message"]}
    response = api.answer(check["id"], first["id"], other["question"]["options"][0]["id"])
    assert response.status_code == 422 and response.json()["error"] == "UNKNOWN_OPTION"
    assert all(r.selected_option_id is None for r in rows(api.db, check["id"]))

    chosen = correct_option(api.db, first["id"])
    assert api.answer(check["id"], first["id"], chosen).status_code == 200
    again = api.answer(check["id"], first["id"], wrong_option(api.db, first["id"]))
    assert again.status_code == 409
    assert api.db.get(ReceiverCheckQuestion, first["id"]).selected_option_id == chosen

    finished = api.run(api.get(check["id"]).json())
    assert api.answer(finished["id"], first["id"], chosen).status_code == 409


def test_three_failures_per_content_version(api):
    handoff_id = api.handoff()
    for _ in range(2):  # giving up does not count
        api.reopen(api.start(handoff_id).json()["id"])
    for _ in range(3):
        assert api.run(api.start(handoff_id).json(), wrong=(0,))["status"] == "FAILED"
    response = api.start(handoff_id)
    assert response.status_code == 409
    assert response.json()["error"] == "CHECK_ATTEMPTS_USED"

    api.row(handoff_id).content_version += 1
    api.db.commit()
    assert api.start(handoff_id).status_code == 200


def test_reopen_voids_and_the_next_check_asks_something_else(api):
    handoff_id = api.handoff(4)
    first = api.start(handoff_id).json()
    seen = {(r.fact_ref, r.field) for r in rows(api.db, first["id"]) if r.asked_at}
    response = api.reopen(first["id"])
    assert response.status_code == 200
    assert response.json()["status"] == "VOID" and response.json()["question"] is None
    assert api.reopen(first["id"]).status_code == 409
    question = first["question"]
    assert api.answer(first["id"], question["id"],
                      question["options"][0]["id"]).status_code == 409

    second = api.start(handoff_id).json()
    assert second["id"] != first["id"]
    again = {(r.fact_ref, r.field) for r in rows(api.db, second["id"])
             if not r.is_follow_up and r.kind != "CONTINGENCY"}
    # each prompt of a contingency quotes the answer of its other field, so after one of
    # them has been read the same one is asked again rather than a question already shown
    assert not again & seen


def test_reopening_after_a_miss_counts_as_a_failed_check(api):
    """Else a receiver could guess, give up at every miss and never run out of checks."""
    handoff_id = api.handoff(4)
    for used in (1, 2, 3):
        check = api.start(handoff_id).json()
        first = check["question"]["id"]
        assert api.answer(check["id"], first, wrong_option(api.db, first)).status_code == 200
        response = api.reopen(check["id"])
        assert response.status_code == 200 and response.json()["status"] == "FAILED"
        assert api.check_row(check["id"]).finished_at is not None
        assert CheckService(api.db).summary(api.row(handoff_id)).failed_count == used
    assert api.start(handoff_id).json()["error"] == "CHECK_ATTEMPTS_USED"


def test_reopening_after_right_answers_only_does_not_count(api):
    handoff_id = api.handoff(4)
    check = api.start(handoff_id).json()
    first = check["question"]["id"]
    api.answer(check["id"], first, correct_option(api.db, first))
    assert api.reopen(check["id"]).json()["status"] == "VOID"


def test_a_passed_check_is_returned_not_replaced(api):
    handoff_id = api.handoff()
    passed = api.run(api.start(handoff_id).json())
    assert api.start(handoff_id).json() == passed
    assert api.reopen(passed["id"]).status_code == 409


@pytest.mark.parametrize("who", ["sender", "third", "admin"])
def test_only_the_receiver(api, who):
    handoff_id = api.handoff()
    check = api.start(handoff_id).json()
    question = check["question"]
    option = question["options"][0]["id"]
    headers = api.sender if who == "sender" else helpers.user(
        api.client, f"{who}@example.com", "admin" if who == "admin" else "doctor")[1]

    assert api.start(handoff_id, headers).status_code == 403
    for response, unknown in (
        (api.get(check["id"], headers), api.get("0" * 32, headers)),
        (api.answer(check["id"], question["id"], option, headers),
         api.answer("0" * 32, question["id"], option, headers)),
        (api.reopen(check["id"], headers), api.reopen("0" * 32, headers)),
    ):
        assert response.status_code == 404
        assert response.json() == unknown.json()  # no hint that it exists
    assert api.check_row(check["id"]).status.value == "OPEN"


def test_signed_out_and_unknown_handoff(api):
    assert api.client.post(f"/handoffs/{api.handoff()}/checks").status_code == 401
    assert api.client.get("/me/missed-facts").status_code == 401
    assert api.start("nothing").status_code == 404


@pytest.mark.parametrize("status", ["DRAFT", "ACCEPTED", "ESCALATED", "COMPLETED"])
def test_only_in_review_but_reopen_always_frees(api, status):
    handoff_id = api.handoff()
    check = api.start(handoff_id).json()
    question = check["question"]
    api.row(handoff_id).status = status
    api.db.commit()
    for response in (api.start(handoff_id), api.get(check["id"]),
                     api.answer(check["id"], question["id"], question["options"][0]["id"])):
        assert response.status_code == 409
        assert question["prompt"] not in response.text
    assert api.reopen(check["id"]).json()["status"] == "VOID"


def test_audit_holds_statuses_only(api):
    handoff_id = api.handoff()
    api.reopen(api.start(handoff_id).json()["id"])
    failed = api.run(api.start(handoff_id).json(), wrong=(0,))
    passed = api.run(api.start(handoff_id).json())
    api.db.expire_all()
    logs = api.db.query(AuditLog).filter_by(entity_type="RECEIVER_CHECK").all()
    assert sorted(log.action.value for log in logs) == sorted(
        ["CHECK_START"] * 3 + ["CHECK_VOID", "CHECK_FAIL", "CHECK_PASS"])
    for log in logs:
        assert log.user_id == api.receiver_id
        assert set(log.old_values or {}) <= {"status"}
        assert set(log.new_values) == {"status", "handoff_id", "content_version"}
        assert log.reason is None
    assert {failed["id"], passed["id"]} <= {log.entity_id for log in logs}


# ---------------------------------------------------------------- after an override

def back_to_review(api, handoff_id):
    """Everything here is open to the receiver alone."""
    for path, body in (("accept", {"override": True, "reason": "urgent bedside care"}),
                       ("escalate", {"reason": "please review"}),
                       ("resolve-escalation", {"action_taken": "reviewed"})):
        response = api.client.post(f"/handoffs/{handoff_id}/{path}", headers=api.receiver, json=body)
        assert response.status_code == 200, response.text


def test_an_override_during_a_check_uses_up_an_attempt(api):
    """It was void before, so override, escalate, resolve and start again never ran out."""
    handoff_id = api.handoff()
    for used in (1, 2, 3):
        check = api.start(handoff_id).json()
        back_to_review(api, handoff_id)
        assert api.check_row(check["id"]).status.value == "FAILED"
        summary = api.client.get(f"/handoffs/{handoff_id}", headers=api.sender).json()["check"]
        assert (summary["failed_count"], summary["attempts_left"]) == (used, 3 - used)
    refused = api.start(handoff_id)
    assert (refused.status_code, refused.json()["error"]) == (409, "CHECK_ATTEMPTS_USED")
    # urgent care is never blocked
    back_to_review(api, handoff_id)


def test_a_receiver_is_not_asked_about_tasks_they_added(api):
    handoff_id = api.handoff(4)
    back_to_review(api, handoff_id)
    api.client.post(f"/handoffs/{handoff_id}/accept", headers=api.receiver,
                    json={"override": True, "reason": "urgent bedside care"})
    for who, title in ((api.receiver, "Own marker test"), (api.sender, "Repeat potassium")):
        response = api.client.post(f"/handoffs/{handoff_id}/items", headers=who,
                                   json={"title": title, "item_type": "LAB_TEST"})
        assert response.status_code == 201, response.text
    items = {i["title"]: i["id"] for i in api.client.get(
        f"/handoffs/{handoff_id}/items", headers=api.sender).json()["items"]}
    for path, body in (("escalate", {"reason": "please review"}),
                       ("resolve-escalation", {"action_taken": "reviewed"})):
        api.client.post(f"/handoffs/{handoff_id}/{path}", headers=api.receiver, json=body)

    asked = set()
    for _ in range(3):
        check = api.start(handoff_id).json()
        api.run(check, wrong=(0, 1))
        asked |= {q.fact_ref for q in api.db.query(ReceiverCheckQuestion)
                  .filter_by(check_id=check["id"])}
    assert f"items[{items['Own marker test']}]" not in asked
    assert f"items[{items['Repeat potassium']}]" in asked
