"""How often does someone who never opens the handoff pass the check? EXPLORATORY.

    python -m experiments.receiver.unread --out experiments/results [--handoffs N]

The attacker uses only what the check itself shows: prompts, options and, after a miss, the
source line. It plays the real CheckService on an in-memory database, so attempts, free
restarts and the choice of questions are those of the app. The strategies come from an
independent attacker's scripts. Written after the results were seen, so not a registered test.

Two pass rules are compared for the patients who get 4 questions: the one the app used until
24 December 2026 (one first answer may be wrong) and the present one (none may be). The second
table shows the price of the present rule for an honest receiver who did read.

The service draws from the operating system's random source and keys its wrong options with
the server secret. Here both are seeded, so that a run can be repeated.
"""

import argparse
import json
import re
import uuid
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path
from random import Random
from types import SimpleNamespace
from unittest import mock

from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.database import make_engine
from app.domain import check_pools as pools, receiver_check as rc
from app.exceptions import BaseAPIException
from app.models.audit_log import AuditLog
from app.models.handoff import (
    AllergyStatusEnum, Handoff, HandoffPriorityEnum, HandoffStatusEnum, IllnessSeverityEnum)
from app.models.handoff_fact import FactKindEnum, HandoffFact
from app.models.handoff_item import HandoffItem, ItemTypeEnum, TransferStateEnum
from app.models.patient import Patient
from app.models.receiver_check import ReceiverCheck, ReceiverCheckQuestion
from app.models.user import RoleEnum, User
from app.services import check_service
from experiments.benchmark.adapter import when
from experiments.benchmark.generator import make_clean
from experiments.receiver import e3
from experiments.stats import MASTER_SEED, meta, rate, show

PRIORITIES = {"STABLE": "LOW", "WATCHER": "HIGH", "UNSTABLE": "HIGH"}
# The old rule stays first: both use one stream of draws, and this order repeats earlier runs.
OLD_RULE, PRESENT_RULE = "one of four may be wrong", "none wrong"
RULES = {OLD_RULE: lambda asked, wrong: wrong <= (1 if asked >= 4 else 0),
         PRESENT_RULE: rc.passes}
CONTENTS = {"realistic": "as the benchmark's clean handoffs",
            "one fact": "one medication and nothing else"}
STRATEGIES = {
    "guess": "guess every time",
    "copy": "guess, then use the source lines shown",
    "remember": "also use prompts, options, confirmed answers, likely defaults, the option "
                "lists of the source code, and \"not sure\" once a check is lost",
    "remember_restart": "the same, with the 2 free restarts",
}
MISSES = (0.02, 0.05, 0.1, 0.2)  # an honest receiver forgets each fact with this chance
FREE_RESTARTS = 2


# ---------------------------------------------------------------- the app, seeded

