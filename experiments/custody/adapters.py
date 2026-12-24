"""One vocabulary of abstract actions, and how each build's HTTP API performs them.

An adapter takes any httpx-like client (TestClient in compare_builds, httpx in races) and a
`query(sql, params)` function on the same database. Actions go through HTTP only. The
database is read to see the result, and to answer a receiver check correctly or wrongly.
An action a build does not have is None: "not available", never a pass.
"""

import json
import uuid
from datetime import datetime, timedelta

PEOPLE = ("S", "R", "O", "A")  # sender, receiver, outsider (all doctors), admin
TEXT = "a reason long enough for every rule"
SUMMARY = "Community acquired pneumonia, day two of antibiotics"
VAGUE_SUMMARY = "Pneumonia, check soon"  # blocked by the older gates


def later(hours: int) -> str:
    # no offset: the original compares it with utcnow()
    return (datetime.utcnow() + timedelta(hours=hours)).replace(microsecond=0).isoformat()


def seed(session_factory, hash_password) -> dict:
    """Four users and one patient, written directly: signup is not part of custody."""
    from app.models.patient import Patient
    from app.models.user import RoleEnum, User

    db = session_factory()
    hashed = hash_password("Harness-Password-1!")
    ids = {p: str(uuid.uuid4()) for p in PEOPLE}
    for p in PEOPLE:
        db.add(User(id=ids[p], email=f"{p.lower()}@example.com", hashed_password=hashed,
                    role=RoleEnum("admin" if p == "A" else "doctor"), is_active=True))
    db.commit()
    patient = str(uuid.uuid4())
    db.add(Patient(id=patient, mrn="SYN-0001", name="Synthetic Patient", created_by=ids["S"]))
    db.commit()
    db.close()
    return {"users": ids, "patient": patient}


