"""While the receiver's check is open, no response shows them anything of the handoff.

Every route of the app is called as that receiver, in calls that succeed and calls that
fail, once as a doctor and once as an admin. A route without a recipe here fails the test.
What a response may show is the current question (prompt and options) and, after a wrong
answer, the source line of the missed fact.
"""

import json

import pytest
from fastapi.routing import APIRoute
from starlette.routing import Route

from app.main import app
from app.models.receiver_check import CheckStatusEnum, ReceiverCheck, ReceiverCheckQuestion
from app.models.user import RoleEnum, User
from tests import helpers
from tests.check_api.conftest import correct_option, wrong_option
from tests.integration.common import Ward, ok

# every piece of free text in the handoff is made of words that occur nowhere else
FACTS = [
    {"kind": "MEDICATION", "payload": {
        "drug": "Zebramycin", "action": "START", "dose": "437 mg", "route": "Gibbonwise",
        "frequency": "every 11 hours", "reason": "Quokka fever"}},
    {"kind": "ALLERGY", "payload": {
        "substance": "Narwhalite", "reaction": "Lemur welts", "severity": "SEVERE"}},
    {"kind": "CONTINGENCY", "payload": {
        "condition": "Ocelot alarm sounds", "action": "Summon the pangolin team"}},
]
TEXT = {
    "diagnosis_summary": "Axolotl pneumonia. Monitor closely overnight.",
    "pending_tests": "Wombat culture awaited",
    "medication_changes": "Zebramycin begun by the meerkat clinic",
    "additional_notes": "Family of the tapir ward will visit",
}
TASKS = ("Chase the Wombat culture", "Telephone the Ibex household")
DESCRIPTION = "Speak to the marmoset desk"
ACK_REASON = "Checked with the dugong registrar"
NOTE = "Which civet number?"

MARKERS = (
    "zebramycin", "437 mg", "gibbonwise", "every 11 hours", "quokka", "narwhalite", "lemur",
    "ocelot", "pangolin", "axolotl", "wombat", "meerkat", "tapir", "ibex", "marmoset",
    "dugong", "civet",
)
# Content that is also a word of the API, so the schema documentation names it too
ENUM_VALUES = ("watcher", "has_allergies", "severe")
DOCUMENTATION = ("/openapi.json", "/docs", "/redoc", "/docs/oauth2-redirect")


def routes() -> set:
    found = set()
    for route in app.routes:
        assert isinstance(route, Route), f"a new kind of route, scan it too: {route!r}"
        # HEAD comes free with every GET of the documentation pages
        found |= {(method, route.path) for method in route.methods - {"HEAD"}}
    return found


class Scene:
    """A submitted handoff with an open check, its receiver being `role`."""

    def __init__(self, client, db, role: str):
        self.client, self.db = client, db
        self.ward = ward = Ward(client, db)
        if role == "admin":
            db.get(User, ward.ids["receiver"]).role = RoleEnum.ADMIN
            db.commit()
            ward.heads["receiver"] = helpers.login(client, "receiver@example.com")
        self.url = ward.create(tasks=(), facts=FACTS, **TEXT)
        self.handoff_id = self.url.rsplit("/", 1)[1]
        for title, kind, extra in ((TASKS[0], "LAB_TEST", {"due_date": helpers.future(2)}),
                                   (TASKS[1], "FOLLOW_UP", {})):
            ok(ward.call("sender", "POST", f"{self.url}/items", {
                "title": title, "item_type": kind, "description": DESCRIPTION, **extra}), 201)
        warnings = ok(ward.call("sender", "POST", f"{self.url}/readiness-check"))["warnings"]
        ok(ward.call("sender", "POST", f"{self.url}/submit", {"acknowledgements": [
            {"code": w["code"], "field": w["field"], "reason": ACK_REASON} for w in warnings]}))
        ward.decide(self.url, TASKS[0], "QUERY", NOTE)
        items = ward.items(self.url)
        self.item_id = items[TASKS[0]]["id"]
        # one task is the receiver's own, so that /me/tasks has both kinds to hide
        ok(ward.call("admin", "POST", f"{self.url}/items/{items[TASKS[1]]['id']}/reassign",
                     {"to": ward.ids["receiver"], "reason": "Cover"}))
        self.check = ward.start_check(self.url)

    # ---------------------------------------------------------------- looking

    def secrets(self) -> set:
        """The markers and the right answer to every question of every check so far."""
        self.db.expire_all()
        emails = {u.email.casefold() for u in self.db.query(User)}
        answers = {
            next(o["text"] for o in q.options if o["id"] == q.correct_option_id).casefold()
            for q in self.db.query(ReceiverCheckQuestion)}
        # who owns a task is asked by email, and the account list shows those anyway
        return set(MARKERS) | set(ENUM_VALUES) | (answers - emails)

    def scan(self, response) -> None:
        seen = response.text
        # only the check's own calls may show a question or a source line
        path = response.request.url.path
        own = path.startswith("/checks/") or path.endswith("/checks")
        if response.headers.get("content-type", "").startswith("application/json"):
            body = response.json()
            if own and isinstance(body, dict):
                check = body.get("check", body)
                if isinstance(check, dict) and check.get("question"):
                    check["question"] = None
                body.pop("source_line", None)
            seen = json.dumps(body, ensure_ascii=False)
        seen = (seen + json.dumps(dict(response.headers))).casefold()
        secrets = self.secrets()
        if response.request.url.path in DOCUMENTATION:
            secrets = set(MARKERS)  # the same page for everyone, whatever is stored
        found = [s for s in secrets if s in seen]
        assert not found, (response.request.method, str(response.request.url), found, seen[:600])

    def status(self) -> str:
        self.db.expire_all()
        return self.db.get(ReceiverCheck, self.check["id"]).status.value

    def call(self, method: str, url: str, body=None, headers=None):
        return self.client.request(
            method, url, json=body, headers=headers or self.ward.heads["receiver"])


