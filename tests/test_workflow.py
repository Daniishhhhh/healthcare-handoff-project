"""The handoff state machine, as docs/API_CONTRACT.md describes it."""

import ast
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from app.exceptions import InvalidStateTransition
from app.models.escalation_event import EscalationEvent
from app.models.handoff import Handoff, HandoffStatusEnum
from app.models.handoff_item import HandoffItem, ItemStatusEnum, ItemTypeEnum
from app.services.escalation_service import EscalationService
from tests import helpers
from tests.helpers import World

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def world(file_client):
    return World(file_client)


def post(world, action, headers=None, **body):
    return world.client.post(f"{world.url}/{action}", json=body or None, headers=headers or world.sender)


def assert_error(response, status, code):
    assert response.status_code == status, response.text
    assert response.json()["error"] == code, response.text


def set_status(file_sessions, world, status):
    with file_sessions() as db:
        db.get(Handoff, world.handoff_id).status = status
        db.commit()


def add_overdue_item(file_sessions, world, title="Overdue"):
    with file_sessions() as db:
        db.add(
            HandoffItem(
                id="overdue-1",
                handoff_id=world.handoff_id,
                title=title,
                item_type=ItemTypeEnum.OTHER,
                assigned_to=world.receiver_id,
                due_date=datetime.utcnow() - timedelta(hours=1),
            )
        )
        db.commit()


def events(file_sessions):
    with file_sessions() as db:
        return db.query(EscalationEvent).count()


# ── COMPLETED is terminal ────────────────────────────────────────────────────

def test_completed_handoff_cannot_be_escalated(file_sessions, world):
    set_status(file_sessions, world, HandoffStatusEnum.COMPLETED)

    response = post(world, "escalate", reason="too late")

    assert_error(response, 409, "INVALID_STATE_TRANSITION")
    assert world.handoff()["status"] == "COMPLETED"
    assert events(file_sessions) == 0


def test_service_refuses_to_escalate_a_completed_handoff(file_sessions, world):
    set_status(file_sessions, world, HandoffStatusEnum.COMPLETED)

    with file_sessions() as db:
        with pytest.raises(InvalidStateTransition):
            EscalationService(db).escalate_handoff(world.handoff_id, "AUTO", "x", None)
        assert db.get(Handoff, world.handoff_id).status == HandoffStatusEnum.COMPLETED


def test_overdue_job_ignores_a_completed_handoff(file_sessions, world):
    set_status(file_sessions, world, HandoffStatusEnum.COMPLETED)
    add_overdue_item(file_sessions, world)

    with file_sessions() as db:
        assert EscalationService(db).check_and_escalate_overdue() == []


def test_overdue_job_reason_fits_its_column(file_sessions, world):
    set_status(file_sessions, world, HandoffStatusEnum.ACCEPTED)
    add_overdue_item(file_sessions, world, title="T" * 255)

    with file_sessions() as db:
        [event] = EscalationService(db).check_and_escalate_overdue()
        assert len(event.reason) <= 255


@pytest.mark.parametrize("action,body", [
    ("submit", {}),
    ("accept", {}),
    ("escalate", {"reason": "r"}),
    ("resolve-escalation", {"action_taken": "a"}),
    ("complete", {}),
])
def test_no_action_leaves_completed(file_sessions, world, action, body):
    set_status(file_sessions, world, HandoffStatusEnum.COMPLETED)
    headers = world.receiver if action == "accept" else world.sender

    assert_error(post(world, action, headers, **body), 409, "INVALID_STATE_TRANSITION")
    assert world.handoff()["status"] == "COMPLETED"


def assigns_handoff_status(path: Path):
    """Line numbers of `<something handoff-like>.status = ...` in a file."""
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Attribute) and target.attr == "status":
                    if "item" not in ast.unparse(target.value).lower():
                        yield node.lineno


def test_only_the_transition_function_assigns_handoff_status():
    found = [
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "app").rglob("*.py")
        for _ in assigns_handoff_status(path)
    ]

    assert found == ["app/services/handoff_service.py"]


# ── submit ───────────────────────────────────────────────────────────────────

def test_sender_submits_a_draft(file_sessions, world):
    response = post(world, "submit")

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "PENDING_REVIEW"
    assert response.json()["is_ready"] is True
    assert response.json()["version"] == 2


def test_submit_runs_the_readiness_gate(world):
    world.add_item(item_type="MEDICATION")

    response = post(world, "submit")

    assert_error(response, 409, "HANDOFF_NOT_READY")
    assert response.json()["details"]["failures"]
    assert world.handoff()["status"] == "DRAFT"


@pytest.mark.parametrize("status", ["PENDING_REVIEW", "ACCEPTED", "ESCALATED"])
def test_submit_only_from_draft(file_sessions, world, status):
    set_status(file_sessions, world, HandoffStatusEnum[status])

    assert_error(post(world, "submit"), 409, "INVALID_STATE_TRANSITION")
    assert world.handoff()["status"] == status


