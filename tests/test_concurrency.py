"""Every write to a handoff or item is compare-and-swap."""

import sqlite3

import pytest
from sqlalchemy import text
from sqlalchemy.orm.exc import StaleDataError

from app.db.database import make_engine
from app.db.unit_of_work import unit_of_work
from app.models.escalation_event import EscalationEvent
from app.models.handoff import Handoff, HandoffStatusEnum
from app.models.handoff_item import HandoffItem
from app.services.handoff_service import HandoffService
from app.services.readiness_service import ReadinessService
from tests import helpers
from tests.helpers import World


@pytest.fixture
def world(file_client):
    return World(file_client)


@pytest.fixture
def two_sessions(file_sessions):
    first, second = file_sessions(), file_sessions()
    yield first, second
    first.close()
    second.close()


def read(db, handoff_id):
    """Load a handoff and keep it, as a request does between reading and writing."""
    return HandoffService(db).handoff_repo.get(handoff_id)


def add_item(db, world):
    with unit_of_work(db):
        HandoffService(db).add_item(
            handoff_id=world.handoff_id,
            title="Late item",
            item_type="OTHER",
            assigned_to=world.receiver_id,
            user_id=world.sender_id,
        )


def transition(db, world, status):
    with unit_of_work(db):
        HandoffService(db).transition_status(world.handoff_id, status, world.receiver_id)


def move_to(file_sessions, world, status):
    with file_sessions() as db:
        db.get(Handoff, world.handoff_id).status = status
        db.commit()


def bump_elsewhere(file_sessions, handoff_id):
    with file_sessions() as db:
        db.get(Handoff, handoff_id).additional_notes = "changed by someone else"
        db.commit()


def test_item_added_first_makes_complete_fail(file_sessions, two_sessions, world):
    move_to(file_sessions, world, HandoffStatusEnum.ACCEPTED)
    completing, adding = two_sessions
    held = read(completing, world.handoff_id)
    read(adding, world.handoff_id)

    add_item(adding, world)
    with pytest.raises(StaleDataError):
        transition(completing, world, "COMPLETED")

    with file_sessions() as db:
        assert db.get(Handoff, world.handoff_id).status == HandoffStatusEnum.ACCEPTED
        assert db.query(HandoffItem).count() == 1
    assert held is not None


def test_complete_first_makes_item_add_fail(file_sessions, two_sessions, world):
    move_to(file_sessions, world, HandoffStatusEnum.ACCEPTED)
    completing, adding = two_sessions
    read(completing, world.handoff_id)
    held = read(adding, world.handoff_id)

    transition(completing, world, "COMPLETED")
    with pytest.raises(StaleDataError):
        add_item(adding, world)

    with file_sessions() as db:
        assert db.get(Handoff, world.handoff_id).status == HandoffStatusEnum.COMPLETED
        assert db.query(HandoffItem).count() == 0
    assert held is not None


def test_only_one_of_two_accepts_succeeds(file_sessions, two_sessions, world):
    move_to(file_sessions, world, HandoffStatusEnum.PENDING_REVIEW)
    first, second = two_sessions
    read(first, world.handoff_id)
    held = read(second, world.handoff_id)

    transition(first, world, "ACCEPTED")
    with pytest.raises(StaleDataError):
        transition(second, world, "ACCEPTED")
    assert held is not None


def test_item_changes_bump_both_versions(world):
    assert world.handoff()["version"] == 1
    item = world.add_item()
    assert item["version"] == 1
    assert world.handoff()["version"] == 2

    url = f"{world.url}/items/{item['id']}"
    for expected_item, expected_handoff in ((2, 3), (3, 4)):
        # the second PATCH repeats the same status and is still a write
        response = world.client.patch(url, json={"status": "IN_PROGRESS"}, headers=world.sender)
        assert response.json()["version"] == expected_item
        assert world.handoff()["version"] == expected_handoff


def mutations(world, item_id, version):
    """(method, url, body, headers) for every mutating call on a handoff."""
    update = helpers.handoff_body(world.patient_id, world.receiver_id)
    return [
        ("patch", world.url, update, world.sender),
        ("post", f"{world.url}/accept", {}, world.receiver),
        ("post", f"{world.url}/complete", {}, world.receiver),
        ("post", f"{world.url}/escalate", {"reason": "worse"}, world.sender),
        ("post", f"{world.url}/items", helpers.item_body(world.receiver_id), world.sender),
        ("patch", f"{world.url}/items/{item_id}", {"status": "COMPLETED"}, world.sender),
    ]


def test_stale_expected_version_is_rejected_everywhere(world):
    item = world.add_item()
    for method, url, body, headers in mutations(world, item["id"], 99):
        response = world.client.request(
            method, url, json={**body, "expected_version": 99}, headers=headers
        )
        current = 1 if url.endswith(item["id"]) else 2
        assert response.status_code == 409, (method, url, response.text)
        assert response.json()["error"] == "VERSION_CONFLICT", url
        assert response.json()["details"] == {"current_version": current}, url
    assert world.handoff()["version"] == 2


def test_current_expected_version_is_accepted(world):
    assert world.client.post(
        f"{world.url}/accept", json={"expected_version": 1}, headers=world.receiver
    ).status_code == 200
    version = world.handoff()["version"]
    assert world.client.post(
        f"{world.url}/complete", json={"expected_version": version}, headers=world.receiver
    ).status_code == 200


def test_lost_race_during_accept_is_a_409(file_sessions, world, monkeypatch):
    original = ReadinessService.assert_ready

    def assert_ready_then_lose_race(self, handoff):
        original(self, handoff)
        bump_elsewhere(file_sessions, handoff.id)

    monkeypatch.setattr(ReadinessService, "assert_ready", assert_ready_then_lose_race)

    response = world.client.post(f"{world.url}/accept", headers=world.receiver)

    assert response.status_code == 409
    assert response.json()["error"] == "VERSION_CONFLICT"
    assert response.json()["details"] == {"current_version": 2}
    assert world.handoff()["status"] == "DRAFT"


def test_escalating_twice_is_still_compare_and_swap(file_sessions, world):
    for expected in (2, 3):
        response = world.client.post(
            f"{world.url}/escalate", json={"reason": "worse"}, headers=world.sender
        )
        assert response.status_code == 200
        assert world.handoff()["version"] == expected
    with file_sessions() as db:
        assert db.query(EscalationEvent).count() == 2


def test_sqlite_enforces_foreign_keys_and_waits_for_locks(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 'p.db').as_posix()}")
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1
        assert connection.execute(text("PRAGMA busy_timeout")).scalar() >= 5000
    engine.dispose()


def test_locked_database_is_a_503(file_sessions, world):
    path = file_sessions.kw["bind"].url.database
    blocker = sqlite3.connect(path, isolation_level=None)
    blocker.execute("BEGIN IMMEDIATE")
    try:
        response = world.client.post(
            "/patients", json=helpers.patient_body("MRN-LOCK"), headers=world.sender
        )
    finally:
        blocker.execute("ROLLBACK")
        blocker.close()

    assert response.status_code == 503
    assert response.json()["error"] == "DATABASE_BUSY"
