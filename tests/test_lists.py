"""GET /patients and GET /handoffs: scope, pages, order, filters and query count."""

from datetime import datetime

import pytest
from sqlalchemy import event

from app.models.handoff import Handoff
from app.models.patient import Patient
from tests import helpers
from tests.helpers import World


@pytest.fixture
def world(file_client):
    return World(file_client)


def get(world, url, headers=None):
    response = world.client.get(url, headers=headers or world.sender)
    assert response.status_code == 200, response.text
    return response.json()


def ids(page):
    return [entry["id"] for entry in page["items"]]


def another(world, number):
    """A further patient and handoff, each with its own sender and receiver."""
    _, sender = helpers.user(world.client, f"sender{number}@example.com")
    receiver_id, _ = helpers.user(world.client, f"receiver{number}@example.com")
    patient = world.client.post(
        "/patients", json=helpers.patient_body(f"MRN-L{number}"), headers=sender
    ).json()["id"]
    handoff = world.client.post(
        "/handoffs", json=helpers.handoff_body(patient, receiver_id), headers=sender
    )
    assert handoff.status_code == 201, handoff.text
    return patient, handoff.json()["id"]


@pytest.fixture
def admin(world):
    return helpers.user(world.client, "admin@example.com", "admin")[1]


@pytest.mark.parametrize("url", ["/handoffs", "/patients"])
def test_lists_are_scoped_to_the_caller(world, admin, url):
    other_patient, other_handoff = another(world, 1)
    mine = world.handoff_id if url == "/handoffs" else world.patient_id
    theirs = other_handoff if url == "/handoffs" else other_patient
    _, stranger = helpers.user(world.client, "stranger@example.com", "intern")

    for headers in (world.sender, world.receiver):
        page = get(world, url, headers)
        assert (page["total"], ids(page)) == (1, [mine])
    assert set(ids(get(world, url, admin))) == {mine, theirs}
    assert get(world, url, stranger) == {"total": 0, "limit": 50, "offset": 0, "items": []}


@pytest.mark.parametrize("url", ["/handoffs", "/patients"])
def test_a_task_owner_sees_the_entry_once(world, url):
    owner_id, owner = helpers.user(world.client, "owner@example.com", "nurse")
    admin_headers = helpers.user(world.client, "boss@example.com", "admin")[1]
    for _ in range(2):
        item = world.add_item()
        moved = world.client.post(
            f"{world.url}/items/{item['id']}/reassign",
            json={"to": owner_id, "reason": "cover"}, headers=admin_headers)
        assert moved.status_code == 200, moved.text

    page = get(world, url, owner)

    assert page["total"] == 1
    assert len(page["items"]) == 1


def test_names_and_emails_are_filled_everywhere(world):
    item = world.add_item()
    listed = get(world, "/handoffs")["items"][0]

    for handoff in (listed, world.handoff()):
        assert handoff["patient_name"] == "Synthetic Patient"
        assert handoff["created_by_email"] == "sender@example.com"
        assert handoff["assigned_to_email"] == "receiver@example.com"
    assert item["owner_email"] == "sender@example.com"
    assert get(world, f"{world.url}/items")["items"][0]["owner_email"] == "sender@example.com"
    assert get(world, f"{world.url}/items/{item['id']}")["owner_email"] == "sender@example.com"


@pytest.mark.parametrize("url,model", [("/handoffs", Handoff), ("/patients", Patient)])
def test_pages_are_newest_first_and_stable(file_sessions, world, admin, url, model):
    for number in range(4):
        another(world, number)
    with file_sessions() as db:
        # identical timestamps: the id has to settle the order
        for row in db.query(model):
            row.created_at = datetime(2026, 1, 1)
        db.commit()
        expected = sorted((row.id for row in db.query(model)), reverse=True)

    seen = []
    for offset in (0, 2, 4):
        page = get(world, f"{url}?limit=2&offset={offset}", admin)
        assert (page["total"], page["limit"], page["offset"]) == (5, 2, offset)
        seen += ids(page)

    assert seen == expected


def test_newest_comes_first(world):
    newer = world.client.post(
        "/handoffs",
        json=helpers.handoff_body(world.patient_id, world.receiver_id),
        headers=world.sender,
    ).json()["id"]

    assert ids(get(world, "/handoffs")) == [newer, world.handoff_id]


def test_handoffs_filter_by_status_and_patient(world, admin):
    other_patient, other_handoff = another(world, 1)
    helpers.submit(world.client, f"{world.url}", world.sender)

    assert ids(get(world, "/handoffs?status=PENDING_REVIEW", admin)) == [world.handoff_id]
    assert ids(get(world, "/handoffs?status=DRAFT", admin)) == [other_handoff]
    assert ids(get(world, f"/handoffs?patient_id={other_patient}", admin)) == [other_handoff]
    # a filter never widens the scope
    assert ids(get(world, f"/handoffs?patient_id={other_patient}")) == []


@pytest.mark.parametrize("query", ["status=LOST", "limit=0", "limit=101", "offset=-1"])
def test_bad_list_queries(world, query):
    response = world.client.get(f"/handoffs?{query}", headers=world.sender)

    assert response.status_code == 422, response.text


def count_queries(file_sessions, world, url, headers):
    statements = []
    engine = file_sessions.kw["bind"]

    def record(*args):
        statements.append(args[2])

    event.listen(engine, "before_cursor_execute", record)
    try:
        page = get(world, url, headers)
    finally:
        event.remove(engine, "before_cursor_execute", record)
    return len(page["items"]), len(statements)


@pytest.mark.parametrize("url", ["/handoffs", "/patients"])
def test_query_count_does_not_grow_with_the_page(file_sessions, world, admin, url):
    for number in range(5):
        another(world, number)

    one, few = count_queries(file_sessions, world, f"{url}?limit=1", admin)
    six, many = count_queries(file_sessions, world, f"{url}?limit=6", admin)

    assert (one, six) == (1, 6)
    assert few == many


def test_item_list_query_count_does_not_grow(file_sessions, world):
    world.add_item()
    _, few = count_queries(file_sessions, world, f"{world.url}/items", world.sender)
    for number in range(4):
        owner_id = helpers.register(world.client, f"owner{number}@example.com", "nurse")
        world.client.post(
            f"{world.url}/items", json=helpers.item_body(), headers=world.sender
        )

    size, many = count_queries(file_sessions, world, f"{world.url}/items", world.sender)

    assert size == 5
    assert few == many
