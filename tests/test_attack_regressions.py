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
