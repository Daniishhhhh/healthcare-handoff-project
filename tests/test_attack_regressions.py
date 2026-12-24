"""Regressions for what independent attackers found on the integrated system."""

import pytest

from app.models.receiver_check import ReceiverCheckQuestion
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
