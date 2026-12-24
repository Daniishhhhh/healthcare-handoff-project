"""The state machine, the gate and the audit trail."""

from datetime import datetime, timedelta

import pytest

from app import policy
from app.models.audit_log import AuditLog
from app.models.escalation_event import EscalationEvent
from app.models.handoff import Handoff, HandoffStatusEnum
from app.models.handoff_item import HandoffItem, ItemTypeEnum
from app.models.user import User
from app.services.escalation_service import EscalationService
from app.services.handoff_service import HandoffService
from tests import helpers
from tests.helpers import World

@pytest.fixture
def world(file_client):
    return World(file_client)


def post(world, path, headers, body=None):
    return world.client.post(f"{world.url}/{path}", json=body, headers=headers)


def check(world):
    return post(world, "readiness-check", world.sender).json()


@pytest.mark.parametrize("expected_version", [None, 1])
def test_accept_after_the_receiver_was_changed_mid_request(file_sessions, world, monkeypatch, expected_version):
    """Two sessions: the sender re-addresses and submits the draft between the
    route's receiver check and the service's own read of the handoff."""
    other_id, _ = helpers.user(world.client, "other@example.com", "doctor")
    original = policy.require_receiver

    def pass_then_lose_race(user, handoff):
        original(user, handoff)
        monkeypatch.setattr(policy, "require_receiver", original)
        with file_sessions() as db:
            service = HandoffService(db)
            service.update_handoff(world.handoff_id, world.sender_id, assigned_to=other_id)
            service.submit_handoff(world.handoff_id, world.sender_id)
            db.commit()

    monkeypatch.setattr(policy, "require_receiver", pass_then_lose_race)
    r = post(world, "accept", world.receiver, {"expected_version": expected_version})

    after = world.handoff()
    with file_sessions() as db:
        last = db.query(AuditLog).filter_by(entity_id=world.handoff_id).order_by(AuditLog.created_at.desc()).first()
        audit = (last.old_values, last.new_values, last.user_id)
    print("RACE", expected_version, r.status_code, r.json().get("error"), after["status"])
    assert r.status_code in (403, 409), str((
        "HTTP", r.status_code, "status", after["status"], "assigned_to", after["assigned_to"],
        "old receiver", world.receiver_id, "new receiver", other_id, "last audit row", audit))


def test_receiver_alone_cannot_take_an_unsubmitted_draft(world):
    """escalate + resolve is a way round the sender-only submit."""
    escalate = post(world, "escalate", world.receiver, {"reason": "r"})
    resolve = post(world, "resolve-escalation", world.receiver, {"action_taken": "r"})
    accept = post(world, "accept", world.receiver)
    assert world.handoff()["status"] != "ACCEPTED", [x.status_code for x in (escalate, resolve, accept)]


def test_a_draft_that_fails_the_gate_cannot_reach_review(world):
    world.client.patch(world.url, json={"diagnosis_summary": "Check soon"}, headers=world.sender)
    assert post(world, "submit", world.sender).status_code == 409
    post(world, "escalate", world.sender, {"reason": "r"})
    post(world, "resolve-escalation", world.sender, {"action_taken": "r"})
    assert world.handoff()["status"] != "PENDING_REVIEW", check(world)["failures"]


def try_to_recover(world, item=None):
    """Everything the API offers to sender and receiver. True if it can be accepted or edited."""
    fix = {"diagnosis_summary": "Stable, awaiting discharge.", "follow_up_deadline": helpers.future()}
    log = []

    def attempt(name, r):
        log.append((name, r.status_code, r.json().get("error")))
        return r.status_code == 200

    for _ in range(2):
        if item:
            url = f"{world.url}/items/{item['id']}"
            attempt("PATCH item text", world.client.patch(url, json={
                "status": "OPEN", "description": "A long enough and precise rationale.", "due_date": helpers.future()}, headers=world.sender))
            attempt("finish item", world.client.patch(url, json={"status": "COMPLETED"}, headers=world.sender))
            attempt("DELETE item", world.client.delete(url, headers=world.sender))
        attempt("PATCH handoff", world.client.patch(world.url, json=fix, headers=world.sender))
        attempt("submit", post(world, "submit", world.sender))
        if attempt("accept", post(world, "accept", world.receiver)):
            return True, log
        attempt("escalate", post(world, "escalate", world.sender, {"reason": "stuck"}))
        attempt("resolve", post(world, "resolve-escalation", world.sender, {"action_taken": "tried"}))
        if attempt("accept", post(world, "accept", world.receiver)):
            return True, log
    return False, log