class Adapter:
    build = ""
    # invariants whose idea the build does not have
    absent = ()
    owner_column = "assigned_to"

    def __init__(self, client, query, world, make_token):
        self.client, self.query = client, query
        self.ids = world["users"]
        self.patient = world["patient"]
        self.who = {v: k for k, v in self.ids.items()}
        self.headers = {
            p: {"Authorization": "Bearer " + make_token(
                self.ids[p], f"{p.lower()}@example.com", "admin" if p == "A" else "doctor")}
            for p in PEOPLE}
        self.responses = []  # (status, error code) of the current action

    # ------------------------------------------------------------ http

    def call(self, person, method, path, **kw):
        response = self.client.request(method, path, headers=self.headers[person], **kw)
        code = None
        if response.status_code >= 400:
            try:
                code = response.json().get("error")
            except ValueError:
                pass
        self.responses.append((response.status_code, code))
        return response

    def h(self, hid, person, method, suffix="", **kw):
        return self.call(person, method, f"/handoffs/{hid}{suffix}", **kw)

    def create_body(self) -> dict:
        return {"patient_id": self.patient, "assigned_to": self.ids["R"], "priority": "MEDIUM",
                "diagnosis_summary": SUMMARY, "follow_up_deadline": later(72)}

    def new_handoff(self) -> str:
        response = self.call("S", "POST", "/handoffs", json=self.create_body())
        if response.status_code != 201:
            raise RuntimeError(f"{self.build}: create failed {response.status_code} {response.text}")
        return response.json()["id"]

    # ------------------------------------------------------------ observation

    def observe(self, hid) -> dict:
        status, summary = self.query(
            "SELECT status, diagnosis_summary FROM handoffs WHERE id=?", (hid,))[0]
        active = {self.who[u]: bool(a) for u, a in
                  self.query("SELECT id, is_active FROM users", ())}
        tasks = [{"id": i, "owner": self.who.get(o, o), "done": s == "COMPLETED"}
                 for i, o, s in self.query(
                     f"SELECT id, {self.owner_column}, status FROM handoff_items "
                     "WHERE handoff_id=?", (hid,))]
        return {"status": status, "ready": summary != VAGUE_SUMMARY,
                "active": tuple(p for p in PEOPLE if active[p]), "tasks": tasks}

    def task_key(self, task) -> tuple:
        return (task["owner"], task["done"])

    def ordered(self, obs) -> list:
        return sorted(obs["tasks"], key=lambda t: (tuple(map(str, self.task_key(t))), t["id"]))

    def key(self, obs, history) -> tuple:
        return (obs["status"], obs["ready"], obs["active"], history,
                tuple(self.task_key(t) for t in self.ordered(obs)))

    # ------------------------------------------------------------ actions

    def actions(self, hid, obs, max_tasks):
        """Yields (name, actor, function or None). Task i is the i-th in abstract order."""
        def act(name, person, *args):
            method = getattr(self, "do_" + name.split(":")[0], None)
            label = name if not args else f"{name}[{','.join(str(a) for a in args[1:])}]"
            run = None if method is None else (lambda: method(hid, person, *args))
            return label, person, run

        for ready in (False, True):
            yield act("fix_content" if ready else "break_content", "S")
        for p in ("S", "R"):
            for name in ("submit", "accept", "return", "complete", "escalate", "resolve"):
                yield act(name, p)
        for name in ("complete", "escalate", "resolve"):
            yield act(name, "A")
        yield act("escalate", "O")
        yield act("accept_override", "R")
        for name in ("check_start", "check_pass", "check_fail", "check_reopen"):
            yield act(name, "R")
        if len(obs["tasks"]) < max_tasks:
            for p in PEOPLE:
                yield act("add_task_self", p)
            for p in ("S", "R"):
                yield act("add_task_for_receiver", p)
        for index, task in enumerate(self.ordered(obs)):
            for p in PEOPLE:
                yield act("task_done", p, task["id"], index)
            for p in ("S", "R"):
                yield act("task_reopen", p, task["id"], index)
                for decision in ("accept", "decline", "query"):
                    yield act("decide_" + decision, p, task["id"], index)
                yield act("reply", p, task["id"], index)
                yield act("propose", p, task["id"], index)
            for to in ("S", "R", "O"):
                yield act("reassign_task", "A", task["id"], index, to)
        for target in ("S", "R", "O"):
            yield act("reassign_handoff", "A", target, target)
            yield act("deactivate", "A", target, target)
            yield act("activate", "A", target, target)


class Original(Adapter):
    """Commit d631086. No submit, return, resolve, user, decision or check route."""

    build = "original"
    absent = ("I2", "I4", "I5", "I6", "I7")

    def _patch(self, hid, p, summary):
        # its PATCH takes the whole create body
        self.h(hid, p, "PATCH", json={**self.create_body(), "diagnosis_summary": summary})

    def do_break_content(self, hid, p):
        self._patch(hid, p, VAGUE_SUMMARY)

    def do_fix_content(self, hid, p):
        self._patch(hid, p, SUMMARY)

    def do_accept(self, hid, p):
        self.h(hid, p, "POST", "/accept")

    def do_complete(self, hid, p):
        self.h(hid, p, "POST", "/complete")

    def do_escalate(self, hid, p):
        self.h(hid, p, "POST", "/escalate", params={"reason": TEXT})

    def _add(self, hid, p, owner):
        self.h(hid, p, "POST", "/items", json={
            "title": "Review bloods", "item_type": "FOLLOW_UP",
            "assigned_to": self.ids[owner], "due_date": later(48)})

    def do_add_task_self(self, hid, p):
        self._add(hid, p, p)

    def do_add_task_for_receiver(self, hid, p):
        self._add(hid, p, "R")

    def _status(self, hid, p, task, status):
        self.h(hid, p, "PATCH", f"/items/{task}", json={"status": status})

    def do_task_done(self, hid, p, task, index):
        self._status(hid, p, task, "COMPLETED")

    def do_task_reopen(self, hid, p, task, index):
        self._status(hid, p, task, "OPEN")


