"""Races and crash test of one build. Run by races.py inside that build's folder:

    python race_worker.py BUILD ROOT TRIALS OUT.json WORKDIR

The allowed outcomes are the table ALLOWED below, fixed before the first run.
"""

import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path

import httpx

import common
from adapters import ADAPTERS, seed

# ---------------------------------------------------------------- allowed outcomes
# A request is "ok" (2xx), "409" (refused) or "503" (DATABASE_BUSY). Any other 5xx is a
# failure whatever the state. Each entry: (first, second) -> what the database must hold.
# Requests that did not succeed must have left no trace, which the state conditions include.
REFUSED = ("409", "503")


def _table(first_wins, second_wins, both=None):
    table = {("ok", r): first_wins for r in REFUSED}
    table.update({(r, "ok"): second_wins for r in REFUSED})
    table[("503", "503")] = "unchanged"
    if both:
        table[("ok", "ok")] = both
    return table


ALLOWED = {
    # receiver accepts, the same receiver accepts again through the other server
    "accept/accept": _table("accepted once", "accepted once"),
    # receiver accepts, sender escalates. Both may succeed only if the escalation survives.
    "accept/escalate": _table("accepted once", "escalated, never accepted", both="escalated"),
    # receiver completes, sender adds a task. Never both.
    "complete/add task": _table("completed with no new task", "still accepted with the new task"),
    # the person a task is proposed to accepts it and declines it
    "two decisions on one task": _table("task taken once", "task declined once"),
}
PAIRS = tuple(ALLOWED)


def classify(status: int, code) -> str:
    if 200 <= status < 300:
        return "ok"
    if status == 503 and code == "DATABASE_BUSY":
        return "503"
    if status >= 500:
        return "5xx"
    return "409" if status == 409 else str(status)


def rows(db: Path, sql: str, params=()):
    connection = sqlite3.connect(db, timeout=10)
    try:
        return connection.execute(sql, params).fetchall()
    finally:
        connection.close()


def facts(db: Path, hid: str, owner_column: str) -> dict:
    status = rows(db, "SELECT status FROM handoffs WHERE id=?", (hid,))[0][0]
    tasks = rows(db, f"SELECT id, {owner_column}, status FROM handoff_items WHERE handoff_id=? "
                     "ORDER BY id", (hid,))
    transfer = []
    if owner_column == "owner_id":
        transfer = rows(db, "SELECT id, transfer_state FROM handoff_items WHERE handoff_id=? "
                            "ORDER BY id", (hid,))
    audits = rows(db, "SELECT action, entity_type, entity_id, new_values FROM audit_logs "
                      "WHERE entity_id=? OR entity_id IN "
                      "(SELECT id FROM handoff_items WHERE handoff_id=?)", (hid, hid))
    accepted = sum(e == "HANDOFF" and json.loads(n or "{}").get("status") == "ACCEPTED"
                   for a, e, i, n in audits)
    taken = sum(e == "HANDOFF_ITEM" and a == "TASK_ACCEPT" for a, e, i, n in audits)
    declined = sum(e == "HANDOFF_ITEM" and a == "TASK_DECLINE" for a, e, i, n in audits)
    return {"status": status, "tasks": tasks, "transfer": transfer, "audits": len(audits),
            "accepted_records": accepted, "taken_records": taken, "declined_records": declined}


def holds(condition: str, before: dict, after: dict) -> bool:
    new_accepts = after["accepted_records"] - before["accepted_records"]
    added = len(after["tasks"]) - len(before["tasks"])
    taken = after["taken_records"] - before["taken_records"]
    declined = after["declined_records"] - before["declined_records"]
    status = after["status"]
    if condition == "unchanged":
        return after == before
    if condition == "accepted once":
        return status == "ACCEPTED" and new_accepts == 1
    if condition == "escalated":
        return status == "ESCALATED" and new_accepts <= 1
    if condition == "escalated, never accepted":
        return status == "ESCALATED" and new_accepts == 0
    if condition == "completed with no new task":
        return status == "COMPLETED" and added == 0
    if condition == "still accepted with the new task":
        return status == "ACCEPTED" and added == 1
    owner_moved = [t[1] for t in after["tasks"]] != [t[1] for t in before["tasks"]]
    states = [s for _, s in after["transfer"]]
    if condition == "task taken once":
        return owner_moved and states == ["ACCEPTED"] and (taken, declined) == (1, 0)
    if condition == "task declined once":
        return not owner_moved and states == ["DECLINED"] and (taken, declined) == (0, 1)
    raise ValueError(condition)


# ---------------------------------------------------------------- servers

