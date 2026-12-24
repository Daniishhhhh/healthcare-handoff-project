"""A state change and its audit record are stored together or not at all."""

import pytest

from app.models.audit_log import AuditLog
from app.models.escalation_event import EscalationEvent
from app.models.handoff import Handoff, HandoffStatusEnum
from app.models.handoff_item import HandoffItem, ItemStatusEnum
from app.models.patient import Patient
from app.models.user import User
from app.repositories.audit_repo import AuditLogRepository
from tests import helpers
from tests.helpers import World


@pytest.fixture
def world(file_client):
    return World(file_client)


@pytest.fixture
def break_audit(monkeypatch):
    """Returns a switch that makes every later audit insert fail."""

    def fail(self, obj):
        raise RuntimeError("audit insert failed")

    return lambda: monkeypatch.setattr(AuditLogRepository, "create", fail)


def count(sessions, model, **filters) -> int:
    with sessions() as db:
        return db.query(model).filter_by(**filters).count()


def load(sessions, model, id):
    with sessions() as db:
        return db.get(model, id)


def test_successful_requests_are_committed_with_their_audit_rows(file_sessions, world):
    item = world.add_item()
    world.accept()
    world.client.patch(
        f"{world.url}/items/{item['id']}", json={"status": "COMPLETED"}, headers=world.receiver
    )

    assert count(file_sessions, User) == 2
    assert count(file_sessions, Patient) == 1
    assert load(file_sessions, Handoff, world.handoff_id).status == HandoffStatusEnum.ACCEPTED
    assert load(file_sessions, HandoffItem, item["id"]).status == ItemStatusEnum.COMPLETED
    # created, decision recorded, taken on acceptance, completed
    assert count(file_sessions, AuditLog, entity_id=item["id"]) == 4
    assert count(file_sessions, AuditLog, entity_id=world.handoff_id) == 3


def test_signup_rolls_back(file_sessions, file_client, break_audit):
    break_audit()
    response = file_client.post(
        "/auth/signup",
        json={"email": "a@example.com", "password": helpers.PASSWORD, "role": "nurse"},
    )
    assert response.status_code == 500
    assert count(file_sessions, User) == 0


def test_create_patient_rolls_back(file_sessions, world, break_audit):
    break_audit()
    response = world.client.post(
        "/patients", json=helpers.patient_body("MRN-H2"), headers=world.sender
    )
    assert response.status_code == 500
    assert count(file_sessions, Patient, mrn="MRN-H2") == 0


def test_create_handoff_rolls_back(file_sessions, world, break_audit):
    break_audit()
    response = world.client.post(
        "/handoffs",
        json=helpers.handoff_body(world.patient_id, world.receiver_id),
        headers=world.sender,
    )
    assert response.status_code == 500
    assert count(file_sessions, Handoff) == 1


def test_update_handoff_rolls_back(file_sessions, world, break_audit):
    break_audit()
    response = world.client.patch(
        world.url,
        json=helpers.handoff_body(world.patient_id, world.receiver_id, additional_notes="changed"),
        headers=world.sender,
    )
    assert response.status_code == 500
    assert load(file_sessions, Handoff, world.handoff_id).additional_notes is None


def test_accept_rolls_back(file_sessions, world, break_audit):
    world.submit()
    helpers.add_check(world.client, world.handoff_id)
    break_audit()
    response = world.client.post(f"{world.url}/accept", headers=world.receiver)
    assert response.status_code == 500
    handoff = load(file_sessions, Handoff, world.handoff_id)
    assert handoff.status == HandoffStatusEnum.PENDING_REVIEW
    assert handoff.accepted_at is None


def test_complete_rolls_back(file_sessions, world, break_audit):
    world.accept()
    break_audit()
    response = world.client.post(f"{world.url}/complete", headers=world.receiver)
    assert response.status_code == 500
    handoff = load(file_sessions, Handoff, world.handoff_id)
    assert handoff.status == HandoffStatusEnum.ACCEPTED
    assert handoff.completed_at is None


def test_create_item_rolls_back(file_sessions, world, break_audit):
    break_audit()
    response = world.client.post(
        f"{world.url}/items", json=helpers.item_body(), headers=world.sender
    )
    assert response.status_code == 500
    assert count(file_sessions, HandoffItem) == 0


def test_update_item_rolls_back(file_sessions, world, break_audit):
    item = world.add_item()
    world.accept()
    break_audit()
    response = world.client.patch(
        f"{world.url}/items/{item['id']}", json={"status": "COMPLETED"}, headers=world.receiver
    )
    assert response.status_code == 500
    assert load(file_sessions, HandoffItem, item["id"]).status == ItemStatusEnum.OPEN


def test_escalate_rolls_back(file_sessions, world, break_audit):
    world.submit()
    break_audit()
    response = world.client.post(
        f"{world.url}/escalate", json={"reason": "worse"}, headers=world.sender
    )
    assert response.status_code == 500
    assert count(file_sessions, EscalationEvent) == 0
    assert load(file_sessions, Handoff, world.handoff_id).status == HandoffStatusEnum.PENDING_REVIEW


def test_submit_rolls_back(file_sessions, world, break_audit):
    break_audit()
    response = helpers.submit(world.client, f"{world.url}", world.sender)
    assert response.status_code == 500
    handoff = load(file_sessions, Handoff, world.handoff_id)
    assert handoff.status == HandoffStatusEnum.DRAFT
    assert not handoff.is_ready


def test_resolve_rolls_back(file_sessions, world, break_audit):
    world.submit()
    world.client.post(f"{world.url}/escalate", json={"reason": "worse"}, headers=world.sender)
    break_audit()
    response = world.client.post(
        f"{world.url}/resolve-escalation", json={"action_taken": "seen"}, headers=world.sender
    )
    assert response.status_code == 500
    assert load(file_sessions, Handoff, world.handoff_id).status == HandoffStatusEnum.ESCALATED
