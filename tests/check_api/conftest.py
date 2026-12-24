"""Handoffs for the check tests are written straight through the models."""

import uuid
from datetime import datetime, timedelta

import pytest

from app.models.handoff import (
    AllergyStatusEnum, Handoff, HandoffPriorityEnum, HandoffStatusEnum, IllnessSeverityEnum,
)
from app.models.handoff_fact import FactKindEnum, HandoffFact
from app.models.patient import Patient
from app.models.receiver_check import ReceiverCheck, ReceiverCheckQuestion
from tests import helpers

SEVERITY_BY_FACTS = {2: "STABLE", 3: "WATCHER", 4: "UNSTABLE"}


def make_handoff(db, sender_id: str, receiver_id: str, facts: int = 2,
                 status: str = "PENDING_REVIEW") -> str:
    """A handoff whose check asks `facts` questions. Returns its id."""
    patient = Patient(id=str(uuid.uuid4()), mrn=f"MRN-{uuid.uuid4().hex[:10]}",
                      name="Synthetic Patient", created_by=sender_id)
    db.add(patient)
    db.flush()
    handoff = Handoff(
        id=str(uuid.uuid4()), patient_id=patient.id, created_by=sender_id,
        assigned_to=receiver_id, status=HandoffStatusEnum(status),
        priority=HandoffPriorityEnum.MEDIUM, diagnosis_summary="Synthetic summary.",
        illness_severity=IllnessSeverityEnum(SEVERITY_BY_FACTS[facts]),
        allergy_status=AllergyStatusEnum.HAS_ALLERGIES,
        follow_up_deadline=datetime.utcnow() + timedelta(days=3),
    )
    db.add(handoff)
    db.flush()
    payloads = [
        (FactKindEnum.MEDICATION, {"drug": "Amoxicillin", "action": "START", "dose": "500 mg",
                                   "route": "PO", "frequency": "q8h"}),
        (FactKindEnum.ALLERGY, {"substance": "Latex", "reaction": "Rash", "severity": "MILD"}),
        (FactKindEnum.CONTINGENCY, {"condition": "temperature above 38.5 C",
                                    "action": "take blood cultures"}),
    ]
    db.add_all(HandoffFact(id=str(uuid.uuid4()), handoff_id=handoff.id, kind=kind,
                           payload=payload, position=i)
               for i, (kind, payload) in enumerate(payloads))
    db.commit()
    return handoff.id


def correct_option(db, question_id: str) -> str:
    db.expire_all()
    return db.get(ReceiverCheckQuestion, question_id).correct_option_id


def wrong_option(db, question_id: str) -> str:
    db.expire_all()
    row = db.get(ReceiverCheckQuestion, question_id)
    return next(o["id"] for o in row.options if o["id"] != row.correct_option_id)


class Api:
    def __init__(self, client, db):
        self.client, self.db = client, db
        self.sender_id, self.sender = helpers.user(client, "sender@example.com")
        self.receiver_id, self.receiver = helpers.user(client, "receiver@example.com")

    def handoff(self, facts: int = 2, **extra) -> str:
        return make_handoff(self.db, self.sender_id, self.receiver_id, facts, **extra)

    def row(self, handoff_id: str) -> Handoff:
        self.db.expire_all()
        return self.db.get(Handoff, handoff_id)

    def check_row(self, check_id: str) -> ReceiverCheck:
        self.db.expire_all()
        return self.db.get(ReceiverCheck, check_id)

    def start(self, handoff_id: str, headers=None):
        return self.client.post(f"/handoffs/{handoff_id}/checks",
                                headers=headers or self.receiver)

    def get(self, check_id: str, headers=None):
        return self.client.get(f"/checks/{check_id}", headers=headers or self.receiver)

    def answer(self, check_id: str, question_id: str, option_id: str, headers=None):
        return self.client.post(
            f"/checks/{check_id}/answers", headers=headers or self.receiver,
            json={"question_id": question_id, "option_id": option_id})

    def reopen(self, check_id: str, headers=None):
        return self.client.post(f"/checks/{check_id}/reopen", headers=headers or self.receiver)

    def run(self, check: dict, wrong=()) -> dict:
        """Answer to the end; the first questions numbered in `wrong` (from 0) are missed."""
        first = 0
        while check["question"] is not None:
            question = check["question"]
            miss = not question["is_follow_up"] and first in wrong
            first += not question["is_follow_up"]
            pick = wrong_option if miss else correct_option
            response = self.answer(check["id"], question["id"], pick(self.db, question["id"]))
            assert response.status_code == 200, response.text
            check = response.json()["check"]
        return check


@pytest.fixture
def api(client, db_session):
    return Api(client, db_session)
