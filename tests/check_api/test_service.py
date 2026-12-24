"""What the handoff services call, the lock helpers and the missed-facts counts."""

import pytest

from app.api.check_lock import ensure_not_locked, locked_stub
from app.dependencies import CurrentUser
from app.exceptions import CheckInProgress
from app.models.audit_log import AuditActionEnum, AuditLog
from app.services.check_service import CheckService
from tests import helpers


def service(api, handoff_id):
    return CheckService(api.db), api.row(handoff_id)


def test_pass_is_used_once_and_only_flushed(api):
    handoff_id = api.handoff()
    checks, handoff = service(api, handoff_id)
    assert not checks.has_passed(handoff, api.receiver_id)
    assert not checks.consume_passed(handoff, api.receiver_id)
    check = api.run(api.start(handoff_id).json())

    checks, handoff = service(api, handoff_id)
    assert checks.has_passed(handoff, api.receiver_id)
    assert not checks.has_passed(handoff, api.sender_id)
    assert not checks.consume_passed(handoff, api.sender_id)
    assert checks.consume_passed(handoff, api.receiver_id)
    assert not checks.consume_passed(handoff, api.receiver_id)
    api.db.rollback()
    assert api.check_row(check["id"]).status.value == "PASSED"


def test_pass_on_old_content_does_not_count(api):
    handoff_id = api.handoff()
    api.run(api.start(handoff_id).json())
    api.row(handoff_id).content_version += 1
    api.db.commit()
    checks, handoff = service(api, handoff_id)
    assert not checks.has_passed(handoff, api.receiver_id)
    assert not checks.consume_passed(handoff, api.receiver_id)
    assert checks.summary(handoff).passed is False


def test_summary_and_void_open(api):
    handoff_id = api.handoff()
    api.reopen(api.start(handoff_id).json()["id"])
    api.run(api.start(handoff_id).json(), wrong=(0,))
    open_id = api.start(handoff_id).json()["id"]

    checks, handoff = service(api, handoff_id)
    assert checks.open_check_id(handoff_id, api.receiver_id) == open_id
    assert checks.open_check_id(handoff_id, api.sender_id) is None
    assert checks.summary(handoff).model_dump() == {
        "open_check_id": open_id, "passed": False, "failed_count": 1,
        "void_count": 1, "attempts_left": 2}

    checks.void_open(handoff, "Returned to the sender")
    api.db.commit()
    assert api.check_row(open_id).status.value == "VOID"
    log = api.db.query(AuditLog).filter_by(
        entity_id=open_id, action=AuditActionEnum.CHECK_VOID).one()
    assert log.reason == "Returned to the sender" and log.user_id is None


def test_void_open_also_voids_an_unused_pass(api):
    handoff_id = api.handoff()
    check = api.run(api.start(handoff_id).json())
    checks, handoff = service(api, handoff_id)
    checks.void_open(handoff, "Returned to the sender")
    api.db.commit()
    assert api.check_row(check["id"]).status.value == "VOID"
    assert not checks.has_passed(api.row(handoff_id), api.receiver_id)


def test_lock_helpers(api):
    handoff_id = api.handoff()
    receiver = CurrentUser(api.receiver_id, "receiver@example.com", "admin")  # no exemption
    sender = CurrentUser(api.sender_id, "sender@example.com", "doctor")
    ensure_not_locked(api.db, api.row(handoff_id), receiver)
    check_id = api.start(handoff_id).json()["id"]

    ensure_not_locked(api.db, api.row(handoff_id), sender)
    with pytest.raises(CheckInProgress) as refused:
        ensure_not_locked(api.db, api.row(handoff_id), receiver)
    assert refused.value.status_code == 423
    assert refused.value.detail["details"] == {"check_id": check_id}
    assert locked_stub(api.row(handoff_id), "Synthetic Patient", check_id).model_dump() == {
        "id": handoff_id, "patient_name": "Synthetic Patient", "status": "PENDING_REVIEW",
        "locked": True, "check_id": check_id}

    api.reopen(check_id)
    ensure_not_locked(api.db, api.row(handoff_id), receiver)


def test_missed_facts_counts_first_answers_of_my_handoffs(api):
    client = api.client
    assert client.get("/me/missed-facts", headers=api.sender).json() == {
        "total_checks": 0, "by_kind": []}
    api.run(api.start(api.handoff(3)).json(), wrong=(0,))  # with a follow-up
    api.run(api.start(api.handoff(2)).json())

    response = client.get("/me/missed-facts", headers=api.sender)
    body = response.json()
    assert body["total_checks"] == 2
    assert sum(row["asked"] for row in body["by_kind"]) == 5
    assert sum(row["missed"] for row in body["by_kind"]) == 1
    assert all(set(row) == {"kind", "field", "asked", "missed"} for row in body["by_kind"])
    assert api.receiver_id not in response.text and "receiver@" not in response.text

    for headers in (api.receiver, helpers.user(client, "other@example.com")[1]):
        assert client.get("/me/missed-facts", headers=headers).json()["total_checks"] == 0
