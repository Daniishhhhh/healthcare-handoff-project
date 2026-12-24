"""A handoff or task can only be given to someone who can take it."""

import pytest

from app.models.user import User
from tests import helpers
from tests.helpers import World


@pytest.fixture
def world(client):
    return World(client)


def deactivated(world, db_session) -> str:
    user_id = helpers.register(world.client, "gone@example.com")
    db_session.query(User).filter(User.id == user_id).update({"is_active": False})
    db_session.commit()
    return user_id


def create(world, receiver_id):
    body = helpers.handoff_body(world.patient_id, receiver_id)
    return world.client.post("/handoffs", json=body, headers=world.sender)


def update(world, receiver_id):
    body = helpers.handoff_body(world.patient_id, receiver_id)
    return world.client.patch(world.url, json=body, headers=world.sender)


def add_task(world, assignee_id):
    """A task reaches another person only when an admin reassigns it."""
    admin = helpers.user(world.client, "admin@example.com", "admin")[1]
    item = world.add_item()
    return world.client.post(f"{world.url}/items/{item['id']}/reassign",
                             json={"to": assignee_id, "reason": "cover"}, headers=admin)


def assert_error(response, status, code):
    assert response.status_code == status, response.text
    assert response.json()["error"] == code


@pytest.mark.parametrize("send", [create, update])
def test_receiver_must_exist(world, send):
    assert_error(send(world, "nobody"), 404, "USER_NOT_FOUND")


@pytest.mark.parametrize("send", [create, update])
def test_receiver_must_be_active(world, db_session, send):
    assert_error(send(world, deactivated(world, db_session)), 422, "INVALID_RECEIVER")


@pytest.mark.parametrize("send", [create, update])
def test_receiver_cannot_be_the_sender(world, send):
    assert_error(send(world, world.sender_id), 422, "INVALID_RECEIVER")


def test_refused_update_leaves_the_receiver_alone(world):
    update(world, world.sender_id)

    assert world.handoff()["assigned_to"] == world.receiver_id


def test_task_assignee_must_exist(world):
    assert_error(add_task(world, "nobody"), 404, "USER_NOT_FOUND")


def test_task_assignee_must_be_active(world, db_session):
    assert_error(add_task(world, deactivated(world, db_session)), 422, "INVALID_ASSIGNEE")


def test_a_task_can_be_reassigned_to_an_active_user(world):
    other = helpers.register(world.client, "other@example.com")

    assert add_task(world, other).json()["owner_id"] == other