class Stabilised(Original):
    """The ordinary bug fixes, before contribution B."""

    build = "stabilised"
    absent = ("I2", "I4", "I5", "I6")

    def _patch(self, hid, p, summary):
        self.h(hid, p, "PATCH", json={"diagnosis_summary": summary})

    def do_submit(self, hid, p):
        self.h(hid, p, "POST", "/submit")

    def do_escalate(self, hid, p):
        self.h(hid, p, "POST", "/escalate", json={"reason": TEXT})

    def do_resolve(self, hid, p):
        self.h(hid, p, "POST", "/resolve-escalation", json={"action_taken": TEXT})

    def _user(self, p, target, active):
        self.call(p, "PATCH", f"/users/{self.ids[target]}", json={"is_active": active})

    def do_deactivate(self, hid, p, target, _label):
        self._user(p, target, False)

    def do_activate(self, hid, p, target, _label):
        self._user(p, target, True)


class Final(Stabilised):
    """docs/API_CONTRACT.md, section Phase 4."""

    build = "final"
    absent = ()
    owner_column = "owner_id"

    def create_body(self) -> dict:
        return {**super().create_body(), "illness_severity": "STABLE",
                "allergy_status": "NONE_KNOWN",
                "facts": [{"kind": "CONTINGENCY", "payload": {
                    "condition": "Temperature above 38.5 C", "action": "Repeat blood cultures"}}]}

    def do_break_content(self, hid, p):
        self.h(hid, p, "PATCH", json={"allergy_status": "UNKNOWN"})

    def do_fix_content(self, hid, p):
        self.h(hid, p, "PATCH", json={"allergy_status": "NONE_KNOWN"})

    def do_submit(self, hid, p):
        response = self.h(hid, p, "POST", "/submit", json={"acknowledgements": []})
        if response.status_code == 409 and response.json().get("error") == "WARNINGS_NOT_ACKNOWLEDGED":
            warnings = response.json()["details"]["warnings"]
            self.responses.pop()
            self.h(hid, p, "POST", "/submit", json={"acknowledgements": [
                {"code": w["code"], "field": w["field"], "reason": TEXT} for w in warnings]})

    def do_accept(self, hid, p):
        self.h(hid, p, "POST", "/accept", json={})

    def do_accept_override(self, hid, p):
        self.h(hid, p, "POST", "/accept", json={"override": True, "reason": TEXT})

    def do_return(self, hid, p):
        self.h(hid, p, "POST", "/return", json={"reason": TEXT})

    def do_check_start(self, hid, p):
        return self.h(hid, p, "POST", "/checks")

    def _finish(self, hid, p, correct):
        response = self.do_check_start(hid, p)
        if response.status_code >= 300:
            return
        check = response.json()
        for _ in range(20):
            question = check.get("question")
            if check["status"] != "OPEN" or not question:
                return
            right = self.query("SELECT correct_option_id FROM receiver_check_questions "
                               "WHERE id=?", (question["id"],))[0][0]
            option = right if correct else next(
                o["id"] for o in question["options"] if o["id"] != right)
            response = self.call(p, "POST", f"/checks/{check['id']}/answers",
                                 json={"question_id": question["id"], "option_id": option})
            if response.status_code != 200:
                return
            check = response.json()["check"]

    def do_check_pass(self, hid, p):
        self._finish(hid, p, True)

    def do_check_fail(self, hid, p):
        self._finish(hid, p, False)

    def do_check_reopen(self, hid, p):
        rows = self.query("SELECT id FROM receiver_checks WHERE handoff_id=? "
                          "ORDER BY rowid DESC LIMIT 1", (hid,))
        check = rows[0][0] if rows else "none"
        self.call(p, "POST", f"/checks/{check}/reopen")

    def _add(self, hid, p, owner):
        self.h(hid, p, "POST", "/items", json={
            "title": "Review bloods", "item_type": "FOLLOW_UP", "due_date": later(48)})

    do_add_task_for_receiver = None  # the creator owns a task; nobody can name an owner

    def do_decide_accept(self, hid, p, task, index):
        self.h(hid, p, "POST", f"/items/{task}/decision", json={"decision": "ACCEPT"})

    def do_decide_decline(self, hid, p, task, index):
        self.h(hid, p, "POST", f"/items/{task}/decision", json={"decision": "DECLINE", "note": TEXT})

    def do_decide_query(self, hid, p, task, index):
        self.h(hid, p, "POST", f"/items/{task}/decision", json={"decision": "QUERY", "note": TEXT})

    def do_reply(self, hid, p, task, index):
        self.h(hid, p, "POST", f"/items/{task}/reply", json={"note": TEXT})

    def do_propose(self, hid, p, task, index):
        self.h(hid, p, "POST", f"/items/{task}/propose", json={})

    def do_reassign_task(self, hid, p, task, index, to):
        self.h(hid, p, "POST", f"/items/{task}/reassign", json={"to": self.ids[to], "reason": TEXT})

    def do_reassign_handoff(self, hid, p, target, _label):
        self.h(hid, p, "POST", "/reassign", json={"to": self.ids[target], "reason": TEXT})

    def observe(self, hid) -> dict:
        obs = super().observe(hid)
        responsible, version, allergy = self.query(
            "SELECT responsible_id, content_version, allergy_status FROM handoffs WHERE id=?",
            (hid,))[0]
        obs["ready"] = allergy != "UNKNOWN"
        obs["responsible"] = self.who.get(responsible, responsible)
        obs["content_version"] = version
        extra = {i: (self.who.get(p), s, d) for i, p, s, d in self.query(
            "SELECT id, proposed_to, transfer_state, pending_decision FROM handoff_items "
            "WHERE handoff_id=?", (hid,))}
        for task in obs["tasks"]:
            task["proposed_to"], task["transfer"], task["pending"] = extra[task["id"]]
        checks = self.query("SELECT status, content_version FROM receiver_checks "
                            "WHERE handoff_id=? ORDER BY rowid", (hid,))
        obs["check"] = (checks[-1][0], checks[-1][1] == version) if checks else None
        obs["passed_now"] = any(s == "PASSED" and v == version for s, v in checks)
        obs["failed"] = min(3, sum(s == "FAILED" and v == version for s, v in checks))
        # checks the receiver gave up without them counting, as CheckService._reopens counts
        # them (a void made by a return has no user, and an override makes it FAILED). After 2 the next one fails.
        obs["reopens"] = min(2, self.query(
            "SELECT COUNT(*) FROM audit_logs a "
            "JOIN receiver_checks c ON c.id=a.entity_id "
            "JOIN handoffs h ON h.id=c.handoff_id "
            "WHERE h.id=? AND c.receiver_id=h.assigned_to "
            "AND c.content_version=h.content_version AND a.entity_type='RECEIVER_CHECK' "
            "AND a.action='CHECK_VOID' AND a.user_id=c.receiver_id", (hid,))[0][0])
        obs["audit"] = [
            {"rowid": r, "action": a, "entity": e, "entity_id": i,
             "old": json.loads(o) if o else {}, "new": json.loads(n) if n else {},
             "reason": why or ""}
            for r, a, e, i, o, n, why in self.query(
                "SELECT rowid, action, entity_type, entity_id, old_values, new_values, reason "
                "FROM audit_logs ORDER BY rowid", ())]
        return obs

    def task_key(self, task) -> tuple:
        return (task["owner"], task["done"], task["proposed_to"], task["transfer"], task["pending"])

    def key(self, obs, history) -> tuple:
        return super().key(obs, history) + (
            obs["responsible"], obs["check"], obs["passed_now"], obs["failed"],
            obs["reopens"])


ADAPTERS = {c.build: c for c in (Original, Stabilised, Final)}