BAD_ITEMS = {
    "medication": dict(item_type="MEDICATION", title="Amoxicillin"),
    "lab": dict(item_type="LAB_TEST", title="FBC"),
    "vague": dict(item_type="OTHER", title="Wound", description="Dressing ASAP"),
}


@pytest.mark.parametrize("when", ["DRAFT", "PENDING_REVIEW"])
@pytest.mark.parametrize("kind", BAD_ITEMS)
def test_an_incomplete_item_does_not_kill_the_handoff(world, kind, when):
    """The API accepts the item (201), then nothing can correct, remove or finish it out of the way."""
    if when == "PENDING_REVIEW":
        assert post(world, "submit", world.sender).status_code == 200
    item = world.add_item(**BAD_ITEMS[kind])
    recovered, log = try_to_recover(world, item)
    assert recovered, str((world.handoff()["status"], check(world)["failures"], log))


def set_deadline_passed(file_sessions, world):
    """Time passing: the follow-up deadline was valid when sent and is now an hour ago."""
    with file_sessions() as db:
        db.get(Handoff, world.handoff_id).follow_up_deadline = datetime.utcnow() - timedelta(hours=1)
        db.commit()


@pytest.mark.parametrize("before", ["PENDING_REVIEW", "ACCEPTED"])
def test_a_passed_deadline_does_not_kill_the_handoff(file_sessions, world, before):
    assert post(world, "submit", world.sender).status_code == 200
    if before == "ACCEPTED":
        world.accept_only()
    set_deadline_passed(file_sessions, world)
    if before == "ACCEPTED":
        assert post(world, "escalate", world.sender, {"reason": "overdue"}).status_code == 200
        assert post(world, "resolve-escalation", world.sender, {"action_taken": "called"}).status_code == 200
    recovered, log = try_to_recover(world)
    assert recovered, str((world.handoff()["status"], check(world)["failures"], log))


def test_a_deactivated_receiver_does_not_strand_the_handoff(file_sessions, world):
    """Gate and submit should notice nobody can accept; nobody can re-address it afterwards."""
    with file_sessions() as db:
        db.get(User, world.receiver_id).is_active = False
        db.commit()
    ready = check(world)["is_ready"]
    submit = post(world, "submit", world.sender)
    accept = post(world, "accept", world.receiver)
    readdress = world.client.patch(world.url, json={"assigned_to": helpers.register(world.client, "o@example.com")}, headers=world.sender)
    assert submit.status_code != 200, str((
        "gate said ready", ready, "submit", submit.status_code, "accept", accept.status_code, "re-address", readdress.status_code))


def counts(file_sessions):
    with file_sessions() as db:
        return db.query(AuditLog).count(), db.query(EscalationEvent).count()


def test_a_repeat_escalation_is_audited(file_sessions, world):
    assert post(world, "escalate", world.sender, {"reason": "first"}).status_code == 200
    audits, events = counts(file_sessions)
    version = world.handoff()["version"]
    assert post(world, "escalate", world.receiver, {"reason": "second"}).status_code == 200
    audits2, events2 = counts(file_sessions)
    assert (world.handoff()["version"], events2) == (version + 1, events + 1)
    assert audits2 == audits + 1, str(("audit rows", audits, "->", audits2, "events", events, "->", events2))


def test_is_ready_follows_the_gate(world):
    assert post(world, "submit", world.sender).status_code == 200
    world.add_item(**BAD_ITEMS["medication"])
    assert world.handoff()["is_ready"] == check(world)["is_ready"], (world.handoff()["is_ready"], check(world)["is_ready"])


def test_overdue_job_rechecks_the_item(file_sessions, world):
    """The second handoff's task is finished by its owner while the job handles the first."""
    second = world.client.post("/handoffs", json=helpers.handoff_body(world.patient_id, world.receiver_id), headers=world.sender).json()["id"]
    ids = [world.handoff_id, second]
    with file_sessions() as db:
        for n, handoff_id in enumerate(ids):
            db.get(Handoff, handoff_id).status = HandoffStatusEnum.ACCEPTED
            db.add(HandoffItem(id=f"late-{n}", handoff_id=handoff_id, title="Late", item_type=ItemTypeEnum.OTHER,
                               assigned_to=world.receiver_id, due_date=datetime.utcnow() - timedelta(hours=1)))
        db.commit()
    done = []
    with file_sessions() as db:
        service = EscalationService(db)
        original = service.escalate_handoff

        def finish_the_other_first(**kwargs):
            if not done:
                other = next(i for i in range(2) if ids[i] != kwargs["handoff_id"])
                done.append(ids[other])
                r = world.client.patch(f"/handoffs/{ids[other]}/items/late-{other}", json={"status": "COMPLETED"}, headers=world.receiver)
                assert r.status_code == 200, r.text
            return original(**kwargs)

        service.escalate_handoff = finish_the_other_first
        service.check_and_escalate_overdue()
    r = world.client.get(f"/handoffs/{done[0]}", headers=world.sender).json()
    assert r["status"] == "ACCEPTED", ("escalated although its only task was finished", r["status"])


