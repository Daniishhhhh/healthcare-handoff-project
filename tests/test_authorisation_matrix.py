"""Every endpoint against every kind of caller, with the exact status for each.

Each cell gets its own database, built through the ORM in the state where an
allowed caller really succeeds, so one cell cannot change the next.
"""

import uuid
from datetime import date, datetime, timedelta

import pytest
from fastapi.routing import APIRoute

from app.main import app
from app.models.handoff_fact import HandoffFact
from app.models.handoff import Handoff, HandoffPriorityEnum, HandoffStatusEnum
from app.models.handoff_item import HandoffItem, ItemStatusEnum, ItemTypeEnum
from app.models.patient import Patient
from app.models.user import RoleEnum, User
from app.services.check_service import CheckService
from app.utils import create_access_token, hash_password
from tests import helpers

ACTORS = (
    "anonymous",
    "unrelated_intern",
    "unrelated_doctor",
    "sender",
    "receiver",
    "item_assignee",
    "admin",
    "inactive_user",
)

ROLES = {
    "unrelated_intern": RoleEnum.INTERN,
    "unrelated_doctor": RoleEnum.DOCTOR,
    "sender": RoleEnum.DOCTOR,
    "receiver": RoleEnum.DOCTOR,
    "item_assignee": RoleEnum.NURSE,
    "admin": RoleEnum.ADMIN,
    # would be allowed everywhere if it were still active
    "inactive_user": RoleEnum.ADMIN,
    # a second possible receiver, so "create" never names the caller
    "colleague": RoleEnum.DOCTOR,
}


def _offer(receiver_id: str, state: str) -> dict:
    if state in ("NONE", "DONE"):
        return {}
    return {"proposed_to": receiver_id, "transfer_state": state}


class Scene:
    def __init__(self, db, status: HandoffStatusEnum, task: str = "NONE"):
        hashed = hash_password(helpers.PASSWORD)
        self.ids = {}
        for name, role in ROLES.items():
            user_id = str(uuid.uuid4())
            db.add(
                User(
                    id=user_id,
                    email=f"{name}@example.com",
                    hashed_password=hashed,
                    role=role,
                    is_active=True,
                )
            )
            self.ids[name] = user_id
        db.flush()

        db.add(
            Patient(
                id="patient-1",
                mrn="MRN-M1",
                name="Synthetic Patient",
                date_of_birth=date(1980, 1, 1),
                created_by=self.ids["sender"],
            )
        )
        db.flush()
        db.add(
            Handoff(
                id="handoff-1",
                patient_id="patient-1",
                created_by=self.ids["sender"],
                assigned_to=self.ids["receiver"],
                status=status,
                priority=HandoffPriorityEnum.MEDIUM,
                diagnosis_summary="Stable, awaiting discharge.",
                follow_up_deadline=datetime.utcnow() + timedelta(days=7),
                illness_severity="STABLE",
                allergy_status="NONE_KNOWN",
            )
        )
        db.flush()
        db.add(HandoffFact(id="fact-1", handoff_id="handoff-1", kind="CONTINGENCY", position=0,
                           payload={"condition": "Fever", "action": "Call the doctor on duty"}))
        db.add(
            HandoffItem(
                id="item-1",
                handoff_id="handoff-1",
                title="Book clinic visit",
                item_type=ItemTypeEnum.FOLLOW_UP,
                assigned_to=self.ids["item_assignee"],
                status=ItemStatusEnum.COMPLETED if task == "DONE" else ItemStatusEnum.OPEN,
                **_offer(self.ids["receiver"], task),
            )
        )
        db.commit()
        db.query(User).filter(User.id == self.ids["inactive_user"]).update({"is_active": False})
        db.commit()

    def open_check(self, db):
        """The receiver's own OPEN check, made by the service."""
        check = CheckService(db).start(db.get(Handoff, "handoff-1"), self.ids["receiver"])
        db.commit()
        return check

    def headers(self, actor: str) -> dict:
        if actor == "anonymous":
            return {}
        token = create_access_token(self.ids[actor], f"{actor}@example.com", ROLES[actor].value)
        return {"Authorization": f"Bearer {token}"}


