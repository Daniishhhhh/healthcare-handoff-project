"""Payload validation, new defaults, error codes and the handoff view."""

from datetime import datetime, timedelta

import pytest
from pydantic import TypeAdapter, ValidationError

from app import policy
from app.domain.gate import evaluate
from app.exceptions import CheckInProgress
from app.models.receiver_check import ReceiverCheck
from app.schemas.fact import FactIn, stored_payload
from app.schemas.handoff import AcceptRequest, HandoffPatch
from app.schemas.item import DecisionRequest
from app.services.audit_service import AuditService
from app.services.handoff_service import HandoffService
from app.services.views import handoff_view
from tests import helpers

fact = TypeAdapter(FactIn)


@pytest.mark.parametrize("kind, payload, stored", [
    ("MEDICATION", {"drug": " Aspirin ", "action": "START", "dose": " "},
     {"drug": "Aspirin", "action": "START"}),
    ("ALLERGY", {"substance": "Latex", "severity": "MILD"}, {"substance": "Latex", "severity": "MILD"}),
    ("CONTINGENCY", {"condition": "Fever", "action": "Call"}, {"condition": "Fever", "action": "Call"}),
])
def test_valid_payloads(kind, payload, stored):
    assert stored_payload(fact.validate_python({"kind": kind, "payload": payload})) == stored


@pytest.mark.parametrize("kind, payload", [
    ("MEDICATION", {"drug": "Aspirin"}),
    ("MEDICATION", {"drug": "  ", "action": "STOP"}),
    ("MEDICATION", {"drug": "Aspirin", "action": "PAUSE"}),
    ("MEDICATION", {"drug": "x" * 201, "action": "STOP"}),
    ("MEDICATION", {"drug": 5, "action": "STOP"}),
    ("ALLERGY", {"substance": "Latex", "drug": "Aspirin"}),
    ("ALLERGY", {"substance": "Latex", "severity": "BAD"}),
    ("CONTINGENCY", {"condition": "Fever"}),
    ("LAB", {"test": "FBC"}),
])
def test_invalid_payloads(kind, payload):
    with pytest.raises(ValidationError):
        fact.validate_python({"kind": kind, "payload": payload})


@pytest.mark.parametrize("model, data", [
    (HandoffPatch, {"facts": None}),
    (HandoffPatch, {"allergy_status": None}),
    (AcceptRequest, {"override": True, "reason": "too short"}),
    (DecisionRequest, {"decision": "DECLINE"}),
])
def test_refused_requests(model, data):
    with pytest.raises(ValidationError):
        model.model_validate(data)


def test_unknown_audit_action_is_refused(db_session):
    with pytest.raises(ValueError):
        AuditService(db_session).log_action(None, "USER", "u", "SHRED")


def test_facts_reach_the_response_and_the_gate_view(client, db_session):
    sender_id, sender = helpers.user(client, "s@example.com", "doctor")
    receiver_id, _ = helpers.user(client, "r@example.com", "doctor")
    patient = client.post("/patients", headers=sender,
                          json={"mrn": "M1", "name": "Synthetic Patient"}).json()
    body = {
        "patient_id": patient["id"], "assigned_to": receiver_id, "diagnosis_summary": "Pneumonia",
        "follow_up_deadline": (datetime.utcnow() + timedelta(days=1)).isoformat(),
        "allergy_status": "HAS_ALLERGIES", "illness_severity": "WATCHER",
        "facts": [{"kind": "ALLERGY", "payload": {"substance": "Latex"}}],
    }
    created = client.post("/handoffs", headers=sender, json=body)
    assert created.status_code == 201, created.text
    data = created.json()
    assert (data["responsible_id"], data["content_version"]) == (sender_id, 1)
    assert [f["payload"] for f in data["facts"]] == [{"substance": "Latex"}]

    patched = client.patch(f"/handoffs/{data['id']}", headers=sender, json={
        "additional_notes": "Synthetic note",
        "facts": [{"kind": "CONTINGENCY", "payload": {"condition": "Fever", "action": "Call"}}]})
    assert patched.json()["version"] == data["version"] + 1
    assert [f["kind"] for f in patched.json()["facts"]] == ["CONTINGENCY"]

    handoff = HandoffService(db_session).require_handoff(data["id"])
    view = handoff_view(db_session, handoff)
    assert (view.sender_id, view.receiver_id, view.illness_severity) == (sender_id, receiver_id, "WATCHER")
    assert [f.kind for f in view.facts] == ["CONTINGENCY"]
    assert "ALLERGY_NOT_LISTED" in {f.code for f in evaluate(view, datetime.utcnow())}

    policy.require_no_open_check(db_session, receiver_id, handoff.id)
    db_session.add(ReceiverCheck(id="c", handoff_id=handoff.id, receiver_id=receiver_id,
                                 content_version=1, budget=3))
    db_session.commit()
    with pytest.raises(CheckInProgress) as locked:
        policy.require_no_open_check(db_session, receiver_id, handoff.id)
    assert locked.value.status_code == 423
    policy.require_no_open_check(db_session, sender_id, handoff.id)