def recipes(s: Scene) -> dict:
    """{(method, route path): [(url, body), ...]}. Calls here must leave the check open."""
    h, i, me = s.url, f"{s.url}/items/{s.item_id}", s.ward.ids["receiver"]
    other = s.ward.ids["colleague"]
    check = f"/checks/{s.check['id']}"
    question = s.check["question"]
    mine = helpers.handoff_body(s.ward.patient_id, other)
    stale = {"expected_version": 999}

    def plain(url, *bodies):
        return [(url, body) for body in bodies or (None,)]

    return {
        ("GET", "/openapi.json"): plain("/openapi.json"),
        ("GET", "/docs"): plain("/docs"),
        ("GET", "/docs/oauth2-redirect"): plain("/docs/oauth2-redirect"),
        ("GET", "/redoc"): plain("/redoc"),
        ("POST", "/auth/signup"): plain(
            "/auth/signup", {"email": "new@example.com", "password": "LongEnough1!x"},
            {"email": "sender@example.com", "password": "LongEnough1!x"}, {}),
        ("POST", "/auth/login"): plain(
            "/auth/login", {"email": "receiver@example.com", "password": helpers.PASSWORD},
            {"email": "receiver@example.com", "password": "wrong"}),
        ("GET", "/auth/me"): plain("/auth/me"),
        ("GET", "/auth/health"): plain("/auth/health"),
        ("GET", "/users"): plain("/users") + plain("/users?limit=0"),
        ("PATCH", "/users/{user_id}"): [
            (f"/users/{me}", {"is_active": False}),
            (f"/users/{s.ward.ids['sender']}", {"is_active": False}),
            (f"/users/{me}", {"nonsense": 1}),
            ("/users/nobody", {"role": "nurse"})],
        ("POST", "/patients"): plain(
            "/patients", helpers.patient_body("MRN-L2"), helpers.patient_body("MRN-I1"), {}),
        ("GET", "/patients"): plain("/patients"),
        ("GET", "/patients/{patient_id}"): plain(f"/patients/{s.ward.patient_id}")
        + plain("/patients/nobody"),
        ("POST", "/handoffs"): plain("/handoffs", mine, {**mine, "assigned_to": me}, {}),
        ("GET", "/handoffs"): plain("/handoffs") + plain("/handoffs?status=PENDING_REVIEW")
        + plain(f"/handoffs?patient_id={s.ward.patient_id}") + plain("/handoffs?status=no"),
        ("GET", "/handoffs/{handoff_id}"): plain(h) + plain("/handoffs/nothing"),
        ("PATCH", "/handoffs/{handoff_id}"): plain(
            h, {}, {"priority": "LOW"}, {**stale, "priority": "LOW"}, {"facts": None}),
        ("POST", "/handoffs/{handoff_id}/readiness-check"): plain(f"{h}/readiness-check"),
        ("POST", "/handoffs/{handoff_id}/submit"): plain(f"{h}/submit", {}, stale),
        ("POST", "/handoffs/{handoff_id}/accept"): plain(
            f"{h}/accept", {}, stale, {"override": True, "reason": "short"},
            {**stale, "override": True, "reason": "Stale override attempt"}),
        ("POST", "/handoffs/{handoff_id}/return"): plain(
            f"{h}/return", {"reason": "Wrong dose"}, {**stale, "reason": "Wrong dose"}, {}),
        ("POST", "/handoffs/{handoff_id}/reassign"): plain(
            f"{h}/reassign", {"to": other, "reason": "Cover"}, {"to": "nobody", "reason": "x"}),
        ("POST", "/handoffs/{handoff_id}/resolve-escalation"): plain(
            f"{h}/resolve-escalation", {"action_taken": "Seen"}, {}),
        ("POST", "/handoffs/{handoff_id}/escalate"): plain(
            f"{h}/escalate", {"reason": "Worse"}, {}),
        ("POST", "/handoffs/{handoff_id}/complete"): plain(f"{h}/complete", None, stale),
        ("POST", "/handoffs/{handoff_id}/items"): plain(
            f"{h}/items", helpers.item_body(), {}),
        ("GET", "/handoffs/{handoff_id}/items"): plain(f"{h}/items"),
        ("GET", "/handoffs/{handoff_id}/items/{item_id}"): plain(i)
        + plain(f"{h}/items/nothing"),
        ("PATCH", "/handoffs/{handoff_id}/items/{item_id}"): plain(
            i, {"status": "COMPLETED"}, {"title": "Mine"}, {**stale, "status": "OPEN"}, {}),
        ("POST", "/handoffs/{handoff_id}/items/{item_id}/decision"): plain(
            f"{i}/decision", {"decision": "ACCEPT"}, {"decision": "DECLINE"},
            {**stale, "decision": "ACCEPT"}),
        ("POST", "/handoffs/{handoff_id}/items/{item_id}/reply"): plain(
            f"{i}/reply", {"note": "Yes"}, {}),
        ("POST", "/handoffs/{handoff_id}/items/{item_id}/propose"): plain(f"{i}/propose"),
        ("POST", "/handoffs/{handoff_id}/items/{item_id}/reassign"): plain(
            f"{i}/reassign", {"to": other, "reason": "Cover"}),
        ("GET", "/me/tasks"): plain("/me/tasks"),
        ("GET", "/me/missed-facts"): plain("/me/missed-facts"),
        ("POST", "/handoffs/{handoff_id}/checks"): plain(f"{h}/checks")
        + plain("/handoffs/nothing/checks"),
        ("GET", "/checks/{check_id}"): plain(check) + plain("/checks/nothing"),
        # the calls that cannot move the check on; answering is tried afterwards
        ("POST", "/checks/{check_id}/answers"): plain(
            f"{check}/answers", {"question_id": "stale", "option_id": "x"},
            {"question_id": question["id"], "option_id": "not-an-option"}, {}),
        ("POST", "/checks/{check_id}/reopen"): plain("/checks/nothing/reopen"),
    }


