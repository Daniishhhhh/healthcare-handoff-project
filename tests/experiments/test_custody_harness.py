"""The HTTP harness of E2: its search key, and a negative control for each of its checks.

experiments/custody/invariants.py is separate from app/domain/custody.py. A check that
reports nothing means something only if it can be seen to report a breach.
"""

from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.utils import create_access_token, hash_password
from experiments.custody import common
from experiments.custody.adapters import Final, seed
from experiments.custody.invariants import INVARIANTS


@pytest.fixture
def final(client, db_engine):
    raw = db_engine.raw_connection().driver_connection
    world = seed(sessionmaker(bind=db_engine), hash_password)
    adapter = Final(client, lambda sql, params: raw.execute(sql, params).fetchall(),
                    world, create_access_token)
    hid = adapter.new_handoff()
    adapter.do_submit(hid, "S")
    return adapter, hid


def test_the_key_counts_the_free_restarts(final):
    """Two states that differ only in this behave differently: the third restart fails."""
    adapter, hid = final
    seen = []
    for _ in range(3):
        obs = adapter.observe(hid)
        seen.append((obs["reopens"], obs["failed"], adapter.key(obs, ())))
        adapter.do_check_start(hid, "R")
        adapter.do_check_reopen(hid, "R")
    obs = adapter.observe(hid)
    assert [(r, f) for r, f, _ in seen] == [(0, 0), (1, 0), (2, 0)]
    assert (obs["reopens"], obs["failed"]) == (2, 1)  # the third one counted as failed
    assert len({key for _, _, key in seen}) == 3


def test_a_check_the_system_voided_is_not_a_free_restart(final):
    adapter, hid = final
    adapter.do_check_start(hid, "R")
    adapter.do_return(hid, "S")  # voids the open check, with nobody on its record
    assert adapter.query("SELECT status FROM receiver_checks", ())[0][0] == "VOID"
    assert adapter.observe(hid)["reopens"] == 0


# ---------------------------------------------------------------- negative controls

def state(status="PENDING_REVIEW", owner="S", done=False, tasks=None, audit=(), **more):
    task = {"id": "t", "owner": owner, "done": done, "proposed_to": None, "pending": None}
    return {"status": status, "ready": True, "active": ("S", "R", "O", "A"),
            "responsible": "S", "passed_now": False, "audit": list(audit),
            "tasks": [task] if tasks is None else tasks, **more}


def record(action, entity="HANDOFF_ITEM", entity_id="t", reason=""):
    return {"action": action, "entity": entity, "entity_id": entity_id, "reason": reason}


PROPOSED = {"id": "t", "owner": "S", "done": False, "proposed_to": "R", "pending": "ACCEPT"}
OVERRIDE = record("ACCEPT_OVERRIDE", "HANDOFF", "h", "a reason long enough")

# name: (breach, the nearest thing that is allowed); each is (before, after, action, actor)
CONTROLS = {
    "I1": ((state(), state(active=("R", "O", "A")), "deactivate", "A"),
           (state(done=True), state(done=True, active=("R", "O", "A")), "deactivate", "A")),
    "I2": ((state(), state(owner="R"), "complete", "S"),
           (state(tasks=[PROPOSED]), state("ACCEPTED", owner="R"), "accept", "R")),
    "I3": ((state("ACCEPTED"), state("COMPLETED"), "complete", "R"),
           (state("ACCEPTED", done=True), state("COMPLETED", done=True), "complete", "R")),
    "I4": ((state(), state(owner="R"), "reassign_task", "A"),
           (state(), state(owner="R", audit=[record("TASK_REASSIGN")]), "reassign_task", "A")),
    "I5": ((state(), state("ACCEPTED"), "accept", "R"),
           (state(), state("ACCEPTED", audit=[OVERRIDE]), "accept_override", "R")),
    "I6": ((state(), state(responsible="O"), "complete", "S"),
           (state(), state(responsible="O"), "reassign_handoff", "A")),
    "I7": ((state("DRAFT"), state("ESCALATED"), "escalate", "S"),
           (state("DRAFT"), state("PENDING_REVIEW"), "submit", "S")),
}


@pytest.mark.parametrize("name", sorted(INVARIANTS))
def test_each_check_reports_a_breach_and_passes_its_legal_neighbour(name):
    breach, legal = CONTROLS[name]
    assert INVARIANTS[name](*breach)
    assert INVARIANTS[name](*legal) == []


def test_the_app_accepts_the_secret_the_harness_gives_it(monkeypatch):
    """A file database and no DEBUG, as in the runs: a published or weak key stops the app."""
    env = common.child_env(Path("."), "sqlite:///run.db")
    for name in ("SECRET_KEY", "DATABASE_URL", "DEBUG"):
        monkeypatch.setenv(name, env[name])
    assert Settings().secret_key == env["SECRET_KEY"]
    # the servers of the race test must accept the tokens of the process that starts them
    assert common.child_env(Path("."), "sqlite:///other.db")["SECRET_KEY"] == env["SECRET_KEY"]


def test_a_second_decision_that_arrives_late_is_refused_as_403(final):
    """The pair of race_worker "two decisions on one task", one after the other. The table
    allows 409 for the loser; a loser that reads after the winner committed gets this."""
    adapter, _ = final
    hid = adapter.new_handoff()
    adapter.do_add_task_self(hid, "S")
    adapter.do_submit(hid, "S")
    task = adapter.observe(hid)["tasks"][0]["id"]
    adapter.do_decide_accept(hid, "R", task, 0)
    adapter.do_check_pass(hid, "R")
    adapter.do_accept(hid, "R")
    adapter.do_propose(hid, "R", task, 0)
    adapter.responses = []
    adapter.do_decide_accept(hid, "S", task, 0)
    adapter.do_decide_decline(hid, "S", task, 0)
    assert adapter.responses == [(200, None), (403, "INSUFFICIENT_PERMISSIONS")]
