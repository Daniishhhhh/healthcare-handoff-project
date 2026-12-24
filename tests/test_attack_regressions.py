"""Regressions for what independent attackers found on the integrated system."""

import pytest

from app.models.audit_log import AuditLog
from app.models.handoff import Handoff
from app.models.handoff_item import HandoffItem
from app.models.receiver_check import ReceiverCheck, ReceiverCheckQuestion
from app.models.user import RoleEnum, User
from app.repositories.handoff_repo import HandoffRepository
from app.services.check_service import CheckService
from app.services.custody_service import CustodyService
from tests import helpers
from tests.helpers import World

FACTS = [
    {"kind": "MEDICATION", "payload": {"drug": "Ceftriaxone", "action": "START",
                                       "dose": "2 g", "route": "IV", "frequency": "OD"}},
    {"kind": "ALLERGY", "payload": {"substance": "Latex", "reaction": "Hives",
                                    "severity": "MILD"}},
    {"kind": "CONTINGENCY", "payload": {"condition": "temperature above 38.5 C",
                                        "action": "take two sets of blood cultures"}},
]


@pytest.fixture
def world(client, db_session):
    world = World(client)
    world.db = db_session
    response = client.patch(world.url, headers=world.sender,
                            json={"facts": FACTS, "allergy_status": "HAS_ALLERGIES"})
    assert response.status_code == 200, response.text
    return world


def start(world):
    return world.client.post(f"{world.url}/checks", headers=world.receiver)


def answer(world, check, right=True):
    question = check["question"]
    world.db.expire_all()
    good = world.db.get(ReceiverCheckQuestion, question["id"]).correct_option_id
    pick = good if right else next(o["id"] for o in question["options"] if o["id"] != good)
    response = world.client.post(
        f"/checks/{check['id']}/answers", headers=world.receiver,
        json={"question_id": question["id"], "option_id": pick})
    assert response.status_code == 200, response.text
    return response.json()["check"]


def take(world, right=True):
    response = start(world)
    assert response.status_code == 200, response.text
    check = response.json()
    while check["status"] == "OPEN":
        check = answer(world, check, right)
    return check


def reopen(world, check):
    response = world.client.post(f"/checks/{check['id']}/reopen", headers=world.receiver)
    assert response.status_code == 200, response.text
    return response.json()


def seen_by_sender(world):
    return world.handoff()


# ---------------------------------------------------------------- restarting checks for free

def test_the_same_prompt_always_comes_with_the_same_options(world):
    """Else the right answer is the one text that keeps coming back."""
    world.submit()
    offered = {}
    for _ in range(40):
        response = start(world)
        if response.status_code != 200:
            break
        check = response.json()
        question = check["question"]
        texts = frozenset(o["text"] for o in question["options"])
        offered.setdefault(question["prompt"], set()).add(texts)
        reopen(world, check)
    assert offered
    assert all(len(seen) == 1 for seen in offered.values())


def test_only_a_few_reopens_are_free(world):
    world.submit()
    statuses = []
    while (response := start(world)).status_code == 200 and len(statuses) < 20:
        statuses.append(reopen(world, response.json())["status"])
    assert statuses == ["VOID", "VOID", "FAILED", "FAILED", "FAILED"]
    assert response.json()["error"] == "CHECK_ATTEMPTS_USED"


def test_a_return_that_voids_a_check_does_not_use_a_free_reopen(world):
    world.submit()
    assert start(world).status_code == 200
    response = world.client.post(f"{world.url}/return", headers=world.sender,
                                 json={"reason": "A correction is coming"})
    assert response.status_code == 200, response.text
    world.submit()
    assert [reopen(world, start(world).json())["status"] for _ in range(2)] == ["VOID", "VOID"]


# ---------------------------------------------------------------- the receiver's own counter

def post(world, path, headers, expect=200, **body):
    response = world.client.post(f"{world.url}{path}", headers=headers, json=body or None)
    assert response.status_code == expect, response.text
    return response.json()


def override_then_back_to_review(world):
    """Three failures, an override, then only the receiver's own calls."""
    world.submit()
    for _ in range(3):
        take(world, right=False)
    post(world, "/accept", world.receiver, override=True, reason="Cannot wait any longer")
    post(world, "/items", world.receiver, 201, **helpers.item_body(title="Dummy"))
    post(world, "/escalate", world.receiver, reason="Synthetic escalation")
    post(world, "/resolve-escalation", world.receiver, action_taken="Done")


def test_the_receiver_cannot_clear_their_own_failed_checks(world):
    override_then_back_to_review(world)
    seen = seen_by_sender(world)["check"]
    assert (seen["failed_count"], seen["attempts_left"]) == (3, 0)
    assert start(world).json()["error"] == "CHECK_ATTEMPTS_USED"


