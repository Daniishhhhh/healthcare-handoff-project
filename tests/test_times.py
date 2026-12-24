"""Datetimes are stored as naive UTC and always sent out with a Z."""

import re
from datetime import datetime, timedelta, timezone

import pytest

from app.models.handoff import Handoff
from app.schemas.handoff import HandoffPatch
from app.api.v1.items import ItemPatch
from tests import helpers
from tests.helpers import World

DATETIME = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d")
IST = timezone(timedelta(hours=5, minutes=30))
# a fixed far-future instant, written three ways
INSTANT = datetime(2090, 3, 1, 6, 30)
SPELLINGS = ["2090-03-01T06:30:00Z", "2090-03-01T12:00:00+05:30", "2090-03-01T06:30:00"]


@pytest.fixture
def world(file_client):
    return World(file_client)


def datetimes(value, path=""):
    """Every (path, string) in a JSON body that looks like a datetime."""
    if isinstance(value, dict):
        for key, child in value.items():
            yield from datetimes(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from datetimes(child, f"{path}[{index}]")
    elif isinstance(value, str) and DATETIME.match(value):
        yield path, value


@pytest.mark.parametrize("deadline", SPELLINGS)
def test_handoff_deadline_is_converted_to_utc(file_sessions, world, deadline):
    response = world.client.post(
        "/handoffs",
        json=helpers.handoff_body(world.patient_id, world.receiver_id, follow_up_deadline=deadline),
        headers=world.sender,
    )

    assert response.status_code == 201, response.text
    assert response.json()["follow_up_deadline"] == "2090-03-01T06:30:00Z"
    with file_sessions() as db:
        assert db.get(Handoff, response.json()["id"]).follow_up_deadline == INSTANT


@pytest.mark.parametrize("due", SPELLINGS)
def test_item_due_date_is_converted_to_utc(world, due):
    assert world.add_item(due_date=due)["due_date"] == "2090-03-01T06:30:00Z"


def test_past_deadline_with_an_offset_is_a_422(world):
    # an hour ago, written as IST wall-clock time, which reads as the future if the offset is ignored
    past = (datetime.now(IST) - timedelta(hours=1)).isoformat()
    body = helpers.handoff_body(world.patient_id, world.receiver_id, follow_up_deadline=past)
    assert world.client.post("/handoffs", json=body, headers=world.sender).status_code == 422
    body = helpers.item_body(due_date=past)
    response = world.client.post(f"{world.url}/items", json=body, headers=world.sender)
    assert response.status_code == 422


def test_unrepresentable_datetime_is_a_422(world):
    body = helpers.item_body(due_date="9999-12-31T23:00:00-05:00")
    response = world.client.post(f"{world.url}/items", json=body, headers=world.sender)
    assert response.status_code == 422


@pytest.mark.parametrize("schema, field", [(HandoffPatch, "follow_up_deadline"), (ItemPatch, "due_date")])
def test_update_schemas_normalise_too(schema, field):
    parsed = schema(**{field: "2090-03-01T12:00:00+05:30"})
    assert getattr(parsed, field) == INSTANT


def test_every_datetime_in_every_response_ends_in_z(world):
    client, sender, receiver = world.client, world.sender, world.receiver
    item = world.add_item(due_date=helpers.future())
    item_url = f"{world.url}/items/{item['id']}"
    handoff_body = helpers.handoff_body(world.patient_id, world.receiver_id)
    login = {"email": "sender@example.com", "password": helpers.PASSWORD}
    responses = [
        client.post("/auth/signup", json={**login, "email": "z@example.com", "role": "nurse"}),
        client.post("/auth/login", json=login),
        client.post("/patients", json=helpers.patient_body("MRN-Z"), headers=sender),
        client.get(f"/patients/{world.patient_id}", headers=sender),
        client.post("/handoffs", json=handoff_body, headers=sender),
        client.patch(world.url, headers=sender,
                     json=helpers.patch_body(world.patient_id, world.receiver_id)),
        client.get(world.url, headers=sender),
        client.post(f"{world.url}/readiness-check", headers=sender),
        client.get(f"{world.url}/items", headers=sender),
        client.get(item_url, headers=sender),
        helpers.submit(client, f"{world.url}", sender),
        client.post(f"{world.url}/escalate", json={"reason": "late"}, headers=sender),
        client.post(f"{world.url}/resolve-escalation", json={"action_taken": "seen"}, headers=sender),
        client.post(f"{item_url}/decision", json={"decision": "ACCEPT"}, headers=receiver),
        client.get("/me/tasks", headers=receiver),
        client.post(f"{world.url}/accept", json={"override": True, "reason": "Seen at the bedside"},
                    headers=receiver),
        client.patch(item_url, json={"status": "COMPLETED"}, headers=receiver),
        client.post(f"{world.url}/complete", headers=receiver),
    ]

    found = []
    for response in responses:
        assert response.status_code < 300, (str(response.url), response.text)
        found += [(str(response.url), *pair) for pair in datetimes(response.json())]

    assert len(found) > 30
    assert [entry for entry in found if not entry[2].endswith("Z")] == []