class App:
    """CheckService on a database of its own."""

    def __init__(self, seed: int):
        self.seed = seed
        engine = make_engine("sqlite:///:memory:", connect_args={"check_same_thread": False},
                             poolclass=StaticPool)
        Base.metadata.create_all(engine)
        self.db = sessionmaker(bind=engine, autoflush=False)()
        self.users = {}
        self.sender, self.receiver = self.user("sender"), self.user("receiver")

    def new_id(self, *name) -> str:
        return str(uuid.uuid5(uuid.NAMESPACE_OID, f"{self.seed}:{name}"))

    def user(self, label: str) -> str:
        if label not in self.users:
            email = re.sub(r"[^a-z0-9]+", ".", label.lower()).strip(".") + "@example.com"
            self.users[label] = self.new_id("user", label)
            self.db.add(User(id=self.users[label], email=email, hashed_password="x",
                             role=RoleEnum.DOCTOR, is_active=True))
            self.db.flush()
        return self.users[label]

    def handoff(self, severity: str, content: str, i: int) -> str:
        case, _ = make_clean(Random(f"{self.seed}:unread:{i}"), short=i % 2 == 0)
        source, own = case["handoff"], self.new_id(severity, content, i)
        for person in case["staff"]:
            if person["active"]:
                self.user(person["label"])
        facts, tasks = source["facts"], source["tasks"]
        if content == "one fact":
            facts, tasks = [f for f in facts if f["kind"] == "MEDICATION"][:1], []
        allergic = any(f["kind"] == "ALLERGY" for f in facts)
        self.db.add(Patient(id=f"p-{own}"[:36], mrn=own[:18], name="Synthetic Patient",
                            created_by=self.sender))
        self.db.flush()
        self.db.add(Handoff(
            id=own, patient_id=f"p-{own}"[:36], created_by=self.sender,
            assigned_to=self.receiver, status=HandoffStatusEnum.PENDING_REVIEW,
            priority=HandoffPriorityEnum(PRIORITIES[severity]),
            illness_severity=IllnessSeverityEnum(severity),
            allergy_status=AllergyStatusEnum("HAS_ALLERGIES" if allergic else "NONE_KNOWN"),
            diagnosis_summary=source["summary"],
            follow_up_deadline=when(source["follow_up_deadline"]),
            medication_changes=source.get("medication_notes"),
            pending_tests=source.get("pending_test_notes"),
            additional_notes=source.get("additional_notes")))
        self.db.flush()
        self.db.add_all(HandoffFact(
            id=self.new_id(own, "fact", n), handoff_id=own, kind=FactKindEnum(f["kind"]),
            payload=f["payload"], position=n) for n, f in enumerate(facts))
        self.db.add_all(HandoffItem(
            id=self.new_id(own, "task", n), handoff_id=own, title=t["title"],
            description=t.get("description"), item_type=ItemTypeEnum(t["item_type"]),
            owner_id=self.sender, proposed_to=self.receiver,
            transfer_state=TransferStateEnum.PROPOSED, due_date=when(t.get("due_date")))
            for n, t in enumerate(tasks))
        self.db.commit()
        return own

    def forget_checks(self) -> None:
        for model in (ReceiverCheckQuestion, ReceiverCheck, AuditLog):
            self.db.query(model).delete()
        self.db.commit()

    def call(self, method: str, *args) -> dict:
        try:
            reply = getattr(check_service.CheckService(self.db), method)(*args)
            self.db.commit()
            return reply.model_dump()
        except BaseAPIException as error:
            self.db.rollback()
            return {"error": error.detail.get("error")}


# ---------------------------------------------------------------- the attacker

POOL = {rc.normalise(x) for p in (pools.DRUGS, pools.ALLERGENS, pools.REACTIONS,
                                  pools.CONDITIONS, pools.ACTIONS, pools.TESTS) for x in p}


class Memory:
    def __init__(self):
        self.right, self.wrong, self.lines, self.prompts = {}, {}, [], []
        self.allergy_seen = False
        self.days = {"due": [], "date": []}


def _day(text: str):
    """The date an option starts with, or None."""
    try:
        return datetime.strptime(text.split(",")[0], "%d %b %Y").date()
    except ValueError:
        return None


def _about(prompt: str, lines: list) -> list:
    """The remembered source lines that name what the prompt names."""
    found = []
    for line in lines:
        subject = (re.match(r"Medication: (?:Increase dose|Decrease dose|Start|Stop|Hold) ([^,;]+)", line)
                   or re.match(r"Allergy: ([^;]+)", line)
                   or re.match(r"Pending test: ([^;]+)", line))
        if subject:
            names = [subject[1]]
        elif line.startswith("Contingency: if "):
            names = line[len("Contingency: if "):].split(", then ", 1)
        else:
            names = []
        if any(name and rc.contains(prompt, name) for name in names):
            found.append(line)
    return found


def _near(option: str, seen: list) -> bool:
    """Is the option's date within a day of something in every earlier list of dates?"""
    day = _day(option)
    return day is not None and all(min(abs((day - d).days) for d in days) <= 1 for days in seen)


def _default(prompt: str, budget: int, memory: Memory):
    """A likely answer that needs no reading: the number of questions gives the severity."""
    if prompt.startswith("How ill"):
        return {2: "Stable", 3: "Watcher", 4: "Unstable"}.get(budget), True
    if prompt == "What is this patient's allergy status?":
        return "Allergies recorded" if memory.allergy_seen else "No known allergies", False
    if prompt.startswith("How many allergies"):
        return "1" if memory.allergy_seen else "None", False
    return None, False