def row(anonymous, unrelated_intern, unrelated_doctor, sender, receiver, item_assignee, admin, inactive_user):
    return dict(zip(ACTORS, (anonymous, unrelated_intern, unrelated_doctor, sender,
                             receiver, item_assignee, admin, inactive_user)))


def everyone(status):
    return dict.fromkeys(ACTORS, status)


def signed_in(status):
    return {**everyone(status), "anonymous": 401, "inactive_user": 401}


DRAFT = HandoffStatusEnum.DRAFT
PENDING = HandoffStatusEnum.PENDING_REVIEW
ACCEPTED = HandoffStatusEnum.ACCEPTED
ESCALATED = HandoffStatusEnum.ESCALATED

H = "/handoffs/{handoff_id}"
I = H + "/items/{item_id}"
C = "/checks/{check_id}"

#                                        anon  intern doctor sender recv  item  admin inactive
MATRIX = {
    ("POST", "/auth/signup"):            (everyone(201), DRAFT),
    ("POST", "/auth/login"):             (everyone(200), DRAFT),
    ("GET", "/auth/health"):             (everyone(200), DRAFT),
    ("GET", "/auth/me"):                 (signed_in(200), DRAFT),
    ("GET", "/users"):                   (signed_in(200), DRAFT),
    ("PATCH", "/users/{user_id}"):       (row(401, 403, 403, 403, 403, 403, 200, 401), DRAFT),
    ("POST", "/patients"):               (row(401, 403, 201, 201, 201, 403, 201, 401), DRAFT),
    ("GET", "/patients"):                (signed_in(200), DRAFT),
    ("GET", "/patients/{patient_id}"):   (row(401, 403, 403, 200, 200, 200, 200, 401), DRAFT),
    ("POST", "/handoffs"):               (row(401, 403, 403, 201, 201, 403, 201, 401), DRAFT),
    ("GET", "/handoffs"):                (signed_in(200), DRAFT),
    ("GET", H):                          (row(401, 403, 403, 200, 200, 403, 200, 401), DRAFT),
    ("PATCH", H):                        (row(401, 403, 403, 200, 403, 403, 403, 401), DRAFT),
    ("POST", H + "/readiness-check"):    (row(401, 403, 403, 200, 200, 403, 200, 401), DRAFT),
    ("POST", H + "/submit"):             (row(401, 403, 403, 200, 403, 403, 403, 401), DRAFT),
    ("POST", H + "/resolve-escalation"): (row(401, 403, 403, 200, 200, 403, 200, 401), ESCALATED),
    ("POST", H + "/accept"):             (row(401, 403, 403, 403, 200, 403, 403, 401), PENDING),
    ("POST", H + "/escalate"):           (row(401, 403, 403, 200, 200, 403, 200, 401), PENDING),
    ("POST", H + "/complete"):           (row(401, 403, 403, 200, 200, 403, 200, 401), ACCEPTED),
    ("POST", H + "/items"):              (row(401, 403, 403, 201, 403, 403, 201, 401), DRAFT),
    ("GET", H + "/items"):               (row(401, 403, 403, 200, 200, 200, 200, 401), DRAFT),
    ("GET", I):                          (row(401, 403, 403, 200, 200, 200, 200, 401), DRAFT),
    ("PATCH", I):                        (row(401, 403, 403, 403, 403, 200, 200, 401), ACCEPTED),
    ("POST", H + "/return"):             (row(401, 403, 403, 200, 200, 403, 403, 401), PENDING),
    ("POST", H + "/reassign"):           (row(401, 403, 403, 403, 403, 403, 200, 401), DRAFT),
    ("POST", I + "/decision"):           (row(401, 403, 403, 403, 200, 403, 403, 401), PENDING),
    ("POST", I + "/reply"):              (row(401, 403, 403, 403, 403, 200, 403, 401), ACCEPTED),
    ("POST", I + "/propose"):            (row(401, 403, 403, 403, 403, 200, 403, 401), ACCEPTED),
    ("POST", I + "/reassign"):           (row(401, 403, 403, 403, 403, 403, 200, 401), DRAFT),
    ("GET", "/me/tasks"):                (signed_in(200), DRAFT),
    ("GET", "/me/missed-facts"):         (signed_in(200), DRAFT),
    ("POST", H + "/checks"):             (row(401, 403, 403, 403, 200, 403, 403, 401), PENDING),
    # somebody else's check looks like no check at all, to an admin too
    ("GET", C):                          (row(401, 404, 404, 404, 200, 404, 404, 401), PENDING),
    ("POST", C + "/answers"):            (row(401, 404, 404, 404, 200, 404, 404, 401), PENDING),
    ("POST", C + "/reopen"):             (row(401, 404, 404, 404, 200, 404, 404, 401), PENDING),
}

