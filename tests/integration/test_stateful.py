"""Several users drive the real API at random; I1 to I7 are checked in the database after
every call, with the functions of app.domain.custody.

Each call is paired with the custody event it stands for, and the effects are rebuilt from
the audit rows the call wrote, so the invariants judge what was stored, not what the rules
said would happen. A refused call must change nothing and write nothing.

HANDOFF_STATEFUL=long runs the long, randomised profile; the default run is repeatable.
"""

import os
import random
import secrets
import uuid
from collections import Counter
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from hypothesis import HealthCheck, settings, strategies as st
from hypothesis.stateful import (
    RuleBasedStateMachine, initialize, precondition, rule, run_state_machine_as_test,
)
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.database import get_db, make_engine
from app.domain import custody
from app.main import app
from app.models.audit_log import AuditLog
from app.models.handoff import Handoff
from app.models.handoff_item import HandoffItem, ItemStatusEnum
from app.models.receiver_check import CheckStatusEnum, ReceiverCheck, ReceiverCheckQuestion
from app.models.user import RoleEnum, User
from app.services import check_service
from app.utils import create_access_token
from tests import helpers
from tests.integration.common import FACTS

LONG = os.environ.get("HANDOFF_STATEFUL") == "long"
PROFILE = settings(
    max_examples=600 if LONG else 40,
    stateful_step_count=60 if LONG else 40,
    derandomize=not LONG,
    database=None,
    deadline=None,
    suppress_health_check=list(HealthCheck),
)

PEOPLE = {"sender": RoleEnum.DOCTOR, "receiver": RoleEnum.DOCTOR, "other": RoleEnum.DOCTOR,
          "nurse": RoleEnum.NURSE, "admin": RoleEnum.ADMIN}
OWNERSHIP = ("CREATE", "TASK_ACCEPT", "TASK_REASSIGN")
REACHED: Counter = Counter()

anyone = st.sampled_from(list(PEOPLE))
pick = st.integers(min_value=0, max_value=10)


def mostly(data, right: str) -> str:
    """The person who may do it, four times in five."""
    return right if data.draw(st.integers(0, 4)) else data.draw(anyone)