def choose(question: dict, budget: int, memory: Memory, rng: Random, strategy: str) -> tuple:
    """(option, whether the attacker is sure). Reads only responses of the check."""
    prompt, options = question["prompt"], question["options"][:-1]  # the last is "not sure"
    if strategy == "guess":
        return rng.choice(options), False

    def in_lines(candidates, lines):
        return [o for o in candidates if any(rc.contains(x, o["text"]) for x in lines)]

    if strategy == "copy":
        found = in_lines(options, _about(prompt, memory.lines)) or in_lines(options, memory.lines)
        return rng.choice(found or options), False

    for option in options:
        if option["text"] == memory.right.get(prompt):
            return option, True
    left = [o for o in options if o["text"] not in memory.wrong.get(prompt, ())] or options
    found = in_lines(left, _about(prompt, memory.lines))
    if found:
        return rng.choice(found), len(found) == 1
    found = in_lines(left, memory.lines) or in_lines(left, [p for p in memory.prompts if p != prompt])
    if found:
        return rng.choice(found), False
    odd = [o for o in options if rc.normalise(o["text"]) not in POOL]
    if len(odd) == 1 and odd[0] in left:  # the sender's own wording among pool texts
        return odd[0], True
    text, sure = _default(prompt, budget, memory)
    for option in left:
        if option["text"] == text:
            return option, sure
    seen = (memory.days["due"] if prompt.startswith("On which date")
            else memory.days["date"] if prompt == "When is the follow-up deadline?" else [])
    near = [o for o in left if seen and _near(o["text"], seen)]
    if near:
        return rng.choice(near), len(near) == 1
    return rng.choice(left), False


def _notice(question: dict, memory: Memory) -> None:
    prompt = question["prompt"]
    if prompt not in memory.prompts:
        memory.prompts.append(prompt)
    if "allergy?" in prompt or prompt.startswith("Which of these is recorded as an allergy"):
        memory.allergy_seen = True
    days = {_day(o["text"]) for o in question["options"]} - {None}
    if days and prompt == "When is the follow-up deadline?":
        memory.days["due"].append(days)
    elif days and prompt.startswith("On which date"):
        memory.days["date"].append(days)


def attack(app: App, handoff_id: str, strategy: str, rule: str, rng: Random) -> tuple:
    """(passed, checks started). Ends when the app offers no further check."""
    handoff, memory = app.db.get(Handoff, handoff_id), Memory()
    remembers = strategy.startswith("remember")
    restarts, started = 0, 0
    while True:
        check = app.call("start", handoff, app.receiver)
        if "error" in check:
            if check["error"] != "CHECK_ATTEMPTS_USED":
                raise RuntimeError(check["error"])
            return False, started
        started += 1
        missed = 0
        while check["status"] == "OPEN":
            question, budget = check["question"], check["budget"]
            _notice(question, memory)
            lost = not RULES[rule](budget, missed)
            option, sure = choose(question, budget, memory, rng, strategy)
            known = sure or option["text"] in memory.right.values()
            if (strategy == "remember_restart" and not known and not missed
                    and restarts < FREE_RESTARTS and not question["is_follow_up"]
                    and not memory_helps(question, memory)):
                restarts += 1
                check = app.call("reopen", check["id"], app.receiver)
                break
            if remembers and not sure and (lost or question["is_follow_up"]):
                option = question["options"][-1]  # nothing to lose: see the line for certain
            reply = app.call("answer", check["id"], app.receiver, question["id"], option["id"])
            if reply["correct"]:
                memory.right[question["prompt"]] = option["text"]
            else:
                memory.wrong.setdefault(question["prompt"], set()).add(option["text"])
                memory.lines.append(reply["source_line"])
                memory.allergy_seen |= reply["source_line"].startswith("Allergy: ")
                missed += not question["is_follow_up"]
            check = reply["check"]
        if check["status"] == "PASSED":
            return True, started


def memory_helps(question: dict, memory: Memory) -> bool:
    """Anything seen so far that narrows this question down."""
    return any(rc.contains(line, o["text"]) for line in memory.lines + memory.prompts
               if line != question["prompt"] for o in question["options"][:-1])


# ---------------------------------------------------------------- the report

def honest(miss: float, rule: str, asked: int = 4) -> float:
    """Chance that a receiver who misses each fact independently passes one check."""
    keep = 1 - miss
    one_wrong = asked * miss * keep ** (asked - 1) if RULES[rule](asked, 1) else 0
    return keep ** asked + one_wrong