TASK_STATE = {I + "/decision": "PROPOSED", I + "/reply": "QUERIED",
              H + "/complete": "DONE"}


def body(method: str, path: str, scene: Scene):
    handoff = helpers.handoff_body("patient-1", scene.ids["colleague"])
    bodies = {
        ("POST", "/auth/signup"): {"email": "new@example.com", "password": helpers.PASSWORD},
        ("POST", "/auth/login"): {"email": "sender@example.com", "password": helpers.PASSWORD},
        ("POST", "/patients"): helpers.patient_body("MRN-M2"),
        ("POST", "/handoffs"): handoff,
        ("PATCH", H): {k: v for k, v in handoff.items() if k != "patient_id"},
        ("POST", H + "/escalate"): {"reason": "Condition changed"},
        ("POST", H + "/resolve-escalation"): {"action_taken": "Reviewed"},
        ("POST", H + "/items"): helpers.item_body(),
        ("PATCH", I): {"status": "IN_PROGRESS"},
        ("POST", H + "/accept"): {"override": True, "reason": "Matrix test override"},
        ("POST", H + "/return"): {"reason": "Wrong patient"},
        ("POST", H + "/reassign"): {"to": scene.ids["colleague"], "reason": "Cover"},
        ("POST", I + "/decision"): {"decision": "ACCEPT"},
        ("POST", I + "/reply"): {"note": "Yes, please take it"},
        ("POST", I + "/reassign"): {"to": scene.ids["colleague"], "reason": "Cover"},
        ("PATCH", "/users/{user_id}"): {"role": "nurse"},
    }
    return bodies.get((method, path))


@pytest.mark.parametrize("actor", ACTORS)
@pytest.mark.parametrize("method,path", MATRIX, ids=[f"{m} {p}" for m, p in MATRIX])
def test_matrix(client, db_session, method, path, actor):
    expected, status = MATRIX[(method, path)]
    scene = Scene(db_session, status, TASK_STATE.get(path, "NONE"))
    check, sent = None, body(method, path, scene)
    if path.startswith(C):
        check = scene.open_check(db_session)
        if path == C + "/answers":
            question = check.question
            sent = {"question_id": question.id, "option_id": question.options[0].id}
    url = path.format(patient_id="patient-1", handoff_id="handoff-1", item_id="item-1",
                      user_id=scene.ids["unrelated_intern"],
                      check_id=check.id if check else None)

    response = client.request(method, url, json=sent, headers=scene.headers(actor))

    assert response.status_code == expected[actor], response.text


def test_every_route_is_in_the_matrix():
    routes = {
        (method, route.path)
        for route in app.routes
        if isinstance(route, APIRoute)
        for method in route.methods
    }

    assert routes == set(MATRIX)