# ── accept ───────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("status", ["DRAFT", "ESCALATED", "ACCEPTED"])
def test_accept_only_from_pending_review(file_sessions, world, status):
    set_status(file_sessions, world, HandoffStatusEnum[status])

    assert_error(post(world, "accept", world.receiver), 409, "INVALID_STATE_TRANSITION")
    assert world.handoff()["status"] == status


def test_accept_on_a_draft_reports_the_state_not_the_gate(world):
    world.add_item(item_type="MEDICATION")

    assert_error(post(world, "accept", world.receiver), 409, "INVALID_STATE_TRANSITION")


def test_accept_runs_the_gate_again(world):
    assert post(world, "submit").status_code == 200
    world.add_item(item_type="MEDICATION")

    assert_error(post(world, "accept", world.receiver), 409, "HANDOFF_NOT_READY")
    assert world.handoff()["status"] == "PENDING_REVIEW"


# ── resolve an escalation ────────────────────────────────────────────────────

def test_resolve_escalation_returns_to_review_and_needs_a_new_accept(world):
    world.accept()
    assert post(world, "escalate", reason="worse").status_code == 200

    response = post(world, "resolve-escalation", world.receiver, action_taken="Seen by consultant")

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "PENDING_REVIEW"
    assert response.json()["accepted_at"] is None
    assert world.accept_only()["status"] == "ACCEPTED"


@pytest.mark.parametrize("status", ["DRAFT", "PENDING_REVIEW", "ACCEPTED"])
def test_resolve_only_from_escalated(file_sessions, world, status):
    set_status(file_sessions, world, HandoffStatusEnum[status])

    response = post(world, "resolve-escalation", action_taken="nothing to resolve")

    assert_error(response, 409, "INVALID_STATE_TRANSITION")
    assert world.handoff()["status"] == status


def test_resolve_checks_the_version(file_sessions, world):
    set_status(file_sessions, world, HandoffStatusEnum.ESCALATED)

    response = post(world, "resolve-escalation", action_taken="x", expected_version=99)

    assert_error(response, 409, "VERSION_CONFLICT")


@pytest.mark.parametrize("action,field", [("escalate", "reason"), ("resolve-escalation", "action_taken")])
@pytest.mark.parametrize("value", [None, "", "   ", "x" * 256])
def test_escalation_text_is_required_and_bounded(file_sessions, world, action, field, value):
    set_status(file_sessions, world, HandoffStatusEnum.ESCALATED)
    body = {} if value is None else {field: value}

    response = world.client.post(f"{world.url}/{action}", json=body, headers=world.sender)

    assert response.status_code == 422, response.text


# ── completion needs every item done ─────────────────────────────────────────

def test_complete_is_refused_while_items_are_open(world):
    done = world.add_item()
    started = world.add_item()
    untouched = world.add_item()
    for item, status in ((done, "COMPLETED"), (started, "IN_PROGRESS")):
        world.client.patch(
            f"{world.url}/items/{item['id']}", json={"status": status}, headers=world.sender
        )
    world.accept()

    response = post(world, "complete", world.receiver)

    assert_error(response, 409, "OPEN_ITEMS")
    assert sorted(response.json()["details"]["item_ids"]) == sorted([started["id"], untouched["id"]])
    assert world.handoff()["status"] == "ACCEPTED"


def test_complete_from_draft_with_open_items_reports_the_state(world):
    world.add_item()

    assert_error(post(world, "complete"), 409, "INVALID_STATE_TRANSITION")


def test_items_are_frozen_once_the_handoff_is_completed(file_sessions, world):
    item = world.add_item()
    set_status(file_sessions, world, HandoffStatusEnum.COMPLETED)

    added = world.client.post(
        f"{world.url}/items", json=helpers.item_body(world.receiver_id), headers=world.sender
    )
    changed = world.client.patch(
        f"{world.url}/items/{item['id']}", json={"status": "COMPLETED"}, headers=world.sender
    )

    assert_error(added, 409, "INVALID_STATE_TRANSITION")
    assert_error(changed, 409, "INVALID_STATE_TRANSITION")
    with file_sessions() as db:
        assert db.query(HandoffItem).count() == 1
        assert db.get(HandoffItem, item["id"]).status == ItemStatusEnum.OPEN


# ── item status ──────────────────────────────────────────────────────────────

def set_item(world, item, status):
    return world.client.patch(
        f"{world.url}/items/{item['id']}", json={"status": status}, headers=world.sender
    )


@pytest.mark.parametrize("status", ["OPEN", "IN_PROGRESS"])
def test_reopening_an_item_clears_completed_at(world, status):
    item = world.add_item()
    assert set_item(world, item, "COMPLETED").json()["completed_at"]

    response = set_item(world, item, status)

    assert response.status_code == 200, response.text
    assert response.json()["status"] == status
    assert response.json()["completed_at"] is None


def test_completing_an_item_twice_keeps_the_first_time(world):
    item = world.add_item()
    first = set_item(world, item, "COMPLETED").json()["completed_at"]
    time.sleep(0.05)

    assert set_item(world, item, "COMPLETED").json()["completed_at"] == first


def test_unknown_item_status_is_an_invalid_body(world):
    item = world.add_item()

    assert_error(set_item(world, item, "CANCELLED"), 422, "VALIDATION_ERROR")
