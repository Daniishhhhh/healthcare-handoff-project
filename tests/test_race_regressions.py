"""A second writer between any two statements of a request."""

import sqlite3

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.orm.exc import StaleDataError

from app.db.base import Base
from app.db.database import get_db, make_engine
from app.exceptions import BaseAPIException
from app.main import app
from app.services.handoff_service import HandoffService
from tests import helpers
from tests.helpers import World

class Lab:
    def __init__(self, tmp_path, timeout=0.01):
        self.path = str(tmp_path / "live.db")
        self.engine = make_engine(f"sqlite:///{(tmp_path / 'live.db').as_posix()}", connect_args={"timeout": timeout, "check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.before = None
        self.count = 0
        event.listen(self.engine, "before_cursor_execute", self._statement)

    def _statement(self, *args):
        if self.before is None:
            return
        self.count += 1
        if self.count == self.at:
            action, self.before = self.before, None
            action()

    def arm(self, at, action):
        self.count, self.at, self.before = 0, at, action

    def save(self):
        self.template = sqlite3.connect(":memory:")
        live = sqlite3.connect(self.path)
        live.backup(self.template)
        live.close()
        return self.template

    def restore(self, template):
        live = sqlite3.connect(self.path)
        template.backup(live)
        live.close()

    def sql(self, query, *args):
        live = sqlite3.connect(self.path)
        try:
            return live.execute(query, args).fetchall()
        finally:
            live.close()


@pytest.fixture
def lab(tmp_path):
    lab = Lab(tmp_path)

    def override():
        db = lab.sessions()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    with TestClient(app, raise_server_exceptions=False) as client:
        lab.client = client
        yield lab
    app.dependency_overrides.clear()
    lab.engine.dispose()


def requests_for(w, i1, i2):
    post = lambda path, who, body=None: ("POST", f"{w.url}/{path}", body, who)
    item = lambda i, s: ("PATCH", f"{w.url}/items/{i}", {"status": s}, w.receiver)
    return {
        "edit": ("PATCH", w.url, {"additional_notes": "A"}, w.sender),
        "submit": post("submit", w.sender),
        "accept": post("accept", w.receiver),
        "escalate": post("escalate", w.sender, {"reason": "A"}),
        "resolve": post("resolve-escalation", w.sender, {"action_taken": "A"}),
        "complete": post("complete", w.receiver),
        "add_item": post("items", w.sender, helpers.item_body(title="A")),
        "finish_1": item(i1, "COMPLETED"),
        "reopen_1": item(i1, "OPEN"),
        "start_2": item(i2, "IN_PROGRESS"),
    }


def attempt(sessions, action):
    db = sessions()
    try:
        action(db)
        db.commit()
        return True
    except (StaleDataError, BaseAPIException, OperationalError):
        db.rollback()
        return False
    finally:
        db.close()


def build_states(lab):
    w = World(lab.client)
    i1, i2 = w.add_item(title="one")["id"], w.add_item(title="two")["id"]
    other = helpers.register(lab.client, "other@example.com")
    ok = lambda r: (r.status_code == 200) or pytest.fail(r.text)
    post = lambda path, who, body=None: ok(lab.client.post(f"{w.url}/{path}", json=body, headers=who))
    finish = lambda i: ok(lab.client.patch(f"{w.url}/items/{i}", json={"status": "COMPLETED"}, headers=w.receiver))
    states = {"DRAFT": lab.save()}
    post("submit", w.sender)
    states["PENDING_REVIEW"] = lab.save()
    w.accept_only()
    states["ACCEPTED_open"] = lab.save()
    finish(i1), finish(i2)
    states["ACCEPTED_done"] = lab.save()
    post("complete", w.receiver)
    states["COMPLETED"] = lab.save()
    lab.restore(states["ACCEPTED_done"])
    post("escalate", w.sender, {"reason": "r"})
    states["ESCALATED"] = lab.save()
    return w, i1, i2, other, states


def facts(lab):
    [(status, version, assigned)] = lab.sql("select status, version, assigned_to from handoffs")
    items = dict((i, (s, v)) for i, s, v in lab.sql("select id, status, version from handoff_items"))
    [(audits,)] = lab.sql("select count(*) from audit_logs")
    [(events,)] = lab.sql("select count(*) from escalation_events")
    [(escalated,)] = lab.sql("select count(*) from audit_logs where action='ESCALATE'")
    return dict(status=status, version=version, assigned=assigned, items=items, audits=audits, events=events,
                escalated=escalated)


def test_the_person_who_accepts_is_always_the_receiver(lab):
    """The other session re-addresses the draft and submits it, before each statement of the accept."""
    w, i1, i2, other, states = build_states(lab)

    def readdress_and_submit(db):
        HandoffService(db).update_handoff(w.handoff_id, w.sender_id, assigned_to=other)
        HandoffService(db).submit_handoff(w.handoff_id, w.sender_id)

    seen = []
    for at in range(1, 40):
        lab.restore(states["DRAFT"])
        lab.arm(at, lambda: attempt(lab.sessions, readdress_and_submit))
        r = lab.client.post(f"{w.url}/accept", headers=w.receiver,
                            json={"override": True, "reason": "Race test override"})
        lab.before = None
        after = facts(lab)
        if after["status"] == "ACCEPTED" and after["assigned"] != w.receiver_id:
            seen.append(f"before statement {at}: HTTP {r.status_code}, accepted by old receiver, assigned_to is someone else")
    print("\nSTOLEN ACCEPTS", seen)
    assert seen == []


TABLES = ("users", "patients", "handoffs", "handoff_items", "escalation_events", "audit_logs")


def dump(lab):
    return {t: lab.sql(f"select * from {t} order by id") for t in TABLES}


def cases(lab):
    w, i1, i2, other, states = build_states(lab)
    admin = helpers.user(lab.client, "admin@example.com", "admin")[1]
    r = requests_for(w, i1, i2)
    # accounts made after the snapshots, so rebuild the ones that need the admin from the live file
    with_admin = lab.save()
    yield from [
        ("edit", states["DRAFT"], r["edit"]), ("submit", states["DRAFT"], r["submit"]),
        ("accept", states["PENDING_REVIEW"], r["accept"]),
        ("escalate", states["ACCEPTED_open"], r["escalate"]), ("escalate again", states["ESCALATED"], r["escalate"]),
        ("resolve", states["ESCALATED"], r["resolve"]), ("complete", states["ACCEPTED_done"], r["complete"]),
        ("add_item", states["ACCEPTED_open"], r["add_item"]), ("finish", states["ACCEPTED_open"], r["finish_1"]),
        ("reopen", states["ACCEPTED_done"], r["reopen_1"]),
        ("patient", states["DRAFT"], ("POST", "/patients", {"mrn": "NEW", "name": "Synthetic"}, w.sender)),
        ("handoff", states["DRAFT"], ("POST", "/handoffs", helpers.handoff_body(w.patient_id, w.receiver_id), w.sender)),
        ("signup", states["DRAFT"], ("POST", "/auth/signup", {"email": "n@example.com", "password": helpers.PASSWORD, "role": "nurse"}, {})),
        ("user", with_admin, ("PATCH", f"/users/{w.receiver_id}", {"role": "nurse"}, admin)),
    ]


def test_503_try_again_means_nothing_was_saved(lab):
    """Another writer takes the file right after our commit, before the response is read back."""
    for name, template, (method, url, body, who) in cases(lab):
        if name != "add_item":
            continue
        lab.restore(template)
        before = len(facts(lab)["items"])
        holder = []

        def take_the_file(session):
            other = sqlite3.connect(lab.path, isolation_level=None, check_same_thread=False)
            other.execute("BEGIN EXCLUSIVE")
            holder.append(other)

        event.listen(Session, "after_commit", take_the_file, once=True)
        first = lab.client.request(method, url, json=body, headers=who)
        holder[0].execute("ROLLBACK")
        holder[0].close()
        assert first.status_code in (201, 503), first.text
        if first.status_code == 503:
            second = lab.client.request(method, url, json=body, headers=who)
            saved = len(facts(lab)["items"]) - before
            assert saved == 1, (first.status_code, first.json(), "retry", second.status_code, "items created", saved)