class Ward(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.engine = make_engine("sqlite:///:memory:",
                                  connect_args={"check_same_thread": False},
                                  poolclass=StaticPool)
        Base.metadata.create_all(bind=self.engine)
        self.sessions = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        def database():
            db = self.sessions()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = database
        # Hypothesis replays examples, so the questions of a check have to come out the same
        rng = random.Random(0)
        check_service.secrets = SimpleNamespace(
            SystemRandom=lambda: rng, token_hex=secrets.token_hex)
        self.client = TestClient(app, raise_server_exceptions=False)
        self.ids, self.heads, self.urls = {}, {}, []
        with self.sessions() as db:
            for name, role in PEOPLE.items():
                user = User(id=str(uuid.uuid4()), email=f"{name}@example.com",
                            hashed_password="not used", role=role, is_active=True)
                db.add(user)
                self.ids[name] = user.id
                token = create_access_token(user.id, user.email, role.value)
                self.heads[name] = {"Authorization": f"Bearer {token}"}
            db.commit()
        self.names = {i: n for n, i in self.ids.items()}

    def teardown(self):
        app.dependency_overrides.pop(get_db, None)
        check_service.secrets = secrets
        self.engine.dispose()

    # ---------------------------------------------------------------- reading the database

    def states(self) -> dict:
        """{handoff_id: custody.State} as stored now."""
        with self.sessions() as db:
            users = db.query(User).all()
            active = frozenset(u.id for u in users if u.is_active)
            admins = frozenset(u.id for u in users if u.role == RoleEnum.ADMIN)
            found = {}
            for h in db.query(Handoff):
                checks = db.query(ReceiverCheck).filter(ReceiverCheck.handoff_id == h.id).all()
                live = sorted(
                    (c for c in checks
                     if c.status in (CheckStatusEnum.PASSED, CheckStatusEnum.OPEN)),
                    key=lambda c: (c.status != CheckStatusEnum.PASSED,
                                   c.receiver_id != h.assigned_to,
                                   c.content_version != h.content_version))
                tasks = db.query(HandoffItem).filter(HandoffItem.handoff_id == h.id)
                found[h.id] = custody.State(
                    status=h.status.value, sender=h.created_by, receiver=h.assigned_to,
                    responsible=h.responsible_id, active=active, admins=admins,
                    content_version=h.content_version,
                    check=custody.Check(live[0].status.value, live[0].receiver_id,
                                        live[0].content_version) if live else None,
                    tasks=tuple(custody.Task(
                        id=i.id, owner=i.owner_id, proposed_to=i.proposed_to,
                        transfer_state=i.transfer_state.value,
                        pending_decision=i.pending_decision.value
                        if i.pending_decision else None,
                        done=i.status == ItemStatusEnum.COMPLETED,
                    ) for i in tasks.order_by(text("handoff_items.rowid"))))
            return found

    def audit(self) -> list:
        """Every audit row, in the order written."""
        with self.sessions() as db:
            return db.query(AuditLog).order_by(text("rowid")).all()

    @staticmethod
    def effects(rows, handoff_id: str, task_ids: set) -> tuple:
        found = []
        for row in rows:
            action = row.action.value
            if row.entity_type == "HANDOFF_ITEM" and row.entity_id in task_ids:
                if action in OWNERSHIP:
                    found.append(custody.OwnershipChange(
                        row.entity_id, row.old_values["owner_id"], row.new_values["owner_id"],
                        row.new_values["why"], row.user_id, row.reason))
            elif row.entity_type == "HANDOFF" and row.entity_id == handoff_id:
                found.append(custody.Audit(action, "HANDOFF", row.user_id, None, row.reason))
        return tuple(found)

    # ---------------------------------------------------------------- one call

    def call(self, who: str, method: str, url: str, body=None, event=None):
        """Make one call, then hold the database to the invariants."""
        before, rows_before = self.states(), len(self.audit())
        response = self.client.request(method, url, json=body, headers=self.heads[who])
        assert response.status_code < 500, (method, url, body, response.text)
        after, rows = self.states(), self.audit()
        new = rows[rows_before:]
        done = response.status_code < 300

        if not done:
            assert (after, new) == (before, []), (method, url, body, response.text)
        else:
            if callable(event):
                event = event(response.json())
            REACHED.update(row.action.value for row in new)
            for handoff_id, state in after.items():
                was = before.get(handoff_id)
                task_ids = {t.id for t in state.tasks}
                broken = custody.violations(
                    state, was, event, self.effects(new, handoff_id, task_ids))
                assert not broken, (who, method, url, body, broken, was, state)
                REACHED[f"status {state.status}"] += 1
                records = [e for row in rows
                           for e in self.effects([row], handoff_id, task_ids)
                           if type(e) is custody.OwnershipChange]
                assert not custody.history_problems(state, records), (method, url, body)
        return response

    # ---------------------------------------------------------------- choosing

    def state(self, data, *wanted):
        """(url, state) of a handoff, mostly one in a wanted status if there is one."""
        states = self.states()
        found = [(url, states[url.rsplit("/", 1)[1]]) for url in self.urls]
        fitting = [f for f in found if f[1].status in wanted]
        if fitting and data.draw(st.integers(0, 4)):
            found = fitting
        return data.draw(st.sampled_from(found), label="handoff")

    def task(self, data, wanted=lambda state, task: True):
        """(url, state, task), mostly a fitting one; None if there is no task at all."""
        states = self.states()
        tasks = [(url, states[url.rsplit("/", 1)[1]], t)
                 for url in self.urls for t in states[url.rsplit("/", 1)[1]].tasks]
        fitting = [f for f in tasks if wanted(f[1], f[2])]
        if fitting and data.draw(st.integers(0, 4)):
            tasks = fitting
        return data.draw(st.sampled_from(tasks), label="task") if tasks else None

    def has(self, status: str) -> bool:
        return any(s.status == status for s in self.states().values())

    def offerable(self, state, task) -> bool:
        return (state.status == custody.ACCEPTED and not task.done
                and task.transfer_state not in (custody.PROPOSED, custody.QUERIED))

    def can_propose(self) -> bool:
        return any(self.offerable(s, t) for s in self.states().values() for t in s.tasks)

    # ---------------------------------------------------------------- drafting

    def create(self, receiver: str):
        with self.sessions() as db:
            patient = db.execute(text("select id from patients")).scalar()
        if patient is None:
            patient = self.call("sender", "POST", "/patients",
                                helpers.patient_body()).json()["id"]
        response = self.call("sender", "POST", "/handoffs", helpers.handoff_body(
            patient, self.ids[receiver], illness_severity="WATCHER",
            allergy_status="HAS_ALLERGIES", facts=FACTS))
        if response.status_code == 201:
            self.urls.append(f"/handoffs/{response.json()['id']}")
            return self.urls[-1]

    @initialize(tasks=st.integers(0, 3))
    def first_handoff(self, tasks):
        url = self.create("receiver")
        for _ in range(tasks):
            self.add(url, "sender")

    def add(self, url: str, who: str):
        self.call(who, "POST", f"{url}/items", helpers.item_body(),
                  lambda body: custody.AddTask(self.ids[who], body["id"]))

    @precondition(lambda self: len(self.urls) < 3)
    @rule(receiver=st.sampled_from(["receiver", "other", "nurse"]))
    def another_handoff(self, receiver):
        self.create(receiver)

    @rule(data=st.data(), who=st.sampled_from(["sender", "sender", "admin", "receiver"]))
    def add_task(self, data, who):
        self.add(self.state(data)[0], who)

    @rule(data=st.data(), note=st.sampled_from(["One", "Two", "Three"]))
    def edit(self, data, note):
        url, state = self.state(data)
        with self.sessions() as db:
            same = db.get(Handoff, url.rsplit("/", 1)[1]).additional_notes == note
        who = mostly(data, "sender")
        self.call(who, "PATCH", url, {"additional_notes": note},
                  None if same else custody.EditContent(self.ids[who]))

    @rule(data=st.data(), to=anyone)
    def change_receiver(self, data, to):
        url, state = self.state(data)
        self.call("sender", "PATCH", url, {"assigned_to": self.ids[to]},
                  custody.ChangeReceiver(self.ids["sender"], self.ids[to]))

    # ---------------------------------------------------------------- moving a handoff

    def submit_to_review(self, url: str, who: str):
        found = self.client.post(f"{url}/readiness-check", headers=self.heads["sender"])
        found = found.json() if found.status_code == 200 else {}
        acks = [{"code": w["code"], "field": w["field"], "reason": "Seen and accepted"}
                for w in found.get("warnings", [])]
        blocks = tuple(b["code"] for b in found.get("blocks", []))
        self.call(who, "POST", f"{url}/submit", {"acknowledgements": acks},
                  custody.Submit(self.ids[who], blocks, ()))

    @rule(data=st.data())
    def submit(self, data):
        self.submit_to_review(self.state(data, custody.DRAFT)[0], mostly(data, "sender"))

    @precondition(lambda self: self.has(custody.PENDING_REVIEW))
    @rule(data=st.data())
    def give_back(self, data):
        url, state = self.state(data, custody.PENDING_REVIEW)
        who = mostly(data, self.names[state.receiver])
        self.call(who, "POST", f"{url}/return", {"reason": "Please correct"},
                  custody.Return(self.ids[who], "Please correct"))

    @rule(data=st.data(), who=anyone, then_resolve=st.booleans())
    def escalate(self, data, who, then_resolve):
        url, state = self.state(data, custody.PENDING_REVIEW, custody.ACCEPTED)
        self.call(who, "POST", f"{url}/escalate", {"reason": "Worse"},
                  custody.Escalate(self.ids[who], "Worse"))
        if then_resolve:
            self.resolve_as(url, self.names[state.sender])

    @precondition(lambda self: self.has(custody.ESCALATED))
    @rule(data=st.data())
    def resolve(self, data):
        url, state = self.state(data, custody.ESCALATED)
        self.resolve_as(url, mostly(data, self.names[state.sender]))

    def resolve_as(self, url: str, who: str):
        self.call(who, "POST", f"{url}/resolve-escalation", {"action_taken": "Reviewed"},
                  custody.Resolve(self.ids[who], "Reviewed"))

    # ---------------------------------------------------------------- the check

    def open_check(self, url: str, who: str):
        response = self.call(who, "POST", f"{url}/checks", None,
                             custody.StartCheck(self.ids[who], 0))
        return response.json() if response.status_code == 200 else None

    def answer(self, check: dict, right: bool):
        who = "receiver"
        with self.sessions() as db:
            owner = db.get(ReceiverCheck, check["id"]).receiver_id
            question = db.get(ReceiverCheckQuestion, check["question"]["id"])
            option = next(o["id"] for o in question.options
                          if (o["id"] == question.correct_option_id) == right)
        who = self.names[owner]
        response = self.call(
            who, "POST", f"/checks/{check['id']}/answers",
            {"question_id": question.id, "option_id": option},
            lambda body: None if body["check"]["status"] == "OPEN" else custody.FinishCheck(
                self.ids[who], body["check"]["status"] == "PASSED"))
        return response.json()["check"] if response.status_code == 200 else None

    @rule(data=st.data(), rights=st.lists(st.booleans(), max_size=6),
          give_up=st.booleans())
    def take_check(self, data, rights, give_up):
        """Some answers, then perhaps reopen; a check left open stays open."""
        url, state = self.state(data, custody.PENDING_REVIEW, custody.DRAFT)
        if state.status == custody.DRAFT:
            self.submit_to_review(url, "sender")
        check = self.open_check(url, mostly(data, self.names[state.receiver]))
        for right in rights:
            if not check or not check["question"]:
                return
            check = self.answer(check, right)
        if give_up and check and check["status"] == "OPEN":
            self.reopen(check)

    def reopen(self, check: dict):
        with self.sessions() as db:
            who = self.names[db.get(ReceiverCheck, check["id"]).receiver_id]
        self.call(who, "POST", f"/checks/{check['id']}/reopen", None,
                  custody.ReopenCheck(self.ids[who]))

    # ---------------------------------------------------------------- accepting

    def accept_as(self, url: str, who: str, override: bool):
        reason = "Cannot wait for the check" if override else None
        self.call(who, "POST", f"{url}/accept",
                  {"override": override, "reason": reason},
                  custody.Accept(self.ids[who], override, reason))

    @rule(data=st.data(), override=st.booleans())
    def accept(self, data, override):
        url, state = self.state(data, custody.PENDING_REVIEW, custody.ESCALATED)
        self.accept_as(url, mostly(data, self.names[state.receiver]), override)

    @rule(data=st.data(), decisions=st.permutations(custody.DECISIONS),
          then_finish=st.booleans(), how=st.sampled_from(["check", "reread", "override"]))
    def take_over(self, data, decisions, then_finish, how):
        """The whole way: submit, decide, pass the check, accept."""
        url, state = self.state(data, custody.DRAFT, custody.PENDING_REVIEW)
        if state.status == custody.DRAFT:
            self.submit_to_review(url, "sender")
        state = self.states()[url.rsplit("/", 1)[1]]
        if state.status != custody.PENDING_REVIEW:
            return
        who = self.names[state.receiver]
        offered = [t for t in state.tasks
                   if t.proposed_to == state.receiver and t.transfer_state == custody.PROPOSED]
        for task, decision in zip(offered, decisions * len(offered)):
            self.decide_as(url, task.id, who, decision)
        if how != "override":
            check = self.open_check(url, who)
            if check and how == "reread" and check["status"] == "OPEN":
                self.reopen(check)
                check = self.open_check(url, who)
            while check and check["question"]:
                check = self.answer(check, True)
        self.accept_as(url, who, how == "override")
        # what was queried or declined goes round again
        for task in self.states()[url.rsplit("/", 1)[1]].tasks:
            owner = self.names[task.owner]
            if task.transfer_state == custody.QUERIED:
                self.reply_as(url, task.id, owner)
            elif task.transfer_state == custody.DECLINED:
                self.propose_as(url, task.id, owner)
        if then_finish:
            self.finish_all(url)

    @precondition(lambda self: self.has(custody.ACCEPTED))
    @rule(data=st.data())
    def finish(self, data):
        self.finish_all(self.state(data, custody.ACCEPTED)[0])

    def finish_all(self, url: str):
        """Finish every task and complete."""
        state = self.states()[url.rsplit("/", 1)[1]]
        for task in state.tasks:
            self.set_status(url, task.id, self.names[task.owner], "COMPLETED")
        who = self.names[state.responsible]
        self.call(who, "POST", f"{url}/complete", None, custody.Complete(self.ids[who]))

    # ---------------------------------------------------------------- tasks

    def decide_as(self, url, task_id, who, decision):
        note = None if decision == custody.ACCEPT else "Not sure about this"
        self.call(who, "POST", f"{url}/items/{task_id}/decision",
                  {"decision": decision, "note": note},
                  custody.Decide(self.ids[who], task_id, decision, note))

    def set_status(self, url, task_id, who, status):
        self.call(who, "PATCH", f"{url}/items/{task_id}", {"status": status},
                  custody.SetTaskStatus(self.ids[who], task_id, status))

    @rule(data=st.data(), decision=st.sampled_from(custody.DECISIONS))
    def decide(self, data, decision):
        if found := self.task(data, lambda s, t: t.transfer_state == custody.PROPOSED):
            url, _, task = found
            right = self.names.get(task.proposed_to, "receiver")
            self.decide_as(url, task.id, mostly(data, right), decision)

    @rule(data=st.data())
    def reply(self, data):
        if found := self.task(data, lambda s, t: s.status == custody.ACCEPTED
                              and t.transfer_state == custody.QUERIED):
            url, _, task = found
            who = mostly(data, self.names[task.owner])
            self.reply_as(url, task.id, who)

    def reply_as(self, url, task_id, who):
        self.call(who, "POST", f"{url}/items/{task_id}/reply", {"note": "Yes"},
                  custody.Reply(self.ids[who], task_id, "Yes"))

    @precondition(lambda self: self.can_propose())
    @rule(data=st.data())
    def propose(self, data):
        if found := self.task(data, self.offerable):
            url, _, task = found
            who = mostly(data, self.names[task.owner])
            self.propose_as(url, task.id, who)

    def propose_as(self, url, task_id, who):
        self.call(who, "POST", f"{url}/items/{task_id}/propose", None,
                  custody.Propose(self.ids[who], task_id))

    @rule(data=st.data(), status=st.sampled_from(custody.WORK_STATUSES))
    def work(self, data, status):
        if found := self.task(data):
            url, _, task = found
            self.set_status(url, task.id, mostly(data, self.names[task.owner]), status)

    # ---------------------------------------------------------------- the admin

    @rule(data=st.data(), to=anyone)
    def reassign_task(self, data, to):
        if found := self.task(data):
            url, _, task = found
            who = mostly(data, "admin")
            self.call(who, "POST", f"{url}/items/{task.id}/reassign",
                      {"to": self.ids[to], "reason": "Cover"},
                      custody.ReassignTask(self.ids[who], task.id, self.ids[to], "Cover"))

    @rule(data=st.data(), to=anyone)
    def reassign_handoff(self, data, to):
        url, _ = self.state(data)
        who = mostly(data, "admin")
        self.call(who, "POST", f"{url}/reassign", {"to": self.ids[to], "reason": "Cover"},
                  custody.ReassignHandoff(self.ids[who], self.ids[to], "Cover"))

    @rule(user=anyone, come_back=st.integers(0, 3))
    def switch(self, user, come_back):
        """Deactivate, and usually bring back: with people gone for good little happens."""
        if user == "admin":  # the last admin cannot go, and nobody else can bring one back
            return
        self.set_active(user, False)
        if come_back:
            self.set_active(user, True)

    def set_active(self, user: str, active: bool):
        kind = custody.Activate if active else custody.Deactivate
        response = self.call("admin", "PATCH", f"/users/{self.ids[user]}",
                             {"is_active": active},
                             kind(self.ids["admin"], self.ids[user]))
        if response.status_code == 200 and not active:
            REACHED["deactivated"] += 1


# what a run must get to, or the invariants were checked against very little
MUST_REACH = (
    "status PENDING_REVIEW", "status ACCEPTED", "status ESCALATED", "status COMPLETED",
    "ACCEPT", "ACCEPT_OVERRIDE", "RETURN", "RESOLVE", "CHECK_PASS", "CHECK_FAIL", "CHECK_VOID",
    "TASK_ACCEPT", "TASK_DECLINE", "TASK_QUERY", "TASK_REPLY", "TASK_PROPOSE",
    "TASK_REASSIGN", "REASSIGN", "deactivated",
)


def test_the_invariants_hold_in_the_database_after_every_call():
    REACHED.clear()

    run_state_machine_as_test(Ward, settings=PROFILE)

    missed = [name for name in MUST_REACH if not REACHED[name]]
    assert not missed, (missed, REACHED)
