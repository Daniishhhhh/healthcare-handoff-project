"""No input, and no lost race, may end in a 500."""

import base64
import json

import pytest

from app.models.patient import Patient
from app.models.user import RoleEnum, User
from app.repositories.patient_repo import PatientRepository
from app.repositories.user_repo import UserRepository
from tests import helpers
from tests.helpers import World

JSON = {"Content-Type": "application/json"}


@pytest.fixture
def world(file_client):
    return World(file_client)


def raw(client, method, url, text, headers):
    """Send a JSON body exactly as written (httpx would refuse some of these)."""
    body = text if isinstance(text, bytes) else text.encode("utf-8")
    return client.request(method, url, content=body, headers={**headers, **JSON})


@pytest.mark.parametrize("path", ["/handoffs", "/patients", "/users"])
@pytest.mark.parametrize("offset", [2**63 - 1, 2**63, 10**30])
def test_huge_offset(world, path, offset):
    r = world.client.get(f"{path}?offset={offset}", headers=world.sender)
    assert r.status_code < 500, (r.status_code, r.text)


@pytest.mark.parametrize("length", [1000, 25001, 50001])
@pytest.mark.parametrize("char", ["a", "_"])
def test_long_user_search(world, char, length):
    r = world.client.get("/users", params={"q": char * length}, headers=world.sender)
    assert r.status_code < 500, (r.status_code, r.text)


SUR = "\\ud800"


@pytest.mark.parametrize("field", [
    "patient_id", "assigned_to", "diagnosis_summary", "pending_tests", "additional_notes",
    "follow_up_deadline", "priority",
])
def test_lone_surrogate_create_handoff(world, field):
    body = helpers.handoff_body(world.patient_id, world.receiver_id)
    body[field] = "@@"
    r = raw(world.client, "POST", "/handoffs", json.dumps(body).replace("@@", "x" + SUR), world.sender)
    assert r.status_code < 500, (r.status_code, r.text)


@pytest.mark.parametrize("field", ["assigned_to", "diagnosis_summary", "pending_tests", "priority"])
def test_lone_surrogate_patch_handoff(world, field):
    r = raw(world.client, "PATCH", world.url, '{"%s": "x%s"}' % (field, SUR), world.sender)
    assert r.status_code < 500, (r.status_code, r.text)


@pytest.mark.parametrize("field", ["title", "description", "assigned_to", "item_type", "due_date"])
def test_lone_surrogate_item(world, field):
    body = helpers.item_body(world.receiver_id)
    body[field] = "@@"
    r = raw(world.client, "POST", f"{world.url}/items", json.dumps(body).replace("@@", "x" + SUR), world.sender)
    assert r.status_code < 500, (r.status_code, r.text)


@pytest.mark.parametrize("url", ["/auth/login", "/auth/signup"])
@pytest.mark.parametrize("field,value", [
    ("password", "GoodPass1234!" + SUR), ("password", "GoodPass1234!\\u0000x"),
    ("password", "GoodPass1234!" + "a" * 5000),
    ("email", "a" + SUR + "@example.com"), ("email", "a\\u0000@example.com"),
])
def test_odd_credentials(world, url, field, value):
    fields = {"email": "sender@example.com" if url.endswith("login") else "new@example.com",
              "password": helpers.PASSWORD, field: value}
    text = "{" + ",".join('"%s": "%s"' % kv for kv in fields.items()) + "}"
    r = raw(world.client, "POST", url, text, {})
    assert r.status_code < 500, (r.status_code, r.text)


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


@pytest.mark.parametrize("token", [
    "x", "a.b.c", "..", "\u00ff.\u00ff.\u00ff", b64(b"[]") + ".e30.x", b64(b'{"alg":[]}') + ".e30.x",
    b64(b'{"alg":"none"}') + ".e30.", b64(b'{"alg":{}}') + ".e30.x", b64(b"\xff") + ".e30.x",
    b64(b"[" * 3000) + ".e30.x", b64(b'{"alg":"HS256"}') + "." + b64(b"[" * 3000) + ".x",
    b64(b"9" * 6000) + ".e30.x",
], ids=range(12))
def test_strange_tokens(world, token):
    r = world.client.get("/auth/me", headers={"Authorization": b"Bearer " + token.encode("latin-1")})
    assert r.status_code == 401, (r.status_code, r.text)


def test_two_sessions_create_the_same_mrn(file_sessions, world, monkeypatch):
    """The other session commits the MRN between this request's check and its insert."""
    original = PatientRepository.find_by_mrn

    def check_then_lose_race(self, mrn):
        found = original(self, mrn)
        with file_sessions() as db:
            db.add(Patient(id="raced", mrn=mrn, name="Other", created_by=world.sender_id))
            db.commit()
        return found

    monkeypatch.setattr(PatientRepository, "find_by_mrn", check_then_lose_race)
    r = world.client.post("/patients", json=helpers.patient_body("MRN-RACE"), headers=world.sender)
    assert r.status_code == 409, (r.status_code, r.text)


def test_two_sessions_sign_up_the_same_email(file_sessions, file_client, monkeypatch):
    original = UserRepository.find_by_email

    def check_then_lose_race(self, email):
        found = original(self, email)
        with file_sessions() as db:
            db.add(User(id="raced", email=email, hashed_password="x", role=RoleEnum.NURSE))
            db.commit()
        return found

    monkeypatch.setattr(UserRepository, "find_by_email", check_then_lose_race)
    r = file_client.post("/auth/signup", json={"email": "race@example.com", "password": helpers.PASSWORD, "role": "nurse"})
    assert r.status_code == 409, (r.status_code, r.text)
