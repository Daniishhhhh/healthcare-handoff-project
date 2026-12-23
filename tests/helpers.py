"""Shared helpers that drive the API the way a client would."""

from datetime import datetime, timedelta

PASSWORD = "DoctorPass123!"


def future(days: int = 7) -> str:
    return (datetime.utcnow() + timedelta(days=days)).isoformat()


def user(client, email: str, role: str = "doctor"):
    """Sign up and log in; returns (user_id, headers)."""
    signup = client.post("/auth/signup", json={"email": email, "password": PASSWORD, "role": role})
    assert signup.status_code == 201, signup.text
    login = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    return signup.json()["id"], {"Authorization": f"Bearer {login.json()['access_token']}"}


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
        response = self.client.post(f"{self.url}/accept", headers=self.receiver)
        assert response.status_code == 200, response.text
        return response.json()

    def handoff(self) -> dict:
        return self.client.get(self.url, headers=self.sender).json()
