"""Accounts, admins and passwords."""

import pytest

from app.models.user import RoleEnum, User
from tests import helpers

def signup(client, **body):
    return client.post("/auth/signup", json={"email": "evil@example.com", "password": helpers.PASSWORD, **body})


@pytest.mark.parametrize("email", ["Boss@example.com", "BOSS@example.com", "boss@EXAMPLE.com", " boss@example.com ", "Boss <boss@example.com>"])
def test_signup_cannot_create_a_lookalike_of_an_existing_account(file_client, email):
    helpers.register(file_client, "boss@example.com", "doctor")
    r = signup(file_client, email=email)
    print(r.status_code, r.text)
    assert r.status_code == 409, r.text


def test_lookalike_does_not_show_up_beside_the_real_doctor(file_client):
    helpers.register(file_client, "boss@example.com", "doctor")
    signup(file_client, email="Boss@example.com", role="nurse")
    _, h = helpers.user(file_client, "sender@example.com")
    found = file_client.get("/users?q=boss@example.com", headers=h).json()
    print(found)
    assert found["total"] == 1


def test_lookalike_cannot_be_picked_into_patient_access(file_client):
    """The first hit for the doctor's exact address is the attacker; the sender picks it."""
    helpers.register(file_client, "boss@example.com", "doctor")
    other = "OtherPass123!"
    taken = file_client.post("/auth/signup", json={"email": "Boss@example.com", "password": other, "role": "nurse"})
    assert taken.status_code == 409, taken.text
    refused = file_client.post("/auth/login", json={"email": "Boss@example.com", "password": other})
    assert refused.status_code == 401
    evil = helpers.user(file_client, "evil@example.com", "nurse")[1]
    _, h = helpers.user(file_client, "sender@example.com")
    patient = file_client.post("/patients", json=helpers.patient_body(), headers=h).json()["id"]
    pick = file_client.get("/users?q=boss@example.com", headers=h).json()["items"][0]
    file_client.post("/handoffs", json=helpers.handoff_body(patient, pick["id"]), headers=h)
    r = file_client.get(f"/patients/{patient}", headers=evil)
    print("picked", pick["email"], pick["role"], "| attacker reads patient:", r.status_code, r.text)
    assert r.status_code != 200


def test_admin_deactivated_during_a_request_cannot_still_promote(file_client, file_sessions, monkeypatch):
    """B's request passed the role check, then A's deactivation of B commits, then B's change is written."""
    from app.services.user_service import UserService

    a, _ = helpers.user(file_client, "a@example.com", "admin")
    b, hb = helpers.user(file_client, "b@example.com", "admin")
    crony = helpers.register(file_client, "crony@example.com", "intern")
    real, done = UserService.update_user, []

    def update_user(self, *args, **kwargs):
        if not done:
            done.append(1)
            with file_sessions() as other:
                real(UserService(other), b, a, is_active=False)
                other.commit()
        return real(self, *args, **kwargs)

    monkeypatch.setattr(UserService, "update_user", update_user)
    r = file_client.patch(f"/users/{crony}", json={"role": "admin"}, headers=hb)
    print(r.status_code, r.text)
    with file_sessions() as db:
        assert not db.get(User, b).is_active
        assert db.get(User, crony).role == RoleEnum.INTERN


def test_a_different_password_does_not_log_in(file_client):
    password = "a" * 72 + "RealSecret1!"
    assert signup(file_client, password=password).status_code == 422
    helpers.register(file_client, "evil@example.com", password="a" * 72)
    r = file_client.post("/auth/login", json={"email": "evil@example.com", "password": password})
    print(r.status_code)
    assert r.status_code == 401


def test_login_does_the_same_work_for_an_unknown_address(file_client, monkeypatch):
    from app.auth import routes

    helpers.register(file_client, "d@example.com")
    calls, real = [], routes.verify_password
    monkeypatch.setattr(routes, "verify_password", lambda *a: calls.append(1) or real(*a))
    for email in ("d@example.com", "nobody@example.com"):
        assert file_client.post("/auth/login", json={"email": email, "password": "x"}).status_code == 401
    print("bcrypt checks for known + unknown address:", len(calls))
    assert len(calls) == 2
