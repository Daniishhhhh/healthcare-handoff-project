"""Explores one build in-process. Run by compare_builds.py inside that build's folder:

    python worker.py BUILD ROOT MAX_TASKS MAX_STATES TIME_LIMIT OUT.json
"""

import json
import sys
import time
import zlib
from collections import Counter, deque

import common
from adapters import ADAPTERS, seed
from invariants import INVARIANTS


def main() -> None:
    build, root, max_tasks, max_states, time_limit, out = sys.argv[1:7]
    max_tasks, max_states, time_limit = int(max_tasks), int(max_states), float(time_limit)
    common.use_build(root)

    import logging
    logging.disable(logging.CRITICAL)
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine, event
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    from app.db.base import Base
    from app.db.database import get_db
    from app.main import app
    from app.utils import create_access_token, hash_password

    engine = create_engine("sqlite:///:memory:", poolclass=StaticPool,
                           connect_args={"check_same_thread": False})
    if build != "original":  # the original never turns foreign keys on
        event.listen(engine, "connect",
                     lambda c, r: c.execute("PRAGMA foreign_keys=ON").close())
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    raw = engine.raw_connection().driver_connection

    def query(sql, params):
        return raw.execute(sql, params).fetchall()

    world = seed(factory, hash_password)
    began = time.perf_counter()
    with TestClient(app, raise_server_exceptions=False) as client:
        adapter = ADAPTERS[build](client, query, world, create_access_token)
        hid = adapter.new_handoff()
        report = explore(adapter, hid, raw, max_tasks, max_states, time_limit)
    report.update(build=build, seconds=round(time.perf_counter() - began, 1))
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)


def explore(adapter, hid, raw, max_tasks, max_states, time_limit) -> dict:
    checked = [n for n in INVARIANTS if n not in adapter.absent]
    start_obs = adapter.observe(hid)
    start_db = raw.serialize()
    # history: whether the handoff is in review or beyond through a submit (part of the state)
    start_key = adapter.key(start_obs, ())
    seen = {start_key}
    queue = deque([(zlib.compress(start_db, 1), start_obs, [])])
    edges = refused = 0
    broken: Counter = Counter()
    examples: dict = {}
    server_errors: Counter = Counter()
    server_error_examples: dict = {}
    accepted: Counter = Counter()
    available: set = set()
    missing: set = set()
    statuses: Counter = Counter({start_obs["status"]: 1})
    truncated = None
    began = time.perf_counter()

    while queue:
        if time.perf_counter() - began > time_limit:
            truncated = "time limit"
            break
        packed, before, path = queue.popleft()
        snapshot = zlib.decompress(packed)
        raw.deserialize(snapshot)
        dirty = False
        for name, actor, run in adapter.actions(hid, before, max_tasks):
            base = name.split("[")[0]
            if run is None:
                missing.add(base)
                continue
            available.add(base)
            if dirty:
                raw.deserialize(snapshot)
            changes = raw.total_changes
            adapter.responses = []
            run()
            dirty = raw.total_changes != changes
            edges += 1
            step = f"{actor}:{name}"
            for status, code in adapter.responses:
                if status >= 500:
                    label = f"{base} {status} {code}"
                    server_errors[label] += 1
                    server_error_examples.setdefault(label, path + [step])
            if adapter.responses and adapter.responses[-1][0] >= 400:
                refused += 1
            else:
                accepted[base] += 1
            if not dirty:
                continue
            after = adapter.observe(hid)
            for inv in checked:
                problems = INVARIANTS[inv](before, after, base, actor)
                if problems:
                    broken[inv] += 1
                    kinds = examples.setdefault(inv, {})
                    for problem in problems:  # breadth-first: the first path is a shortest one
                        kinds.setdefault(problem, {"count": 0, "path": path + [step]})
                        kinds[problem]["count"] += 1
            key = adapter.key(after, ())
            if key in seen:
                continue
            if len(seen) >= max_states:
                truncated = "state cap"
                continue
            seen.add(key)
            statuses[after["status"]] += 1
            queue.append((zlib.compress(raw.serialize(), 1), after, path + [step]))

    def verdict(inv):
        if inv in adapter.absent:
            return {"result": "property absent"}
        if inv == "I1" and "deactivate" not in available:
            return {"result": "not exercised: no route deactivates a user"}
        if broken[inv]:
            return {"result": "violated", "violating_transitions": broken[inv],
                    "problems": examples[inv]}
        if truncated:
            return {"result": f"none found, search truncated by the {truncated}"}
        return {"result": "no violation found"}

    return {
        "max_tasks": max_tasks,
        "max_states": max_states,
        "time_limit_seconds": time_limit,
        "complete": truncated is None,
        "truncated_by": truncated,
        "states": len(seen),
        "states_not_expanded": len(queue),
        # every state reachable in fewer actions than this was expanded (not under a state cap)
        "expanded_all_below_depth": len(queue[0][2]) if truncated == "time limit" and queue else None,
        "transitions_tried": edges,
        "transitions_refused": refused,
        "states_by_status": dict(sorted(statuses.items())),
        "invariants": {inv: verdict(inv) for inv in INVARIANTS},
        "server_errors_5xx": {k: {"count": v, "path": server_error_examples[k]}
                              for k, v in sorted(server_errors.items())},
        "actions_not_available": sorted(missing - available),
        "accepted_by_action": dict(sorted(accepted.items())),
    }


if __name__ == "__main__":
    main()
