"""GET /auth/me, GET /users and PATCH /users/{id}."""

import pytest

from app.db.unit_of_work import unit_of_work
from app.exceptions import Forbidden
from app.models.audit_log import AuditLog
from app.models.user import RoleEnum, User
from app.services.user_service import UserService
from tests import helpers


@pytest.fixture
def admin(client):
    """(user_id, headers) of the only admin."""
    return helpers.user(client, "admin@example.com", "admin")


def patch(client, user_id, headers, **body):
    return client.patch(f"/users/{user_id}", json=body, headers=headers)


def stored(db_session, user_id) -> User:
    db_session.expire_all()
    return db_session.get(User, user_id)


def test_me_is_the_same_object_login_returns(client):
    helpers.register(client, "n@example.com", "nurse")
    login = client.post(
        "/auth/login", json={"email": "n@example.com", "password": helpers.PASSWORD}
    ).json()

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {login['access_token']}"})

    assert response.status_code == 200
    assert response.json() == login["user"]


def test_user_list_holds_active_users_with_only_id_email_role(client, db_session, admin):
    nurse_id, nurse = helpers.user(client, "nurse@example.com", "nurse")
    gone = helpers.register(client, "gone@example.com")
    db_session.query(User).filter(User.id == gone).update({"is_active": False})
    db_session.commit()

    body = client.get("/users", headers=nurse).json()

    assert body == {
        "total": 2,
        "limit": 50,
        "offset": 0,
        "items": [
            {"id": admin[0], "email": "admin@example.com", "role": "admin"},
            {"id": nurse_id, "email": "nurse@example.com", "role": "nurse"},
        ],
    }


def test_user_list_searches_and_pages(client, admin):
    for name in ("carol", "alice", "bob_1", "bobx1"):
        helpers.register(client, f"{name}@example.com")
    headers = admin[1]

    def emails(query):
        response = client.get(f"/users?{query}", headers=headers)
        assert response.status_code == 200, response.text
        return [u["email"].split("@")[0] for u in response.json()["items"]]

    assert emails("q=BOB") == ["bob_1", "bobx1"]
    assert emails("q=bob_") == ["bob_1"]  # _ is a character, not a wildcard
    assert emails("q=%25") == []
    assert emails("limit=2&offset=1") == ["alice", "bob_1"]
    assert client.get("/users?q=b&limit=1", headers=headers).json()["total"] == 2


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_user_list_rejects_out_of_range_paging(client, admin, query):
    assert client.get(f"/users?{query}", headers=admin[1]).status_code == 422


def test_admin_changes_a_role_and_it_is_audited(client, db_session, admin):
    user_id = helpers.register(client, "j@example.com", "intern")

    response = patch(client, user_id, admin[1], role="doctor")

    assert response.status_code == 200, response.text
    assert response.json()["role"] == "doctor"
    assert response.json()["is_active"] is True
    assert stored(db_session, user_id).role == RoleEnum.DOCTOR
    log = db_session.query(AuditLog).filter(AuditLog.entity_id == user_id).one()
    assert log.user_id == admin[0]
    assert (log.entity_type, log.action.value) == ("USER", "UPDATE")
    assert log.old_values == {"role": "intern", "is_active": True}
    assert log.new_values == {"role": "doctor", "is_active": True}


def test_admin_deactivates_and_reactivates_a_user(client, admin):
    user_id, headers = helpers.user(client, "d@example.com")

    assert patch(client, user_id, admin[1], is_active=False).status_code == 200
    assert client.get("/auth/me", headers=headers).status_code == 401
    assert patch(client, user_id, admin[1], is_active=True).status_code == 200
    assert client.get("/auth/me", headers=headers).status_code == 200


def test_unknown_user_is_404(client, admin):
    response = patch(client, "nobody", admin[1], role="nurse")

    assert response.status_code == 404
    assert response.json()["error"] == "USER_NOT_FOUND"


def test_only_an_admin_may_patch(client, admin):
    doctor_id, doctor = helpers.user(client, "d@example.com")

    assert patch(client, doctor_id, doctor, role="admin").status_code == 403


@pytest.mark.parametrize("body", [{"role": "superuser"}, {"email": "x@example.com"}, {"role": None}])
def test_patch_rejects_other_bodies(client, admin, body):
    assert patch(client, admin[0], admin[1], **body).status_code == 422


@pytest.mark.parametrize("body", [{"role": "doctor"}, {"is_active": False}])
def test_last_active_admin_cannot_be_removed(client, db_session, admin, body):
    # a deactivated admin does not count
    spare = helpers.register(client, "spare@example.com", "admin")
    assert patch(client, spare, admin[1], is_active=False).status_code == 200

    response = patch(client, admin[0], admin[1], **body)

    assert response.status_code == 409, response.text
    assert response.json()["error"] == "LAST_ADMIN"
    account = stored(db_session, admin[0])
    assert (account.role, account.is_active) == (RoleEnum.ADMIN, True)
    assert db_session.query(AuditLog).filter(AuditLog.entity_id == admin[0]).count() == 0


def test_an_admin_can_step_down_when_another_remains(client, admin):
    helpers.register(client, "second@example.com", "admin")

    assert patch(client, admin[0], admin[1], role="doctor").status_code == 200


def test_two_admins_cannot_remove_each_other(file_sessions):
    """The second writer read both accounts while both were still admins."""
    with file_sessions() as db, unit_of_work(db):
        service = UserService(db)
        first, second = (
            service.create_user(f"{n}@example.com", helpers.PASSWORD, RoleEnum.ADMIN, "setup").id
            for n in ("first", "second")
        )

    with file_sessions() as one, file_sessions() as two:
        held = [two.get(User, first), two.get(User, second)]  # noqa: F841

        with unit_of_work(one):
            UserService(one).update_user(second, first, is_active=False)

        # the second actor is no longer an admin by the time the lock is theirs
        with pytest.raises(Forbidden), unit_of_work(two):
            UserService(two).update_user(first, second, is_active=False)

    with file_sessions() as db:
        assert db.get(User, first).is_active