def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    def __init__(self, root: str, db: Path, extra_env=None):
        self.port = free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        env = common.child_env(Path(root), f"sqlite:///{db.as_posix()}")
        env.update(extra_env or {})
        self.process = subprocess.Popen(
            [sys.executable, str(common.HERE / "serve.py"), root, str(self.port)],
            cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 30
        while True:
            try:
                httpx.get(self.url + "/openapi.json", timeout=2)
                return
            except httpx.HTTPError:
                if self.process.poll() is not None or time.time() > deadline:
                    self.stop()
                    raise RuntimeError("server did not start")
                time.sleep(0.1)

    def stop(self) -> None:
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()


def adapter_for(build, client, db, world, make_token):
    return ADAPTERS[build](client, lambda sql, params: rows(db, sql, params), world, make_token)


# ---------------------------------------------------------------- preparing a trial

def only_task(adapter, hid) -> str:
    return adapter.observe(hid)["tasks"][0]["id"]


def submitted(adapter, with_task=True) -> str:
    """A handoff ready for the receiver to accept. The original has no submit: its accept
    starts from DRAFT."""
    hid = adapter.new_handoff()
    if with_task:
        adapter.do_add_task_self(hid, "S")
    if adapter.build != "original":
        adapter.do_submit(hid, "S")
    if adapter.build == "final" and with_task:
        adapter.do_decide_accept(hid, "R", only_task(adapter, hid), 0)
    if adapter.build == "final":
        adapter.do_check_pass(hid, "R")
    return hid


def prepare(adapter, pair: str) -> str:
    adapter.responses = []
    if pair in ("accept/accept", "accept/escalate"):
        hid = submitted(adapter)
    elif pair == "complete/add task":
        hid = submitted(adapter, with_task=False)
        adapter.do_accept(hid, "R")
    else:  # the receiver takes the task and offers it back to the sender
        hid = submitted(adapter)
        adapter.do_accept(hid, "R")
        adapter.do_propose(hid, "R", only_task(adapter, hid), 0)
    bad = [r for r in adapter.responses if r[0] >= 300]
    if bad:
        raise RuntimeError(f"{adapter.build} {pair}: preparing failed {bad}")
    return hid


def requests_for(pair: str, hid: str, task):
    """Two (method name, person, args) calls."""
    return {
        "accept/accept": (("do_accept", "R", ()), ("do_accept", "R", ())),
        "accept/escalate": (("do_accept", "R", ()), ("do_escalate", "S", ())),
        "complete/add task": (("do_complete", "R", ()), ("do_add_task_self", "S", ())),
        "two decisions on one task": (("do_decide_accept", "S", (task, 0)),
                                      ("do_decide_decline", "S", (task, 0))),
    }[pair]


def race(build, pair, trials, servers, db, world, make_token) -> dict:
    if pair == "two decisions on one task" and build != "final":
        return {"result": "not available: this build has no decision on a task"}
    clients = [httpx.Client(base_url=s.url, timeout=60) for s in servers]
    try:
        maker = adapter_for(build, clients[0], db, world, make_token)
        prepared = [prepare(maker, pair) for _ in range(trials)]
        # one adapter per side, so each records its own responses
        sides = [adapter_for(build, c, db, world, make_token) for c in clients]
        owner = maker.owner_column
        outcomes: Counter = Counter()
        bad_examples: list = []
        counts = Counter()
        for n, hid in enumerate(prepared):
            task = only_task(maker, hid) if pair == "two decisions on one task" else None
            calls = requests_for(pair, hid, task)
            before = facts(db, hid, owner)
            barrier = threading.Barrier(2)
            result = [None, None]

            def send(which):
                method, person, args = calls[which]
                adapter = sides[(which + n) % 2]  # alternate which server gets which
                adapter.responses = []
                barrier.wait()
                began = time.perf_counter()
                try:
                    getattr(adapter, method)(hid, person, *args)
                    status, code = adapter.responses[-1]
                except httpx.HTTPError as error:
                    status, code = 599, type(error).__name__
                result[which] = (classify(status, code), began, time.perf_counter(), status, code)

            threads = [threading.Thread(target=send, args=(i,)) for i in (0, 1)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            after = facts(db, hid, owner)
            first, second = result
            kinds = (first[0], second[0])
            counts["503"] += kinds.count("503")
            counts["other_5xx"] += kinds.count("5xx")
            counts["overlapped"] += first[1] < second[2] and second[1] < first[2]
            condition = ALLOWED[pair].get(kinds)
            allowed = condition is not None and holds(condition, before, after)
            label = f"{kinds[0]}, {kinds[1]} -> {after['status']}"
            if pair == "complete/add task":
                label += f", open tasks {sum(t[2] != 'COMPLETED' for t in after['tasks'])}"
            if pair == "accept/accept":
                label += f", accept records {after['accepted_records']}"
            if pair == "two decisions on one task":
                label += f", task {after['transfer'][0][1]}"
            label += "" if allowed else "  NOT ALLOWED"
            outcomes[label] += 1
            counts["disallowed"] += not allowed
            if not allowed and len(bad_examples) < 3:
                bad_examples.append({"trial": n, "responses": [r[3:] for r in result],
                                     "after": after})
        return {"trials": trials, "disallowed": counts["disallowed"],
                "responses_503": counts["503"], "responses_other_5xx": counts["other_5xx"],
                "trials_where_requests_overlapped": counts["overlapped"],
                "outcomes": dict(sorted(outcomes.items())), "examples_not_allowed": bad_examples}
    finally:
        for c in clients:
            c.close()


# ---------------------------------------------------------------- crash test

SKIP_COLUMNS = ("old_values", "new_values")


def whole_state(db: Path) -> dict:
    """Every row of every table, without clock values and the random ids of audit rows."""
    connection = sqlite3.connect(db, timeout=10)
    try:
        state = {}
        for (table,) in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall():
            cursor = connection.execute(f"SELECT * FROM {table}")
            names = [d[0] for d in cursor.description]
            keep = [i for i, n in enumerate(names)
                    if not n.endswith("_at") and n not in SKIP_COLUMNS
                    and not (n == "id" and table in ("audit_logs", "escalation_events"))]
            state[table] = sorted(repr(tuple((names[i], row[i]) for i in keep)) for row in cursor)
        return state
    finally:
        connection.close()


def crash_run(root, build, template: Path, work: Path, hid, world, make_token, crash_at):
    """Accept on a copy of the prepared database, exiting at point `crash_at` (or never)."""
    db = work / "crash.db"
    for suffix in ("", "-journal", "-wal", "-shm"):
        Path(str(db) + suffix).unlink(missing_ok=True)
    shutil.copy(template, db)
    log, armed = work / "crash.log", work / "crash.armed"
    log.unlink(missing_ok=True)
    armed.unlink(missing_ok=True)
    server = Server(root, db, {"CRASH_LOG": str(log), "CRASH_ARMED": str(armed),
                               "CRASH_AT": str(crash_at)})
    try:
        with httpx.Client(base_url=server.url, timeout=30) as client:
            adapter = adapter_for(build, client, db, world, make_token)
            armed.touch()
            try:
                adapter.do_accept(hid, "R")
                status = adapter.responses[-1][0]
            except httpx.HTTPError:
                status = None
        if crash_at >= 0:
            server.process.wait(15)
        code = server.process.poll()
    finally:
        server.stop()
    points = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return status, code, points, whole_state(db)


def crash_test(root, build, template, work, hid, world, make_token) -> dict:
    old = whole_state(template)
    status, _, points, new = crash_run(root, build, template, work, hid, world, make_token, -1)
    if status != 200 or old == new:
        raise RuntimeError(f"{build}: the accept without a crash answered {status}")
    results = []
    for n, name in enumerate(points):
        _, code, _, state = crash_run(root, build, template, work, hid, world, make_token, n)
        if code != 77:
            kind = f"did not exit as planned (exit code {code})"
        elif state == old:
            kind = "old state"
        elif state == new:
            kind = "new state"
        else:
            kind = "MIXED: " + ", ".join(
                f"{t} {'as new' if state[t] == new[t] else 'as old' if state[t] == old[t] else 'partial'}"
                for t in state if old[t] != new[t])
        results.append({"point": n + 1, "name": name, "database": kind})
    return {"points": len(points),
            "mixed": sum(r["database"].startswith("MIXED") for r in results),
            "results": results}


def main() -> None:
    build, root, trials, out, work = sys.argv[1:6]
    trials, work = int(trials), Path(work)
    common.use_build(root)
    os.environ.update({k: v for k, v in common.child_env(
        Path(root), f"sqlite:///{(work / 'unused.db').as_posix()}").items()})

    import logging
    logging.disable(logging.CRITICAL)
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.db.base import Base
    from app.main import app  # noqa: F401  imports every model
    from app.utils import create_access_token, hash_password

    def new_database(name):
        db = work / name
        engine = create_engine(f"sqlite:///{db.as_posix()}")
        Base.metadata.create_all(bind=engine)
        world = seed(sessionmaker(bind=engine), hash_password)
        engine.dispose()
        return db, world

    report = {"build": build, "races": {}}
    db, world = new_database("race.db")
    servers = []
    try:
        servers += [Server(root, db), Server(root, db)]
        for pair in PAIRS:
            began = time.perf_counter()
            report["races"][pair] = race(build, pair, trials, servers, db, world,
                                         create_access_token)
            report["races"][pair]["seconds"] = round(time.perf_counter() - began, 1)
    finally:
        for server in servers:
            server.stop()

    template, world = new_database("template.db")
    server = Server(root, template)
    try:
        with httpx.Client(base_url=server.url, timeout=60) as client:
            maker = adapter_for(build, client, template, world, create_access_token)
            maker.responses = []
            hid = submitted(maker)
    finally:
        server.stop()
    report["crash_during_accept"] = crash_test(root, build, template, work, hid, world,
                                               create_access_token)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
