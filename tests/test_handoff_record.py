"""What a handoff says about itself: the passed check, why it was returned or escalated."""

import pytest

from app.models.receiver_check import CheckStatusEnum
from app.services.escalation_service import EscalationService
from tests import helpers
from tests.helpers import World


@pytest.fixture
def world(file_client):
    return World(file_client)


def post(world, action, headers, body=None):
    response = world.client.post(f"{world.url}/{action}", json=body, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def both(world, headers=None):
    """The handoff as read alone and as listed; they must agree."""
    headers = headers or world.sender
    alone = world.client.get(world.url, headers=headers).json()
    listed = world.client.get("/handoffs", headers=headers).json()["items"][0]
    for name in ("check", "returned", "escalation"):
        assert alone[name] == listed[name], name
    return alone


def test_a_new_handoff_has_neither(world):
    seen = both(world)
    assert (seen["returned"], seen["escalation"]) == (None, None)


def test_the_latest_return_is_shown_while_the_handoff_is_a_draft(world):
    world.submit()
    assert post(world, "return", world.receiver, {"reason": "Add the stop date"})[
        "returned"]["reason"] == "Add the stop date"
    returned = both(world)["returned"]
    assert returned["reason"] == "Add the stop date"
    assert returned["by_email"] == "receiver@example.com"
    assert returned["at"].endswith("Z")

    assert world.submit()["returned"] is None
    post(world, "return", world.sender, {"reason": "Wrong patient notes"})
    assert both(world)["returned"]["reason"] == "Wrong patient notes"
    assert both(world)["returned"]["by_email"] == "sender@example.com"


def test_the_latest_escalation_is_shown_while_the_handoff_is_escalated(world):
    world.submit()
    post(world, "escalate", world.sender, {"reason": "Condition worsening"})
    shown = both(world, world.receiver)["escalation"]
    assert (shown["reason"], shown["action_taken"], shown["by_email"]) == (
        "Condition worsening", "Escalated by sender@example.com", "sender@example.com")
    assert shown["at"].endswith("Z")

    assert post(world, "resolve-escalation", world.sender,
                {"action_taken": "Reviewed"})["escalation"] is None
    post(world, "escalate", world.receiver, {"reason": "Worse again"})
    shown = both(world)["escalation"]
    assert (shown["reason"], shown["by_email"]) == ("Worse again", "receiver@example.com")


def test_an_escalation_by_the_system_names_nobody(world, file_sessions):
    world.submit()
    with file_sessions() as db:
        EscalationService(db).escalate_handoff(
            handoff_id=world.handoff_id, triggered_by="AUTO", reason="Task overdue",
            user_id=None, action_taken="Senior review requested")
        db.commit()
    shown = both(world)["escalation"]
    assert shown["by_email"] is None and shown["action_taken"] == "Senior review requested"


def test_a_receiver_with_an_open_check_sees_neither(world):
    world.submit()
    post(world, "return", world.receiver, {"reason": "Not for the receiver to see later"})
    world.submit()
    helpers.add_check(world.client, world.handoff_id, CheckStatusEnum.OPEN.value)
    listed = world.client.get("/handoffs", headers=world.receiver).json()["items"][0]
    assert listed["locked"] is True
    assert "returned" not in listed and "escalation" not in listed


def test_a_check_used_by_the_accept_still_counts_as_passed(world):
    accepted = world.accept()
    assert accepted["check"]["passed"] is True
    assert both(world)["check"]["passed"] is True

    post(world, "escalate", world.sender, {"reason": "Condition worsening"})
    assert both(world)["check"]["passed"] is True  # still accepted

    # the receiver must accept again, and the used check is not enough for that
    assert post(world, "resolve-escalation", world.sender,
                {"action_taken": "Reviewed"})["check"]["passed"] is False
    assert both(world)["check"]["passed"] is False
    refused = world.client.post(f"{world.url}/accept", headers=world.receiver)
    assert refused.json()["error"] == "CHECK_REQUIRED"

    helpers.add_check(world.client, world.handoff_id)
    assert both(world)["check"]["passed"] is True
    post(world, "accept", world.receiver)
    assert post(world, "complete", world.receiver)["check"]["passed"] is True


def test_an_override_is_not_a_passed_check(world):
    world.submit()
    accepted = post(world, "accept", world.receiver,
                    {"override": True, "reason": "Emergency, no time to read"})
    assert accepted["check"]["passed"] is False


OVERRIDE = {"override": True, "reason": "Emergency, no time to read"}


@pytest.mark.parametrize("resolve", [True, False], ids=["resolved", "from ESCALATED"])
def test_an_override_after_a_used_pass_is_not_a_passed_check(world, resolve):
    """The used check of the earlier accept is still on record for the same content."""
    world.accept()
    post(world, "escalate", world.sender, {"reason": "Condition worsening"})
    if resolve:
        post(world, "resolve-escalation", world.sender, {"action_taken": "Reviewed"})

    accepted = post(world, "accept", world.receiver, OVERRIDE)

    assert "CHECK_REQUIRED" in accepted["override"]["skipped"]
    assert accepted["check"]["passed"] is False
    assert both(world)["check"]["passed"] is False


def test_an_override_that_used_a_passed_check_counts_it(world):
    world.add_item()  # left undecided, so only an override can accept
    world.submit()
    helpers.add_check(world.client, world.handoff_id)

    accepted = post(world, "accept", world.receiver, OVERRIDE)

    assert accepted["override"]["skipped"] == ["UNDECIDED_TASKS"]
    assert accepted["check"]["passed"] is True


def test_an_earlier_override_does_not_spoil_a_later_checked_accept(world):
    world.submit()
    post(world, "accept", world.receiver, OVERRIDE)
    post(world, "escalate", world.sender, {"reason": "Condition worsening"})
    post(world, "resolve-escalation", world.sender, {"action_taken": "Reviewed"})
    helpers.add_check(world.client, world.handoff_id)

    accepted = post(world, "accept", world.receiver)

    assert accepted["override"] is not None
    assert accepted["check"]["passed"] is True