def test_escalation_action_fits_its_column(file_sessions, file_client):
    """The longest address signup accepts, against escalation_events.action_taken VARCHAR(255)."""
    domain = ".".join(["d" * 60] * 3) + ".com"
    email = "a" * (254 - 1 - len(domain)) + "@" + domain
    email = "a" * min(64, 254 - 1 - len(domain)) + "@" + domain
    r = file_client.post("/auth/signup", json={"email": email, "password": helpers.PASSWORD, "role": "nurse"})
    assert r.status_code == 201, r.text
    world = World(file_client)
    receiver = helpers.login(file_client, email)
    assert file_client.patch(world.url, json={"assigned_to": r.json()["id"]}, headers=world.sender).status_code == 200
    assert post(world, "escalate", receiver, {"reason": "r"}).status_code == 200
    with file_sessions() as db:
        size = len(db.query(EscalationEvent).one().action_taken)
    assert size <= 255, (len(email), size)


def failures(world):
    return world.client.post(f"{world.url}/readiness-check", headers=world.sender).json()["failures"]


@pytest.mark.parametrize("text", ["Follow-up soon.", "Check-later.", "Follow\u2011up soon.", "A.S.A.P."])
def test_common_spellings_of_listed_vague_phrases_are_caught(world, text):
    assert world.client.patch(world.url, json={"diagnosis_summary": text}, headers=world.sender).status_code == 200
    assert failures(world) != []


# ── the rules the fixes added ───────────────────────────────────────────────

def test_resolve_returns_to_draft_when_the_gate_no_longer_passes(file_sessions, world):
    world.accept()
    set_deadline_passed(file_sessions, world)
    post(world, "escalate", world.sender, {"reason": "r"})
    handoff = post(world, "resolve-escalation", world.sender, {"action_taken": "r"}).json()
    assert (handoff["status"], handoff["is_ready"], handoff["accepted_at"]) == ("DRAFT", False, None)


def test_a_task_owner_cannot_reword_the_task(world):
    nurse_id, nurse = helpers.user(world.client, "nurse@example.com", "nurse")
    item = world.client.post(f"{world.url}/items", json=helpers.item_body(nurse_id), headers=world.sender).json()
    url = f"{world.url}/items/{item['id']}"
    for body in ({"description": "Rewritten"}, {"status": "OPEN", "due_date": helpers.future()}):
        assert world.client.patch(url, json=body, headers=nurse).status_code == 403
    assert world.client.patch(url, json={"status": "COMPLETED"}, headers=nurse).status_code == 200


@pytest.mark.parametrize("body", [{}, {"status": None}, {"description": None}, {"due_date": "2000-01-01T00:00:00Z"}])
def test_an_item_change_must_change_something_valid(world, body):
    item = world.add_item()
    r = world.client.patch(f"{world.url}/items/{item['id']}", json=body, headers=world.sender)
    assert r.status_code == 422, r.text


def test_correcting_an_item_is_audited_with_old_and_new_text(file_sessions, world):
    item = world.add_item(description="Old text")
    url = f"{world.url}/items/{item['id']}"
    r = world.client.patch(url, json={"description": "New text"}, headers=world.receiver)
    assert (r.json()["description"], r.json()["status"]) == ("New text", "OPEN")
    with file_sessions() as db:
        row = db.query(AuditLog).filter_by(entity_id=item["id"], action="UPDATE").one()
        assert (row.old_values["description"], row.new_values) == ("Old text", {"description": "New text"})


def test_replacing_the_receiver_moves_their_tasks_and_records_it(file_sessions, world):
    item = world.add_item()
    new = helpers.register(world.client, "new@example.com")
    assert world.client.patch(world.url, json={"assigned_to": new}, headers=world.sender).status_code == 200
    moved = world.client.get(f"{world.url}/items/{item['id']}", headers=world.sender).json()
    assert moved["assigned_to"] == new
    with file_sessions() as db:
        row = db.query(AuditLog).filter_by(entity_id=item["id"], action="REASSIGN").one()
        assert row.old_values == {"assigned_to": world.receiver_id}
