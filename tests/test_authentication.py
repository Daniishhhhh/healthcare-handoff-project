"""Who the caller is: the database decides on every request, not the token."""

from datetime import datetime, timedelta

import pytest
from jose import jwt

from app.config import settings
from app.models.user import RoleEnum, User
from app.utils import create_access_token
from tests import helpers


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def signed(claims: dict, key: str = None) -> dict:
    return bearer(jwt.encode(claims, key or settings.secret_key, algorithm=settings.jwt_algorithm))


def in_an_hour() -> datetime:
    return datetime.utcnow() + timedelta(hours=1)


def create_patient(client, headers, mrn="MRN-A1"):
    return client.post("/patients", json=helpers.patient_body(mrn), headers=headers)


def assert_401(response):
    assert response.status_code == 401, response.text
    assert response.json()["error"] == "UNAUTHORIZED"


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Basic dXNlcjpwdw=="}])
def test_no_bearer_token_is_401(client, headers):
    assert_401(client.get("/patients/anything", headers=headers))


def test_wrong_role_is_403(client):
    _, nurse = helpers.user(client, "n@example.com", "nurse")

    response = create_patient(client, nurse)

    assert response.status_code == 403
    assert response.json()["error"] == "INSUFFICIENT_PERMISSIONS"


BAD_TOKENS = {
    "garbage": lambda uid: bearer("not.a.token"),
    "wrong key": lambda uid: signed({"sub": uid, "exp": in_an_hour()}, key="x" * 40),
    "expired": lambda uid: signed({"sub": uid, "exp": datetime.utcnow() - timedelta(minutes=1)}),
    "no expiry": lambda uid: signed({"sub": uid, "email": "d@example.com", "role": "doctor"}),
    "no subject": lambda uid: signed({"email": "d@example.com", "role": "doctor", "exp": in_an_hour()}),
    "numeric subject": lambda uid: signed({"sub": 7, "email": "d@example.com", "role": "doctor", "exp": in_an_hour()}),
    "no claims": lambda uid: signed({}),
}


@pytest.mark.parametrize("kind", BAD_TOKENS)
def test_bad_token_is_401(client, kind):
    user_id, _ = helpers.user(client, "d@example.com")

    assert_401(create_patient(client, BAD_TOKENS[kind](user_id)))


def test_token_for_an_unknown_user_is_401(client):
    ghost = create_access_token("no-such-id", "ghost@example.com", "admin")

    assert_401(create_patient(client, bearer(ghost)))


def change(db_session, user_id, **values):
    db_session.query(User).filter(User.id == user_id).update(values)
    db_session.commit()


def test_deactivated_user_is_401_with_an_old_token(client, db_session):
    user_id, headers = helpers.user(client, "d@example.com")
    change(db_session, user_id, is_active=False)

    assert_401(create_patient(client, headers))


def test_role_comes_from_the_database_not_the_token(client, db_session):
    user_id, headers = helpers.user(client, "d@example.com")
    change(db_session, user_id, role=RoleEnum.NURSE)

    assert create_patient(client, headers).status_code == 403

    forged = create_access_token(user_id, "d@example.com", "admin")
    assert create_patient(client, bearer(forged), "MRN-A2").status_code == 403


# ── signup ────────────────────────────────────────────────────────────────────

def signup(client, **body):
    return client.post(
        "/auth/signup", json={"email": "new@example.com", "password": helpers.PASSWORD, **body}
    )


@pytest.mark.parametrize("role", ["intern", "nurse"])
def test_signup_accepts_self_assignable_roles(client, role):
    response = signup(client, role=role)

    assert response.status_code == 201
    assert response.json()["role"] == role


@pytest.mark.parametrize("role", ["doctor", "admin"])
def test_signup_refuses_privileged_roles(client, db_session, role):
    response = signup(client, role=role)

    assert response.status_code == 403
    assert response.json()["error"] == "ROLE_NOT_SELF_ASSIGNABLE"
    assert db_session.query(User).count() == 0


def test_signup_role_defaults_to_intern(client):
    response = signup(client)

    assert response.status_code == 201, response.text
    assert response.json()["role"] == "intern"


def test_refused_role_does_not_reveal_whether_the_email_exists(client):
    helpers.register(client, "new@example.com")

    assert signup(client, role="admin").json()["error"] == "ROLE_NOT_SELF_ASSIGNABLE"


# ── authorise before anything that says something about the record ────────────

@pytest.fixture
def world(client):
    return helpers.World(client)


def test_outsider_with_a_stale_version_gets_403_not_the_current_version(world):
    item = world.add_item()
    _, outsider = helpers.user(world.client, "outsider@example.com")
    stale = {"expected_version": 99}
    calls = [
        world.client.patch(
            world.url,
            json=helpers.handoff_body(world.patient_id, world.receiver_id, **stale),
            headers=outsider,
        ),
        world.client.post(f"{world.url}/accept", json=stale, headers=outsider),
        world.client.post(f"{world.url}/complete", json=stale, headers=outsider),
        world.client.post(f"{world.url}/escalate", json={"reason": "x", **stale}, headers=outsider),
        world.client.post(
            f"{world.url}/items",
            json=helpers.item_body(world.receiver_id, **stale),
            headers=outsider,
        ),
        world.client.patch(
            f"{world.url}/items/{item['id']}",
            json={"status": "COMPLETED", **stale},
            headers=outsider,
        ),
    ]

    assert [c.status_code for c in calls] == [403] * len(calls)
    assert not any("current_version" in c.text for c in calls)
