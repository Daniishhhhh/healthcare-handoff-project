"""Shared helpers that drive the API the way a client would."""

import uuid
from datetime import datetime, timedelta

from app.db.database import get_db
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
        **extra,
    }


def item_body(assignee_id: str, **extra) -> dict:
    return {"title": "Follow up", "item_type": "FOLLOW_UP", "assigned_to": assignee_id, **extra}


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
        response = self.client.post(
            f"{self.url}/items", json=item_body(self.receiver_id, **extra), headers=self.sender
        )
        assert response.status_code == 201, response.text
        return response.json()

    def accept(self) -> dict:
        """Submit as the sender, then accept as the receiver."""
        response = self.client.post(f"{self.url}/submit", headers=self.sender)
        assert response.status_code == 200, response.text
        return self.accept_only()

    def accept_only(self) -> dict:
        response = self.client.post(f"{self.url}/accept", headers=self.receiver)
        assert response.status_code == 200, response.text
        return response.json()

    def handoff(self) -> dict:
        return self.client.get(self.url, headers=self.sender).json()