def test_an_override_stays_visible_to_the_sender(world):
    world.submit()
    post(world, "/accept", world.receiver, override=True, reason="Cannot wait any longer")
    post(world, "/escalate", world.receiver, reason="Synthetic escalation")
    post(world, "/resolve-escalation", world.receiver, action_taken="Done")
    assert take(world)["status"] == "PASSED"
    post(world, "/accept", world.receiver)
    assert seen_by_sender(world)["override"]["reason"] == "Cannot wait any longer"
    post(world, "/escalate", world.receiver, reason="Synthetic escalation")
    post(world, "/resolve-escalation", world.receiver, action_taken="Done")
    post(world, "/return", world.receiver, reason="Please correct it")
    assert seen_by_sender(world)["override"]["reason"] == "Cannot wait any longer"


# ---------------------------------------------------------------- edits that change nothing

def test_resending_a_task_or_handoff_as_it_is_gives_no_new_attempts(world):
    task = world.add_item(title="Same title", description="Same words",
                          due_date="2099-01-01T10:00:00Z", item_type="LAB_TEST")
    world.submit()
    for _ in range(3):
        take(world, right=False)
    version = seen_by_sender(world)["content_version"]
    post(world, "/return", world.receiver, reason="Please look again")
    for body in ({"title": "Same title"}, {"description": "Same words"},
                 {"due_date": "2099-01-01T10:00:00Z"}, {"item_type": "LAB_TEST"}):
        response = world.client.patch(f"{world.url}/items/{task['id']}", headers=world.sender,
                                      json=body)
        assert response.status_code == 200, response.text
    response = world.client.patch(world.url, headers=world.sender,
                                  json={"facts": FACTS, "allergy_status": "HAS_ALLERGIES"})
    assert response.status_code == 200, response.text
    world.submit()
    after = seen_by_sender(world)
    assert after["content_version"] == version
    assert after["check"]["attempts_left"] == 0


def test_only_the_sender_may_resend_a_task(world):
    task = world.add_item(title="Same title")
    response = world.client.patch(f"{world.url}/items/{task['id']}", headers=world.receiver,
                                  json={"title": "Same title"})
    assert response.status_code == 403, response.text


# ---------------------------------------------------------------- two requests at once

def between(monkeypatch, owner, name, action, after=True):
    """Run `action` once, from a second writer, just before or after `owner.name`."""
    real, done = getattr(owner, name), []

    def wrapped(*args, **kwargs):
        first = not done
        done.append(True)
        if first and not after:
            action()
        result = real(*args, **kwargs)
        if first and after:
            action()
        return result

    monkeypatch.setattr(owner, name, wrapped)


def second_writer(sessions, work):
    def action():
        db = sessions()
        try:
            work(db)
            db.commit()
        finally:
            db.close()
    return action


def start_a_check(sessions, world):
    def work(db):
        CheckService(db).start(db.get(Handoff, world.handoff_id), world.receiver_id)
    return second_writer(sessions, work)


def checks_of(sessions, handoff_id):
    with sessions() as db:
        rows = db.query(ReceiverCheck.status).filter(ReceiverCheck.handoff_id == handoff_id)
        return sorted(row.status.value for row in rows)


@pytest.mark.parametrize("path, who, body, ended", [
    ("/return", "sender", {"reason": "Please correct it"}, "VOID"),
    ("/accept", "receiver", {"override": True, "reason": "Cannot wait any longer"}, "FAILED"),
])
def test_a_check_started_while_the_handoff_moves_on_is_ended(
        file_client, file_sessions, monkeypatch, path, who, body, ended):
    world = World(file_client)
    world.submit()
    between(monkeypatch, CustodyService, "load", start_a_check(file_sessions, world))
    response = file_client.post(f"{world.url}{path}", headers=getattr(world, who), json=body)
    assert response.status_code == 200, response.text
    assert checks_of(file_sessions, world.handoff_id) == [ended]
    assert file_client.get(world.url, headers=world.receiver).status_code == 200


@pytest.mark.parametrize("target", ["task", "handoff"])
def test_an_admin_demoted_while_reassigning_changes_nothing(
        file_client, file_sessions, monkeypatch, target):
    world = World(file_client)
    task = world.add_item()
    world.accept()
    admin_id, admin = helpers.user(file_client, "admin@example.com", "admin")
    third_id, _ = helpers.user(file_client, "third@example.com")

    def demote(db):
        db.get(User, admin_id).role = RoleEnum.NURSE

    between(monkeypatch, CustodyService, "load", second_writer(file_sessions, demote))
    path = f"{world.url}/items/{task['id']}" if target == "task" else world.url
    response = file_client.post(f"{path}/reassign", headers=admin,
                                json={"to": third_id, "reason": "Cover"})
    assert response.status_code == 403, response.text
    with file_sessions() as db:
        assert db.get(Handoff, world.handoff_id).responsible_id == world.receiver_id
        assert db.get(HandoffItem, task["id"]).owner_id == world.receiver_id


