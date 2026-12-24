"""Every write to a handoff or item is compare-and-swap."""

import sqlite3
from datetime import datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.orm.exc import StaleDataError

from app.db.database import make_engine
from app.db.unit_of_work import unit_of_work
from app.models.escalation_event import EscalationEvent
from app.models.handoff import Handoff, HandoffStatusEnum
from app.models.handoff_item import HandoffItem, ItemTypeEnum
from app.repositories.item_repo import HandoffItemRepository
from app.services import custody_service
from app.services.escalation_service import EscalationService
from app.services.handoff_service import HandoffService
from app.services.custody_service import CustodyService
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
            user_id=world.sender_id,
        )


def transition(db, world, status):
    with unit_of_work(db):
        service = HandoffService(db)
        if status == "COMPLETED":
            service.complete_handoff(world.handoff_id, world.receiver_id)
        else:
            service.accept_handoff(world.handoff_id, world.receiver_id, override=True,
                                   reason="Concurrency test override")


def move_to(file_sessions, world, status):
    with file_sessions() as db:
        db.get(Handoff, world.handoff_id).status = status
        db.commit()


def bump_elsewhere(file_sessions, handoff_id):
    with file_sessions() as db:
        db.get(Handoff, handoff_id).additional_notes = "changed by someone else"
        db.commit()


def test_item_added_first_makes_complete_fail(file_sessions, two_sessions, world, monkeypatch):
    move_to(file_sessions, world, HandoffStatusEnum.ACCEPTED)
    completing, adding = two_sessions
    held = read(completing, world.handoff_id)
    read(adding, world.handoff_id)

    # the item lands after completion has looked for open items, before it writes
    original = HandoffItemRepository.find_by_handoff

    def find_then_lose_race(self, handoff_id):
        found = original(self, handoff_id)
        monkeypatch.setattr(HandoffItemRepository, "find_by_handoff", original)
        add_item(adding, world)
        return found

    monkeypatch.setattr(HandoffItemRepository, "find_by_handoff", find_then_lose_race)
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
    world.accept()
    before = world.handoff()["version"]
    taken = world.client.get(f"{world.url}/items/{item['id']}", headers=world.receiver).json()["version"]

    url = f"{world.url}/items/{item['id']}"
    for expected_item, expected_handoff in ((taken + 1, before + 1), (taken + 2, before + 2)):
        # the second PATCH repeats the same status and is still a write
        response = world.client.patch(url, json={"status": "IN_PROGRESS"}, headers=world.receiver)
        assert response.json()["version"] == expected_item
        assert world.handoff()["version"] == expected_handoff


