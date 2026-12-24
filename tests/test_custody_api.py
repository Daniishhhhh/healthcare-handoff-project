"""Custody through the API: what moves a task, when a handoff is accepted, what a check hides."""

import ast
from pathlib import Path

import pytest

from app.models.audit_log import AuditLog
from app.models.receiver_check import CheckStatusEnum, ReceiverCheck
from app.models.user import User
from app.services.custody_service import CustodyService
from tests import helpers
from tests.helpers import World

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def world(file_client):
    return World(file_client)


@pytest.fixture
def admin(world):
    return helpers.user(world.client, "admin@example.com", "admin")


def post(world, path, headers, body=None):
    return world.client.post(f"{world.url}/{path}", json=body, headers=headers)


def get(world, url, headers):
    response = world.client.get(url, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def error(response, status):
    assert response.status_code == status, response.text
    return response.json()["error"]


def check_status(file_sessions, check_id):
    with file_sessions() as db:
        return db.get(ReceiverCheck, check_id).status


def test_accept_needs_every_task_decided_and_a_passed_check(file_sessions, world):
    item = world.add_item()
    world.submit()
    assert error(post(world, "accept", world.receiver), 409) == "CHECK_REQUIRED"

    check_id = helpers.add_check(world.client, world.handoff_id)
    refused = post(world, "accept", world.receiver)
    assert error(refused, 409) == "UNDECIDED_TASKS"
    assert refused.json()["details"]["item_ids"] == [item["id"]]

    decided = post(world, f"items/{item['id']}/decision", world.receiver, {"decision": "ACCEPT"})
    assert (decided.json()["owner_id"], decided.json()["pending_decision"]) == (
        world.sender_id, "ACCEPT")
    accepted = post(world, "accept", world.receiver).json()

    assert (accepted["status"], accepted["responsible_id"], accepted["override"]) == (
        "ACCEPTED", world.receiver_id, None)
    assert get(world, f"{world.url}/items/{item['id']}", world.sender)["owner_id"] == world.receiver_id
    assert check_status(file_sessions, check_id) == CheckStatusEnum.CONSUMED


def test_a_check_of_older_content_does_not_count(world):
    world.submit()
    helpers.add_check(world.client, world.handoff_id)
    assert post(world, "return", world.receiver, {"reason": "wrong dose"}).status_code == 200
    world.client.patch(world.url, json={"additional_notes": "corrected"}, headers=world.sender)
    world.submit()

    assert error(post(world, "accept", world.receiver), 409) == "CHECK_REQUIRED"


def test_override_leaves_undecided_tasks_with_the_sender(file_sessions, world):
    item = world.add_item()
    world.submit()
    check_id = helpers.add_check(world.client, world.handoff_id, "OPEN")

    short = post(world, "accept", world.receiver, {"override": True, "reason": "busy"})
    assert short.status_code == 422
    accepted = post(world, "accept", world.receiver,
                    {"override": True, "reason": "Patient is deteriorating"})

    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["override"]["skipped"] == ["CHECK_REQUIRED", "UNDECIDED_TASKS"]
    task = get(world, f"{world.url}/items/{item['id']}", world.sender)
    assert (task["owner_id"], task["transfer_state"]) == (world.sender_id, "PROPOSED")
    assert check_status(file_sessions, check_id) == CheckStatusEnum.FAILED


def test_submit_needs_a_reason_for_each_warning(world):
    refused = post(world, "submit", world.sender)

    assert error(refused, 409) == "WARNINGS_NOT_ACKNOWLEDGED"
    [warning] = refused.json()["details"]["warnings"]
    submitted = post(world, "submit", world.sender, {"acknowledgements": [
        {"code": warning["code"], "field": warning["field"], "reason": "Nothing left to do"}]})
    assert submitted.json()["acknowledged_warnings"][0]["user_id"] == world.sender_id


def test_query_reply_and_accept_after_acceptance(world):
    item = world.add_item()
    url = f"items/{item['id']}"
    world.submit()
    post(world, f"{url}/decision", world.receiver, {"decision": "QUERY", "note": "Which wound?"})
    helpers.add_check(world.client, world.handoff_id)
    assert post(world, "accept", world.receiver).status_code == 200

    replied = post(world, f"{url}/reply", world.sender, {"note": "The left one"}).json()
    assert (replied["transfer_state"], replied["reply_note"]) == ("PROPOSED", "The left one")
    taken = post(world, f"{url}/decision", world.receiver, {"decision": "ACCEPT"}).json()
    assert (taken["owner_id"], taken["transfer_state"]) == (world.receiver_id, "ACCEPTED")
    offered = post(world, f"{url}/propose", world.receiver).json()
    assert (offered["owner_id"], offered["proposed_to"]) == (world.receiver_id, world.sender_id)


def test_my_tasks_lists_owned_and_proposed(world):
    item = world.add_item()
    assert get(world, "/me/tasks", world.receiver) == {"owned": [], "proposed": []}
    world.submit()

    proposed = get(world, "/me/tasks", world.receiver)["proposed"]
    owned = get(world, "/me/tasks", world.sender)["owned"]

    assert [(t["id"], t["patient_name"]) for t in proposed] == [(item["id"], "Synthetic Patient")]
    assert [t["handoff_id"] for t in owned] == [world.handoff_id]


def test_an_open_check_hides_the_handoff_everywhere(world, admin):
    admin_id, admin_headers = admin
    item = world.add_item(title="SECRET-TASK", description="SECRET-TEXT")
    world.submit()
    check_id = helpers.add_check(world.client, world.handoff_id, "OPEN")
    base = world.url
    calls = [
        ("get", base, None), ("get", f"{base}/items", None), ("get", f"{base}/items/{item['id']}", None),
        ("post", f"{base}/readiness-check", None), ("post", f"{base}/accept", {}),
        ("post", f"{base}/return", {"reason": "r"}), ("post", f"{base}/escalate", {"reason": "r"}),
        ("post", f"{base}/resolve-escalation", {"action_taken": "r"}), ("post", f"{base}/complete", {}),
        ("post", f"{base}/items", helpers.item_body()),
        ("patch", f"{base}/items/{item['id']}", {"status": "COMPLETED"}),
        ("post", f"{base}/items/{item['id']}/decision", {"decision": "ACCEPT"}),
        ("post", f"{base}/items/{item['id']}/reply", {"note": "n"}),
        ("post", f"{base}/items/{item['id']}/propose", {}),
    ]
    for method, url, body in calls:
        response = world.client.request(method, url, json=body, headers=world.receiver)
        assert error(response, 423) == "CHECK_IN_PROGRESS", url
        assert response.json()["details"] == {"check_id": check_id}

    stub = {"id": world.handoff_id, "patient_name": "Synthetic Patient", "status": "PENDING_REVIEW",
            "locked": True, "check_id": check_id}
    assert get(world, "/handoffs", world.receiver)["items"] == [stub]
    assert get(world, "/me/tasks", world.receiver) == {"owned": [], "proposed": [stub]}
    # only the person whose check is open is locked
    assert get(world, world.url, world.sender)["check"]["open_check_id"] == check_id


def test_deactivating_someone_with_open_work_is_refused(world, admin):
    admin_id, headers = admin
    item = world.add_item()
    world.accept()
    url = f"/users/{world.receiver_id}"

    refused = world.client.patch(url, json={"is_active": False}, headers=headers)
    assert error(refused, 409) == "OWNS_OPEN_WORK"
    assert refused.json()["details"] == {
        "item_ids": [item["id"]], "responsible": [world.handoff_id]}

    moved = post(world, "reassign", headers, {"to": world.sender_id, "reason": "Leaving"})
    assert moved.status_code == 200, moved.text
    assert moved.json()["responsible_id"] == world.sender_id
    assert world.client.patch(url, json={"is_active": False}, headers=headers).status_code == 200


def test_every_ownership_change_has_one_audit_record(file_sessions, world, admin):
    admin_id, headers = admin
    item = world.add_item()
    world.accept()
    post(world, f"items/{item['id']}/reassign", headers, {"to": admin_id, "reason": "cover"})

    with file_sessions() as db:
        rows = db.query(AuditLog).filter(AuditLog.entity_id == item["id"]).order_by(
            AuditLog.created_at).all()
        chain = [(r.old_values["owner_id"], r.new_values["owner_id"]) for r in rows
                 if r.new_values and "owner_id" in r.new_values]
    assert chain == [(None, world.sender_id), (world.sender_id, world.receiver_id),
                     (world.receiver_id, admin_id)]


def test_accepting_while_being_deactivated_changes_nothing(file_sessions, world, monkeypatch):
    world.submit()
    helpers.add_check(world.client, world.handoff_id)
    original = CustodyService.load

    def load_then_deactivate(self, handoff, items, people=()):
        state = original(self, handoff, items, people)
        with file_sessions() as db:
            db.get(User, world.receiver_id).is_active = False
            db.commit()
        return state

    monkeypatch.setattr(CustodyService, "load", load_then_deactivate)

    assert error(post(world, "accept", world.receiver), 409) == "VERSION_CONFLICT"
    handoff = world.handoff()
    assert (handoff["status"], handoff["responsible_id"]) == ("PENDING_REVIEW", world.sender_id)


def test_a_task_owner_outside_the_handoff_lists_only_their_own(world, admin):
    nurse_id, nurse = helpers.user(world.client, "nurse@example.com", "nurse")
    mine = world.add_item()
    world.add_item()
    post(world, f"items/{mine['id']}/reassign", admin[1], {"to": nurse_id, "reason": "cover"})

    page = get(world, f"{world.url}/items", nurse)

    assert (page["item_count"], [i["id"] for i in page["items"]]) == (1, [mine["id"]])


def test_reopening_while_being_deactivated_changes_nothing(file_sessions, world, monkeypatch):
    item = world.add_item()
    world.accept()
    url = f"{world.url}/items/{item['id']}"
    assert world.client.patch(url, json={"status": "COMPLETED"}, headers=world.receiver).status_code == 200
    original = CustodyService.load

    def load_then_deactivate(self, handoff, items, people=()):
        state = original(self, handoff, items, people)
        with file_sessions() as db:
            db.get(User, world.receiver_id).is_active = False
            db.commit()
        return state

    monkeypatch.setattr(CustodyService, "load", load_then_deactivate)
    reopened = world.client.patch(url, json={"status": "OPEN"}, headers=world.receiver)

    assert error(reopened, 409) == "VERSION_CONFLICT"
    assert get(world, url, world.sender)["status"] == "COMPLETED"


GUARDED = {"status", "owner_id", "assigned_to", "responsible_id", "transfer_state",
           "pending_decision", "content_version"}
# the custody service writes the rows; the check service writes only receiver_checks.status
MAY_WRITE = {"app/services/custody_service.py", "app/services/check_service.py"}


def writes(path: Path):
    """Line numbers that set a custody column on an existing object or in a bulk update."""
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                for inner in ast.walk(target):
                    if isinstance(inner, ast.Attribute) and inner.attr in GUARDED:
                        yield node.lineno
        elif isinstance(node, ast.Call):
            name = getattr(node.func, "attr", getattr(node.func, "id", None))
            if name == "setattr" and len(node.args) > 1 and getattr(node.args[1], "value", None) in GUARDED:
                yield node.lineno
            if name in ("values", "update") and (
                    any(k.arg in GUARDED for k in node.keywords)
                    or any(isinstance(n, ast.Constant) and n.value in GUARDED
                           for a in node.args if isinstance(a, ast.Dict) for n in a.keys)):
                yield node.lineno


def test_only_the_custody_service_moves_a_handoff_or_a_task():
    found = [
        f"{path.relative_to(ROOT).as_posix()}:{line}"
        for path in (ROOT / "app").rglob("*.py")
        if path.relative_to(ROOT).as_posix() not in MAY_WRITE
        for line in writes(path)
    ]

    assert found == []


def test_an_admin_cannot_deactivate_themselves_while_holding_work(world):
    first, headers = helpers.user(world.client, "admin1@example.com", "admin")
    helpers.user(world.client, "admin2@example.com", "admin")
    created = world.client.post(f"{world.url}/items", json=helpers.item_body(), headers=headers)
    assert created.status_code == 201, created.text

    response = world.client.patch(f"/users/{first}", json={"is_active": False}, headers=headers)

    assert response.status_code == 409, response.text
    assert response.json()["details"]["item_ids"] == [created.json()["id"]]
    assert world.client.get("/auth/me", headers=headers).status_code == 200