@pytest.mark.parametrize("who, status", [("sender", 401), ("receiver", 422)])
def test_no_handoff_is_created_for_someone_being_deactivated(
        file_client, file_sessions, monkeypatch, who, status):
    world = World(file_client)
    sender_id, sender = helpers.user(file_client, "new-sender@example.com")
    receiver_id, _ = helpers.user(file_client, "new-receiver@example.com")
    gone = sender_id if who == "sender" else receiver_id

    patient = file_client.post("/patients", headers=sender, json=helpers.patient_body("MRN-2"))
    assert patient.status_code == 201, patient.text

    def deactivate(db):
        db.get(User, gone).is_active = False

    between(monkeypatch, HandoffRepository, "create",
            second_writer(file_sessions, deactivate), after=False)
    response = file_client.post(
        "/handoffs", headers=sender,
        json=helpers.handoff_body(patient.json()["id"], receiver_id))
    assert response.status_code == status, response.text
    with file_sessions() as db:
        assert db.query(Handoff).filter(Handoff.created_by == sender_id).count() == 0


# ---------------------------------------------------------------- smaller things

INVISIBLE = ["\u200b", "\u2060", "\ufeff", "\u00ad", "\u3164", "\u2800", "\ufe0f", "\x00"]


@pytest.mark.parametrize("mark", INVISIBLE)
def test_a_reason_nobody_can_see_is_no_reason(world, mark):
    world.submit()
    post(world, "/accept", world.receiver, 422, override=True, reason=mark * 10)
    post(world, "/return", world.receiver, 422, reason=mark * 10)


def test_an_override_reason_is_counted_in_visible_characters(world):
    world.submit()
    post(world, "/accept", world.receiver, 422, override=True, reason="a" + "\u200b" * 20 + "b")
    post(world, "/accept", world.receiver, override=True, reason="\u0915\u093f\u0938\u0940 \u0915\u093e\u0930\u0923 \u0938\u0947")


def test_where_a_locked_task_is_listed_says_nothing_about_it(world):
    """Else its place among the other tasks shows when the hidden one is due."""
    def propose(due, mrn):
        patient = world.client.post("/patients", headers=world.sender,
                                    json=helpers.patient_body(mrn)).json()["id"]
        url = "/handoffs/" + world.client.post(
            "/handoffs", headers=world.sender,
            json=helpers.handoff_body(patient, world.receiver_id)).json()["id"]
        world.client.post(f"{url}/items", headers=world.sender,
                          json=helpers.item_body(due_date=due))
        assert helpers.submit(world.client, url, world.sender).status_code == 200

    propose("2099-01-01T00:00:00Z", "MRN-A")
    propose("2099-01-05T00:00:00Z", "MRN-B")

    def position(due):
        response = world.client.patch(
            f"{world.url}/items/{task['id']}", headers=world.sender, json={"due_date": due})
        assert response.status_code == 200, response.text
        world.submit()
        check = start(world).json()
        listed = world.client.get("/me/tasks", headers=world.receiver).json()["proposed"]
        reopen(world, check)
        post(world, "/return", world.sender, reason="Changing the date")
        return [bool(entry.get("locked")) for entry in listed]

    task = world.add_item(due_date="2098-01-01T00:00:00Z")
    assert position("2098-06-01T00:00:00Z") == position("2099-03-01T00:00:00Z")


def test_the_audit_record_of_an_edit_shows_the_old_and_new_facts(world):
    changed = [{"kind": "ALLERGY", "payload": {"substance": "Penicillin"}}]
    response = world.client.patch(world.url, headers=world.sender, json={"facts": changed})
    assert response.status_code == 200, response.text
    logs = world.db.query(AuditLog).filter(AuditLog.entity_id == world.handoff_id).all()
    created = next(log for log in logs if log.action.value == "CREATE")
    assert created.new_values["facts"][0]["kind"] == "CONTINGENCY"
    last = [log for log in logs if "Penicillin" in str(log.new_values)]
    assert len(last) == 1
    assert "Latex" in str(last[0].old_values) and "Latex" not in str(last[0].new_values)


def test_an_escalation_by_someone_else_closes_the_check_without_using_a_reopen(world):
    world.submit()
    check = start(world).json()
    post(world, "/escalate", world.sender, reason="Synthetic escalation")
    assert world.client.get(world.url, headers=world.receiver).status_code == 200
    post(world, "/resolve-escalation", world.sender, action_taken="Done")
    assert world.client.get(f"/checks/{check['id']}", headers=world.receiver).json()["status"] == "VOID"
    assert [reopen(world, start(world).json())["status"] for _ in range(2)] == ["VOID", "VOID"]