def mutations(world, item_id, version):
    """(method, url, body, headers) for every mutating call on a handoff."""
    update = helpers.handoff_body(world.patient_id, world.receiver_id)
    return [
        ("patch", world.url, update, world.sender),
        ("post", f"{world.url}/submit", {}, world.sender),
        ("post", f"{world.url}/resolve-escalation", {"action_taken": "seen"}, world.sender),
        ("post", f"{world.url}/accept", {}, world.receiver),
        ("post", f"{world.url}/complete", {}, world.receiver),
        ("post", f"{world.url}/escalate", {"reason": "worse"}, world.sender),
        ("post", f"{world.url}/items", helpers.item_body(), world.sender),
        ("post", f"{world.url}/return", {"reason": "wrong"}, world.sender),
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
    assert helpers.submit(
        world.client, world.url, world.sender, expected_version=1
    ).status_code == 200
    helpers.add_check(world.client, world.handoff_id)
    assert world.client.post(
        f"{world.url}/accept", json={"expected_version": 2}, headers=world.receiver
    ).status_code == 200
    version = world.handoff()["version"]
    assert world.client.post(
        f"{world.url}/complete", json={"expected_version": version}, headers=world.receiver
    ).status_code == 200


def test_lost_race_during_accept_is_a_409(file_sessions, world, monkeypatch):
    world.submit()
    helpers.add_check(world.client, world.handoff_id)
    original = CustodyService.load

    def load_then_lose_race(self, handoff, items, people=()):
        state = original(self, handoff, items, people)
        bump_elsewhere(file_sessions, handoff.id)
        return state

    monkeypatch.setattr(CustodyService, "load", load_then_lose_race)

    response = world.client.post(f"{world.url}/accept", headers=world.receiver)

    assert response.status_code == 409
    assert response.json()["error"] == "VERSION_CONFLICT"
    assert response.json()["details"] == {"current_version": 3}
    assert world.handoff()["status"] == "PENDING_REVIEW"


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


def test_lost_race_on_item_patch_reports_both_versions(file_sessions, world, monkeypatch):
    """The stale row can be the parent, so the item's version alone would mislead."""
    item = world.add_item()
    world.accept()
    before = world.handoff()["version"]
    taken = world.client.get(f"{world.url}/items/{item['id']}", headers=world.receiver).json()["version"]
    original = custody_service.touch
    raced = []

    def touch_after_losing_race(obj):
        if not raced:
            raced.append(True)
            bump_elsewhere(file_sessions, world.handoff_id)
        original(obj)

    monkeypatch.setattr(custody_service, "touch", touch_after_losing_race)

    response = world.client.patch(
        f"{world.url}/items/{item['id']}", json={"status": "COMPLETED"}, headers=world.receiver
    )

    assert response.status_code == 409
    assert response.json()["details"] == {"current_version": taken, "handoff_version": before + 1}


def two_overdue_handoffs(file_sessions, world) -> list:
    second = world.client.post(
        "/handoffs",
        json=helpers.handoff_body(world.patient_id, world.receiver_id),
        headers=world.sender,
    ).json()["id"]
    ids = [world.handoff_id, second]
    with file_sessions() as db:
        for number, handoff_id in enumerate(ids):
            db.get(Handoff, handoff_id).status = HandoffStatusEnum.ACCEPTED
            db.add(
                HandoffItem(
                    id=f"overdue-{number}",
                    handoff_id=handoff_id,
                    title="Overdue",
                    item_type=ItemTypeEnum.OTHER,
                    assigned_to=world.receiver_id,
                    due_date=datetime.utcnow() - timedelta(hours=1),
                )
            )
        db.commit()
    return ids


def run_overdue_job(file_sessions, during_first_escalation):
    """Run the job, calling the hook with the first handoff it is about to write."""
    with file_sessions() as db:
        service = EscalationService(db)
        original = service.escalation_repo.create
        seen = []

        def create(event):
            if not seen:
                seen.append(event.handoff_id)
                during_first_escalation(event.handoff_id)
            return original(event)

        service.escalation_repo.create = create
        events = service.check_and_escalate_overdue()
        return seen[0], [e.handoff_id for e in events]


def status_of(file_sessions, handoff_id):
    with file_sessions() as db:
        return db.get(Handoff, handoff_id).status


def test_overdue_job_leaves_a_handoff_completed_while_it_ran(file_sessions, world):
    ids = two_overdue_handoffs(file_sessions, world)

    def complete_the_other(first):
        with file_sessions() as db:
            other = next(i for i in ids if i != first)
            db.get(Handoff, other).status = HandoffStatusEnum.COMPLETED
            db.commit()

    first, escalated = run_overdue_job(file_sessions, complete_the_other)

    other = next(i for i in ids if i != first)
    assert escalated == [first]
    assert status_of(file_sessions, other) == HandoffStatusEnum.COMPLETED


def test_overdue_job_carries_on_after_a_conflict(file_sessions, world):
    ids = two_overdue_handoffs(file_sessions, world)

    first, escalated = run_overdue_job(
        file_sessions, lambda handoff_id: bump_elsewhere(file_sessions, handoff_id)
    )

    other = next(i for i in ids if i != first)
    assert escalated == [other]
    assert status_of(file_sessions, first) == HandoffStatusEnum.ACCEPTED
    assert status_of(file_sessions, other) == HandoffStatusEnum.ESCALATED
