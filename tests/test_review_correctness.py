"""Defects the independent reviewers found in the server."""

import pytest

from app.models.audit_log import AuditLog
from tests import helpers
from tests.helpers import World


@pytest.fixture
def world(file_client):
    return World(file_client)


def post(world, path, headers, body=None):
    return world.client.post(f"{world.url}/{path}", json=body, headers=headers)


# ---------------------------------------------------------------- is_ready

def test_is_ready_sees_the_task_that_was_just_added(world):
    before = world.accept()
    assert before["is_ready"] is True

    world.add_item(title="Repeat CRP", item_type="LAB_TEST")  # no due date: a block

    checked = post(world, "readiness-check", world.sender).json()
    assert checked["is_ready"] is False
    after = world.handoff()
    assert after["is_ready"] is False
    assert after["version"] == before["version"] + 1


# ---------------------------------------------------------------- a PATCH that changes nothing

def test_resending_a_task_as_it_is_changes_nothing(world, file_sessions):
    item = world.add_item(description="Ring the lab")
    before = world.handoff()

    def audit_rows():
        with file_sessions() as db:
            return db.query(AuditLog).count()

    rows = audit_rows()
    response = world.client.patch(
        f"{world.url}/items/{item['id']}", headers=world.sender,
        json={"title": item["title"], "description": "Ring the lab",
              "item_type": item["item_type"]})

    assert response.status_code == 200, response.text
    assert response.json()["version"] == item["version"]
    assert world.handoff()["version"] == before["version"]
    assert audit_rows() == rows


# ---------------------------------------------------------------- a second decision

def decide(world, item_id, headers, decision):
    note = None if decision == "ACCEPT" else "Not mine to do"
    return post(world, f"items/{item_id}/decision", headers,
                {"decision": decision, "note": note})


def offered_back(world) -> str:
    """A task the receiver holds after accepting and now offers to the sender."""
    item_id = world.add_item()["id"]
    world.submit()
    world.accept_only()
    assert post(world, f"items/{item_id}/propose", world.receiver).status_code == 200
    return item_id


@pytest.mark.parametrize("second", ["ACCEPT", "DECLINE"])
@pytest.mark.parametrize("first", ["ACCEPT", "DECLINE"])
def test_deciding_a_task_you_have_just_settled_is_a_conflict(world, first, second):
    item_id = offered_back(world)
    assert decide(world, item_id, world.sender, first).status_code == 200

    again = decide(world, item_id, world.sender, second)

    assert again.status_code == 409, again.text
    assert again.json()["error"] == "INVALID_STATE_TRANSITION"


@pytest.mark.parametrize("first", ["ACCEPT", "DECLINE"])
def test_so_is_one_that_accepting_the_handoff_settled(world, first):
    item_id = world.add_item()["id"]
    world.submit()
    assert decide(world, item_id, world.receiver, first).status_code == 200
    helpers.add_check(world.client, world.handoff_id)
    assert post(world, "accept", world.receiver).status_code == 200

    again = decide(world, item_id, world.receiver, "ACCEPT")

    assert again.status_code == 409, again.text


@pytest.mark.parametrize("first", ["ACCEPT", "DECLINE"])
def test_a_task_that_was_never_offered_to_you_stays_forbidden(world, first):
    item_id = offered_back(world)
    assert decide(world, item_id, world.sender, first).status_code == 200
    _, admin = helpers.user(world.client, "admin@example.com", "admin")

    assert decide(world, item_id, admin, "ACCEPT").status_code == 403
    if first == "DECLINE":  # the owner who offered it did not decide it
        assert decide(world, item_id, world.receiver, "ACCEPT").status_code == 403
