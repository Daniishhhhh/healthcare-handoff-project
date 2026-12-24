"""Shared helpers that drive the API the way a client would."""

import uuid
from datetime import datetime, timedelta

from app.db.database import get_db
from app.models.handoff import Handoff
from app.models.receiver_check import CheckStatusEnum, ReceiverCheck
from app.models.user import RoleEnum, User
from app.utils import hash_password

PASSWORD = "DoctorPass123!"


def future(days: int = 7) -> str:
    return (datetime.utcnow() + timedelta(days=days)).isoformat()


def register(client, email: str, role: str = "doctor", password: str = PASSWORD) -> str:
    """Store an account directly: public signup only hands out intern and nurse.

    Returns the user id, the existing one if the email is already there.
    """
    sessions = client.app.dependency_overrides[get_db]()
    db = next(sessions)
    try:
        account = db.query(User).filter(User.email == email).first()
        if account is None:
            account = User(
                id=str(uuid.uuid4()),
                email=email,
                hashed_password=hash_password(password),
                role=RoleEnum(role),
                is_active=True,
            )
            db.add(account)
            db.commit()
        return account.id
    finally:
        sessions.close()


def login(client, email: str, password: str = PASSWORD) -> dict:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def user(client, email: str, role: str = "doctor"):
    """Create an account and log in; returns (user_id, headers)."""
    user_id = register(client, email, role)
    return user_id, login(client, email)


def patient_body(mrn: str = "MRN-H1") -> dict:
    return {"mrn": mrn, "name": "Synthetic Patient"}


def handoff_body(patient_id: str, assignee_id: str, **extra) -> dict:
    return {
        "patient_id": patient_id,
        "assigned_to": assignee_id,
        "diagnosis_summary": "Stable, awaiting discharge.",
        "follow_up_deadline": future(),
        "illness_severity": "STABLE",
        "allergy_status": "NONE_KNOWN",
        "facts": [{"kind": "CONTINGENCY", "payload": {
            "condition": "Temperature above 38.0 C", "action": "Call the doctor on duty"}}],
        **extra,
    }


def patch_body(patient_id: str, assignee_id: str, **extra) -> dict:
    """The fields of handoff_body that PATCH takes: a handoff keeps its patient."""
    body = handoff_body(patient_id, assignee_id, **extra)
    del body["patient_id"]
    return body


def item_body(**extra) -> dict:
    return {"title": "Follow up", "item_type": "FOLLOW_UP", **extra}


def submit(client, url: str, headers: dict, **body):
    """Submit, giving a reason for every warning the gate reports."""
    found = client.post(f"{url}/readiness-check", headers=headers)
    warnings = found.json().get("warnings", []) if found.status_code == 200 else []
    body["acknowledgements"] = [
        {"code": w["code"], "field": w["field"], "reason": "Checked for this test"}
        for w in warnings
    ]
    return client.post(f"{url}/submit", json=body, headers=headers)


def add_check(client, handoff_id: str, status: str = "PASSED") -> str:
    """A receiver check on the current content, written straight to the database."""
    sessions = client.app.dependency_overrides[get_db]()
    db = next(sessions)
    try:
        handoff = db.get(Handoff, handoff_id)
        check = ReceiverCheck(
            id=str(uuid.uuid4()), handoff_id=handoff_id, receiver_id=handoff.assigned_to,
            content_version=handoff.content_version, status=CheckStatusEnum(status), budget=2)
        db.add(check)
        db.commit()
        return check.id
    finally:
        sessions.close()


class World:
    """A sender, a receiver, a patient and a DRAFT handoff between them."""

    def __init__(self, client):
        self.client = client
        self.sender_id, self.sender = user(client, "sender@example.com")
        self.receiver_id, self.receiver = user(client, "receiver@example.com")
        patient = client.post("/patients", json=patient_body(), headers=self.sender)
        assert patient.status_code == 201, patient.text
        self.patient_id = patient.json()["id"]
        handoff = client.post(
            "/handoffs",
            json=handoff_body(self.patient_id, self.receiver_id),
            headers=self.sender,
        )
        assert handoff.status_code == 201, handoff.text
        self.handoff_id = handoff.json()["id"]
        self.url = f"/handoffs/{self.handoff_id}"

    def add_item(self, **extra) -> dict:
        """The sender's task; in a draft it is proposed to the receiver."""
        response = self.client.post(
            f"{self.url}/items", json=item_body(**extra), headers=self.sender
        )
        assert response.status_code == 201, response.text
        return response.json()

    def submit(self) -> dict:
        response = submit(self.client, self.url, self.sender)
        assert response.status_code == 200, response.text
        return response.json()

    def accept(self) -> dict:
        """Submit as the sender, then accept as the receiver."""
        self.submit()
        return self.accept_only()

    def accept_only(self) -> dict:
        """Take every proposed task, pass the check and accept."""
        items = self.client.get(f"{self.url}/items", headers=self.receiver).json()["items"]
        for item in items:
            if item["transfer_state"] == "PROPOSED":
                decided = self.client.post(
                    f"{self.url}/items/{item['id']}/decision",
                    json={"decision": "ACCEPT"}, headers=self.receiver)
                assert decided.status_code == 200, decided.text
        add_check(self.client, self.handoff_id)
        response = self.client.post(f"{self.url}/accept", headers=self.receiver)
        assert response.status_code == 200, response.text
        return response.json()

    def handoff(self) -> dict:
        return self.client.get(self.url, headers=self.sender).json()