@pytest.fixture(params=["doctor", "admin"])
def scene(request, client, db_session):
    return Scene(client, db_session, request.param)


def test_every_route_keeps_the_handoff_hidden(scene):
    table = recipes(scene)
    assert set(table) == routes()

    # the locked routes do answer with the lock, so the calls reach what they aim at
    locked = scene.call("GET", scene.url)
    assert (locked.status_code, locked.json()["details"]) == (
        423, {"check_id": scene.check["id"]})
    assert scene.client.get(scene.url, headers=scene.ward.heads["sender"]).status_code == 200

    for (method, path), calls in table.items():
        for url, body in calls:
            response = scene.call(method, url, body)
            assert response.status_code < 500, (method, url, response.text)
            scene.scan(response)
            assert scene.status() == "OPEN", (method, url, body)
        # and without a token
        url, body = calls[0]
        scene.scan(scene.client.request(method, url, json=body))


@pytest.mark.parametrize("right", [False, True], ids=["missed", "right"])
def test_answering_shows_only_the_next_question_and_the_missed_line(scene, right):
    check = scene.check
    while check["question"] is not None:
        question = check["question"]
        pick = correct_option if right else wrong_option
        answered = scene.call("POST", f"/checks/{check['id']}/answers", {
            "question_id": question["id"], "option_id": pick(scene.db, question["id"])})
        response = ok(answered)
        scene.scan(answered)
        check = response["check"]
        assert bool(response["source_line"]) is not right
        scene.scan(scene.call("GET", f"/checks/{check['id']}"))
        # answering the same question again
        scene.scan(scene.call("POST", f"/checks/{check['id']}/answers", {
            "question_id": question["id"], "option_id": question["options"][0]["id"]}))
        if check["question"] is not None:
            scene.scan(scene.call("GET", scene.url))
            scene.scan(scene.call("GET", "/handoffs"))
    assert check["status"] == ("PASSED" if right else "FAILED")


def test_reopening_shows_nothing_and_unlocks(scene):
    response = scene.call("POST", f"/checks/{scene.check['id']}/reopen")

    scene.scan(response)
    assert response.json()["status"] == "VOID" and response.json()["question"] is None
    assert scene.call("GET", scene.url).status_code == 200


def test_the_override_ends_the_check_before_it_shows_anything(scene):
    """The one call that returns the content: it ends the check as failed and is audited."""
    accepted = ok(scene.call("POST", f"{scene.url}/accept",
                             {"override": True, "reason": "Patient cannot wait"}))

    assert "CHECK_REQUIRED" in accepted["override"]["skipped"]
    assert scene.status() == CheckStatusEnum.FAILED.value