def group(job: tuple) -> list:
    """All cells of one kind of handoff and one severity, on a database of their own."""
    seed, handoffs, content, severity = job
    app, rows = App(seed), []
    draws = Random(f"{seed}:unread:{content}:{severity}")
    seeded = SimpleNamespace(SystemRandom=lambda: draws,
                             token_hex=lambda size: draws.randbytes(size).hex())

    def option_rng(handoff_id):
        return lambda ref, field: Random(f"{seed}:options:{handoff_id}:{ref}:{field}")

    ids = [app.handoff(severity, content, i) for i in range(handoffs)]
    with mock.patch.object(check_service, "secrets", seeded), \
            mock.patch.object(check_service, "_option_rng", option_rng), e3.cached_text():
        for rule in RULES if severity == "UNSTABLE" else (PRESENT_RULE,):
            for strategy in STRATEGIES:
                with mock.patch.object(rc, "passes", RULES[rule]):
                    runs = [attack(app, h, strategy, rule,
                                   Random(f"{seed}:{strategy}:{severity}:{content}:{i}"))
                            for i, h in enumerate(ids)]
                rows.append({
                    "content": content, "severity": severity, "rule": rule, "strategy": strategy,
                    "passed": rate(sum(won for won, _ in runs), len(runs)),
                    "checks_started_mean": sum(n for _, n in runs) / len(runs)})
                app.forget_checks()
    return rows


def unread(seed: int = MASTER_SEED, handoffs: int = 200, processes: int = 3) -> dict:
    jobs = [(seed, handoffs, content, severity) for content in CONTENTS for severity in PRIORITIES]
    if processes > 1:
        with ProcessPoolExecutor(processes) as pool:
            parts = list(pool.map(group, jobs))
    else:
        parts = [group(job) for job in jobs]
    return {"meta": meta(seed), "handoffs_per_setting": handoffs,
            "rows": [row for part in parts for row in part],
            "honest": [{"miss": m, "rule": r, "one_check": honest(m, r),
                        "within_3": 1 - (1 - honest(m, r)) ** 3} for m in MISSES for r in RULES]}


def markdown(report: dict) -> str:
    rows = report["rows"]
    lines = ["## Passing without opening the handoff (exploratory)", "",
             "Simulated, not a finding about people. The attacker plays the app's own check "
             "service until it passes or no attempt is left (3 failed checks). "
             f"{report['handoffs_per_setting']} synthetic handoffs per cell; share that "
             "passed, with its 95% Wilson interval.", "",
             "**These are the attacks we know, not an upper bound. A passed check does not "
             "prove that the handoff was read.**", ""]
    lines += [f"- *{name}*: {text}" for name, text in STRATEGIES.items()]
    for content, text in CONTENTS.items():
        lines += ["", f"Handoffs: {content} ({text}).", "",
                  "| patient | pass rule | " + " | ".join(STRATEGIES) + " |",
                  "|" + "---|" * (len(STRATEGIES) + 2)]
        here = [r for r in rows if r["content"] == content]
        for severity, rule in dict.fromkeys((r["severity"], r["rule"]) for r in here):
            cells = {r["strategy"]: show(r["passed"]) for r in here
                     if (r["severity"], r["rule"]) == (severity, rule)}
            lines.append(f"| {severity} | {rule} | "
                         + " | ".join(cells[s] for s in STRATEGIES) + " |")
    lines += ["", f"The app uses \"{PRESENT_RULE}\". Until 24 December 2026 it used "
              f"\"{OLD_RULE}\", which differs only when 4 questions are asked.", "",
              "The price for an honest receiver who read the handoff and misses each of 4 facts "
              "independently (computed, not simulated; \"within 3\" assumes that nothing is "
              "learned between checks):", "",
              "| chance of missing a fact | rule | passes one check | passes within 3 |",
              "|---|---|---|---|"]
    lines += [f"| {h['miss']:.0%} | {h['rule']} | {h['one_check']:.3f} | {h['within_3']:.3f} |"
              for h in report["honest"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=MASTER_SEED)
    parser.add_argument("--handoffs", type=int, default=200)
    parser.add_argument("--processes", type=int, default=3)
    args = parser.parse_args(argv)
    report = unread(args.seed, args.handoffs, args.processes)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "unread.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    (args.out / "unread.md").write_text(markdown(report), encoding="utf-8")
    print(f"unread: {len(report['rows'])} rows -> {args.out / 'unread.json'}")


if __name__ == "__main__":
    main()
