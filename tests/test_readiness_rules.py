"""Readiness rules that used to reject valid text or could never fire."""

import pytest

from app.models.handoff_item import HandoffItem, ItemStatusEnum
from app.models.user import User
from tests import helpers
from tests.helpers import World


@pytest.fixture
def world(file_client):
    return World(file_client)


def check(world):
    response = world.client.post(f"{world.url}/readiness-check", headers=world.sender)
    assert response.status_code == 200, response.text
    return response.json()


def diagnose(world, text):
    response = world.client.patch(
        world.url,
        json=helpers.handoff_body(world.patient_id, world.receiver_id, diagnosis_summary=text),
        headers=world.sender,
    )
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("text", [
    "Paracetamol 1 g PRN, maximum four doses a day.",
    "Salbutamol inhaler as needed for wheeze.",
    "Recheck later results are filed.",       # contains "check later" inside a word
    "Seen by the Asapov team yesterday.",     # contains "asap" inside a word
])
def test_valid_clinical_text_passes(world, text):
    diagnose(world, text)

    result = check(world)
    assert result["blocks"] == []
    assert [w for w in result["warnings"] if w["field"] == "summary"] == []


@pytest.mark.parametrize("text,phrase", [
    ("Stable. Check   later.", "check later"),
    ("Please review later.", "review later"),
    ("Please (monitor closely).", "monitor closely"),
])
def test_vague_phrases_match_whole_words(world, text, phrase):
    diagnose(world, text)

    assert any(phrase in w["message"] for w in check(world)["warnings"])


def test_padding_is_not_a_medication_rationale(world):
    body = helpers.handoff_body(world.patient_id, world.receiver_id)
    body["facts"] = [{"kind": "MEDICATION", "payload": {
        "drug": "Amoxicillin", "action": "START", "dose": "500 mg", "reason": "needed needed needed"}}]
    assert world.client.patch(world.url, json=body, headers=world.sender).status_code == 200

    assert any(w["field"].endswith(".reason") for w in check(world)["warnings"])


def deactivate_item_owner(file_sessions, world, item_type, priority=None):
    owner_id = helpers.register(world.client, "owner@example.com", "nurse")
    if priority:
        response = world.client.patch(
            world.url,
            json=helpers.handoff_body(world.patient_id, world.receiver_id, priority=priority),
            headers=world.sender,
        )
        assert response.status_code == 200, response.text
    item = world.add_item(item_type=item_type)
    admin = helpers.user(world.client, "admin@example.com", "admin")[1]
    response = world.client.post(
        f"{world.url}/items/{item['id']}/reassign",
        json={"to": owner_id, "reason": "cover"}, headers=admin)
    assert response.status_code == 200, response.text
    with file_sessions() as db:
        db.get(User, owner_id).is_active = False
        db.commit()
    return response.json()


@pytest.mark.parametrize("item_type,priority", [("FOLLOW_UP", None), ("MONITORING", "CRITICAL")])
def test_an_inactive_owner_blocks_the_handoff(file_sessions, world, item_type, priority):
    deactivate_item_owner(file_sessions, world, item_type, priority)

    result = check(world)

    assert not result["is_ready"]
    assert any("active" in f["message"] for f in result["blocks"])


def test_a_finished_task_does_not_need_an_active_owner(file_sessions, world):
    item = deactivate_item_owner(file_sessions, world, "FOLLOW_UP")
    with file_sessions() as db:
        db.get(HandoffItem, item["id"]).status = ItemStatusEnum.COMPLETED
        db.commit()

    assert check(world)["blocks"] == []
